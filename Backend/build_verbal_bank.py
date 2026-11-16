"""Builds data/verbal/ from the workbook: items.json, report.json and the review sheet.

    python build_verbal_bank.py "C:/Desktop/Final_Year/ASE Sem 5, 6 WORKBOOK 2020.docx"
"""
import json
import sys
from pathlib import Path

from backend_M10_Aptitude_OA_Engine import verbal_bank, verbal_import

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data" / "verbal"


def main(docx_path: str) -> None:
    parsed = verbal_import.parse(verbal_import.read_docx(docx_path))
    drafts = json.loads((DATA / "keys_draft.json").read_text(encoding="utf-8"))
    report = verbal_bank.write_all(parsed, drafts, DATA)
    items = json.loads((DATA / "items.json").read_text(encoding="utf-8"))
    verbal_bank.write_review_sheet(items, DATA / "REVIEW_verbal_keys.xlsx")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
