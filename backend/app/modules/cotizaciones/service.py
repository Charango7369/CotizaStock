"""
Servicios de dominio — módulo cotizaciones, archivos media y generación .odt.
"""

from __future__ import annotations

import io
import re
from datetime import datetime, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

import httpx
from PIL import Image as PilImage, UnidentifiedImageError
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.modules.cotizaciones.models import (
    NOTA_TECNICA_DEFAULT,
    ConfiguracionCotizacion,
    Cotizacion,
    DetalleCotizacion,
    EstadoCotizacion,
    MediaArchivo,
)
from app.modules.cotizaciones.odt_generator import decode_data_uri, generar_proforma_odt
from app.modules.cotizaciones.schemas import (
    ConfiguracionCotizacionUpdate,
    CotizacionCreate,
    CotizacionUpdate,
    DetalleCotizacionCreate,
)
from app.modules.inventario.models import Almacen, Negocio, Producto, Variante
from app.modules.ventas.models import Cliente


ZONA_BOLIVIA = ZoneInfo("America/La_Paz")
ALLOWED_IMAGE_FORMATS = {"PNG": "image/png", "JPEG": "image/jpeg", "WEBP": "image/webp"}
MAX_UPLOAD_BYTES = 6 * 1024 * 1024  # 6 MB


def anio_comercial_actual() -> int:
    return datetime.now(ZONA_BOLIVIA).year


# ===========================================================================
# 1. ARCHIVOS MEDIA (Fotos de catálogo y marcas de agua con transparencia)
# ===========================================================================
def guardar_imagen_media(
    db: Session,
    negocio_id: str,
    usuario_id: str | None,
    nombre_archivo: str,
    raw_bytes: bytes,
    preservar_original: bool = False,
) -> MediaArchivo:
    if not raw_bytes:
        raise ValueError("El archivo de imagen está vacío")
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise ValueError("La imagen supera el tamaño máximo permitido (6 MB)")

    try:
        with PilImage.open(io.BytesIO(raw_bytes)) as probe:
            probe.verify()
        with PilImage.open(io.BytesIO(raw_bytes)) as img:
            fmt = (img.format or "").upper()
            if fmt not in ALLOWED_IMAGE_FORMATS:
                raise ValueError("Formato no soportado. Usa imágenes PNG, JPEG o WEBP.")
            orig_w, orig_h = img.size

            if preservar_original:
                # Para marca de agua: conservar bytes originales intactos (transparencia 100% fiel)
                final_bytes = raw_bytes
                final_mime = ALLOWED_IMAGE_FORMATS[fmt]
                final_w, final_h = orig_w, orig_h
            else:
                # Para fotos de catálogo: redimensionar si excede 720px y convertir WEBP a PNG
                # para compatibilidad 100% universal en todas las versiones de LibreOffice Writer (.odt)
                max_dim = 720
                if max(orig_w, orig_h) > max_dim or fmt == "WEBP":
                    work = img.copy()
                    if max(orig_w, orig_h) > max_dim:
                        work.thumbnail((max_dim, max_dim), PilImage.Resampling.LANCZOS)
                    out = io.BytesIO()
                    if fmt in ("PNG", "WEBP"):
                        work.save(out, format="PNG", optimize=True)
                        final_mime = "image/png"
                    else:
                        if work.mode not in ("RGB", "L"):
                            work = work.convert("RGB")
                        work.save(out, format="JPEG", quality=88, optimize=True)
                        final_mime = "image/jpeg"
                    final_bytes = out.getvalue()
                    final_w, final_h = work.size
                else:
                    final_bytes = raw_bytes
                    final_mime = ALLOWED_IMAGE_FORMATS[fmt]
                    final_w, final_h = orig_w, orig_h
    except UnidentifiedImageError:
        raise ValueError("El archivo subido no es una imagen válida")

    media = MediaArchivo(
        negocio_id=negocio_id,
        usuario_id=usuario_id,
        nombre_archivo=(nombre_archivo or "imagen.png")[:255],
        mime_type=final_mime,
        tamano_bytes=len(final_bytes),
        ancho_px=final_w,
        alto_px=final_h,
        contenido=final_bytes,
    )
    db.add(media)
    db.commit()
    db.refresh(media)
    return media


