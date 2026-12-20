"""Offline comparison of VeNote vector benchmarks, generated after timing ends."""

import csv
import json
from datetime import datetime
from html import escape
from pathlib import Path
from statistics import mean, median


def load_run(folder):
    with (folder / "metadata.json").open(encoding="utf-8") as file:
        meta = json.load(file)
    with (folder / "results.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    # Compare identical questions and targets, even if the row order changes.
    cases = sorted((r["dataset"], r["query"], r["expected_note"]) for r in rows)
    sizes = {name: data["candidates_per_query"] for name, data in meta["datasets"].items()}
    signature = (meta["point_limit"], meta["rerank"], sizes, cases)
    answered = [r for r in rows if r["expected_note"]]
    if len(answered) != meta["overall"]["query_count"] or not answered:
        raise ValueError("Incomplete benchmark results")

    def metrics(group):
        return (
            mean(int(r["hit_at_1"]) for r in group),
            mean(int(r["hit_at_3"]) for r in group),
            mean(float(r["reciprocal_rank"]) for r in group),
            median(float(r["latency_ms"]) for r in group),
        )

    scores = {"overall": metrics(answered)}
    for name in sizes:
        scores[name] = metrics([r for r in answered if r["dataset"] == name])
    stamp = datetime.strptime(folder.name.removeprefix("vector_search_quality_"), "%Y%m%dT%H%M%S%fZ")
    key = (meta["embedding_model"], meta.get("test_stack", "Unknown"))
    return signature, key, (stamp, scores)


def write_report(run_dir: Path) -> Path:
    signature, current, results = load_run(run_dir)
    runs = {current: results}
    for folder in sorted(run_dir.parent.glob("vector_search_quality_*"), reverse=True):
        if folder.name >= run_dir.name or not folder.is_dir():
            continue
        try:
            previous, key, results = load_run(folder)
        except (OSError, ValueError, KeyError, TypeError, csv.Error) as error:
            print(f"Skipping {folder.name}: {error}")
            continue
        if previous == signature:
            runs.setdefault(key, results)

    limit, _, sizes, cases = signature
    count = sum(bool(target) for _, _, target in cases)
    sections = []
    for name in ["overall", *sizes]:
        title = name.replace("_", " ").capitalize()
        details = f"{count} queries"
        if name != "overall":
            n = sum(1 for dataset, _, target in cases if dataset == name and target)
            details = f"{n} queries · {sizes[name]} notes"
        entries = [(key, stamp, scores[name]) for key, (stamp, scores) in runs.items()]
        entries.sort(key=lambda entry: entry[2][2], reverse=True)
        slowest = max(0.001, max(values[3] for _, _, values in entries))
        rows = []
        for key, stamp, values in entries:
            model, stack = key
            badge = " · Current" if key == current else ""
            cells = []
            for i, value in enumerate(values):
                fraction = value / slowest if i == 3 else value
                label = f"{value:.1%}" if i < 2 else f"{value:.3f}" if i == 2 else f"{value:.2f} ms"
                cells.append(f'<td>{label}<div><i style="width:{fraction:.3%}"></i></div></td>')
            rows.append(f'<tr><th scope="row">{escape(model)}<small>{escape(stack)} stack'
                        f' · {stamp:%Y-%m-%d %H:%M UTC}{badge}</small></th>{"".join(cells)}</tr>')
        sections.append(f"""
        <section><h2>{escape(title)} <span>{details}</span></h2>
        <table><thead><tr><th>Embedding model</th><th>Hit@1 ↑</th><th>Hit@3 ↑</th>
        <th>MRR ↑</th><th>Median latency ↓</th></tr></thead>
        <tbody>{''.join(rows)}</tbody></table></section>""")

    report = run_dir / "report.html"
    report.write_text(f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>VeNote · Vector search quality</title>
<style>
body {{background:#f2f5f8;color:#182a40;font:15px system-ui;margin:32px auto;max-width:1120px;padding:0 16px}}
header {{color:#106b66;font-weight:700;letter-spacing:2px}}
h1 {{margin:8px 0;font-size:30px}} p,small,span {{color:#526579;line-height:1.55}}
section {{background:white;border:1px solid #dce4ec;border-radius:12px;padding:16px 22px;
          margin:18px 0;overflow:auto;break-inside:avoid}}
h2 {{margin:0 0 12px;font-size:19px}} span {{font-size:14px;font-weight:400;margin-left:10px}}
table {{width:100%;min-width:720px;border-collapse:collapse;table-layout:fixed}}
th,td {{text-align:left;padding:10px 12px 10px 0;font-variant-numeric:tabular-nums}}
th:first-child {{width:34%;overflow-wrap:anywhere}} thead {{font-size:13px;color:#526579}}
tbody tr {{border-top:1px solid #e6ecf1}} small {{display:block;font-weight:400}}
div,i {{display:block;border-radius:5px;height:8px;background:#e6ecf1;margin-top:5px}}
i {{background:#16847c}} td:last-child i {{background:#c66a29}}
@media print {{body {{margin:0;padding:0;print-color-adjust:exact}} table {{min-width:0}}}}
</style>
<header>VENOTE / VECTOR SEARCH</header>
<h1>Embedding model comparison</h1>
<p>{count} answerable queries · {len(cases)-count} unanswerable excluded ·
{len(sizes)} datasets · Point limit {limit} · Reranking off</p>
<p>Latest run per model and test stack with matching queries, targets, candidate counts and point limit.
Older runs may have an unknown stack. Compare speed on the same hardware.
Quality bars use a 0–1 scale. Latency bars scale to the slowest median in each table.</p>
{''.join(sections)}
</html>""", encoding="utf-8")
    return report
