"""Report content assembly (from stored data only) and DOCX/PDF rendering."""
import io
import re
from datetime import date
from pathlib import Path

from django.conf import settings

TYPES = {
    "research": ("Legal research report", "تقرير بحث قانوني"),
    "case_analysis": ("Case analysis report", "تقرير تحليل قضية"),
    "contract_analysis": ("Contract analysis report", "تقرير تحليل عقد"),
    "memorandum": ("Legal memorandum draft", "مذكرة قانونية (مسودة)"),
    "opinion": ("Legal opinion draft", "رأي قانوني (مسودة)"),
    "comparison": ("Legal comparison report", "تقرير مقارنة قانونية"),
    "document_summary": ("Document summary", "ملخص مستند"),
    "evidence_analysis": ("Evidence analysis report", "تقرير تحليل أدلة"),
}
LABELS = {
    "ar": {"draft": "مسودة للمراجعة من محامٍ مرخص - ليست رأيًا قانونيًا نهائيًا", "conf": "سري - Confidential",
           "date": "تاريخ التقرير", "refs": "المراجع", "page": "صفحة"},
    "en": {"draft": "DRAFT for review by a licensed lawyer. Not a final legal opinion", "conf": "CONFIDENTIAL",
           "date": "Report date", "refs": "References", "page": "Page"},
}


def _fmt(v, indent=0):
    """Flatten JSON-ish structures into (heading, [lines]) friendly text lines."""
    pad = "  " * indent
    if isinstance(v, dict):
        return [f"{pad}{k}: " + ("" if isinstance(x, (dict, list)) else str(x)) if not isinstance(x, (dict, list))
                else f"{pad}{k}:" for k, x in v.items() for _ in [0]] if False else sum(
            ([f"{pad}{k}: {x}"] if not isinstance(x, (dict, list)) else [f"{pad}{k}:"] + _fmt(x, indent + 1)
             for k, x in v.items()), [])
    if isinstance(v, list):
        out = []
        for x in v:
            if isinstance(x, (dict, list)):
                out += _fmt(x, indent + 1) + [""]
            else:
                out.append(f"{pad}- {x}")
        return out
    return [f"{pad}{v}"]


def assemble(kind, title, sections, references, lang="ar"):
    en, ar = TYPES[kind]
    return {"kind": kind, "title": title or (ar if lang == "ar" else en), "type_name": ar if lang == "ar" else en,
            "sections": sections, "references": references, "lang": lang, "date": date.today().isoformat()}


def render_docx(rep) -> bytes:
    import docx
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor
    L = LABELS[rep["lang"]]
    rtl = rep["lang"] == "ar"
    d = docx.Document()
    st = d.styles["Normal"]; st.font.name = "Arial"; st.font.size = Pt(12)

    def para(text, bold=False, size=None, color=None, align=None):
        p = d.add_paragraph()
        r = p.add_run(text); r.bold = bold
        if size: r.font.size = Pt(size)
        if color: r.font.color.rgb = RGBColor(*color)
        if rtl:
            pPr = p._p.get_or_add_pPr(); b = OxmlElement("w:bidi"); pPr.append(b)
            r._r.get_or_add_rPr().append(OxmlElement("w:rtl"))
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        return p

    sec = d.sections[0]
    hp = sec.header.paragraphs[0]; hp.text = L["conf"] + "  |  " + L["draft"]
    fp = sec.footer.paragraphs[0]; fp.add_run(L["page"] + " ")
    run = fp.add_run()
    for t, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        if t:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t)
        else:
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt
        run._r.append(e)
    para("LawMind AI", True, 10, (0x9A, 0x7B, 0x1C))
    para(rep["title"], True, 20)
    para(f"{rep['type_name']}  -  {L['date']}: {rep['date']}", size=10, color=(0x66, 0x66, 0x66))
    para(L["draft"], True, 10, (0xB0, 0x20, 0x20))
    for h, lines in rep["sections"]:
        para(h, True, 14)
        for ln in lines:
            para(ln)
    if rep["references"]:
        para(L["refs"], True, 14)
        for i, r in enumerate(rep["references"], 1):
            para(f"[{i}] {r}")
    buf = io.BytesIO(); d.save(buf)
    return buf.getvalue()


def render_pdf(rep) -> bytes:
    import arabic_reshaper
    from bidi.algorithm import get_display
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
    from xml.sax.saxutils import escape
    fd = Path(settings.BASE_DIR) / "assets" / "fonts"
    pdfmetrics.registerFont(TTFont("LM", str(fd / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("LM-B", str(fd / "DejaVuSans-Bold.ttf")))
    rtl = rep["lang"] == "ar"
    L = LABELS[rep["lang"]]

    def sh(t):
        t = str(t)
        return get_display(arabic_reshaper.reshape(t)) if rtl or re.search("[\u0600-\u06FF]", t) else t

    al = 2 if rtl else 0
    body = ParagraphStyle("b", fontName="LM", fontSize=10.5, leading=17, alignment=al)
    h = ParagraphStyle("h", fontName="LM-B", fontSize=14, leading=20, alignment=al, spaceBefore=10)
    t = ParagraphStyle("t", fontName="LM-B", fontSize=20, leading=26, alignment=al)
    small = ParagraphStyle("s", fontName="LM", fontSize=8.5, leading=12, alignment=al, textColor="#B02020")

    def footer(c, doc):
        c.setFont("LM", 8)
        c.drawString(40, 28, sh(L["conf"]))
        c.drawRightString(A4[0] - 40, 28, f"{doc.page}")
        c.setFillColorRGB(0.69, 0.13, 0.13); c.drawString(40, A4[1] - 28, sh(L["draft"])[:110])

    story = [Paragraph(sh(rep["title"]), t), Paragraph(sh(f"{rep['type_name']} - {L['date']}: {rep['date']}"), body),
             Paragraph(sh(L["draft"]), small), Spacer(1, 10)]
    for hd, lines in rep["sections"]:
        story.append(Paragraph(sh(hd), h))
        for ln in lines:
            story.append(Paragraph(escape(sh(ln)) or "&nbsp;", body))
    if rep["references"]:
        story.append(Paragraph(sh(L["refs"]), h))
        for i, r in enumerate(rep["references"], 1):
            story.append(Paragraph(escape(sh(f"[{i}] {r}")), body))
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=40, rightMargin=40, topMargin=48, bottomMargin=48).build(
        story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()