def obtener_media_por_id(db: Session, media_id: str) -> MediaArchivo | None:
    return db.query(MediaArchivo).filter(MediaArchivo.id == media_id).first()


def resolver_media_para_negocio(
    db: Session,
    negocio_id: str,
    url: str | None,
) -> tuple[bytes, str] | None:
    """
    Resuelve imágenes para incrustar dentro de Pictures/ del .odt:
    1. Rutas internas /api/v1/media/<uuid> (con validación multi-tenant estricta)
    2. Data URIs base64 (data:image/...;base64,...)
    3. URLs externas http(s):// con validación de imagen
    """
    if not url:
        return None
    clean = url.strip()
    if not clean:
        return None

    media_match = re.search(r"/media/([0-9a-fA-F-]{36})(?:$|[/?#])", clean)
    if media_match:
        media_id = media_match.group(1)
        media = (
            db.query(MediaArchivo)
            .filter(MediaArchivo.id == media_id, MediaArchivo.negocio_id == negocio_id)
            .first()
        )
        if media and media.contenido:
            return media.contenido, media.mime_type
        return None

    if clean.startswith("data:image/"):
        return decode_data_uri(clean)

    if clean.startswith("http://") or clean.startswith("https://"):
        try:
            resp = httpx.get(clean, timeout=4.0, follow_redirects=True)
            if resp.status_code == 200 and len(resp.content) <= MAX_UPLOAD_BYTES:
                with PilImage.open(io.BytesIO(resp.content)) as img:
                    fmt = (img.format or "").upper()
                    if fmt in ALLOWED_IMAGE_FORMATS:
                        return resp.content, ALLOWED_IMAGE_FORMATS[fmt]
        except Exception:
            return None

    return None


# ===========================================================================
# 2. CONFIGURACIÓN DE PLANTILLA POR NEGOCIO
# ===========================================================================
def get_or_create_configuracion(db: Session, negocio_id: str) -> ConfiguracionCotizacion:
    config = (
        db.query(ConfiguracionCotizacion)
        .filter(ConfiguracionCotizacion.negocio_id == negocio_id)
        .first()
    )
    if config:
        return config

    negocio = db.query(Negocio).filter(Negocio.id == negocio_id).first()
    propietario = negocio.propietario if negocio else ""
    telefono = f"Cel {negocio.telefono}" if (negocio and negocio.telefono) else ""

    config = ConfiguracionCotizacion(
        negocio_id=negocio_id,
        correlativo_inicial=1001,
        pie_pagina_linea1=propietario or None,
        pie_pagina_linea2=telefono or None,
        localidad_default="Apolo",
        saludo_default="Distinguido Sr:",
        subtitulo_caracteristicas_default="El sistema cuenta con las siguientes características:",
        nota_tecnica_default=NOTA_TECNICA_DEFAULT,
        marca_default="",
        garantia_servicio_default="12 Meses.",
        tiempo_entrega_default="4 días Hábiles",
        forma_pago_default="al contado una vez concluido la instalación.",
        duracion_oferta_default="30 días.",
        lugar_entrega_default="Domicilio del cliente.",
        moneda_texto_default="Expresados en Bolivianos.",
        despedida_default="Un Cordial Saludo.",
        firmante_nombre_default=propietario or None,
        firmante_cargo_default="INGENIERO DE PROYECTOS",
    )
    db.add(config)
    db.commit()
    db.refresh(config)
    return config


def update_configuracion(
    db: Session,
    negocio_id: str,
    data: ConfiguracionCotizacionUpdate,
) -> ConfiguracionCotizacion:
    config = get_or_create_configuracion(db, negocio_id)
    updates = data.model_dump(exclude_unset=True)

    for url_field in ("marca_agua_url", "logo_servicio_url"):
        if url_field in updates and updates[url_field]:
            val = updates[url_field].strip()
            media_match = re.search(r"/media/([0-9a-fA-F-]{36})(?:$|[/?#])", val)
            if media_match:
                exists = (
                    db.query(MediaArchivo)
                    .filter(
                        MediaArchivo.id == media_match.group(1),
                        MediaArchivo.negocio_id == negocio_id,
                    )
                    .first()
                )
                if not exists:
                    raise ValueError(f"La imagen asignada a {url_field} no pertenece a este negocio")
            updates[url_field] = val
        elif url_field in updates:
            updates[url_field] = None

    for key, val in updates.items():
        setattr(config, key, val)

    config.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(config)
    return config


