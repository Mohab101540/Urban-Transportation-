"""Join everyone's report files into one Word document.

Reads report/NN_*.md in order and writes report/build/technical_report.docx.
The text itself is never changed. Missing parts are listed.
Usage: python python/build_report.py [--final]
"""
import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "report"
REPOSITORY = "https://github.com/Mohab101540/Urban-Transportation-/blob/main/"
SOURCES = "## Sources cited in this section"
FILE_NAME = re.compile(r"(\d\d)_[a-z_]+?(?:_([123])_[a-z0-9_]+)?\.md")

MOHAB, YOUSSEF, VINCENT = 1, 2, 3
MEMBERS = {MOHAB: "Mohab", YOUSSEF: "Youssef", VINCENT: "Vincent", None: "Everyone"}
EVERY_PART = [MOHAB, YOUSSEF, VINCENT]
# Section 1 is the cover page and 24 is collected from the other files.
WHO = {**{n: [None] for n in (1, 2, 3, 4, 5, 20, 21, 22, 23, 25)},
       **{n: EVERY_PART for n in (8, 9, 10, 11, 12, 15, 16, 17)},
       **{n: [MOHAB] for n in (6, 7)}, **{n: [YOUSSEF] for n in (13, 14)},
       **{n: [VINCENT] for n in (18, 19)}}


def read_files(folder):
    """Return (name, part, text) for every section file, in reading order."""
    found = []
    for path in sorted(folder.glob("[0-9][0-9]_*.md")):
        match = FILE_NAME.fullmatch(path.name)
        if not match:
            raise SystemExit(f"{path.name}: the name does not follow report/README.md")
        text = path.read_text("utf-8-sig").replace("\r\n", "\n")
        found.append((path.name, int(match[2]) if match[2] else None, text))
    return found


def outside_code(text):
    """Blank out code blocks, so a # comment is not mistaken for a heading."""
    return re.sub(r"^```.*?^```", "", text, flags=re.M | re.S)


def join(files):
    """Return (sections, missing). Sections maps a number to its joined text."""
    sections, titles, written, sources = {}, {}, set(), set()
    for name, part, text in files:
        text, _, cited = text.partition(SOURCES)
        sources.update(line[2:].strip() for line in cited.splitlines() if line.startswith("- "))
        headings = re.findall(r"^# (\d+)\. (.+)$", outside_code(text), flags=re.M)
        if not headings or int(headings[0][0]) != int(name[:2]):
            raise SystemExit(f"{name}: must start with '# {int(name[:2])}. Section title'")
        for number, title in headings:
            number = int(number)
            if titles.setdefault(number, title) != title:
                raise SystemExit(f"{name}: section {number} is called '{titles[number]}' elsewhere")
            start = text.index(f"# {number}. {title}\n") + len(f"# {number}. {title}\n")
            following = [text.index(f"# {n}. {t}\n") for n, t in headings if int(n) > number]
            body = text[start:min(following, default=len(text))].strip()
            sections[number] = f"{sections.get(number, '')}\n\n{body}".strip()
            written.add((number, part))
    if sources:
        sections[24] = "\n".join(f"- {source}" for source in sorted(sources, key=str.lower))
        titles[24] = "References"
    missing = [(number, MEMBERS[member]) for number, members in sorted(WHO.items())
               for member in members
               if (number, member) not in written and (number, None) not in written]
    return {n: f"# {n}. {titles[n]}\n\n{sections[n]}" for n in sorted(sections)}, missing


def cover_options(section):
    """Return the cover page as Pandoc options, which print it before the table of contents."""
    title, subtitle, *lines, date = section.split("\n\n")[1:]
    return [f"--metadata={key}:{value}" for key, value in
            [("title", title), ("subtitle", subtitle), *(("author", line) for line in lines), ("date", date)]]


def check_images(text):
    for link in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", outside_code(text)):
        if not (REPORT / link).exists():
            raise SystemExit(f"Image not found: {link}")


def style(path):
    """Add page breaks, table borders, page numbers and a table of contents update."""
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor

    def element(tag, **attributes):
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
    document.styles["Title"].paragraph_format.space_before = Pt(200)  # the cover page
    for name in ("Subtitle", "Author", "Date"):  # these inherit the space from Title
        document.styles[name].paragraph_format.space_before = Pt(12)
    document.styles["Heading 1"].paragraph_format.page_break_before = True
    for paragraph in document.paragraphs:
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
    for section in document.sections:
        footer = section.footer.paragraphs[0]
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        footer._p.append(element("w:fldSimple", instr="PAGE"))
    document.settings.element.append(element("w:updateFields", val="true"))
    document.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final", action="store_true", help="stop if any part is missing")
    final = parser.parse_args().final
    sections, missing = join(read_files(REPORT))
    count, cover = len(sections), cover_options(sections.pop(1)) if 1 in sections else []
    text = "\n\n".join(sections.values())
    check_images(text)
    for member in MEMBERS.values():
        numbers = [str(number) for number, name in missing if name == member]
        if numbers:
            print(f"Still missing from {member}: sections {', '.join(numbers)}")
    if final and missing:
        raise SystemExit("The report is not complete.")

    import pypandoc
    text = re.sub(r"(?<!!)(\[[^\]]+\]\()\.\./", rf"\g<1>{REPOSITORY}", text)
    out = REPORT / "build" / "technical_report.docx"
    out.parent.mkdir(exist_ok=True)
    pypandoc.convert_text(text, "docx", format="gfm", outputfile=str(out), extra_args=[
        "--toc", "--toc-depth=2", f"--resource-path={REPORT}", *cover])
    style(out)
    print(f"Written: {out.relative_to(ROOT)} ({count} sections)")


if __name__ == "__main__":
    main()
