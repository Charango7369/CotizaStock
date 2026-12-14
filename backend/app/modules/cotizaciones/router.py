"""
Router FastAPI — módulo cotizaciones, archivos media y descarga .odt.
"""

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_admin, get_current_user
from app.modules.auth.models import User
from app.modules.cotizaciones import service
from app.modules.cotizaciones.schemas import (
    ConfiguracionCotizacionResponse,
    ConfiguracionCotizacionUpdate,
    CotizacionCreate,
    CotizacionResponse,
    CotizacionUpdate,
    MediaUploadResponse,
    SiguienteNumeroCotizacionResponse,
)

router = APIRouter(tags=["cotizaciones"])


# ===========================================================================
# 1. ARCHIVOS MEDIA (Fotos de catálogo y marcas de agua)
# ===========================================================================
@router.post("/media", response_model=MediaUploadResponse, status_code=status.HTTP_201_CREATED)
async def subir_imagen_media(
    file: UploadFile = File(...),
    preservar_original: bool = Form(False),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    raw_bytes = await file.read()
    try:
        media = service.guardar_imagen_media(
            db=db,
            negocio_id=user.negocio_id,
            usuario_id=user.id,
            nombre_archivo=file.filename or "imagen.png",
            raw_bytes=raw_bytes,
            preservar_original=preservar_original,
        )
        return MediaUploadResponse(
            id=media.id,
            url=f"/api/v1/media/{media.id}",
            nombre_archivo=media.nombre_archivo,
            mime_type=media.mime_type,
            tamano_bytes=media.tamano_bytes,
            ancho_px=media.ancho_px,
            alto_px=media.alto_px,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/media/{media_id}")
def servir_imagen_media(
    media_id: str,
    db: Session = Depends(get_db),
):
    media = service.obtener_media_por_id(db, media_id)
    if not media:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Imagen no encontrada")
    return Response(
        content=media.contenido,
        media_type=media.mime_type,
        headers={
            "Cache-Control": "public, max-age=31536000, immutable",
        },
    )


# ===========================================================================
# 2. CONFIGURACIÓN DE PLANTILLA .ODT POR NEGOCIO
# ===========================================================================
@router.get("/cotizaciones/configuracion", response_model=ConfiguracionCotizacionResponse)
def obtener_configuracion_cotizacion(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return service.get_or_create_configuracion(db, user.negocio_id)


@router.put("/cotizaciones/configuracion", response_model=ConfiguracionCotizacionResponse)
def actualizar_configuracion_cotizacion(
    data: ConfiguracionCotizacionUpdate,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    try:
        return service.update_configuracion(db, admin.negocio_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/cotizaciones/siguiente-numero", response_model=SiguienteNumeroCotizacionResponse)
def obtener_siguiente_numero(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    anio, seq, codigo = service.obtener_siguiente_numero(db, user.negocio_id)
    return SiguienteNumeroCotizacionResponse(anio=anio, numero_secuencial=seq, codigo=codigo)


# ===========================================================================
# 3. CRUD DE COTIZACIONES Y DESCARGA .ODT
# ===========================================================================
@router.get("/cotizaciones")
def listar_cotizaciones(
    busqueda: str | None = Query(None),
    estado: str | None = Query(None),
    cliente_id: str | None = Query(None),
    page: int = Query(1, ge=1),
    per_page: int = Query(30, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total = service.listar_cotizaciones(
        db=db,
        negocio_id=user.negocio_id,
        busqueda=busqueda,
        estado=estado,
        cliente_id=cliente_id,
        page=page,
        per_page=per_page,
    )
    return {
        "items": [CotizacionResponse.model_validate(c) for c in items],
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": (total + per_page - 1) // per_page,
    }


@router.post("/cotizaciones", response_model=CotizacionResponse, status_code=status.HTTP_201_CREATED)
def crear_cotizacion(
    data: CotizacionCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return service.crear_cotizacion(db, user.negocio_id, user.id, data)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/cotizaciones/{cotizacion_id}", response_model=CotizacionResponse)
def obtener_cotizacion(
    cotizacion_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cot = service.obtener_cotizacion(db, user.negocio_id, cotizacion_id)
    if not cot:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Proforma no encontrada")
    return cot


@router.put("/cotizaciones/{cotizacion_id}", response_model=CotizacionResponse)
def actualizar_cotizacion(
    cotizacion_id: str,
    data: CotizacionUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cot = service.obtener_cotizacion(db, user.negocio_id, cotizacion_id)
    if not cot:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Proforma no encontrada")
    try:
        return service.actualizar_cotizacion(db, user.negocio_id, cot, data)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.delete("/cotizaciones/{cotizacion_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_cotizacion(
    cotizacion_id: str,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    cot = service.obtener_cotizacion(db, admin.negocio_id, cotizacion_id)
    if not cot:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Proforma no encontrada")
    service.eliminar_cotizacion(db, cot)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/cotizaciones/{cotizacion_id}/duplicar",
    response_model=CotizacionResponse,
    status_code=status.HTTP_201_CREATED,
)
def duplicar_cotizacion(
    cotizacion_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cot = service.obtener_cotizacion(db, user.negocio_id, cotizacion_id)
    if not cot:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Proforma no encontrada")
    return service.duplicar_cotizacion(db, user.negocio_id, user.id, cot)


@router.get("/cotizaciones/{cotizacion_id}/odt")
def descargar_proforma_odt(
    cotizacion_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cot = service.obtener_cotizacion(db, user.negocio_id, cotizacion_id)
    if not cot:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Proforma no encontrada")
    try:
        odt_bytes, filename = service.exportar_cotizacion_odt_bytes(db, user.negocio_id, cot)
        return Response(
            content=odt_bytes,
            media_type="application/vnd.oasis.opendocument.text",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
            },
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
