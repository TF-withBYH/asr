# -*- coding: utf-8 -*-
"""Helper library for building the AUTOSAR OS study deck with python-pptx."""
import re
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.oxml.ns import qn
from pptx.oxml import parse_xml
from lxml import etree

FONT = "Malgun Gothic"

def rgb(h):
    h = h.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))

NAVY = rgb("14213D")
DEEP_BLUE = rgb("1F4E79")
BLUE = rgb("2E75B6")
SKY = rgb("DCEAF7")
PALE_BLUE = rgb("EEF4FB")
PANEL = rgb("F4F7FA")
BORDER = rgb("D3DCE6")
GRAY = rgb("334155")
MUTED = rgb("64748B")
LIGHT_MUTED = rgb("94A3B8")
GREEN = rgb("1E7B4D")
PALE_GREEN = rgb("E8F5EC")
AMBER = rgb("B45309")
PALE_AMBER = rgb("FDF1DF")
RED = rgb("B3261E")
PALE_RED = rgb("FBEAE8")
PURPLE = rgb("5B3FA6")
PALE_PURPLE = rgb("EEEAF8")
WHITE = rgb("FFFFFF")
INK = rgb("0F172A")

W, H = 13.333, 7.5


def _set_font(run, size=14, bold=False, color=GRAY, italic=False, name=FONT):
    f = run.font
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.name = name
    f.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rPr, qn(tag))
        el.set("typeface", name)


def _emit(p, text, size, color, bold=False, italic=False, mono=False):
    r = p.add_run()
    r.text = text
    _set_font(r, size=size, bold=bold, color=color, italic=italic, name="Consolas" if mono else FONT)


def _add_runs(p, text, size, color, bold=False, italic=False):
    """Add runs to paragraph, supporting **bold** and `code` inline markup."""
    parts = re.split(r"(\*\*.*?\*\*)", text)
    for part in parts:
        if not part:
            continue
        b = bold
        t = part
        if part.startswith("**") and part.endswith("**") and len(part) >= 4:
            t = part[2:-2]
            b = True
        for sub in re.split(r"(`[^`]*`)", t):
            if not sub:
                continue
            if sub.startswith("`") and sub.endswith("`") and len(sub) >= 2:
                _emit(p, sub[1:-1], size, color, bold=b, italic=italic, mono=True)
            else:
                _emit(p, sub, size, color, bold=b, italic=italic, mono=False)


def _set_bullet(p, char="•", marL=0.20, indent=0.20, color=None):
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", str(int(Inches(marL))))
    pPr.set("indent", str(int(-Inches(indent))))
    if color is not None:
        buClr = etree.SubElement(pPr, qn("a:buClr"))
        srgb = etree.SubElement(buClr, qn("a:srgbClr"))
        srgb.set("val", str(color))
    buFont = etree.SubElement(pPr, qn("a:buFont"))
    buFont.set("typeface", "Arial")
    buChar = etree.SubElement(pPr, qn("a:buChar"))
    buChar.set("char", char)


def _no_bullet(p):
    pPr = p._p.get_or_add_pPr()
    etree.SubElement(pPr, qn("a:buNone"))


def _set_alpha(fill_or_line, alpha=None):
    pass


