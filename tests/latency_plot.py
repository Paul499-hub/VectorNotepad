"""Draw search and reranker benchmarks as standalone SVGs."""

import csv
import json
from html import escape
from math import floor, log10
from pathlib import Path


def write_latency_plot(run_dir: Path) -> Path:
    metadata = json.loads((run_dir / "metadata.json").read_text(encoding="utf-8"))
    with (run_dir / "results.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    models = metadata.get("reranker_models")
    if models:
        title = "Reranker latency by candidate count"
        subtitle = (f'{metadata["device"]} · Median of {metadata["repeats"]} calls per size'
                    ' · Includes tokenization and scoring · Excludes model loading')
        colors = ("#087e79", "#bf571e", "#3456ab", "#8c489f", "#976900", "#495463")
        series = [(name, name, colors[i % len(colors)]) for i, name in enumerate(models)]
    else:
        title = "Search latency by notebook size"
        subtitle = (f'Embedding model: {metadata["embedding_model"]}'
                    f' · Reranker: {metadata["reranker_model"]} · Point limit: {metadata["point_limit"]}')
        series = [
            ("rerank_off_median_ms", "Reranking off", "#087e79"),
            ("rerank_on_median_ms", "Reranking on", "#bf571e"),
        ]
    peak = max(float(row[key]) for row in rows for key, _, _ in series)
    # Round up to a readable tick interval, leaving room for the highest label.
    target = max(peak, 1) / 5
    unit = 10 ** floor(log10(target))
    tick = next(n * unit for n in (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10) if n * unit >= target)

    left = 110 if models else 88
    bottom, height = 526, 360
    group_width = 64 * len(series) + 16
    right = left + len(rows) * group_width
    legend_widths = [max(170, 10 * len(label) + 42) for _, label, _ in series]
    width = max(1080, right + 26, sum(legend_widths) + 280)
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="632" '
        f'viewBox="0 0 {width} 632" style="max-width:100%;height:auto" '
        'font-family="Arial, sans-serif" font-size="16" fill="#192f45">',
        f'<title>{title}</title>',
        '<rect width="100%" height="100%" fill="white"/>',
        f'<text x="30" y="42" font-size="28" font-weight="bold">{title}</text>',
        f'<text x="30" y="76">{escape(subtitle)}</text>',
        '<text x="30" y="122" font-weight="bold">Median latency (ms)</text>',
    ]
    x = width - sum(legend_widths)
    for space, (_, label, color) in zip(legend_widths, series):
        svg.append(f'<rect x="{x}" y="108" width="16" height="16" fill="{color}"/>')
        svg.append(f'<text x="{x + 24}" y="122">{escape(label)}</text>')
        x += space

    for i in range(6):
        y = bottom - i * height / 5
        svg.append(f'<path d="M{left} {y} H{right}" stroke="#d6e0e8"/>')
        svg.append(f'<text x="{left - 12}" y="{y + 5}" text-anchor="end">{i * tick:g}</text>')

    svg.append('<g text-anchor="middle">')
    for index, row in enumerate(rows):
        center = left + group_width * (index + 0.5)
        for i, (key, _, color) in enumerate(series):
            value = float(row[key])
            bar_height = value / (5 * tick) * height
            x = center + (i - (len(series) - 1) / 2) * 64
            y = bottom - bar_height
            svg.append(f'<rect x="{x - 24}" y="{y:.2f}" width="48" height="{bar_height:.2f}" fill="{color}"/>')
            svg.append(f'<text x="{x}" y="{y - 9:.2f}" font-size="15" font-weight="bold">{value:.1f}</text>')
        count = row["candidates"] if models else row["notes"]
        svg.append(f'<text x="{center}" y="554" font-weight="bold">{int(count)}</text>')
        if not models:
            svg.append(f'<text x="{center}" y="578" fill="#526579">{int(row["total_chunks"])}</text>')
    svg.append('</g>')
    axis = "Candidates" if models else "Notes"
    svg.append(f'<text x="{left - 12}" y="554" text-anchor="end" font-weight="bold">{axis}</text>')
    if not models:
        svg.append('<text x="76" y="578" text-anchor="end" fill="#526579">Chunks</text>')
    svg.append('</svg>')
    plot = run_dir / "latency.svg"
    plot.write_text("\n".join(svg), encoding="utf-8")
    return plot
