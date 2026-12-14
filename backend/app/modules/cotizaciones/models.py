"""
Modelos SQLAlchemy — módulo cotizaciones y archivos media para proformas .odt

Tablas:
  media_archivos             → imágenes de equipos y marcas de agua persistidas en PostgreSQL
  configuracion_cotizaciones → plantilla comercial, marca de agua, pie de página y firma por negocio
  cotizaciones               → cabecera de proforma/cotización (NO altera ni bloquea stock)
  detalle_cotizaciones       → filas ordenadas con descripción técnica, foto y precios ofertados
"""

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def new_uuid() -> str:
    return str(uuid.uuid4())


class EstadoCotizacion(str, Enum):
    BORRADOR = "BORRADOR"
    EMITIDA = "EMITIDA"
    APROBADA = "APROBADA"
    RECHAZADA = "RECHAZADA"
    CONVERTIDA = "CONVERTIDA"


NOTA_TECNICA_DEFAULT = (
    "Los predios deberán estar energizados de acuerdo a norma (instalación a tierra) "
    "y con instalaciones eléctricas que permitan el normal funcionamiento de los equipos."
)


class MediaArchivo(Base):
    """
    Almacenamiento binario ligero en PostgreSQL para fotos de catálogo y marcas de agua.
    Sobrevive redeploys en contenedores efímeros (Railway) sin requerir S3 externo.
    """

    __tablename__ = "media_archivos"
    __table_args__ = (
        Index("ix_media_archivos_negocio", "negocio_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    negocio_id: Mapped[str] = mapped_column(String(36), ForeignKey("negocios.id"), nullable=False)
    usuario_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)

    nombre_archivo: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    tamano_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    ancho_px: Mapped[int | None] = mapped_column(Integer, nullable=True)
    alto_px: Mapped[int | None] = mapped_column(Integer, nullable=True)
    contenido: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class ConfiguracionCotizacion(Base):
    """Plantilla institucional y condiciones comerciales por defecto de cada negocio."""

    __tablename__ = "configuracion_cotizaciones"
    __table_args__ = (
        UniqueConstraint("negocio_id", name="uq_config_cotizacion_negocio"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    negocio_id: Mapped[str] = mapped_column(String(36), ForeignKey("negocios.id"), nullable=False)

    correlativo_inicial: Mapped[int] = mapped_column(Integer, default=1001, nullable=False)

    # Branding (respeta intacta la transparencia PNG subida por el usuario)
    marca_agua_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    logo_servicio_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    pie_pagina_linea1: Mapped[str | None] = mapped_column(String(200), nullable=True)
    pie_pagina_linea2: Mapped[str | None] = mapped_column(String(200), nullable=True)

    # Valores por defecto del documento
    localidad_default: Mapped[str] = mapped_column(String(120), default="Apolo", nullable=False)
    saludo_default: Mapped[str] = mapped_column(String(120), default="Distinguido Sr:", nullable=False)
    subtitulo_caracteristicas_default: Mapped[str] = mapped_column(
        String(255),
        default="El sistema cuenta con las siguientes características:",
        nullable=False,
    )
    nota_tecnica_default: Mapped[str | None] = mapped_column(Text, default=NOTA_TECNICA_DEFAULT)

    # Condiciones comerciales por defecto
    marca_default: Mapped[str | None] = mapped_column(String(120), default="")
    garantia_servicio_default: Mapped[str | None] = mapped_column(String(200), default="12 Meses.")
    tiempo_entrega_default: Mapped[str | None] = mapped_column(String(200), default="4 días Hábiles")
    forma_pago_default: Mapped[str | None] = mapped_column(
        String(255),
        default="al contado una vez concluido la instalación.",
    )
    duracion_oferta_default: Mapped[str | None] = mapped_column(String(120), default="30 días.")
    lugar_entrega_default: Mapped[str | None] = mapped_column(String(200), default="Domicilio del cliente.")
    moneda_texto_default: Mapped[str | None] = mapped_column(String(200), default="Expresados en Bolivianos.")
    despedida_default: Mapped[str | None] = mapped_column(String(200), default="Un Cordial Saludo.")

    # Firma
    firmante_nombre_default: Mapped[str | None] = mapped_column(String(200), nullable=True)
    firmante_cargo_default: Mapped[str | None] = mapped_column(String(200), default="INGENIERO DE PROYECTOS")

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class Cotizacion(Base):
    """Cabecera de proforma/cotización emitida por un negocio."""

    __tablename__ = "cotizaciones"
    __table_args__ = (
        UniqueConstraint("negocio_id", "codigo", name="uq_cotizaciones_negocio_codigo"),
        CheckConstraint(
            "estado IN ('BORRADOR', 'EMITIDA', 'APROBADA', 'RECHAZADA', 'CONVERTIDA')",
            name="chk_cotizaciones_estado",
        ),
        Index("ix_cotizaciones_negocio_fecha", "negocio_id", "created_at"),
        Index("ix_cotizaciones_negocio_anio_seq", "negocio_id", "anio", "numero_secuencial"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    negocio_id: Mapped[str] = mapped_column(String(36), ForeignKey("negocios.id"), nullable=False)
    almacen_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("almacenes.id"), nullable=True)
    usuario_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)

    anio: Mapped[int] = mapped_column(Integer, nullable=False)
    numero_secuencial: Mapped[int] = mapped_column(Integer, nullable=False)
    codigo: Mapped[str] = mapped_column(String(40), nullable=False)

    estado: Mapped[str] = mapped_column(
        String(20),
        default=EstadoCotizacion.EMITIDA.value,
        nullable=False,
    )

    # Destinatario
    cliente_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("clientes.id"), nullable=True)
    cliente_nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    cliente_nit: Mapped[str | None] = mapped_column(String(30), nullable=True)
    cliente_telefono: Mapped[str | None] = mapped_column(String(30), nullable=True)
    localidad: Mapped[str | None] = mapped_column(String(120), nullable=True)
    saludo: Mapped[str | None] = mapped_column(String(120), default="Distinguido Sr:")

    # Propuesta y encabezado de tabla
    titulo_proyecto: Mapped[str] = mapped_column(String(255), nullable=False)
    parrafo_intro: Mapped[str | None] = mapped_column(Text, nullable=True)
    subtitulo_caracteristicas: Mapped[str | None] = mapped_column(
        String(255),
        default="El sistema cuenta con las siguientes características:",
    )

    # Totales
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    descuento: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)

    # Nota técnica, condiciones comerciales y firma (snapshot editable por proforma)
    nota_tecnica: Mapped[str | None] = mapped_column(Text, nullable=True)
    marca: Mapped[str | None] = mapped_column(String(120), nullable=True)
    garantia_servicio: Mapped[str | None] = mapped_column(String(200), nullable=True)
    tiempo_entrega: Mapped[str | None] = mapped_column(String(200), nullable=True)
    forma_pago: Mapped[str | None] = mapped_column(String(255), nullable=True)
    duracion_oferta: Mapped[str | None] = mapped_column(String(120), nullable=True)
    lugar_entrega: Mapped[str | None] = mapped_column(String(200), nullable=True)
    moneda_texto: Mapped[str | None] = mapped_column(String(200), nullable=True)
    despedida: Mapped[str | None] = mapped_column(String(200), default="Un Cordial Saludo.")
    firmante_nombre: Mapped[str | None] = mapped_column(String(200), nullable=True)
    firmante_cargo: Mapped[str | None] = mapped_column(String(200), nullable=True)

    venta_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("ventas.id"), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    detalles: Mapped[list["DetalleCotizacion"]] = relationship(
        back_populates="cotizacion",
        order_by="DetalleCotizacion.orden",
        cascade="all, delete-orphan",
    )


class DetalleCotizacion(Base):
    """Línea individual dentro de una proforma/cotización."""

    __tablename__ = "detalle_cotizaciones"
    __table_args__ = (
        Index("ix_detalle_cotizaciones_cotizacion", "cotizacion_id", "orden"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    cotizacion_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("cotizaciones.id", ondelete="CASCADE"),
        nullable=False,
    )
    orden: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    variante_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("variantes.id"), nullable=True)
    producto_nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    variante_sku: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Texto técnico/viñetas que aparece en la columna DESCRIPCION del .odt
    descripcion: Mapped[str] = mapped_column(Text, nullable=False)
    # Imagen que aparece en la columna MODELO del .odt
    foto_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    es_servicio: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    cantidad: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    precio_unitario: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    descuento_linea: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    cotizacion: Mapped["Cotizacion"] = relationship(back_populates="detalles")
