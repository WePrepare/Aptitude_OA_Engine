"""Build the versioned offline pool used if a generator cannot serve a section."""
import gzip
import json
from pathlib import Path

from backend_M10_Aptitude_OA_Engine.generate import core

OUTPUT = Path(__file__).resolve().parents[1] / "data" / "generated-reserve.json.gz"


def main() -> None:
    items = {}
    seed = 0
    while len(items) < 5000:
        for template in sorted(core.TEMPLATES):
            for item_id in core.item_ids(template, seed):
                items[item_id] = core.make(item_id)
        seed += 1
    raw = json.dumps(items, ensure_ascii=False, separators=(",", ":")).encode()
    temp = OUTPUT.with_suffix(".tmp")
    temp.write_bytes(gzip.compress(raw, mtime=0))
    temp.replace(OUTPUT)
    print(f"Stored {len(items)} questions in {OUTPUT.name}")


if __name__ == "__main__":
    main()
