"""Joins parsed verbal items with their DRAFT answer keys and writes the bank and a review sheet.

Every key here is a draft. Syllogism keys are computed by ``syllogism.py`` (so they are as sound as its rules); the rest
were drafted by a model and are marked as such. **This module never marks anything `verified`**: only a person does,
in the review sheet, read back by ``apply_review``. A wrong key teaches many students a
wrong method (plan EC-10.8), so an unverified item must not be served to students as scored.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import syllogism as sy
from .verbal_import import Item, Parsed

UNVERIFIED = "unverified"
VERIFIED = "verified"


def draft_keys(items: list[Item], model_drafts: dict[str, dict]) -> dict[str, dict]:
    keys: dict[str, dict] = {}
    for it in items:
        if it.kind == "syllogism":
            label, why = sy.key_for(it.premises, it.conclusions, it.options)
            if label:
                keys[it.id] = {"key": label, "basis": "computed", "confidence": "high", "note": why}
            continue
        d = model_drafts.get(it.id)
        if d and d["key"] in it.options:
            keys[it.id] = dict(d)
    return keys


def bank(parsed: Parsed, keys: dict[str, dict]) -> list[dict]:
    out = []
    for it in parsed.items:
        k = keys.get(it.id)
        out.append({
            "id": it.id, "section": "verbal", "topic": it.topic, "module": it.module, "part": it.section,
            "number": it.number, "kind": it.kind, "stem": it.stem, "options": it.options,
            "key": ({"label": k["key"], "basis": k["basis"], "confidence": k["confidence"], "note": k["note"],
                     "status": UNVERIFIED} if k else None),
            "servable": False,        # only a verified key makes an item servable as scored
        })
    return out


def write_all(parsed: Parsed, model_drafts: dict[str, dict], out_dir: Path) -> dict:
    keys = draft_keys(parsed.items, model_drafts)
    items = bank(parsed, keys)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "items.json").write_text(json.dumps(items, indent=1, ensure_ascii=False), encoding="utf-8")
    unkeyed = [i["id"] for i in items if i["key"] is None]
    report = {"parsed": len(items), "keyed": len(items) - len(unkeyed), "unkeyed": unkeyed,
              "by_basis": {b: sum(1 for k in keys.values() if k["basis"] == b) for b in ("computed", "model_draft")},
              "by_confidence": {c: sum(1 for k in keys.values() if k["confidence"] == c)
                                for c in ("high", "medium", "low")},
              "set_aside": {r: len(v) for r, v in parsed.set_aside.items()}}
    (out_dir / "report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    return report


REVIEW_COLUMNS = ["id", "topic", "part", "stem", "A", "B", "C", "D", "E", "drafted key", "basis", "confidence",
                  "why / caveat", "REVIEWER: correct key", "REVIEWER: name", "REVIEWER: note"]


def write_review_sheet(items: list[dict], path: Path) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = "Review"
    ws.append(REVIEW_COLUMNS)
    order = {"low": 0, "medium": 1, "high": 2}
    for it in sorted((i for i in items if i["key"]), key=lambda i: (order[i["key"]["confidence"]], i["id"])):
        k = it["key"]
        o = it["options"]
        ws.append([it["id"], it["topic"], it["part"], it["stem"], *[o.get(x, "") for x in "ABCDE"], k["label"],
                   k["basis"], k["confidence"], k["note"], "", "", ""])
    head = PatternFill("solid", fgColor="DDDDDD")
    for c in ws[1]:
        c.font, c.fill = Font(bold=True), head
    for col, w in zip("ABCDEFGHIJKLMNOP", [10, 18, 6, 60, 28, 28, 28, 28, 28, 8, 12, 10, 40, 12, 14, 30], strict=True):
        ws.column_dimensions[col].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "B2"
    note = wb.create_sheet("Read me")
    note.append(["Every key here is a DRAFT. Low-confidence rows are listed first."])
    note.append(["Fill 'REVIEWER: correct key' with the right letter (same as drafted if you agree), and your name."])
    note.append(["An item only becomes servable as scored once a reviewer has filled both columns."])
    wb.save(path)


def apply_review(items: list[dict], sheet_rows: list[dict]) -> list[dict]:
    """Applies a reviewer's sheet: verified only with a name and a key that is one of the item's options."""
    by_id = {i["id"]: i for i in items}
    for r in sheet_rows:
        it = by_id.get(r.get("id"))
        key, who = (r.get("REVIEWER: correct key") or "").strip().upper(), (r.get("REVIEWER: name") or "").strip()
        if not it or not key or not who or key not in it["options"]:
            continue
        agreed = it["key"] is not None and it["key"]["label"] == key
        it["key"] = {"label": key, "basis": "reviewer", "confidence": "high",
                     "note": ("confirmed by " if agreed else "corrected by ") + who, "status": VERIFIED}
        it["servable"] = True
    return items
