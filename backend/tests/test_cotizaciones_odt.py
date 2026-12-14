"""
Suite integral de pruebas para el módulo de Cotizaciones/Proformas y exportación .odt (Writer).

Verifica:
1. Subida de imágenes PNG con transparencia preservada byte a byte para marca de agua.
2. Creación, edición, duplicación y numeración YYYY/NNNN de proformas.
3. Inmutabilidad estricta del inventario (cotizar jamás altera stock, lotes ni movimientos).
4. Aislamiento multi-tenant (IDOR prevention en proformas, configuración e imágenes).
5. Estructura interna válida ISO OpenDocument (.odt): mimetype sin compresión, manifest.xml,
   styles.xml (marca de agua de fondo + pie de página), content.xml (6 columnas, viñetas,
   TOTAL OFERTA Bs.-, Nota-.- y Condiciones Comerciales) e imágenes incrustadas en Pictures/.
"""

import io
import uuid
import zipfile
from decimal import Decimal

from PIL import Image as PilImage

from app.modules.auth.models import User, UserRole
from app.modules.auth.service import create_access_token, hash_password
from app.modules.inventario.models import Almacen, Lote, MovimientoStock, Negocio, Producto, Stock, Variante


def _crear_png_transparente_bytes(color=(36, 60, 150, 48), size=(120, 140)) -> bytes:
    img = PilImage.new("RGBA", size, color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _crear_tenant_con_admin(db, nombre="ServDomTec"):
    neg = Negocio(
        id=str(uuid.uuid4()),
        nombre=nombre,
        propietario="Ing. Edwin Rivero Antezana",
        telefono="76509789",
        moneda="BOB",
        activo=True,
    )
    db.add(neg)
    db.flush()

    alm = Almacen(
        id=str(uuid.uuid4()),
        negocio_id=neg.id,
        nombre="Principal",
        es_principal=True,
    )
    db.add(alm)

    user = User(
        id=str(uuid.uuid4()),
        email=f"admin@{nombre.lower()}.bo",
        password_hash=hash_password("secret123"),
        nombre="Edwin Rivero",
        negocio_id=neg.id,
        rol=UserRole.ADMIN.value,
        activo=True,
    )
    db.add(user)
    db.commit()

    token = create_access_token({"sub": user.id, "negocio_id": neg.id, "rol": user.rol})
    headers = {"Authorization": f"Bearer {token}"}
    return neg, alm, user, headers


def test_flujo_completo_proforma_odt_y_stock_intacto(client, db):
    neg, alm, user, headers = _crear_tenant_con_admin(db, "ServDomTec")

    # 1. Subir marca de agua PNG con transparencia y verificar preservación exacta de bytes
    wm_bytes = _crear_png_transparente_bytes(color=(36, 60, 150, 45), size=(160, 180))
    res_wm = client.post(
        "/api/v1/media",
        files={"file": ("watermark_servdomtec.png", wm_bytes, "image/png")},
        data={"preservar_original": "true"},
        headers=headers,
    )
    assert res_wm.status_code == 201, res_wm.text
    wm_url = res_wm.json()["url"]

    res_get_wm = client.get(wm_url)
    assert res_get_wm.status_code == 200
    assert res_get_wm.content == wm_bytes  # Transparencia original 100% intacta

    # 2. Configurar plantilla del negocio con correlativo 1004
    res_cfg = client.put(
        "/api/v1/cotizaciones/configuracion",
        json={
            "correlativo_inicial": 1004,
            "marca_agua_url": wm_url,
            "pie_pagina_linea1": "Ing. Edwin Rivero Antezana",
            "pie_pagina_linea2": "Cel 76509789 - Apolo. Franz Tamayo",
            "localidad_default": "Apolo",
            "marca_default": "DAHUA",
            "firmante_nombre_default": "EDWIN RIVERO ANTEZANA",
            "firmante_cargo_default": "INGENIERO DE PROYECTOS",
        },
        headers=headers,
    )
    assert res_cfg.status_code == 200, res_cfg.text

    # 3. Subir foto de cámara y crear producto físico con stock + servicio de instalación
    cam_photo = _crear_png_transparente_bytes(color=(200, 200, 200, 255), size=(200, 200))
    res_cam_img = client.post(
        "/api/v1/media",
        files={"file": ("camara_dahua.png", cam_photo, "image/png")},
        data={"preservar_original": "false"},
        headers=headers,
    )
    assert res_cam_img.status_code == 201
    cam_foto_url = res_cam_img.json()["url"]

    res_prod = client.post(
        "/api/v1/productos",
        json={
            "nombre": "Cámara Domo Metálica Exterior 5MP",
            "descripcion": "• 3 CAMARAS DOMO METALICAS DE EXTERIORES\n• 5MP*1/4\"CMOS\n• LENTE 2.8MM\n• IP67 A PRUEBA DE AGUA",
            "precio_venta": 247.00,
            "precio_costo": 160.00,
            "sku": "DH-HAC-HDW1500EM",
            "foto_url": cam_foto_url,
            "es_servicio": False,
        },
        headers=headers,
    )
    assert res_prod.status_code == 201, res_prod.text
    variante_cam_id = res_prod.json()["variantes"][0]["id"]

    res_srv = client.post(
        "/api/v1/productos",
        json={
            "nombre": "Montaje, Instalación y Mano de Obra",
            "descripcion": "MONTAJE, INSTALACIÓN Y MANO DE OBRA\nDETALLE:\n- Diseño e Instalación del cableado.",
            "precio_venta": 1950.00,
            "es_servicio": True,
        },
        headers=headers,
    )
    assert res_srv.status_code == 201
    variante_srv_id = res_srv.json()["variantes"][0]["id"]

    # Registrar stock inicial de 10 cámaras para comprobar que cotizar NO toca el stock
    lote = Lote(
        id=str(uuid.uuid4()),
        variante_id=variante_cam_id,
        almacen_id=alm.id,
        codigo_lote="LOTE-01",
        cantidad_inicial=Decimal("10.000"),
        cantidad_actual=Decimal("10.000"),
        costo_unitario=Decimal("160.00"),
        activo=True,
    )
    stock = Stock(
        id=str(uuid.uuid4()),
        variante_id=variante_cam_id,
        almacen_id=alm.id,
        cantidad_actual=Decimal("10.000"),
        cantidad_minima=Decimal("2.000"),
    )
    db.add_all([lote, stock])
    db.commit()
    movs_antes = db.query(MovimientoStock).count()

    # 4. Crear proforma igual que desde el carrito del POS
    res_cot = client.post(
        "/api/v1/cotizaciones",
        json={
            "almacen_id": alm.id,
            "cliente_nombre": "JORGE BASCOPE",
            "localidad": "Apolo",
            "titulo_proyecto": "KIT DE VIDEOPORTERO",
            "detalles": [
                {"variante_id": variante_cam_id, "cantidad": 4, "precio_unitario": 247},
                {"variante_id": variante_srv_id, "cantidad": 1, "precio_unitario": 1950},
            ],
        },
        headers=headers,
    )
    assert res_cot.status_code == 201, res_cot.text
    cot_data = res_cot.json()
    assert cot_data["codigo"].endswith("/1004")
    assert Decimal(str(cot_data["total"])) == Decimal("2938.00")  # (4 * 247) + 1950

    # Verificar que el inventario sigue 100% intacto
    db.expire_all()
    stock_despues = db.query(Stock).filter_by(id=stock.id).first()
    lote_despues = db.query(Lote).filter_by(id=lote.id).first()
    assert stock_despues.cantidad_actual == Decimal("10.000")
    assert lote_despues.cantidad_actual == Decimal("10.000")
    assert db.query(MovimientoStock).count() == movs_antes

    # 5. Descargar el archivo .odt y auditar su estructura ZIP / ODF XML
    res_odt = client.get(f"/api/v1/cotizaciones/{cot_data['id']}/odt", headers=headers)
    assert res_odt.status_code == 200
    assert res_odt.headers["content-type"] == "application/vnd.oasis.opendocument.text"
    assert "Proforma_" in res_odt.headers.get("content-disposition", "")
    assert res_odt.headers["content-disposition"].endswith('.odt"')

    with zipfile.ZipFile(io.BytesIO(res_odt.content), "r") as zf:
        namelist = zf.namelist()
        # Regla ISO ODF: primer archivo debe ser 'mimetype' sin compresión
        assert namelist[0] == "mimetype"
        assert zf.getinfo("mimetype").compress_type == zipfile.ZIP_STORED
        assert zf.read("mimetype").decode("utf-8") == "application/vnd.oasis.opendocument.text"

        assert "META-INF/manifest.xml" in namelist
        assert "content.xml" in namelist
        assert "styles.xml" in namelist

        # Verificar que tanto la marca de agua como la foto del equipo están embebidas en Pictures/
        pictures = [n for n in namelist if n.startswith("Pictures/")]
        assert len(pictures) >= 2
        wm_entries = [n for n in pictures if "watermark" in n]
        assert len(wm_entries) == 1
        assert zf.read(wm_entries[0]) == wm_bytes  # Bytes transparentes exactos en el .odt

        styles_xml = zf.read("styles.xml").decode("utf-8")
        assert "Ing. Edwin Rivero Antezana" in styles_xml
        assert "Cel 76509789 - Apolo. Franz Tamayo" in styles_xml
        assert 'run-through="background"' in styles_xml

        content_xml = zf.read("content.xml").decode("utf-8")
        for expected_text in [
            "PROFORMA",
            f"No. {cot_data['codigo']}",
            "Cliente: JORGE BASCOPE",
            "Localidad Apolo",
            "KIT DE VIDEOPORTERO",
            "ITEMS",
            "DESCRIPCION",
            "MODELO",
            "CANTIDAD",
            "COSTO UNIT.",
            "COSTO TOTAL",
            "3 CAMARAS DOMO METALICAS DE EXTERIORES",
            "MONTAJE, INSTALACIÓN Y MANO DE OBRA",
            "TOTAL OFERTA Bs.-",
            "2,938.-",
            "Nota-.- ",
            "CONDICIONES COMERCIALES:",
            "Marca: DAHUA",
            "Garantía de Servicio:",
            "EDWIN RIVERO ANTEZANA",
            "INGENIERO DE PROYECTOS",
        ]:
            assert expected_text in content_xml, f"Falta '{expected_text}' en content.xml"


def test_aislamiento_multitenant_y_duplicacion(client, db):
    _neg_a, _alm_a, _usr_a, headers_a = _crear_tenant_con_admin(db, "TenantA")
    _neg_b, _alm_b, _usr_b, headers_b = _crear_tenant_con_admin(db, "TenantB")

    # Tenant A crea proforma con ítem libre
    res_create = client.post(
        "/api/v1/cotizaciones",
        json={
            "cliente_nombre": "Cliente A",
            "titulo_proyecto": "SISTEMA CCTV 8 CAMARAS",
            "detalles": [
                {
                    "producto_nombre": "Instalación CCTV",
                    "descripcion": "• Instalación completa",
                    "cantidad": 1,
                    "precio_unitario": 1200,
                    "es_servicio": True,
                }
            ],
        },
        headers=headers_a,
    )
    assert res_create.status_code == 201
    cot_id = res_create.json()["id"]

    # Tenant B NO puede leer, editar, duplicar ni descargar el .odt de Tenant A
    assert client.get(f"/api/v1/cotizaciones/{cot_id}", headers=headers_b).status_code == 404
    assert client.get(f"/api/v1/cotizaciones/{cot_id}/odt", headers=headers_b).status_code == 404
    assert client.post(f"/api/v1/cotizaciones/{cot_id}/duplicar", headers=headers_b).status_code == 404
    assert (
        client.put(
            f"/api/v1/cotizaciones/{cot_id}",
            json={"cliente_nombre": "Intruso"},
            headers=headers_b,
        ).status_code
        == 404
    )

    # Tenant A sí puede duplicarla con nuevo correlativo consecutivo
    res_dup = client.post(f"/api/v1/cotizaciones/{cot_id}/duplicar", headers=headers_a)
    assert res_dup.status_code == 201
    dup_data = res_dup.json()
    assert dup_data["id"] != cot_id
    assert dup_data["codigo"] != res_create.json()["codigo"]
    assert dup_data["estado"] == "BORRADOR"
