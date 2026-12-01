"""Excel (.xlsx) template for batch screening, with dropdown lists.

Sheets:
* Students:   header + one example row; dropdowns on every category/yes-no column and
              range checks on number columns (rows 2..501).
* How to use: short instructions in the user's language.
* Code guide: every option with its code, English name and Bangla name.
* Lists:      hidden source ranges for the dropdowns (Excel limits inline lists to
              255 characters, so the lists live on their own sheet).
"""

from __future__ import annotations

import io

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from ..i18n import translate
from . import category_lookup
from .csv_io import XLSX_SHEET, code_guide_rows, example_values
from .inputs import FIELDS

LAST_ROW = 501  # header + 500 students (the upload limit)
HEADER_FILL = PatternFill("solid", fgColor="0F6E66")
HEADER_FONT = Font(bold=True, color="FFFFFF")
EXAMPLE_FONT = Font(italic=True, color="445264")


def build_template(lang: str) -> bytes:
    t = lambda key, **kw: translate(key, lang=lang, **kw)  # noqa: E731
    wb = Workbook()

    # ------------------------------------------------------------ Students
    ws = wb.active
    ws.title = XLSX_SHEET
    header = ["student_ref"] + [f.feature for f in FIELDS]
    ws.append(header)
    ws.append(example_values(lang))
    for col, name in enumerate(header, start=1):
        cell = ws.cell(row=1, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.cell(row=2, column=col).font = EXAMPLE_FONT
        is_option = col > 1 and FIELDS[col - 2].kind == "category"
        ws.column_dimensions[get_column_letter(col)].width = 36 if is_option else max(16, min(42, len(name) + 4))
    ws.row_dimensions[1].height = 42
    ws.freeze_panes = "B2"

    # ------------------------------------------------------------ Lists (hidden)
    lists = wb.create_sheet("Lists")
    list_column = 1
    for index, field in enumerate(FIELDS, start=2):  # Students column index (A = student_ref)
        letter = get_column_letter(index)
        target = f"{letter}2:{letter}{LAST_ROW}"
        if field.kind in ("category", "binary"):
            options = category_lookup.option_labels(field, lang)
            lists.cell(row=1, column=list_column, value=field.feature)
            for row, option in enumerate(options, start=2):
                lists.cell(row=row, column=list_column, value=option)
            source_letter = get_column_letter(list_column)
            dv = DataValidation(
                type="list",
                formula1=f"Lists!${source_letter}$2:${source_letter}${len(options) + 1}",  # no "=": Excel's own format
                allow_blank=True,
                showDropDown=False,  # openpyxl: False means "show the in-cell dropdown arrow"
            )
            list_column += 1
        elif field.kind == "int":
            dv = DataValidation(type="whole", operator="between", formula1=str(int(field.min)),
                                formula2=str(int(field.max)), allow_blank=True)
        else:
            dv = DataValidation(type="decimal", operator="between", formula1=str(field.min),
                                formula2=str(field.max), allow_blank=True)
        dv.showErrorMessage = True
        dv.errorStyle = "warning"  # warn but still allow codes or the other language's names
        dv.errorTitle = t("xlsx.check_title")
        dv.error = t("xlsx.check_list") if field.kind in ("category", "binary") else \
            t("xlsx.check_range", min=int(field.min), max=int(field.max))
        dv.showInputMessage = True
        dv.promptTitle = t(f"fields.{field.key}.label")[:32]
        dv.prompt = t(f"fields.{field.key}.hint")[:255]
        ws.add_data_validation(dv)
        dv.add(target)
    lists.sheet_state = "hidden"

    # ------------------------------------------------------------ How to use
    how = wb.create_sheet("How to use", 1)
    how.column_dimensions["A"].width = 110
    how.append([t("xlsx.how_title")])
    how["A1"].font = Font(bold=True, size=14)
    for i in range(1, 6):
        how.append([f"{i}. {t(f'xlsx.how{i}')}"])
        how.cell(row=i + 1, column=1).alignment = Alignment(wrap_text=True)

    # ------------------------------------------------------------ Code guide
    guide = wb.create_sheet("Code guide")
    guide.append(["Column", "Code", "English", "বাংলা"])
    for col in range(1, 5):
        guide.cell(row=1, column=col).fill = HEADER_FILL
        guide.cell(row=1, column=col).font = HEADER_FONT
    for guide_row in code_guide_rows():
        guide.append(guide_row)
    for letter, width in (("A", 34), ("B", 8), ("C", 60), ("D", 60)):
        guide.column_dimensions[letter].width = width
    guide.freeze_panes = "A2"

    wb.active = 0
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
