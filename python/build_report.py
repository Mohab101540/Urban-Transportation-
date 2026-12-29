"""Turn report/report.md into a Word document, report/build/technical_report.docx.

Usage: python python/build_report.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "report" / "report.md"
REPOSITORY = "https://github.com/Mohab101540/Urban-Transportation-/blob/main/"


def check_links(text):
    """Stop if the report points to a picture or file that does not exist."""
    for link in re.findall(r"\]\((\.\./[^)]+)\)", text):
        if not (SOURCE.parent / link).exists():
            raise SystemExit(f"File not found: {link}")

def style(path):
    """Add page breaks, table borders, page numbers and a table of contents update."""
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    def element(tag, **attributes):
        """Create one Word XML element with its attributes."""
        item = OxmlElement(tag)
        for key, value in attributes.items():
            item.set(qn(f"w:{key}"), value)
        return item

    document = Document(path)
    for name in ("Title", "Heading 1", "Heading 2", "Heading 3", "Normal", "Body Text",
                 "First Paragraph", "Compact", "TOC Heading"):
        if name in document.styles:
            font = document.styles[name].font
            font.name, font.color.rgb = "Calibri", RGBColor(0x19, 0x19, 0x19)
            fonts = document.styles[name].element.get_or_add_rPr().get_or_add_rFonts()
            for theme in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
                fonts.attrib.pop(qn(f"w:{theme}"), None)
    document.styles["Title"].paragraph_format.space_before = Pt(90)  # the cover page
    for name in ("Subtitle", "Author", "Date"):  # these inherit the space from Title
        document.styles[name].paragraph_format.space_before = Pt(12)
    first = next(p for p in document.paragraphs if p.style.name == "Heading 1")
    first.paragraph_format.page_break_before = True  # the cover and contents stay on page 1
    for paragraph in document.paragraphs:
        if paragraph._p.xpath(".//w:drawing"):
            paragraph.paragraph_format.keep_with_next = True  # a figure stays with its caption
        if paragraph.style.name == "Source Code":
            paragraph.paragraph_format.keep_together = True
            for run in paragraph.runs:
                run.font.size = Pt(8)
    for table in document.tables:
        if len(table.rows) <= 10:  # keep short tables on one page
            for row in table.rows[:-1]:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        paragraph.paragraph_format.keep_with_next = True
        borders = element("w:tblBorders")
        for side in ("top", "bottom", "insideH"):
            borders.append(element(f"w:{side}", val="single", sz="4", space="0", color="BFBFBF"))
        table._tbl.tblPr.append(borders)
        for row in table.rows:
            row._tr.get_or_add_trPr().append(element("w:cantSplit"))
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.size = Pt(9.5)
        for cell in table.rows[0].cells:
            cell._tc.get_or_add_tcPr().append(element("w:shd", val="clear", fill="EAF2FD"))
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.bold = True
    for picture in document.inline_shapes:
        ratio = picture.width / picture.height
        picture.width = Cm(17 if ratio > 2 else 15 if ratio < 1.5 else 13)  # diagram, dashboard, chart
        picture.height = int(picture.width / ratio)
    for section in document.sections:
        section.page_width, section.page_height = Cm(21), Cm(29.7)
        section.left_margin = section.right_margin = section.top_margin = section.bottom_margin = Cm(2)
        footer = section.footer.paragraphs[0]
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        footer._p.append(element("w:fldSimple", instr="PAGE"))
    document.settings.element.append(element("w:updateFields", val="true"))
    document.save(path)


def main():
    """Convert the Markdown report to Word and apply the style."""
    import pypandoc
    text = SOURCE.read_text("utf-8")
    check_links(text)
    text = re.sub(r"(?<!!)(\[[^\]]+\]\()\.\./", rf"\g<1>{REPOSITORY}", text)
    out = SOURCE.parent / "build" / "technical_report.docx"
    out.parent.mkdir(exist_ok=True)
    pypandoc.convert_text(text, "docx", format="gfm+yaml_metadata_block", outputfile=str(out), extra_args=[
        "--toc", "--toc-depth=1", f"--resource-path={SOURCE.parent}"])
    style(out)
    print(f"Written: {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
