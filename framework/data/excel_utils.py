from pathlib import Path

from openpyxl import Workbook, load_workbook


def load_excel(path, sheet_name: str = None) -> list:
    """Reads a worksheet into a list of dicts, keyed by its header row."""
    workbook = load_workbook(Path(path), read_only=True, data_only=True)
    sheet = workbook[sheet_name] if sheet_name else workbook.active

    rows = sheet.iter_rows(values_only=True)
    header = next(rows)
    return [dict(zip(header, row)) for row in rows]


def write_excel(path, rows: list, sheet_name: str = "Sheet1") -> None:
    """Writes a list of dicts to a worksheet, using the first row's keys
    as the header."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = sheet_name

    if rows:
        header = list(rows[0].keys())
        sheet.append(header)
        for row in rows:
            sheet.append([row.get(key) for key in header])

    workbook.save(Path(path))
