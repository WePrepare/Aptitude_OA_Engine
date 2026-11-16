"""Reads the ASE verbal workbook into question items. Pure on a list of paragraphs; ``read_docx`` is the only I/O.

Only what can honestly be scored becomes an item: a stem and labelled options. Everything else (open rewrites, fill-ins
from a word box, email tasks) is counted and set aside with a reason, never forced into a shape. **No item carries an
answer here**: keys come from ``keys.py`` and stay ``unverified`` until a person confirms them (plan EC-10.8).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

MODULES = {1: "Sentence completion", 2: "Error spotting", 3: "Sentence correction", 4: "Rewriting sentences",
           5: "Syllogisms", 6: "Logical ordering of sentences", 7: "Reading comprehension", 8: "Critical reasoning",
           9: "Idioms", 10: "Phrasal verbs", 11: "One-word substitutes", 12: "Punctuation", 13: "Email writing"}


@dataclass
class Item:
    id: str
    module: int
    section: str
    number: int
    stem: str
    options: dict[str, str]
    kind: str = "mcq"
    #: For syllogisms: the statements and conclusions the key is computed from.
    premises: list[str] = field(default_factory=list)
    conclusions: list[str] = field(default_factory=list)

    @property
    def topic(self) -> str:
        return MODULES[self.module]


@dataclass
class Parsed:
    items: list[Item] = field(default_factory=list)
    set_aside: dict[str, list[str]] = field(default_factory=dict)       # reason -> item ids / descriptions

    def aside(self, reason: str, what: str) -> None:
        self.set_aside.setdefault(reason, []).append(what)


def clean(t: str) -> str:
    """The workbook lost its curly quotes and dashes to a bad encoding (shown as U+FFFD); put plain ones back."""
    return (t.replace(" ", " ").replace("�", "'").replace("’", "'").replace("‘", "'")
            .replace("“", '"').replace("”", '"'))


def lines_of(paragraphs: list[str]) -> list[str]:
    out: list[str] = []
    for p in paragraphs:
        for ln in clean(p).split("\n"):
            if ln.strip():
                out.append(ln.rstrip())
    return out


def read_docx(path: str) -> list[str]:
    import docx
    return [p.text for p in docx.Document(path).paragraphs]


def module_blocks(lines: list[str]) -> dict[int, list[str]]:
    blocks: dict[int, list[str]] = {}
    cur: int | None = None
    for ln in lines:
        m = re.match(r"^MODULE\s+(\d+)\b", ln.strip(), re.I)
        if m:
            cur = int(m.group(1))
            blocks[cur] = []
            continue
        if re.match(r"^MOCK TEST", ln.strip(), re.I):
            cur = None
        if cur is not None:
            blocks[cur].append(ln)
    return blocks


_ROMAN = re.compile(r"^([IVX]+)\s*[\.\)]\s*(?:\(?([A-C])\)?\.?\s*)?")
_QSTART = re.compile(r"^\s*(\d{1,3})\s*[\.\)]\s*(.*)$")


def split_options(text: str, upper: bool = False) -> list[tuple[str, str]]:
    """Splits "a. insist   b. insists" or "A.General\\t\\tB.Common" into labelled pieces, labels in order a, b, c..."""
    letters = "ABCDE" if upper else "abcde"
    lead = re.match(r"^\s*\(?([a-eA-E])\s*[\.\)]", text)
    if lead:                                    # a line that starts with its own label, e.g. a bare "c. text"
        letters = letters[letters.upper().index(lead.group(1).upper()):]
    found: list[tuple[int, int, str]] = []
    pos = 0
    for want in letters:
        m = re.compile(rf"(?:(?<=\s)|^|(?<=\t)){want}\s*[\.\)]\s*").search(text, pos)
        if not m:
            break
        found.append((m.start(), m.end(), want.upper()))
        pos = m.end()
    out = []
    for i, (_, end, lab) in enumerate(found):
        stop = found[i + 1][0] if i + 1 < len(found) else len(text)
        out.append((lab, text[end:stop].strip()))
    return out


def _sections(block: list[str]):
    """Yield (section label, lines) where a section starts at a roman numeral heading."""
    label, buf = "", []
    for ln in block:
        m = _ROMAN.match(ln.strip())
        if m and len(ln.strip()) > 8 and not _QSTART.match(ln.strip()):
            if buf:
                yield label, buf
            label, buf = m.group(1) + (m.group(2) or ""), []
        else:
            buf.append(ln)
    if buf:
        yield label, buf


# ---- module 3: sentence correction (stem, five options a-e) --------------------------------------------------------
def parse_sentence_correction(block: list[str], out: Parsed) -> None:
    for sec, lines in _sections(block):
        cur: Item | None = None
        for ln in lines:
            q = _QSTART.match(ln)
            opts = split_options(ln.strip())
            if q and not (opts and opts[0][0] == "A" and not ln.strip().lower().startswith("a")):
                cur = Item(f"v3.{sec}.{int(q.group(1))}", 3, sec, int(q.group(1)), q.group(2).strip(), {})
                out.items.append(cur)
            elif cur and opts:
                for lab, txt in opts:
                    cur.options[lab] = txt
            elif cur and not cur.options:
                cur.stem += " " + ln.strip()
        for it in [i for i in out.items if i.module == 3 and i.section == sec]:
            if len(it.options) < 4:
                out.items.remove(it)
                out.aside("sentence correction: options did not parse", it.id)


# ---- module 2: error spotting ("... (a) ... (b) ... (c) ... (d). No error (e).") -----------------------------------
_MARK = re.compile(r"\(([a-e])\)")


def parse_error_spotting(block: list[str], out: Parsed) -> None:
    n_by_sec: dict[str, int] = {}
    for sec, lines in _sections(block):
        for ln in lines:
            t = ln.strip()
            marks = [m.group(1) for m in _MARK.finditer(t)]
            if marks != ["a", "b", "c", "d", "e"]:
                continue
            q = _QSTART.match(t)
            n_by_sec[sec] = n_by_sec.get(sec, 0) + 1
            number = int(q.group(1)) if q else n_by_sec[sec]
            stem = (q.group(2) if q else t).strip()
            parts, start = {}, 0
            for m in _MARK.finditer(stem):
                parts[m.group(1).upper()] = stem[start:m.start()].strip(" ,;")
                start = m.end()
            if len(parts) < 5 or any(not parts[k] for k in "ABCD"):
                out.aside("error spotting: part markers did not parse", f"v2.{sec}.{number}")
                continue
            options = {k: parts[k] for k in "ABCD"} | {"E": "No error"}
            out.items.append(Item(f"v2.{sec}.{number}", 2, sec, number, stem, options, kind="error_spotting"))


# ---- module 11: one-word substitutes -------------------------------------------------------------------------------
def parse_one_word(block: list[str], out: Parsed) -> None:
    pending: Item | None = None
    for ln in block:
        t = ln.strip()
        q = _QSTART.match(t)
        opts = split_options(t, upper=True)
        if q and not t.startswith("MODULE"):
            head = q.group(2)
            inline = split_options(head, upper=True)
            stem = head[: head.upper().find("A.")].strip() if inline else head.strip()
            pending = Item(f"v11.{int(q.group(1))}", 11, "", int(q.group(1)), stem, dict(inline))
            out.items.append(pending)
        elif pending and opts and not pending.options:
            pending.options = dict(opts)
    for it in [i for i in out.items if i.module == 11 and len(i.options) < 4]:
        out.items.remove(it)
        out.aside("one-word substitutes: options did not parse", it.id)


# ---- module 5: syllogisms ------------------------------------------------------------------------------------------
def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[A-Za-z\)])\.\s+(?=[A-Z])|\t+|\s{3,}", text.strip())
    return [p.strip().rstrip(".").strip() for p in parts if p and p.strip()]


def _numbered(text: str) -> list[str]:
    parts = re.split(r"(?:^|(?<=[\s\.a-zA-Z]))(?:\d\.|I{1,3}\.|IV\.)\s*(?=[A-Za-z])", text.strip())
    return [p.strip() for p in parts if p.strip()]


def _clean_conclusion(c: str) -> str:
    return re.sub(r"\s+", " ", c).strip().rstrip(".").strip()


def _is_heading(t: str) -> bool:
    """A heading like "III) Each question below...", not a roman-numbered conclusion like "II. No machine..."."""
    m = _ROMAN.match(t)
    if not m or len(t) <= 8 or _QSTART.match(t):
        return False
    return t[m.end():].split(" ", 1)[0] not in ("Some", "All", "No", "Only", "Statements:")


def parse_syllogisms(block: list[str], out: Parsed) -> None:
    fixed_ae = {"A": "Only (1) follows", "B": "Only (2) follows", "C": "Either (1) or (2) follows",
                "D": "Neither (1) nor (2) follows", "E": "Both (1) and (2) follow"}
    sec = ""
    n = 0
    i = 0
    while i < len(block):
        t = block[i].strip()
        m = _ROMAN.match(t)
        if _is_heading(t):
            sec, n = m.group(1), 0
        if re.match(r"^(\d{1,2})\.\s+Statements?\s*:", t) or (sec == "III" and re.match(r"^Statements?\s*:", t)):
            start = i
            i += 1
            while i < len(block) and not re.match(r"^(\d{1,2})\.\s+Statements?\s*:", block[i].strip()) \
                    and not re.match(r"^Statements?\s*:", block[i].strip()) \
                    and not _is_heading(block[i].strip()):
                i += 1
            chunk = block[start:i]
            n += 1
            body = " ".join(c.strip() for c in chunk)
            opts = {}
            for c in chunk:
                mm = re.match(r"^\s*\(?([A-E])[\.\)]\s*(.+)$", c.strip())
                if mm:
                    opts[mm.group(1)] = mm.group(2).strip()
            stmt_part = re.split(r"Conclusions?\s*:", body, maxsplit=1)
            if len(stmt_part) < 2:
                out.aside("syllogism: no conclusions found", f"v5.{sec}.{n}")
                continue
            st = re.sub(r"^\d{1,2}\.\s+", "", stmt_part[0])
            st = re.sub(r"^Statements?\s*:", "", st).strip()
            rest = stmt_part[1]
            for lab in opts:
                rest = rest.split(f"{lab}. ")[0] if f"{lab}. " in rest and lab == "A" else rest
            first_opt = re.search(r"(?:^|\s)\(?A[\.\)]\s", rest)
            concl_text = rest[: first_opt.start()] if first_opt else rest
            premises = _sentences(st)
            conclusions = [_clean_conclusion(c) for c in
                           (_numbered(concl_text) if re.search(r"(?:^|\s)(?:\d\.|I{1,3}\.|IV\.)", concl_text)
                            else _sentences(concl_text))]
            options = opts or (fixed_ae if sec == "I" else {})
            out.items.append(Item(f"v5.{sec}.{n}", 5, sec, n, f"Statements: {st} Conclusions: {concl_text.strip()}",
                                  options, kind="syllogism", premises=premises, conclusions=conclusions))
            continue
        i += 1
    for it in [x for x in out.items if x.module == 5]:
        if not it.options or len(it.conclusions) < 2:
            out.items.remove(it)
            out.aside("syllogism: format not handled", it.id)


def parse(paragraphs: list[str]) -> Parsed:
    blocks = module_blocks(lines_of(paragraphs))
    out = Parsed()
    parse_error_spotting(blocks.get(2, []), out)
    parse_sentence_correction(blocks.get(3, []), out)
    parse_syllogisms(blocks.get(5, []), out)
    parse_one_word(blocks.get(11, []), out)
    for mod in sorted(set(MODULES) - {2, 3, 5, 11}):
        if mod in blocks:
            out.aside(f"module {mod} ({MODULES[mod]}): not parsed yet or not scoreable as written", f"module {mod}")
    return out