# ===========================================================================
# 3. NUMERACIÓN Y CRUD DE COTIZACIONES (SIN ALTERAR STOCK)
# ===========================================================================
def obtener_siguiente_numero(db: Session, negocio_id: str, anio: int | None = None) -> tuple[int, int, str]:
    anio_target = anio or anio_comercial_actual()
    config = get_or_create_configuracion(db, negocio_id)

    max_seq = (
        db.query(func.max(Cotizacion.numero_secuencial))
        .filter(
            Cotizacion.negocio_id == negocio_id,
            Cotizacion.anio == anio_target,
        )
        .scalar()
    )
    if max_seq is None:
        siguiente = config.correlativo_inicial
    else:
        siguiente = max(max_seq + 1, config.correlativo_inicial)

    codigo = f"{anio_target}/{siguiente:04d}"
    return anio_target, siguiente, codigo


def _construir_detalles(
    db: Session,
    negocio_id: str,
    lineas: list[DetalleCotizacionCreate],
) -> tuple[list[DetalleCotizacion], Decimal]:
    if not lineas:
        raise ValueError("La proforma debe incluir al menos un ítem")

    detalles_orm: list[DetalleCotizacion] = []
    subtotal_acum = Decimal("0.00")

    for idx, linea in enumerate(lineas, start=1):
        variante: Variante | None = None
        if linea.variante_id:
            variante = (
                db.query(Variante)
                .join(Producto, Variante.producto_id == Producto.id)
                .filter(
                    Variante.id == linea.variante_id,
                    Producto.negocio_id == negocio_id,
                )
                .first()
            )
            if not variante:
                raise ValueError(f"La variante {linea.variante_id} no existe o no pertenece a su negocio")

        if variante:
            prod = variante.producto
            producto_nombre = (linea.producto_nombre or prod.nombre).strip()
            variante_sku = linea.variante_sku if linea.variante_sku is not None else variante.sku
            es_servicio = linea.es_servicio if linea.es_servicio is not None else bool(prod.es_servicio)
            foto_url = linea.foto_url if linea.foto_url is not None else variante.foto_url
            precio_unit = (
                Decimal(str(linea.precio_unitario))
                if linea.precio_unitario is not None
                else Decimal(str(variante.precio_venta))
            )
            desc_base = (
                linea.descripcion
                if (linea.descripcion and linea.descripcion.strip())
                else (prod.descripcion if (prod.descripcion and prod.descripcion.strip()) else producto_nombre)
            )
        else:
            producto_nombre = (linea.producto_nombre or linea.descripcion or "").strip()[:200]
            if not producto_nombre:
                raise ValueError(f"El ítem #{idx} sin producto asociado requiere nombre o descripción")
            if linea.precio_unitario is None:
                raise ValueError(f"El ítem #{idx} requiere precio unitario")
            variante_sku = linea.variante_sku
            es_servicio = bool(linea.es_servicio)
            foto_url = linea.foto_url
            precio_unit = Decimal(str(linea.precio_unitario))
            desc_base = (linea.descripcion or producto_nombre).strip()

        cantidad = Decimal(str(linea.cantidad))
        descuento_linea = Decimal(str(linea.descuento_linea or Decimal("0.00")))
        bruto = (cantidad * precio_unit).quantize(Decimal("0.01"))
        if descuento_linea > bruto:
            raise ValueError(f"El descuento del ítem '{producto_nombre}' supera su importe")

        subtotal_linea = (bruto - descuento_linea).quantize(Decimal("0.01"))
        subtotal_acum += subtotal_linea

        detalles_orm.append(
            DetalleCotizacion(
                orden=linea.orden or idx,
                variante_id=variante.id if variante else None,
                producto_nombre=producto_nombre,
                variante_sku=variante_sku,
                descripcion=desc_base,
                foto_url=foto_url.strip() if foto_url else None,
                es_servicio=es_servicio,
                cantidad=cantidad,
                precio_unitario=precio_unit.quantize(Decimal("0.01")),
                descuento_linea=descuento_linea.quantize(Decimal("0.01")),
                subtotal=subtotal_linea,
            )
        )

    return detalles_orm, subtotal_acum


