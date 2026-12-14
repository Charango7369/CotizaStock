"""
Generador nativo de Proformas en formato OpenDocument Text (.odt) para LibreOffice Writer.

Replica el formato de Proforma de 2 páginas:
- Marca de agua centrada en el fondo de cada página (respetando intacta la transparencia original)
- Pie de página institucional repetido en todas las páginas
- Cabecera PROFORMA + No. YYYY/NNNN + Cliente/Localidad/Saludo + Párrafo de propuesta
- Tabla nativa editable de 6 columnas (ITEMS | DESCRIPCION | MODELO | CANTIDAD | COSTO UNIT. | COSTO TOTAL)
  con banner superior combinado, viñetas/párrafos técnicos, fotografías incrustadas en Pictures/,
  fila de TOTAL OFERTA Bs.- y cuadro combinado de Nota técnica
- Bloque editable de CONDICIONES COMERCIALES y Firma del responsable
"""

from __future__ import annotations

import base64
import io
import re
from decimal import Decimal
from typing import Callable

from PIL import Image as PilImage
from odf.draw import Frame, Image as OdfImage
from odf.opendocument import OpenDocumentText
from odf.style import (
    Footer,
    GraphicProperties,
    Header,
    MasterPage,
    PageLayout,
    PageLayoutProperties,
    ParagraphProperties,
    Style,
    TableCellProperties,
    TableColumnProperties,
    TableProperties,
    TableRowProperties,
    TextProperties,
)
from odf.table import (
    CoveredTableCell,
    Table,
    TableCell,
    TableColumn,
    TableHeaderRows,
    TableRow,
)
from odf.text import P, Span

from app.modules.cotizaciones.models import ConfiguracionCotizacion, Cotizacion
from app.modules.inventario.models import Negocio


MediaResolver = Callable[[str | None], tuple[bytes, str] | None]


def _fmt_cantidad(val: Decimal | float | int) -> str:
    d = Decimal(str(val))
    if d == d.to_integral_value():
        return str(int(d))
    return f"{d.normalize():f}"


def _fmt_precio(val: Decimal | float | int) -> str:
    d = Decimal(str(val)).quantize(Decimal("0.01"))
    if d == d.to_integral_value():
        return str(int(d))
    return f"{d:,.2f}"


def _fmt_total_oferta(val: Decimal | float | int) -> str:
    d = Decimal(str(val)).quantize(Decimal("0.01"))
    if d == d.to_integral_value():
        return f"{int(d):,}.-"
    return f"{d:,.2f}"


def _calcular_dimensiones_cm(
    image_bytes: bytes,
    max_w_cm: float,
    max_h_cm: float,
) -> tuple[str, str]:
    """Calcula dimensiones físicas proporcionales en cm sin alterar los bytes originales."""
    try:
        with PilImage.open(io.BytesIO(image_bytes)) as img:
            w_px, h_px = img.size
            if w_px <= 0 or h_px <= 0:
                return f"{max_w_cm:.2f}cm", f"{max_h_cm:.2f}cm"
            ratio = min(max_w_cm / float(w_px), max_h_cm / float(h_px))
            out_w = max(0.8, round(w_px * ratio, 2))
            out_h = max(0.8, round(h_px * ratio, 2))
            return f"{out_w:.2f}cm", f"{out_h:.2f}cm"
    except Exception:
        return f"{max_w_cm:.2f}cm", f"{max_h_cm:.2f}cm"


def _ext_from_mime(mime_type: str) -> str:
    m = (mime_type or "").lower()
    if "png" in m:
        return "png"
    if "webp" in m:
        return "webp"
    if "gif" in m:
        return "gif"
    return "jpg"


def decode_data_uri(url: str) -> tuple[bytes, str] | None:
    """Soporta imágenes data:image/...;base64,... si se proveen directamente."""
    if not url or not url.startswith("data:image/"):
        return None
    try:
        header, b64_data = url.split(",", 1)
        mime_match = re.match(r"data:(image/[a-zA-Z0-9.+-]+);base64", header)
        mime = mime_match.group(1) if mime_match else "image/png"
        return base64.b64decode(b64_data), mime
    except Exception:
        return None