class Deck:
    def __init__(self):
        self.prs = Presentation()
        self.prs.slide_width = Inches(W)
        self.prs.slide_height = Inches(H)
        self.blank = self.prs.slide_layouts[6]

    # ------------------------------------------------------------------ slides
    def new_slide(self, section, title, source="", notes="", number=True):
        slide = self.prs.slides.add_slide(self.blank)
        bg = slide.background.fill
        bg.solid()
        bg.fore_color.rgb = WHITE

        # top section label
        self.text(slide, 0.55, 0.26, 10.5, 0.28, section.upper(), size=10.5, bold=True, color=BLUE)
        # title
        self.text(slide, 0.55, 0.52, 12.2, 0.68, title, size=25, bold=True, color=NAVY)
        # accent bar + hairline
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(1.26), Inches(0.95), Inches(0.055))
        bar.fill.solid(); bar.fill.fore_color.rgb = BLUE; bar.line.fill.background(); bar.shadow.inherit = False
        ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(1.55), Inches(1.2875), Inches(12.78), Inches(1.2875))
        ln.line.color.rgb = BORDER; ln.line.width = Pt(0.9)
        # footer
        fl = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(0.55), Inches(7.04), Inches(12.78), Inches(7.04))
        fl.line.color.rgb = BORDER; fl.line.width = Pt(0.9)
        self.text(slide, 0.55, 7.10, 9.6, 0.26, source, size=8.5, color=MUTED)
        self.text(slide, 10.2, 7.10, 2.58, 0.26, "AUTOSAR CP R4.4 · OS", size=8.5, color=LIGHT_MUTED, align=PP_ALIGN.RIGHT)
        if number:
            n = len(self.prs.slides)
            self.text(slide, 12.25, 7.10, 0.53, 0.26, str(n), size=9, bold=True, color=DEEP_BLUE, align=PP_ALIGN.RIGHT)
        if notes:
            slide.notes_slide.notes_text_frame.text = notes
        return slide

    def section_slide(self, kicker, title, subtitle, items, notes=""):
        """Divider slide (dark navy)."""
        slide = self.prs.slides.add_slide(self.blank)
        bg = slide.background.fill; bg.solid(); bg.fore_color.rgb = NAVY
        # decorative circles
        c1 = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(10.6), Inches(-1.1), Inches(4.2), Inches(4.2))
        c1.fill.solid(); c1.fill.fore_color.rgb = rgb("1D3557"); c1.line.fill.background(); c1.shadow.inherit = False
        c2 = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(11.9), Inches(5.3), Inches(2.6), Inches(2.6))
        c2.fill.solid(); c2.fill.fore_color.rgb = rgb("274C77"); c2.line.fill.background(); c2.shadow.inherit = False
        self.text(slide, 0.9, 1.45, 8.0, 0.4, kicker.upper(), size=12, bold=True, color=rgb("8FC3F2"))
        self.text(slide, 0.9, 1.95, 10.5, 1.0, title, size=38, bold=True, color=WHITE)
        self.text(slide, 0.9, 3.02, 10.2, 0.55, subtitle, size=15, color=rgb("C9D8EA"))
        y = 4.05
        for it in items:
            b = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.9), Inches(y), Inches(9.6), Inches(0.44))
            b.adjustments[0] = 0.18
            b.fill.solid(); b.fill.fore_color.rgb = rgb("1E3350"); b.line.color.rgb = rgb("3E5C80"); b.line.width = Pt(0.75); b.shadow.inherit = False
            tf = b.text_frame; tf.word_wrap = True; tf.margin_left = Inches(0.18); tf.margin_right = Inches(0.12)
            tf.margin_top = Inches(0.03); tf.margin_bottom = Inches(0.02)
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
            _add_runs(p, it, 11.5, rgb("E2ECF7"))
            y += 0.53
        n = len(self.prs.slides)
        self.text(slide, 12.25, 7.10, 0.53, 0.26, str(n), size=9, bold=True, color=rgb("8FC3F2"), align=PP_ALIGN.RIGHT)
        if notes:
            slide.notes_slide.notes_text_frame.text = notes
        return slide

    # ------------------------------------------------------------------ text
    def text(self, slide, x, y, w, h, text, size=14, bold=False, color=GRAY, align=PP_ALIGN.LEFT,
             anchor=MSO_ANCHOR.TOP, italic=False, spacing=1.0, margin=0.0):
        tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(margin)
        tf.vertical_anchor = anchor
        lines = str(text).split("\n")
        for i, line in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = align
            p.line_spacing = spacing
            _add_runs(p, line, size, color, bold=bold, italic=italic)
        return tb

    def bullets(self, slide, x, y, w, h, items, size=14, color=GRAY, spacing=1.08, space_after=4,
                margin=0.0):
        """items: str | (str, level) | (str, level, dict(bold=, color=, size=))"""
        tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(margin)
        first = True
        for it in items:
            level = 0
            opts = {}
            if isinstance(it, tuple):
                if len(it) == 2:
                    text, level = it
                else:
                    text, level, opts = it
            else:
                text = it
            p = tf.paragraphs[0] if first else tf.add_paragraph()
            first = False
            p.line_spacing = spacing
            p.space_after = Pt(opts.get("space_after", space_after))
            sz = opts.get("size", size if level == 0 else max(size - 1.5, 9.5))
            col = opts.get("color", color if level == 0 else GRAY)
            if level == 0:
                _set_bullet(p, "•", 0.20, 0.20, color=opts.get("bullet_color", BLUE))
            elif level == 1:
                _set_bullet(p, "–", 0.44, 0.18, color=opts.get("bullet_color", LIGHT_MUTED))
            else:
                _set_bullet(p, "▪", 0.68, 0.16, color=opts.get("bullet_color", LIGHT_MUTED))
            _add_runs(p, str(text), sz, col, bold=opts.get("bold", False))
        return tb

    # ------------------------------------------------------------------ shapes
    def panel(self, slide, x, y, w, h, title=None, fill=PANEL, border=BORDER, title_color=NAVY,
              title_size=14, radius=0.06, accent=None, line_width=1.0):
        shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shp.adjustments[0] = radius
        shp.fill.solid(); shp.fill.fore_color.rgb = fill
        if border is None:
            shp.line.fill.background()
        else:
            shp.line.color.rgb = border; shp.line.width = Pt(line_width)
        shp.shadow.inherit = False
        if accent is not None:
            bar = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(0.09), Inches(h))
            bar.adjustments[0] = 0.3
            bar.fill.solid(); bar.fill.fore_color.rgb = accent; bar.line.fill.background(); bar.shadow.inherit = False
        if title:
            self.text(slide, x + 0.22, y + 0.12, w - 0.38, 0.36, title, size=title_size, bold=True, color=title_color)
        return shp

    def card(self, slide, x, y, w, h, title, body=None, accent=BLUE, fill=PANEL, border=BORDER,
             title_size=14, body_size=12, body_color=GRAY, title_color=NAVY, icon=None):
        self.panel(slide, x, y, w, h, fill=fill, border=border, accent=accent)
        tx = x + 0.22
        tw = w - 0.36
        if icon:
            self.badge(slide, x + 0.18, y + 0.14, 0.42, 0.34, icon, accent, WHITE, size=11)
            tx = x + 0.70; tw = w - 0.84
        self.text(slide, tx, y + 0.14, tw, 0.36, title, size=title_size, bold=True, color=title_color)
        if body:
            if isinstance(body, str):
                self.text(slide, x + 0.22, y + 0.56, w - 0.40, h - 0.66, body, size=body_size, color=body_color, spacing=1.05)
            else:
                self.bullets(slide, x + 0.20, y + 0.55, w - 0.36, h - 0.62, body, size=body_size, color=body_color,
                             space_after=3)
        return

    def box(self, slide, x, y, w, h, text, fill=PALE_BLUE, border=BLUE, text_color=NAVY, size=11.5,
            bold=False, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.10, align=PP_ALIGN.CENTER, line_width=1.0):
        shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
        if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
            shp.adjustments[0] = radius
        shp.fill.solid(); shp.fill.fore_color.rgb = fill
        if border is None:
            shp.line.fill.background()
        else:
            shp.line.color.rgb = border; shp.line.width = Pt(line_width)
        shp.shadow.inherit = False
        tf = shp.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(0.06)
        tf.margin_top = tf.margin_bottom = Inches(0.03)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        lines = str(text).split("\n")
        for i, line in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = align
            p.line_spacing = 0.98
            _add_runs(p, line, size, text_color, bold=bold)
        return shp

    def badge(self, slide, x, y, w, h, text, fill=BLUE, color=WHITE, size=10, bold=True, shape=MSO_SHAPE.ROUNDED_RECTANGLE):
        shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
        if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
            shp.adjustments[0] = 0.25
        shp.fill.solid(); shp.fill.fore_color.rgb = fill
        shp.line.fill.background(); shp.shadow.inherit = False
        tf = shp.text_frame; tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(0.03); tf.margin_top = tf.margin_bottom = Inches(0.0)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        _add_runs(p, text, size, color, bold)
        return shp

    def arrow(self, slide, x1, y1, x2, y2, color=MUTED, width=1.75, dashed=False, head=True):
        c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
        c.line.color.rgb = color
        c.line.width = Pt(width)
        ln = c.line._get_or_add_ln()
        if dashed:
            d = etree.SubElement(ln, qn("a:prstDash")); d.set("val", "dash")
        if head:
            tail = etree.SubElement(ln, qn("a:tailEnd"))
            tail.set("type", "triangle"); tail.set("w", "med"); tail.set("len", "med")
        return c

    def note(self, slide, x, y, w, h, text, kind="info", size=11, bold=False):
        if kind == "warn":
            fill, border, col, bar = PALE_AMBER, AMBER, AMBER, AMBER
        elif kind == "danger":
            fill, border, col, bar = PALE_RED, RED, RED, RED
        elif kind == "ok":
            fill, border, col, bar = PALE_GREEN, GREEN, GREEN, GREEN
        else:
            fill, border, col, bar = PALE_BLUE, BLUE, DEEP_BLUE, BLUE
        shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shp.adjustments[0] = 0.10
        shp.fill.solid(); shp.fill.fore_color.rgb = fill
        shp.line.color.rgb = border; shp.line.width = Pt(0.9); shp.shadow.inherit = False
        b = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(0.07), Inches(h))
        b.fill.solid(); b.fill.fore_color.rgb = bar; b.line.fill.background(); b.shadow.inherit = False
        tf = shp.text_frame; tf.word_wrap = True
        tf.margin_left = Inches(0.18); tf.margin_right = Inches(0.10)
        tf.margin_top = tf.margin_bottom = Inches(0.04)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        lines = str(text).split("\n")
        for i, line in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.LEFT
            p.line_spacing = 1.0
            _add_runs(p, line, size, col, bold=bold)
        return shp

    def pill(self, slide, x, y, w, h, text, fill=PALE_BLUE, color=DEEP_BLUE, size=10.5, bold=True):
        shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shp.adjustments[0] = 0.5
        shp.fill.solid(); shp.fill.fore_color.rgb = fill
        shp.line.fill.background(); shp.shadow.inherit = False
        tf = shp.text_frame; tf.word_wrap = False
        tf.margin_left = tf.margin_right = Inches(0.05); tf.margin_top = tf.margin_bottom = Inches(0.0)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        _add_runs(p, text, size, color, bold)
        return shp

    # ------------------------------------------------------------------ table
    def table(self, slide, x, y, w, h, headers, rows, col_widths=None, font_size=10.5, header_size=10.5,
              header_fill=NAVY, header_color=WHITE, row_heights=None, zebra=True, first_col_bold=True,
              aligns=None, row_fills=None, row_colors=None, cell_margin=0.055):
        nrows, ncols = len(rows) + 1, len(headers)
        shape = slide.shapes.add_table(nrows, ncols, Inches(x), Inches(y), Inches(w), Inches(h))
        tbl = shape.table
        # disable banding so manual fills show cleanly
        tbl.first_row = True
        tbl.horz_banding = False
        if col_widths:
            tot = sum(col_widths)
            for i, cw in enumerate(col_widths):
                tbl.columns[i].width = Emu(int(Inches(w) * cw / tot))
        if row_heights:
            for i, rh in enumerate(row_heights):
                tbl.rows[i].height = Inches(rh)
        def fill_cell(cell, fill):
            cell.fill.solid(); cell.fill.fore_color.rgb = fill
        def set_cell(cell, text, size, bold, color, align, fill):
            fill_cell(cell, fill)
            cell.margin_left = cell.margin_right = Inches(cell_margin)
            cell.margin_top = cell.margin_bottom = Inches(0.025)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame; tf.word_wrap = True
            lines = str(text).split("\n")
            for i, line in enumerate(lines):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                p.alignment = align
                p.line_spacing = 0.96
                _add_runs(p, line, size, color, bold=bold)
        # header
        for j, htxt in enumerate(headers):
            set_cell(tbl.cell(0, j), htxt, header_size, True, header_color, PP_ALIGN.CENTER, header_fill)
        # body
        for i, row in enumerate(rows):
            fill = WHITE if (i % 2 == 0) else rgb("F5F8FC")
            if not zebra:
                fill = WHITE
            if row_fills and row_fills.get(i) is not None:
                fill = row_fills[i]
            for j, val in enumerate(row):
                if aligns:
                    al = aligns[j] if j < len(aligns) else PP_ALIGN.LEFT
                else:
                    al = PP_ALIGN.LEFT if j > 0 or not first_col_bold else PP_ALIGN.LEFT
                if isinstance(al, str):
                    al = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[al]
                col = GRAY
                if row_colors and row_colors.get(i) is not None:
                    col = row_colors[i]
                b = first_col_bold and j == 0
                set_cell(tbl.cell(i + 1, j), val, font_size, b, col, al, fill)
        return shape

    def save(self, path):
        self.prs.save(path)
