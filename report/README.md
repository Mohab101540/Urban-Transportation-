# Writing the report

Each member writes separate files. A script joins them into one Word document, so nobody edits the same file.

## Who writes what

| Section | Mohab (part 1) | Youssef (part 2) | Vincent (part 3) |
|---|---|---|---|
| 6, 7 Sources and collection | All six sources | - | - |
| 8 Data exploration | Bus | Capacity, traffic counts | Subway |
| 9 Data quality | Bus | Capacity, traffic counts | Subway |
| 10 Cleaning | Bus | Capacity, traffic counts | Subway |
| 11 Transformation | Bus | Capacity, traffic counts | Subway |
| 12 Python | Shared tools, bus | Capacity, traffic counts, database loader | Subway, clustering |
| 13, 14 Database, ER diagram | - | All | - |
| 15 SQL queries | Q4, Q5 | Q6, Q7 | Q1, Q2, Q3 |
| 16 Exploratory analysis | Q1, Q2 | Q7, Q9 | Q3, Q8 |
| 17 Statistical findings | Bus | Capacity, traffic counts | Subway, clusters |
| 18, 19 Dashboards, visual results | - | Dashboard 3, with Vincent | All |

**Written together at the end:** 1 cover page, 2 abstract, 3 introduction, 4 problem statement, 5 objectives, 20 insights, 21 recommendations, 22 limitations, 23 conclusion, 25 appendices. Section 24, references, is collected by the script. The script prints section 1 before the table of contents.

## File names

`<section>_<name>_<part>_<topic>.md`, for example:

- `10_cleaning_1_bus.md`
- `10_cleaning_2_capacity_traffic.md`
- `10_cleaning_3_subway.md`

If one person writes the whole section, leave out the part and topic: `13_database.md`.

## Template

```markdown
# 10. Data Cleaning and Preprocessing

## 10.2 Express capacity and traffic counts

### 10.2.1 First topic

Text, tables and charts.

## Sources cited in this section

- Author. (Year). *Title*. Website. Retrieved date, from link
```

- Copy the first line exactly as it appears in the other parts of that section. The script prints it once.
- Your part number is the second number: Mohab `10.1`, Youssef `10.2`, Vincent `10.3`.
- Add charts as images: `![What it shows](../outputs/eda/name.png)`. Export diagrams as PNG too.
- Only list sources that are new. The six datasets are already cited in section 6.

## Style

- Use plain, precise English and write "we". Write "do not", not "don't".
- Write paragraphs with one main idea each. Use a list or table only when it is easier to read than a paragraph, and use bold rarely.
- Explain each point once. Section 8 describes the raw data, 9 measures the problems, 10 explains the decisions, 11 the reshaping, 16 the patterns, and 17 how large and reliable they are. Refer back to a section and do not repeat it.
- Say what a result means for this project. Leave out general statements that would fit any report.
- Separate what we measured from what we think explains it.
- Open every source before citing it, and check that it supports the sentence.
- For every decision, say what the problem was, what you did and why.
- Every number must come from a script's or query's output.
- Do not claim that slow buses prove traffic, or that the data shows causes.

## Build the report

```powershell
.venv\Scripts\python.exe python\build_report.py
```

This writes `report/build/technical_report.docx` and lists the parts still missing. Add `--final` to stop if anything is missing. In Word, choose **Yes** if asked to update fields, which fills in the table of contents.