def generar_proforma_odt(
    cotizacion: Cotizacion,
    config: ConfiguracionCotizacion,
    negocio: Negocio,
    media_resolver: MediaResolver,
) -> bytes:
    """
    Construye el archivo .odt en memoria y retorna sus bytes listos para descarga.
    """
    doc = OpenDocumentText()

    # =========================================================================
    # 1. DEFINICIÓN DE ESTILOS (Texto, Párrafos, Tabla y Gráficos)
    # =========================================================================
    def add_para_style(
        name: str,
        *,
        align: str = "left",
        fontsize: str = "10.5pt",
        bold: bool = False,
        color: str | None = None,
        fontfamily: str = "Arial",
        margin_top: str = "0cm",
        margin_bottom: str = "0.12cm",
        margin_left: str = "0cm",
        text_indent: str | None = None,
    ) -> Style:
        st = Style(name=name, family="paragraph")
        p_kwargs = {
            "textalign": align,
            "margintop": margin_top,
            "marginbottom": margin_bottom,
            "marginleft": margin_left,
        }
        if text_indent:
            p_kwargs["textindent"] = text_indent
        st.addElement(ParagraphProperties(**p_kwargs))

        t_kwargs = {
            "fontsize": fontsize,
            "fontname": fontfamily,
            "fontfamily": fontfamily,
        }
        if bold:
            t_kwargs["fontweight"] = "bold"
        if color:
            t_kwargs["color"] = color
        st.addElement(TextProperties(**t_kwargs))
        doc.automaticstyles.addElement(st)
        return st

    st_title_main = add_para_style(
        "P_TitleMain", align="center", fontsize="12pt", bold=True, margin_bottom="0.22cm"
    )
    st_title_code = add_para_style(
        "P_TitleCode", align="center", fontsize="11pt", bold=True, margin_bottom="0.45cm"
    )
    st_client = add_para_style(
        "P_ClientLine", align="left", fontsize="10.5pt", bold=True, margin_left="0.7cm", margin_bottom="0.06cm"
    )
    st_saludo = add_para_style(
        "P_Saludo", align="left", fontsize="10.5pt", bold=True, margin_left="0.7cm", margin_bottom="0.35cm"
    )
    st_intro = add_para_style(
        "P_Intro",
        align="left",
        fontsize="10.5pt",
        bold=True,
        margin_bottom="0.35cm",
        text_indent="0.7cm",
    )
    st_subtitulo = add_para_style(
        "P_Subtitulo", align="left", fontsize="10.5pt", bold=True, margin_left="0.7cm", margin_bottom="0.35cm"
    )

    # Estilos dentro de celdas
    st_banner_text = add_para_style(
        "P_Banner", align="center", fontsize="11.5pt", bold=True, margin_top="0.1cm", margin_bottom="0.1cm"
    )
    st_th = add_para_style(
        "P_TH", align="left", fontsize="9.5pt", bold=True, margin_bottom="0cm"
    )
    st_th_center = add_para_style(
        "P_TH_Center", align="center", fontsize="9.5pt", bold=True, margin_bottom="0cm"
    )
    st_td_center = add_para_style(
        "P_TD_Center", align="center", fontsize="9.5pt", bold=False, margin_bottom="0cm"
    )
    st_td_right = add_para_style(
        "P_TD_Right", align="right", fontsize="9.5pt", bold=False, margin_bottom="0cm"
    )
    st_td_right_bold = add_para_style(
        "P_TD_RightBold", align="right", fontsize="10pt", bold=True, margin_bottom="0cm"
    )
    st_td_desc = add_para_style(
        "P_TD_Desc", align="left", fontsize="9.5pt", bold=False, margin_bottom="0.05cm"
    )
    st_td_bullet = add_para_style(
        "P_TD_Bullet",
        align="left",
        fontsize="9.5pt",
        bold=False,
        margin_left="0.45cm",
        text_indent="-0.3cm",
        margin_bottom="0.04cm",
    )
    st_nota = add_para_style(
        "P_Nota", align="left", fontsize="8.5pt", bold=False, margin_top="0.05cm", margin_bottom="0.05cm"
    )

    # Estilos condiciones comerciales y firma
    st_cond_header = add_para_style(
        "P_CondHeader", align="left", fontsize="10.5pt", bold=True, margin_top="0.45cm", margin_bottom="0.3cm"
    )
    st_cond_marca = add_para_style(
        "P_CondMarca", align="left", fontsize="10pt", bold=True, margin_bottom="0.3cm"
    )
    st_cond_line = add_para_style(
        "P_CondLine", align="left", fontsize="10pt", bold=False, margin_bottom="0.08cm"
    )
    st_cond_line_bold = add_para_style(
        "P_CondLineBold", align="left", fontsize="10pt", bold=True, margin_bottom="0.08cm"
    )
    st_despedida = add_para_style(
        "P_Despedida", align="left", fontsize="10.5pt", bold=False, margin_top="0.55cm", margin_bottom="0.75cm"
    )
    st_firma_nombre = add_para_style(
        "P_FirmaNombre",
        align="left",
        fontsize="9.5pt",
        bold=False,
        fontfamily="Times New Roman",
        margin_bottom="0.05cm",
    )
    st_firma_cargo = add_para_style(
        "P_FirmaCargo", align="left", fontsize="10pt", bold=True, margin_bottom="0.2cm"
    )

    # Estilos de cabecera (ancla de marca de agua) y pie de página en styles.xml
    st_header_anchor = Style(name="MP_HeaderAnchor", family="paragraph")
    st_header_anchor.addElement(ParagraphProperties(marginbottom="0cm", margintop="0cm"))
    st_header_anchor.addElement(TextProperties(fontsize="2pt"))
    doc.styles.addElement(st_header_anchor)

    st_footer_blue = Style(name="MP_FooterBlue", family="paragraph")
    st_footer_blue.addElement(
        ParagraphProperties(textalign="left", marginleft="0.5cm", margintop="0.04cm", marginbottom="0.02cm")
    )
    st_footer_blue.addElement(
        TextProperties(
            fontsize="11.5pt",
            fontweight="bold",
            color="#243c96",
            fontname="Georgia",
            fontfamily="Georgia",
        )
    )
    doc.styles.addElement(st_footer_blue)

    # Spans inline en negrita / normal
    sp_bold = Style(name="T_Bold", family="text")
    sp_bold.addElement(TextProperties(fontweight="bold"))
    doc.automaticstyles.addElement(sp_bold)

    # Estilos gráficos para imágenes de celda y marca de agua
    st_img_inline = Style(name="G_CellImage", family="graphic")
    st_img_inline.addElement(
        GraphicProperties(
            verticalpos="middle",
            verticalrel="baseline",
            stroke="none",
            fill="none",
        )
    )
    doc.automaticstyles.addElement(st_img_inline)

    st_watermark_frame = Style(name="G_WatermarkBg", family="graphic")
    st_watermark_frame.addElement(
        GraphicProperties(
            wrap="run-through",
            runthrough="background",
            horizontalpos="center",
            horizontalrel="page",
            verticalpos="middle",
            verticalrel="page",
            stroke="none",
            fill="none",
            backgroundtransparency="100%",
        )
    )
    doc.styles.addElement(st_watermark_frame)

    # =========================================================================
    # 2. MASTER PAGE: MARCA DE AGUA EN TODAS LAS PÁGINAS + PIE DE PÁGINA
    # =========================================================================
    page_layout = PageLayout(name="PL_Proforma")
    page_layout.addElement(
        PageLayoutProperties(
            pagewidth="21.0cm",
            pageheight="29.7cm",
            printorientation="portrait",
            margintop="1.6cm",
            marginbottom="1.8cm",
            marginleft="2.0cm",
            marginright="2.0cm",
        )
    )
    doc.automaticstyles.addElement(page_layout)

    master_page = MasterPage(name="Standard", pagelayoutname=page_layout)

    # Marca de agua centrada en el fondo de cada hoja (conserva PNG y transparencia intacta)
    watermark_data = media_resolver(config.marca_agua_url)
    if watermark_data:
        wm_bytes, wm_mime = watermark_data
        wm_ext = _ext_from_mime(wm_mime)
        wm_href = doc.addPicture(
            filename=f"Pictures/watermark.{wm_ext}",
            mediatype=wm_mime,
            content=wm_bytes,
        )
        wm_w, wm_h = _calcular_dimensiones_cm(wm_bytes, max_w_cm=12.8, max_h_cm=15.0)
        header = Header()
        p_wm = P(stylename=st_header_anchor)
        frame_wm = Frame(
            stylename=st_watermark_frame,
            anchortype="paragraph",
            width=wm_w,
            height=wm_h,
            zindex="0",
        )
        frame_wm.addElement(OdfImage(href=wm_href, type="simple", show="embed", actuate="onLoad"))
        p_wm.addElement(frame_wm)
        header.addElement(p_wm)
        master_page.addElement(header)

    # Pie de página institucional repetido en todas las hojas
    linea1 = (config.pie_pagina_linea1 or negocio.propietario or "").strip()
    linea2 = (
        config.pie_pagina_linea2
        or (f"Cel {negocio.telefono}" if negocio.telefono else "")
    ).strip()
    if linea1 or linea2:
        footer = Footer()
        if linea1:
            footer.addElement(P(stylename=st_footer_blue, text=linea1))
        if linea2:
            footer.addElement(P(stylename=st_footer_blue, text=linea2))
        master_page.addElement(footer)

    doc.masterstyles.addElement(master_page)

    # =========================================================================
    # 3. CABECERA DEL DOCUMENTO (PROFORMA, NÚMERO, CLIENTE E INTRODUCCIÓN)
    # =========================================================================
    doc.text.addElement(P(stylename=st_title_main, text="PROFORMA"))
    doc.text.addElement(P(stylename=st_title_code, text=f"No. {cotizacion.codigo}"))

    doc.text.addElement(P(stylename=st_client, text=f"Cliente: {cotizacion.cliente_nombre}"))
    if cotizacion.cliente_nit:
        doc.text.addElement(P(stylename=st_client, text=f"NIT/CI: {cotizacion.cliente_nit}"))
    if cotizacion.localidad:
        doc.text.addElement(P(stylename=st_client, text=f"Localidad {cotizacion.localidad}"))
    if cotizacion.saludo:
        doc.text.addElement(P(stylename=st_saludo, text=cotizacion.saludo))

    if cotizacion.parrafo_intro:
        doc.text.addElement(P(stylename=st_intro, text=cotizacion.parrafo_intro))

    if cotizacion.subtitulo_caracteristicas:
        doc.text.addElement(P(stylename=st_subtitulo, text=cotizacion.subtitulo_caracteristicas))

    # =========================================================================
    # 4. TABLA NATIVA DE 6 COLUMNAS (17.0cm)
    # =========================================================================
    st_table = Style(name="Tbl_Proforma", family="table")
    st_table.addElement(TableProperties(width="17.0cm", align="margins"))
    doc.automaticstyles.addElement(st_table)

    col_widths = ["1.35cm", "6.95cm", "3.70cm", "1.60cm", "1.70cm", "1.70cm"]
    col_styles = []
    for idx, width in enumerate(col_widths, start=1):
        cs = Style(name=f"Tbl_Col_{idx}", family="table-column")
        cs.addElement(TableColumnProperties(columnwidth=width))
        doc.automaticstyles.addElement(cs)
        col_styles.append(cs)

    def make_cell_style(
        name: str,
        *,
        border: str = "0.5pt solid #000000",
        border_top: str | None = None,
        border_bottom: str | None = None,
        border_left: str | None = None,
        border_right: str | None = None,
        padding: str = "0.14cm",
        valign: str = "middle",
    ) -> Style:
        cs = Style(name=name, family="table-cell")
        kwargs = {
            "padding": padding,
            "verticalalign": valign,
            "backgroundcolor": "transparent",
        }
        if any(b is not None for b in (border_top, border_bottom, border_left, border_right)):
            if border_top is not None:
                kwargs["bordertop"] = border_top
            if border_bottom is not None:
                kwargs["borderbottom"] = border_bottom
            if border_left is not None:
                kwargs["borderleft"] = border_left
            if border_right is not None:
                kwargs["borderright"] = border_right
        else:
            kwargs["border"] = border
        cs.addElement(TableCellProperties(**kwargs))
        doc.automaticstyles.addElement(cs)
        return cs

    cs_banner = make_cell_style("Cell_Banner", padding="0.24cm", valign="middle")
    cs_header = make_cell_style("Cell_Header", padding="0.14cm", valign="middle")
    cs_item_mid = make_cell_style("Cell_ItemMid", padding="0.14cm", valign="middle")
    cs_item_top = make_cell_style("Cell_ItemTop", padding="0.14cm", valign="top")
    cs_item_bot = make_cell_style("Cell_ItemBot", padding="0.14cm", valign="bottom")
    cs_empty_total_left = make_cell_style(
        "Cell_TotalLeftEmpty",
        border_top="0.5pt solid #000000",
        border_bottom="none",
        border_left="none",
        border_right="none",
        padding="0.12cm",
    )
    cs_nota = make_cell_style("Cell_Nota", padding="0.18cm", valign="top")

    st_row_banner = Style(name="Row_Banner", family="table-row")
    st_row_banner.addElement(TableRowProperties(minrowheight="1.05cm"))
    doc.automaticstyles.addElement(st_row_banner)

    st_row_item = Style(name="Row_Item", family="table-row")
    st_row_item.addElement(TableRowProperties(minrowheight="1.6cm", keeptogether="always"))
    doc.automaticstyles.addElement(st_row_item)

    table = Table(name="TablaProforma", stylename=st_table)
    for cs in col_styles:
        table.addElement(TableColumn(stylename=cs))

    # --- Fila 0: Banner combinado con título del Kit / Proyecto ---
    row_banner = TableRow(stylename=st_row_banner)
    cell_banner = TableCell(stylename=cs_banner, numbercolumnsspanned=6, valuetype="string")
    cell_banner.addElement(P(stylename=st_banner_text, text=(cotizacion.titulo_proyecto or "PROPUESTA TÉCNICA").upper()))
    row_banner.addElement(cell_banner)
    for _ in range(5):
        row_banner.addElement(CoveredTableCell())
    table.addElement(row_banner)

    # --- Fila 1: Encabezados de las 6 columnas ---
    header_rows = TableHeaderRows()
    row_th = TableRow()
    headers = [
        ("ITEMS", st_th_center),
        ("DESCRIPCION", st_th),
        ("MODELO", st_th),
        ("CANTIDAD", st_th),
        ("COSTO UNIT.", st_th),
        ("COSTO TOTAL", st_th),
    ]
    for label, p_style in headers:
        c = TableCell(stylename=cs_header, valuetype="string")
        c.addElement(P(stylename=p_style, text=label))
        row_th.addElement(c)
    header_rows.addElement(row_th)
    table.addElement(header_rows)

    # Cache local de imágenes ya incrustadas en el .odt para no duplicar bytes
    embedded_pictures: dict[str, tuple[str, str, str]] = {}

    def resolve_and_embed_item_image(foto_url: str | None, es_servicio: bool, idx: int) -> tuple[str, str, str] | None:
        effective_url = foto_url
        if not effective_url and es_servicio:
            effective_url = config.logo_servicio_url or config.marca_agua_url
        if not effective_url:
            return None
        if effective_url in embedded_pictures:
            return embedded_pictures[effective_url]

        resolved = media_resolver(effective_url)
        if not resolved:
            return None
        img_bytes, img_mime = resolved
        ext = _ext_from_mime(img_mime)
        href = doc.addPicture(
            filename=f"Pictures/modelo_{idx}.{ext}",
            mediatype=img_mime,
            content=img_bytes,
        )
        w_cm, h_cm = _calcular_dimensiones_cm(img_bytes, max_w_cm=3.15, max_h_cm=2.45)
        result = (href, w_cm, h_cm)
        embedded_pictures[effective_url] = result
        return result

    # --- Filas 1..N: Ítems de la cotización ---
    for idx, det in enumerate(cotizacion.detalles, start=1):
        row = TableRow(stylename=st_row_item)

        # Col 1: ITEMS
        c_num = TableCell(stylename=cs_item_mid, valuetype="string")
        c_num.addElement(P(stylename=st_td_center, text=str(idx)))
        row.addElement(c_num)

        # Col 2: DESCRIPCION (soporta viñetas • / * y párrafos multilínea)
        c_desc = TableCell(stylename=cs_item_top, valuetype="string")
        raw_desc = (det.descripcion or det.producto_nombre or "").strip()
        lines = [ln.strip() for ln in raw_desc.splitlines() if ln.strip()]
        if not lines:
            lines = [det.producto_nombre]

        for ln in lines:
            bullet_match = re.match(r"^[•*▪]\s*(.+)$", ln)
            if bullet_match:
                c_desc.addElement(P(stylename=st_td_bullet, text=f"•   {bullet_match.group(1)}"))
            else:
                c_desc.addElement(P(stylename=st_td_desc, text=ln))
        row.addElement(c_desc)

        # Col 3: MODELO (foto incrustada centrada o texto SKU editable)
        c_mod = TableCell(stylename=cs_item_mid, valuetype="string")
        pic_info = resolve_and_embed_item_image(det.foto_url, det.es_servicio, idx)
        if pic_info:
            href, w_cm, h_cm = pic_info
            p_img = P(stylename=st_td_center)
            fr = Frame(
                stylename=st_img_inline,
                anchortype="as-char",
                width=w_cm,
                height=h_cm,
            )
            fr.addElement(OdfImage(href=href, type="simple", show="embed", actuate="onLoad"))
            p_img.addElement(fr)
            c_mod.addElement(p_img)
        else:
            c_mod.addElement(P(stylename=st_td_center, text=det.variante_sku or ""))
        row.addElement(c_mod)

        # Col 4: CANTIDAD
        c_cant = TableCell(stylename=cs_item_bot, valuetype="string")
        c_cant.addElement(P(stylename=st_td_right, text=_fmt_cantidad(det.cantidad)))
        row.addElement(c_cant)

        # Col 5: COSTO UNIT.
        c_unit = TableCell(stylename=cs_item_bot, valuetype="string")
        c_unit.addElement(P(stylename=st_td_right, text=_fmt_precio(det.precio_unitario)))
        row.addElement(c_unit)

        # Col 6: COSTO TOTAL
        c_tot = TableCell(stylename=cs_item_bot, valuetype="string")
        c_tot.addElement(P(stylename=st_td_right, text=_fmt_precio(det.subtotal)))
        row.addElement(c_tot)

        table.addElement(row)

    # --- Fila de Descuento Global (solo si existe descuento > 0) ---
    if cotizacion.descuento and Decimal(str(cotizacion.descuento)) > Decimal("0"):
        row_desc = TableRow()
        c_empty_d = TableCell(stylename=cs_empty_total_left, numbercolumnsspanned=3, valuetype="string")
        c_empty_d.addElement(P(stylename=st_td_desc, text=""))
        row_desc.addElement(c_empty_d)
        row_desc.addElement(CoveredTableCell())
        row_desc.addElement(CoveredTableCell())

        c_lbl_d = TableCell(stylename=cs_header, numbercolumnsspanned=2, valuetype="string")
        c_lbl_d.addElement(P(stylename=st_th, text="DESCUENTO Bs.-"))
        row_desc.addElement(c_lbl_d)
        row_desc.addElement(CoveredTableCell())

        c_val_d = TableCell(stylename=cs_header, valuetype="string")
        c_val_d.addElement(P(stylename=st_td_right, text=f"-{_fmt_precio(cotizacion.descuento)}"))
        row_desc.addElement(c_val_d)
        table.addElement(row_desc)

    # --- Fila Resumen: TOTAL OFERTA Bs.- ---
    row_total = TableRow()
    c_empty = TableCell(stylename=cs_empty_total_left, numbercolumnsspanned=3, valuetype="string")
    c_empty.addElement(P(stylename=st_td_desc, text=""))
    row_total.addElement(c_empty)
    row_total.addElement(CoveredTableCell())
    row_total.addElement(CoveredTableCell())

    c_total_lbl = TableCell(stylename=cs_header, numbercolumnsspanned=2, valuetype="string")
    c_total_lbl.addElement(P(stylename=st_th, text="TOTAL OFERTA Bs.-"))
    row_total.addElement(c_total_lbl)
    row_total.addElement(CoveredTableCell())

    c_total_val = TableCell(stylename=cs_header, valuetype="string")
    c_total_val.addElement(P(stylename=st_td_right_bold, text=_fmt_total_oferta(cotizacion.total)))
    row_total.addElement(c_total_val)
    table.addElement(row_total)

    # --- Fila Combinada: Nota-.- técnica ---
    if cotizacion.nota_tecnica:
        row_nota = TableRow()
        c_nota = TableCell(stylename=cs_nota, numbercolumnsspanned=6, valuetype="string")
        p_nota = P(stylename=st_nota)
        p_nota.addElement(Span(stylename=sp_bold, text="Nota-.- "))
        p_nota.addText(cotizacion.nota_tecnica.strip())
        c_nota.addElement(p_nota)
        row_nota.addElement(c_nota)
        for _ in range(5):
            row_nota.addElement(CoveredTableCell())
        table.addElement(row_nota)

    doc.text.addElement(table)

    # =========================================================================
    # 5. CONDICIONES COMERCIALES Y FIRMA
    # =========================================================================
    doc.text.addElement(P(stylename=st_cond_header, text="CONDICIONES COMERCIALES:"))

    if cotizacion.marca:
        doc.text.addElement(P(stylename=st_cond_marca, text=f"Marca: {cotizacion.marca}"))

    def add_condicion(etiqueta: str, valor: str | None, *, full_bold: bool = False) -> None:
        if not valor:
            return
        if full_bold:
            doc.text.addElement(P(stylename=st_cond_line_bold, text=f"{etiqueta} {valor}"))
            return
        p = P(stylename=st_cond_line)
        p.addElement(Span(stylename=sp_bold, text=f"{etiqueta} "))
        p.addText(valor)
        doc.text.addElement(p)

    add_condicion("Garantía de Servicio:", cotizacion.garantia_servicio)
    add_condicion("Tiempo de entrega:", cotizacion.tiempo_entrega)
    add_condicion("Forma de pago:", cotizacion.forma_pago)
    add_condicion("Duración de la oferta:", cotizacion.duracion_oferta, full_bold=True)
    add_condicion("Lugar de entrega:", cotizacion.lugar_entrega)
    add_condicion("Los precios:", cotizacion.moneda_texto)

    if cotizacion.despedida:
        doc.text.addElement(P(stylename=st_despedida, text=cotizacion.despedida))

    firmante_nombre = (cotizacion.firmante_nombre or negocio.propietario or "").strip()
    firmante_cargo = (cotizacion.firmante_cargo or "").strip()
    if firmante_nombre:
        doc.text.addElement(P(stylename=st_firma_nombre, text=firmante_nombre.upper()))
    if firmante_cargo:
        doc.text.addElement(P(stylename=st_firma_cargo, text=firmante_cargo.upper()))

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
