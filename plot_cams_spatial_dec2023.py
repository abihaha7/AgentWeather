
import csv
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "processed"

HOURLY_FILE = DATA / "cams_aurn_grid_neighbourhood_dec2023_hourly.csv"
SUMMARY_FILE = DATA / "cams_aurn_grid_neighbourhood_dec2023_summary.csv"
OUTPUT_FILE = DATA / "cams_spatial_diagnostic_dec2023.html"

def read_csv(path):
    with path.open("r", newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))

hourly = read_csv(HOURLY_FILE)
summary = read_csv(SUMMARY_FILE)

if not hourly or not summary:
    raise ValueError("One or more input CSV files are empty.")

grid_columns = [
    column for column in hourly[0]
    if column.startswith("lat_")
]

dates = ["2023-12-22", "2023-12-26"]

def make_chart(title, subtitle, series, y_label):
    width, height = 1050, 440
    left, right, top, bottom = 85, 35, 65, 75
    plot_width = width - left - right
    plot_height = height - top - bottom

    all_values = [
        value
        for item in series
        for value in item["values"]
        if value is not None
    ]

    low = min(0, min(all_values))
    high = max(all_values) * 1.12
    if high == low:
        high = low + 1

    def x(i, count):
        return left + (i / max(count - 1, 1)) * plot_width

    def y(value):
        return top + (high - value) / (high - low) * plot_height

    parts = [
        f'<section class="chart"><h2>{html.escape(title)}</h2>',
        f'<p>{html.escape(subtitle)}</p>',
        f'<svg viewBox="0 0 {width} {height}" role="img">'
    ]

    for tick in range(6):
        value = low + (high - low) * tick / 5
        yy = y(value)
        parts.append(
            f'<line x1="{left}" y1="{yy:.1f}" '
            f'x2="{width-right}" y2="{yy:.1f}" class="grid"/>'
        )
        parts.append(
            f'<text x="{left-12}" y="{yy+5:.1f}" '
            f'text-anchor="end">{value:.1f}</text>'
        )

    count = max(len(item["values"]) for item in series)

    for hour in range(0, count, 3):
        xx = x(hour, count)
        parts.append(
            f'<text x="{xx:.1f}" y="{height-35}" '
            f'text-anchor="middle">{hour:02d}:00</text>'
        )

    for item in series:
        coords = [
            f'{x(i, len(item["values"])):.1f},{y(value):.1f}'
            for i, value in enumerate(item["values"])
            if value is not None
        ]

        parts.append(
            f'<polyline points="{" ".join(coords)}" '
            f'fill="none" stroke="{item["color"]}" '
            f'stroke-width="3" stroke-linejoin="round"/>'
        )

    parts.append(
        f'<text x="20" y="{top + plot_height/2:.1f}" '
        f'transform="rotate(-90 20 {top + plot_height/2:.1f})" '
        f'text-anchor="middle">{html.escape(y_label)}</text>'
    )

    parts.append('</svg><div class="legend">')

    for item in series:
        parts.append(
            f'<span><i style="background:{item["color"]}"></i>'
            f'{html.escape(item["name"])}</span>'
        )

    parts.append('</div></section>')
    return "\n".join(parts)


