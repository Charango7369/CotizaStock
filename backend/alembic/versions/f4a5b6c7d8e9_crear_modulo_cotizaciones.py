"""crear_modulo_cotizaciones

Revision ID: f4a5b6c7d8e9
Revises: f3a4b5c6d7e8
Create Date: 2026-12-14 14:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f4a5b6c7d8e9"
down_revision: Union[str, None] = "f3a4b5c6d7e8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "media_archivos",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("negocio_id", sa.String(36), sa.ForeignKey("negocios.id"), nullable=False),
        sa.Column("usuario_id", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("nombre_archivo", sa.String(255), nullable=False),
        sa.Column("mime_type", sa.String(100), nullable=False),
        sa.Column("tamano_bytes", sa.Integer(), nullable=False),
        sa.Column("ancho_px", sa.Integer(), nullable=True),
        sa.Column("alto_px", sa.Integer(), nullable=True),
        sa.Column("contenido", sa.LargeBinary(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_media_archivos_negocio", "media_archivos", ["negocio_id"])

    op.create_table(
        "configuracion_cotizaciones",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("negocio_id", sa.String(36), sa.ForeignKey("negocios.id"), nullable=False),
        sa.Column("correlativo_inicial", sa.Integer(), server_default="1001", nullable=False),
        sa.Column("marca_agua_url", sa.String(500), nullable=True),
        sa.Column("logo_servicio_url", sa.String(500), nullable=True),
        sa.Column("pie_pagina_linea1", sa.String(200), nullable=True),
        sa.Column("pie_pagina_linea2", sa.String(200), nullable=True),
        sa.Column("localidad_default", sa.String(120), server_default="Apolo", nullable=False),
        sa.Column("saludo_default", sa.String(120), server_default="Distinguido Sr:", nullable=False),
        sa.Column(
            "subtitulo_caracteristicas_default",
            sa.String(255),
            server_default="El sistema cuenta con las siguientes características:",
            nullable=False,
        ),
        sa.Column("nota_tecnica_default", sa.Text(), nullable=True),
        sa.Column("marca_default", sa.String(120), nullable=True),
        sa.Column("garantia_servicio_default", sa.String(200), nullable=True),
        sa.Column("tiempo_entrega_default", sa.String(200), nullable=True),
        sa.Column("forma_pago_default", sa.String(255), nullable=True),
        sa.Column("duracion_oferta_default", sa.String(120), nullable=True),
        sa.Column("lugar_entrega_default", sa.String(200), nullable=True),
        sa.Column("moneda_texto_default", sa.String(200), nullable=True),
        sa.Column("despedida_default", sa.String(200), nullable=True),
        sa.Column("firmante_nombre_default", sa.String(200), nullable=True),
        sa.Column("firmante_cargo_default", sa.String(200), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("negocio_id", name="uq_config_cotizacion_negocio"),
    )

    op.create_table(
        "cotizaciones",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("negocio_id", sa.String(36), sa.ForeignKey("negocios.id"), nullable=False),
        sa.Column("almacen_id", sa.String(36), sa.ForeignKey("almacenes.id"), nullable=True),
        sa.Column("usuario_id", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("anio", sa.Integer(), nullable=False),
        sa.Column("numero_secuencial", sa.Integer(), nullable=False),
        sa.Column("codigo", sa.String(40), nullable=False),
        sa.Column("estado", sa.String(20), server_default="EMITIDA", nullable=False),
        sa.Column("cliente_id", sa.String(36), sa.ForeignKey("clientes.id"), nullable=True),
        sa.Column("cliente_nombre", sa.String(200), nullable=False),
        sa.Column("cliente_nit", sa.String(30), nullable=True),
        sa.Column("cliente_telefono", sa.String(30), nullable=True),
        sa.Column("localidad", sa.String(120), nullable=True),
        sa.Column("saludo", sa.String(120), nullable=True),
        sa.Column("titulo_proyecto", sa.String(255), nullable=False),
        sa.Column("parrafo_intro", sa.Text(), nullable=True),
        sa.Column("subtitulo_caracteristicas", sa.String(255), nullable=True),
        sa.Column("subtotal", sa.Numeric(12, 2), server_default="0.00", nullable=False),
        sa.Column("descuento", sa.Numeric(12, 2), server_default="0.00", nullable=False),
        sa.Column("total", sa.Numeric(12, 2), server_default="0.00", nullable=False),
        sa.Column("nota_tecnica", sa.Text(), nullable=True),
        sa.Column("marca", sa.String(120), nullable=True),
        sa.Column("garantia_servicio", sa.String(200), nullable=True),
        sa.Column("tiempo_entrega", sa.String(200), nullable=True),
        sa.Column("forma_pago", sa.String(255), nullable=True),
        sa.Column("duracion_oferta", sa.String(120), nullable=True),
        sa.Column("lugar_entrega", sa.String(200), nullable=True),
        sa.Column("moneda_texto", sa.String(200), nullable=True),
        sa.Column("despedida", sa.String(200), nullable=True),
        sa.Column("firmante_nombre", sa.String(200), nullable=True),
        sa.Column("firmante_cargo", sa.String(200), nullable=True),
        sa.Column("venta_id", sa.String(36), sa.ForeignKey("ventas.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("negocio_id", "codigo", name="uq_cotizaciones_negocio_codigo"),
        sa.CheckConstraint(
            "estado IN ('BORRADOR', 'EMITIDA', 'APROBADA', 'RECHAZADA', 'CONVERTIDA')",
            name="chk_cotizaciones_estado",
        ),
    )
    op.create_index("ix_cotizaciones_negocio_fecha", "cotizaciones", ["negocio_id", "created_at"])
    op.create_index(
        "ix_cotizaciones_negocio_anio_seq",
        "cotizaciones",
        ["negocio_id", "anio", "numero_secuencial"],
    )

    op.create_table(
        "detalle_cotizaciones",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "cotizacion_id",
            sa.String(36),
            sa.ForeignKey("cotizaciones.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("orden", sa.Integer(), server_default="1", nullable=False),
        sa.Column("variante_id", sa.String(36), sa.ForeignKey("variantes.id"), nullable=True),
        sa.Column("producto_nombre", sa.String(200), nullable=False),
        sa.Column("variante_sku", sa.String(100), nullable=True),
        sa.Column("descripcion", sa.Text(), nullable=False),
        sa.Column("foto_url", sa.String(500), nullable=True),
        sa.Column("es_servicio", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("cantidad", sa.Numeric(12, 3), nullable=False),
        sa.Column("precio_unitario", sa.Numeric(12, 2), nullable=False),
        sa.Column("descuento_linea", sa.Numeric(12, 2), server_default="0.00", nullable=False),
        sa.Column("subtotal", sa.Numeric(12, 2), nullable=False),
    )
    op.create_index(
        "ix_detalle_cotizaciones_cotizacion",
        "detalle_cotizaciones",
        ["cotizacion_id", "orden"],
    )


def downgrade() -> None:
    op.drop_index("ix_detalle_cotizaciones_cotizacion", table_name="detalle_cotizaciones")
    op.drop_table("detalle_cotizaciones")
    op.drop_index("ix_cotizaciones_negocio_anio_seq", table_name="cotizaciones")
    op.drop_index("ix_cotizaciones_negocio_fecha", table_name="cotizaciones")
    op.drop_table("cotizaciones")
    op.drop_table("configuracion_cotizaciones")
    op.drop_index("ix_media_archivos_negocio", table_name="media_archivos")
    op.drop_table("media_archivos")