def _validar_referencias_negocio(
    db: Session,
    negocio_id: str,
    almacen_id: str | None,
    cliente_id: str | None,
) -> Cliente | None:
    if almacen_id:
        alm = (
            db.query(Almacen)
            .filter(Almacen.id == almacen_id, Almacen.negocio_id == negocio_id)
            .first()
        )
        if not alm:
            raise ValueError("El almacén indicado no pertenece a su negocio")

    cliente: Cliente | None = None
    if cliente_id:
        cliente = (
            db.query(Cliente)
            .filter(Cliente.id == cliente_id, Cliente.negocio_id == negocio_id)
            .first()
        )
        if not cliente:
            raise ValueError("El cliente seleccionado no pertenece a su negocio")
    return cliente


def _sugerir_parrafo_intro(titulo_proyecto: str, localidad: str | None) -> str:
    destino = f" en {localidad.strip()}" if (localidad and localidad.strip()) else ""
    return (
        f"Le envío la siguiente propuesta que incluye equipos, instalación y soporte técnico "
        f"para {titulo_proyecto.strip().lower()} para su domicilio{destino}."
    )


def crear_cotizacion(
    db: Session,
    negocio_id: str,
    usuario_id: str | None,
    data: CotizacionCreate,
) -> Cotizacion:
    config = get_or_create_configuracion(db, negocio_id)
    cliente = _validar_referencias_negocio(db, negocio_id, data.almacen_id, data.cliente_id)

    anio_gen, seq_gen, codigo_gen = obtener_siguiente_numero(db, negocio_id)
    if data.codigo and data.codigo.strip():
        codigo = data.codigo.strip()
        existente = (
            db.query(Cotizacion)
            .filter(Cotizacion.negocio_id == negocio_id, Cotizacion.codigo == codigo)
            .first()
        )
        if existente:
            raise ValueError(f"Ya existe una proforma con el código '{codigo}'")
        m = re.match(r"^(\d{4})/(\d+)$", codigo)
        if m:
            anio_gen = int(m.group(1))
            seq_gen = int(m.group(2))
    else:
        codigo = codigo_gen

    detalles_orm, subtotal = _construir_detalles(db, negocio_id, data.detalles)
    descuento_global = Decimal(str(data.descuento or Decimal("0.00"))).quantize(Decimal("0.01"))
    if descuento_global > subtotal:
        raise ValueError("El descuento global no puede superar el subtotal de la proforma")
    total = (subtotal - descuento_global).quantize(Decimal("0.01"))

    localidad = (
        data.localidad.strip()
        if data.localidad is not None
        else config.localidad_default
    )
    parrafo_intro = (
        data.parrafo_intro.strip()
        if (data.parrafo_intro and data.parrafo_intro.strip())
        else _sugerir_parrafo_intro(data.titulo_proyecto, localidad)
    )

    cot = Cotizacion(
        negocio_id=negocio_id,
        almacen_id=data.almacen_id,
        usuario_id=usuario_id,
        anio=anio_gen,
        numero_secuencial=seq_gen,
        codigo=codigo,
        estado=data.estado,
        cliente_id=cliente.id if cliente else None,
        cliente_nombre=data.cliente_nombre.strip() or (cliente.nombre if cliente else "Cliente"),
        cliente_nit=data.cliente_nit if data.cliente_nit is not None else (cliente.nit if cliente else None),
        cliente_telefono=(
            data.cliente_telefono
            if data.cliente_telefono is not None
            else (cliente.telefono if cliente else None)
        ),
        localidad=localidad or None,
        saludo=data.saludo if data.saludo is not None else config.saludo_default,
        titulo_proyecto=data.titulo_proyecto.strip(),
        parrafo_intro=parrafo_intro,
        subtitulo_caracteristicas=(
            data.subtitulo_caracteristicas
            if data.subtitulo_caracteristicas is not None
            else config.subtitulo_caracteristicas_default
        ),
        subtotal=subtotal,
        descuento=descuento_global,
        total=total,
        nota_tecnica=data.nota_tecnica if data.nota_tecnica is not None else config.nota_tecnica_default,
        marca=data.marca if data.marca is not None else config.marca_default,
        garantia_servicio=(
            data.garantia_servicio
            if data.garantia_servicio is not None
            else config.garantia_servicio_default
        ),
        tiempo_entrega=(
            data.tiempo_entrega
            if data.tiempo_entrega is not None
            else config.tiempo_entrega_default
        ),
        forma_pago=data.forma_pago if data.forma_pago is not None else config.forma_pago_default,
        duracion_oferta=(
            data.duracion_oferta
            if data.duracion_oferta is not None
            else config.duracion_oferta_default
        ),
        lugar_entrega=(
            data.lugar_entrega
            if data.lugar_entrega is not None
            else config.lugar_entrega_default
        ),
        moneda_texto=(
            data.moneda_texto
            if data.moneda_texto is not None
            else config.moneda_texto_default
        ),
        despedida=data.despedida if data.despedida is not None else config.despedida_default,
        firmante_nombre=(
            data.firmante_nombre
            if data.firmante_nombre is not None
            else config.firmante_nombre_default
        ),
        firmante_cargo=(
            data.firmante_cargo
            if data.firmante_cargo is not None
            else config.firmante_cargo_default
        ),
        detalles=detalles_orm,
    )
    db.add(cot)
    db.commit()
    db.refresh(cot)
    return obtener_cotizacion(db, negocio_id, cot.id)  # type: ignore[return-value]


