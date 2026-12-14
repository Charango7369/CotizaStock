"""Schemas Pydantic — módulo cotizaciones y archivos media."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


EstadoCotizacionLiteral = Literal[
    "BORRADOR",
    "EMITIDA",
    "APROBADA",
    "RECHAZADA",
    "CONVERTIDA",
]


class MediaUploadResponse(BaseModel):
    id: str
    url: str
    nombre_archivo: str
    mime_type: str
    tamano_bytes: int
    ancho_px: int | None = None
    alto_px: int | None = None


class ConfiguracionCotizacionUpdate(BaseModel):
    correlativo_inicial: int | None = Field(None, ge=1)
    marca_agua_url: str | None = Field(None, max_length=500)
    logo_servicio_url: str | None = Field(None, max_length=500)
    pie_pagina_linea1: str | None = Field(None, max_length=200)
    pie_pagina_linea2: str | None = Field(None, max_length=200)
    localidad_default: str | None = Field(None, max_length=120)
    saludo_default: str | None = Field(None, max_length=120)
    subtitulo_caracteristicas_default: str | None = Field(None, max_length=255)
    nota_tecnica_default: str | None = None
    marca_default: str | None = Field(None, max_length=120)
    garantia_servicio_default: str | None = Field(None, max_length=200)
    tiempo_entrega_default: str | None = Field(None, max_length=200)
    forma_pago_default: str | None = Field(None, max_length=255)
    duracion_oferta_default: str | None = Field(None, max_length=120)
    lugar_entrega_default: str | None = Field(None, max_length=200)
    moneda_texto_default: str | None = Field(None, max_length=200)
    despedida_default: str | None = Field(None, max_length=200)
    firmante_nombre_default: str | None = Field(None, max_length=200)
    firmante_cargo_default: str | None = Field(None, max_length=200)


class ConfiguracionCotizacionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    negocio_id: str
    correlativo_inicial: int
    marca_agua_url: str | None
    logo_servicio_url: str | None
    pie_pagina_linea1: str | None
    pie_pagina_linea2: str | None
    localidad_default: str
    saludo_default: str
    subtitulo_caracteristicas_default: str
    nota_tecnica_default: str | None
    marca_default: str | None
    garantia_servicio_default: str | None
    tiempo_entrega_default: str | None
    forma_pago_default: str | None
    duracion_oferta_default: str | None
    lugar_entrega_default: str | None
    moneda_texto_default: str | None
    despedida_default: str | None
    firmante_nombre_default: str | None
    firmante_cargo_default: str | None
    updated_at: datetime


class SiguienteNumeroCotizacionResponse(BaseModel):
    anio: int
    numero_secuencial: int
    codigo: str


class DetalleCotizacionCreate(BaseModel):
    orden: int | None = Field(None, ge=1)
    variante_id: str | None = None
    producto_nombre: str | None = Field(None, max_length=200)
    variante_sku: str | None = Field(None, max_length=100)
    descripcion: str | None = None
    foto_url: str | None = Field(None, max_length=500)
    es_servicio: bool | None = None
    cantidad: Decimal = Field(..., gt=Decimal("0"))
    precio_unitario: Decimal | None = Field(None, ge=Decimal("0"))
    descuento_linea: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0"))


class DetalleCotizacionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    cotizacion_id: str
    orden: int
    variante_id: str | None
    producto_nombre: str
    variante_sku: str | None
    descripcion: str
    foto_url: str | None
    es_servicio: bool
    cantidad: Decimal
    precio_unitario: Decimal
    descuento_linea: Decimal
    subtotal: Decimal


class CotizacionCreate(BaseModel):
    codigo: str | None = Field(
        None,
        max_length=40,
        description="Código opcional (ej. 2026/1001). Si se omite, se autogenera.",
    )
    estado: EstadoCotizacionLiteral = "EMITIDA"
    almacen_id: str | None = None

    cliente_id: str | None = None
    cliente_nombre: str = Field(..., min_length=1, max_length=200)
    cliente_nit: str | None = Field(None, max_length=30)
    cliente_telefono: str | None = Field(None, max_length=30)
    localidad: str | None = Field(None, max_length=120)
    saludo: str | None = Field(None, max_length=120)

    titulo_proyecto: str = Field(..., min_length=1, max_length=255)
    parrafo_intro: str | None = None
    subtitulo_caracteristicas: str | None = Field(None, max_length=255)

    descuento: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0"))

    nota_tecnica: str | None = None
    marca: str | None = Field(None, max_length=120)
    garantia_servicio: str | None = Field(None, max_length=200)
    tiempo_entrega: str | None = Field(None, max_length=200)
    forma_pago: str | None = Field(None, max_length=255)
    duracion_oferta: str | None = Field(None, max_length=120)
    lugar_entrega: str | None = Field(None, max_length=200)
    moneda_texto: str | None = Field(None, max_length=200)
    despedida: str | None = Field(None, max_length=200)
    firmante_nombre: str | None = Field(None, max_length=200)
    firmante_cargo: str | None = Field(None, max_length=200)

    detalles: list[DetalleCotizacionCreate] = Field(..., min_length=1)


class CotizacionUpdate(BaseModel):
    codigo: str | None = Field(None, max_length=40)
    estado: EstadoCotizacionLiteral | None = None
    almacen_id: str | None = None

    cliente_id: str | None = None
    cliente_nombre: str | None = Field(None, min_length=1, max_length=200)
    cliente_nit: str | None = Field(None, max_length=30)
    cliente_telefono: str | None = Field(None, max_length=30)
    localidad: str | None = Field(None, max_length=120)
    saludo: str | None = Field(None, max_length=120)

    titulo_proyecto: str | None = Field(None, min_length=1, max_length=255)
    parrafo_intro: str | None = None
    subtitulo_caracteristicas: str | None = Field(None, max_length=255)

    descuento: Decimal | None = Field(None, ge=Decimal("0"))

    nota_tecnica: str | None = None
    marca: str | None = Field(None, max_length=120)
    garantia_servicio: str | None = Field(None, max_length=200)
    tiempo_entrega: str | None = Field(None, max_length=200)
    forma_pago: str | None = Field(None, max_length=255)
    duracion_oferta: str | None = Field(None, max_length=120)
    lugar_entrega: str | None = Field(None, max_length=200)
    moneda_texto: str | None = Field(None, max_length=200)
    despedida: str | None = Field(None, max_length=200)
    firmante_nombre: str | None = Field(None, max_length=200)
    firmante_cargo: str | None = Field(None, max_length=200)

    venta_id: str | None = None
    detalles: list[DetalleCotizacionCreate] | None = None


class CotizacionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    negocio_id: str
    almacen_id: str | None
    usuario_id: str | None
    anio: int
    numero_secuencial: int
    codigo: str
    estado: str
    cliente_id: str | None
    cliente_nombre: str
    cliente_nit: str | None
    cliente_telefono: str | None
    localidad: str | None
    saludo: str | None
    titulo_proyecto: str
    parrafo_intro: str | None
    subtitulo_caracteristicas: str | None
    subtotal: Decimal
    descuento: Decimal
    total: Decimal
    nota_tecnica: str | None
    marca: str | None
    garantia_servicio: str | None
    tiempo_entrega: str | None
    forma_pago: str | None
    duracion_oferta: str | None
    lugar_entrega: str | None
    moneda_texto: str | None
    despedida: str | None
    firmante_nombre: str | None
    firmante_cargo: str | None
    venta_id: str | None
    created_at: datetime
    updated_at: datetime
    detalles: list[DetalleCotizacionResponse] = []
