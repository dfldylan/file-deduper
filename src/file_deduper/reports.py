import csv
from pathlib import Path
from typing import Iterable

from .models import Result

HEADERS = ["source", "item_type", "size", "extension", "status", "duplicate_of", "error"]


def _row(result: Result):
    return [
        str(result.source),
        result.item_type,
        result.size,
        result.extension,
        result.action,
        str(result.duplicate_of) if result.duplicate_of else "",
        result.error,
    ]


def write_report(results: Iterable[Result], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = [_row(result) for result in results]
    if output.suffix.casefold() == ".csv":
        with output.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(HEADERS)
            writer.writerows(rows)
        return
    if output.suffix.casefold() != ".xlsx":
        raise ValueError("Report path must end in .xlsx or .csv")

    from openpyxl import Workbook

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "duplicates"
    sheet.append(HEADERS)
    for row in rows:
        sheet.append(row)
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    widths = [60, 14, 14, 14, 24, 60, 40]
    for column, width in zip(sheet.columns, widths):
        sheet.column_dimensions[column[0].column_letter].width = width
    workbook.save(output)