def make_bar_chart(title, metric, description):
    selected = sorted(
        summary,
        key=lambda row: (
            row["date"],
            int(row["lat_index"]),
            int(row["lon_index"])
        )
    )

    values = [
        float(row[metric])
        for row in selected
    ]

    maximum = max(values) * 1.15
    width, height = 1050, 440
    left, right, top, bottom = 85, 35, 65, 65
    plot_width = width - left - right
    bar_width = plot_width / len(selected) * 0.65
    parts = [
        f'<section class="chart"><h2>{html.escape(title)}</h2>',
        f'<p>{html.escape(description)}</p>',
        f'<svg viewBox="0 0 {width} {height}">'
    ]

    for tick in range(6):
        value = maximum * tick / 5
        yy = height - bottom - (value / maximum) * (height-top-bottom)
        parts.append(
            f'<line x1="{left}" y1="{yy:.1f}" '
            f'x2="{width-right}" y2="{yy:.1f}" class="grid"/>'
        )
        parts.append(
            f'<text x="{left-12}" y="{yy+5:.1f}" '
            f'text-anchor="end">{value:.2f}</text>'
        )

    for i, row in enumerate(selected):
        value = float(row[metric])
        x = left + i * plot_width / len(selected) + (
            plot_width / len(selected) - bar_width
        ) / 2
        bar_height = value / maximum * (height-top-bottom)
        y = height - bottom - bar_height

        color = "#d97757" if row["date"] == dates[0] else "#648fcb"

        parts.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" '
            f'width="{bar_width:.1f}" height="{bar_height:.1f}" '
            f'fill="{color}" rx="4">'
            f'<title>{row["date"]}, cell {row["lat_index"]},'
            f'{row["lon_index"]}: {value:.3f}</title></rect>'
        )

        parts.append(
            f'<text x="{x + bar_width/2:.1f}" y="{height-bottom+20}" '
            f'text-anchor="middle">'
            f'{row["lat_index"]},{row["lon_index"]}</text>'
        )

    parts.append('</svg>')
    parts.append(
        '<div class="legend">'
        '<span><i style="background:#d97757"></i>December 22</span>'
        '<span><i style="background:#648fcb"></i>December 26</span>'
        '</div></section>'
    )
    return "\n".join(parts)


charts = []

for date in dates:
    rows = [
        row for row in hourly
        if row["timestamp"].startswith(date)
    ]

    if len(rows) != 24:
        raise ValueError(
            f"{date}: expected 24 records, found {len(rows)}"
        )

    series = [
        {
            "name": "AURN Bloomsbury",
            "color": "#222222",
            "values": [float(row["aurn_no2"]) for row in rows]
        },
        {
            "name": "Original CAMS cell (215,248)",
            "color": "#d97757",
            "values": [
                float(row["lat_215_lon_248"]) for row in rows
            ]
        }
    ]

    charts.append(
        make_chart(
            f"Hourly NO₂ comparison — {date}",
            "CAMS grid cell 215,248 versus AURN Bloomsbury.",
            series,
            "NO₂ (µg/m³)"
        )
    )

charts.append(
    make_bar_chart(
        "RMSE across the nine CAMS grid cells",
        "rmse",
        "Lower values indicate smaller hourly disagreement with AURN."
    )
)

charts.append(
    make_bar_chart(
        "Correlation across the nine CAMS grid cells",
        "correlation",
        "Higher values indicate stronger linear association, not necessarily agreement."
    )
)

page = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CAMS–AURN Spatial Diagnostic | December 2023</title>
<style>
body {
    margin: 0;
    padding: 32px;
    background: #f3f5f8;
    color: #202938;
    font-family: Arial, sans-serif;
}
main { max-width: 1150px; margin: auto; }
header { margin-bottom: 30px; }
h1 { margin-bottom: 8px; }
.chart {
    background: white;
    padding: 24px;
    margin: 22px 0;
    border-radius: 12px;
    box-shadow: 0 3px 15px #0000000c;
}
.chart svg { width: 100%; height: auto; }
.chart svg text { font-size: 12px; fill: #586273; }
.grid { stroke: #e5e9ef; stroke-width: 1; }
.legend { display: flex; flex-wrap: wrap; gap: 22px; }
.legend span { display: flex; align-items: center; gap: 8px; }
.legend i { width: 13px; height: 13px; display: inline-block; }
footer { color: #687386; margin: 30px 0; }
</style>
</head>
<body>
<main>
<header>
<h1>CAMS–AURN Spatial Validation</h1>
<p>December 22 and 26, 2023 | London Bloomsbury</p>
<p>Hourly NO₂ comparison and nine-cell spatial sensitivity analysis.</p>
</header>
""" + "\n".join(charts) + """
<footer>
Source: Existing CAMS–AURN diagnostic CSV files.
Concentrations in µg/m³. This comparison does not establish
whether differences arise from model error or station-grid
representativeness.
</footer>
</main>
</body>
</html>
"""

OUTPUT_FILE.write_text(page, encoding="utf-8")
print("REPORT CREATED:", OUTPUT_FILE)
print("HOURLY ROWS:", len(hourly))
print("SUMMARY ROWS:", len(summary))
print("CHARTS:", len(charts))