def listar_cotizaciones(
    db: Session,
    negocio_id: str,
    busqueda: str | None = None,
    estado: str | None = None,
    cliente_id: str | None = None,
    page: int = 1,
    per_page: int = 30,
) -> tuple[list[Cotizacion], int]:
    q = (
        db.query(Cotizacion)
        .options(joinedload(Cotizacion.detalles))
        .filter(Cotizacion.negocio_id == negocio_id)
    )
    if estado:
        q = q.filter(Cotizacion.estado == estado)
    if cliente_id:
        q = q.filter(Cotizacion.cliente_id == cliente_id)
    if busqueda and busqueda.strip():
        term = f"%{busqueda.strip()}%"
        q = q.filter(
            or_(
                Cotizacion.codigo.ilike(term),
                Cotizacion.cliente_nombre.ilike(term),
                Cotizacion.titulo_proyecto.ilike(term),
            )
        )

    total = q.count()
    items = (
        q.order_by(Cotizacion.created_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )
    return items, total


def obtener_cotizacion(db: Session, negocio_id: str, cotizacion_id: str) -> Cotizacion | None:
    return (
        db.query(Cotizacion)
        .options(joinedload(Cotizacion.detalles))
        .filter(Cotizacion.id == cotizacion_id, Cotizacion.negocio_id == negocio_id)
        .first()
    )


def actualizar_cotizacion(
    db: Session,
    negocio_id: str,
    cotizacion: Cotizacion,
    data: CotizacionUpdate,
) -> Cotizacion:
    updates = data.model_dump(exclude_unset=True)
    nuevas_lineas = updates.pop("detalles", None)

    almacen_id = updates.get("almacen_id", cotizacion.almacen_id)
    cliente_id = updates.get("cliente_id", cotizacion.cliente_id)
    _validar_referencias_negocio(db, negocio_id, almacen_id, cliente_id)

    if "codigo" in updates and updates["codigo"]:
        nuevo_cod = updates["codigo"].strip()
        if nuevo_cod != cotizacion.codigo:
            dup = (
                db.query(Cotizacion)
                .filter(
                    Cotizacion.negocio_id == negocio_id,
                    Cotizacion.codigo == nuevo_cod,
                    Cotizacion.id != cotizacion.id,
                )
                .first()
            )
            if dup:
                raise ValueError(f"Ya existe otra proforma con el código '{nuevo_cod}'")
            updates["codigo"] = nuevo_cod

    for key, val in updates.items():
        setattr(cotizacion, key, val)

    if data.detalles is not None:
        detalles_orm, nuevo_subtotal = _construir_detalles(db, negocio_id, data.detalles)
        cotizacion.detalles.clear()
        db.flush()
        for d in detalles_orm:
            cotizacion.detalles.append(d)
        cotizacion.subtotal = nuevo_subtotal

    descuento_actual = Decimal(str(cotizacion.descuento or Decimal("0.00"))).quantize(Decimal("0.01"))
    if descuento_actual > Decimal(str(cotizacion.subtotal)):
        raise ValueError("El descuento global supera el subtotal de la proforma")
    cotizacion.total = (Decimal(str(cotizacion.subtotal)) - descuento_actual).quantize(Decimal("0.01"))
    cotizacion.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(cotizacion)
    return obtener_cotizacion(db, negocio_id, cotizacion.id)  # type: ignore[return-value]


def eliminar_cotizacion(db: Session, cotizacion: Cotizacion) -> None:
    db.delete(cotizacion)
    db.commit()


def duplicar_cotizacion(
    db: Session,
    negocio_id: str,
    usuario_id: str | None,
    origen: Cotizacion,
) -> Cotizacion:
    anio_gen, seq_gen, codigo_gen = obtener_siguiente_numero(db, negocio_id)
    copia = Cotizacion(
        negocio_id=negocio_id,
        almacen_id=origen.almacen_id,
        usuario_id=usuario_id,
        anio=anio_gen,
        numero_secuencial=seq_gen,
        codigo=codigo_gen,
        estado=EstadoCotizacion.BORRADOR.value,
        cliente_id=origen.cliente_id,
        cliente_nombre=origen.cliente_nombre,
        cliente_nit=origen.cliente_nit,
        cliente_telefono=origen.cliente_telefono,
        localidad=origen.localidad,
        saludo=origen.saludo,
        titulo_proyecto=origen.titulo_proyecto,
        parrafo_intro=origen.parrafo_intro,
        subtitulo_caracteristicas=origen.subtitulo_caracteristicas,
        subtotal=origen.subtotal,
        descuento=origen.descuento,
        total=origen.total,
        nota_tecnica=origen.nota_tecnica,
        marca=origen.marca,
        garantia_servicio=origen.garantia_servicio,
        tiempo_entrega=origen.tiempo_entrega,
        forma_pago=origen.forma_pago,
        duracion_oferta=origen.duracion_oferta,
        lugar_entrega=origen.lugar_entrega,
        moneda_texto=origen.moneda_texto,
        despedida=origen.despedida,
        firmante_nombre=origen.firmante_nombre,
        firmante_cargo=origen.firmante_cargo,
        detalles=[
            DetalleCotizacion(
                orden=d.orden,
                variante_id=d.variante_id,
                producto_nombre=d.producto_nombre,
                variante_sku=d.variante_sku,
                descripcion=d.descripcion,
                foto_url=d.foto_url,
                es_servicio=d.es_servicio,
                cantidad=d.cantidad,
                precio_unitario=d.precio_unitario,
                descuento_linea=d.descuento_linea,
                subtotal=d.subtotal,
            )
            for d in origen.detalles
        ],
    )
    db.add(copia)
    db.commit()
    db.refresh(copia)
    return obtener_cotizacion(db, negocio_id, copia.id)  # type: ignore[return-value]


def exportar_cotizacion_odt_bytes(
    db: Session,
    negocio_id: str,
    cotizacion: Cotizacion,
) -> tuple[bytes, str]:
    negocio = db.query(Negocio).filter(Negocio.id == negocio_id).first()
    if not negocio:
        raise ValueError("Negocio no encontrado")
    config = get_or_create_configuracion(db, negocio_id)

    odt_bytes = generar_proforma_odt(
        cotizacion=cotizacion,
        config=config,
        negocio=negocio,
        media_resolver=lambda url: resolver_media_para_negocio(db, negocio_id, url),
    )

    safe_code = re.sub(r"[^A-Za-z0-9_-]+", "-", cotizacion.codigo).strip("-")
    safe_client = re.sub(r"[^A-Za-z0-9_-]+", "_", cotizacion.cliente_nombre).strip("_")[:40]
    filename = f"Proforma_{safe_code}_{safe_client or 'Cliente'}.odt"
    return odt_bytes, filename
