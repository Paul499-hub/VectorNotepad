"""Build a self-contained HTML comparison beside a saved xAFS results file."""

import json
from pathlib import Path


def write_report(path: Path) -> Path:
    results = json.loads(path.read_text(encoding="utf-8"))
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    # Keep filenames and model names from closing the embedded JSON script tag.
    payload = json.dumps({"filename": path.name, "data": results}).replace("<", r"\u003c")
    report = path.with_suffix(".html")
    report.write_text(template.replace("__XAFS_DATA__", payload), encoding="utf-8")
    return report
