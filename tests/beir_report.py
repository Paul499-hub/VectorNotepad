"""Save a combined offline report after each completed BEIR model run."""

import json
from html import escape
from pathlib import Path

from tests.msmarco_cache import write_cache


def save_report(path: Path, run: dict):
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"runs": []}
    data["runs"].append(run)
    write_cache(path, data, indent=2)

    metrics = ["NDCG@10", "Recall@5", "Hit@1", "Hit@3", "MRR"]
    rows = [(item, method, scores) for item in data["runs"]
            for method, scores in item["summary"].items()]
    rows.sort(key=lambda row: row[2]["NDCG@10"], reverse=True)
    best = {key: max(scores[key] for _, _, scores in rows) for key in metrics}
    config = run["chunk_config"]
    html = [f"""<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>VeNote · BEIR · {escape(run['dataset'])}</title>
<style>
body{{font:15px/1.5 system-ui;color:#163456;background:#f3f6fa;margin:4% auto;padding:0 2%;max-width:1180px}}
h1{{line-height:1.2;margin:.4em 0}}strong{{color:#08796f;letter-spacing:.1em}}
section{{overflow:auto;background:white;border:1px solid #dfe6ef;border-radius:12px;padding:12px}}
table{{width:100%;border-collapse:collapse;white-space:nowrap;font-variant-numeric:tabular-nums}}
th,td{{padding:10px;text-align:left;border-bottom:1px solid #e2e8ef}}
button{{border:0;background:none;color:inherit;font:inherit;cursor:pointer;padding:0}}
button:hover{{text-decoration:underline}}
small,p{{color:#52667c}}small{{display:block}}.best{{background:#e8f7f2;font-weight:700}}
.bar{{margin-top:5px;width:94px;height:6px;border-radius:5px;background:#e8edf3;overflow:hidden}}
.bar div{{height:100%;background:#14877b}}
</style>
<body><strong>VENOTE / BEIR</strong>
<h1>{escape(run['dataset'])} · Search quality</h1>
<p>{len(run['gold'])} queries · {run['notes']:,} notes · {len(data['runs'])} completed {escape(run['mode'].upper())} model runs<br>
Point limit {run['limit']} · BM25 limit 50 · Chunks {config['chunk_limit']} tokens ·
Overlap {config['chunk_overlap']} tokens · Reranker {escape(run['reranker'] or 'off')}</p>
<p>All metrics use all judged queries. MRR uses the first relevant note in the returned list.
Skipped {len(run['skipped_empty'])} empty documents and kept the original relevance labels.</p>
<section><table><thead><tr>"""]
    for column in ["Embedding model", "Method", *metrics]:
        html.append(f"<th><button>{column}</button></th>")
    html.append("</tr></thead><tbody>")
    for item, method, scores in rows:
        html.append(f"<tr><td>{escape(item['model'])}<small>{item['vector_size']} dimensions · "
                    f"{item['chunks']:,} chunks</small></td><td>{escape(method)}</td>")
        for key in metrics:
            value = scores[key]
            label = f"{value:.3f}" if key in ("NDCG@10", "MRR") else f"{value:.1%}"
            css = "best" if value == best[key] else ""
            html.append(f'<td data-value="{value}" class="{css}">{label}'
                        f'<div class="bar"><div style="width:{value:.3%}"></div></div></td>')
        html.append("</tr>")
    html.append("""</tbody></table></section>
<p>Click a heading to sort. Bars run from 0 to 1. Highlighted values share the highest score.</p>
<script>
const body = document.querySelector("tbody");
const buttons = [...document.querySelectorAll("th button")];
let active = 2, direction = -1;
buttons[2].parentElement.setAttribute("aria-sort","descending");
buttons.forEach((button, i) => button.onclick = () => {
    direction = active === i ? -direction : (i < 2 ? 1 : -1);
    buttons[active].parentElement.removeAttribute("aria-sort");
    active = i;
    button.parentElement.setAttribute("aria-sort", direction === 1 ? "ascending" : "descending");
    const rows = [...body.rows];
    rows.sort((a,b) => direction * (i < 2
        ? a.cells[i].textContent.localeCompare(b.cells[i].textContent)
        : a.cells[i].dataset.value - b.cells[i].dataset.value));
    body.append(...rows);
});
</script></body></html>""")
    report = path.with_suffix(".html")
    report.write_text("".join(html), encoding="utf-8")
    print(f"Open tests/log/{report.name}", flush=True)
