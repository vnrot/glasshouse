"""
Report generator.

Writes a single self-contained HTML file to disk on your machine. There is
no server, no upload, no telemetry. Open it in any browser locally.
"""

from __future__ import annotations
from datetime import datetime
from html import escape

CSS = """
body { font-family: -apple-system, Segoe UI, Roboto, sans-serif; max-width: 900px; margin: 2rem auto; padding: 0 1rem; color: #1a1a1a; background: #fafafa; }
h1 { border-bottom: 3px solid #2b6cb0; padding-bottom: .5rem; }
h2 { margin-top: 2.5rem; color: #2b6cb0; }
.card { background: white; border: 1px solid #ddd; border-radius: 8px; padding: 1rem 1.5rem; margin: 1rem 0; }
.tag { display: inline-block; padding: .15rem .6rem; border-radius: 999px; font-size: .8rem; font-weight: 600; }
.high { background: #fed7d7; color: #822727; }
.medium { background: #feebc8; color: #7b341e; }
.low { background: #fefcbf; color: #744210; }
.minimal { background: #c6f6d5; color: #22543d; }
.found { color: #822727; font-weight: 600; }
.notfound { color: #718096; }
.inconclusive { color: #a0752c; font-style: italic; }
table { width: 100%; border-collapse: collapse; }
td, th { text-align: left; padding: .4rem .6rem; border-bottom: 1px solid #eee; }
.footer { margin-top: 3rem; font-size: .85rem; color: #718096; }
code { background: #edf2f7; padding: .1rem .3rem; border-radius: 4px; }
"""


def _risk_class(label: str) -> str:
    return label.split(" ")[0].lower()


def build_report(
    output_path: str,
    username_results: list | None = None,
    exif_findings: list | None = None,
    linkability_findings: list | None = None,
    optout_requests: list | None = None,
) -> str:
    sections = []

    if username_results:
        rows = "".join(
            f"<tr><td>{escape(r.site)}</td>"
            f"<td>{'<span class=\"found\">present</span>' if r.found is True else '<span class=\"notfound\">not found</span>' if r.found is False else '<span class=\"inconclusive\">inconclusive</span>'}</td>"
            f"<td><code>{escape(r.url)}</code></td></tr>"
            for r in username_results
        )
        found_count = sum(1 for r in username_results if r.found is True)
        sections.append(f"""
        <h2>Username exposure</h2>
        <div class="card">
        <p>Found on <strong>{found_count}</strong> of {len(username_results)} checked platforms.</p>
        <table><tr><th>Platform</th><th>Status</th><th>URL checked</th></tr>{rows}</table>
        </div>""")

    if exif_findings:
        gps_photos = [f for f in exif_findings if f.has_gps]
        rows = "".join(
            f"<tr><td>{escape(f.path)}</td>"
            f"<td>{f'{f.latitude:.5f}, {f.longitude:.5f}' if f.has_gps else '-'}</td>"
            f"<td>{escape(f.camera_make or '-')}{' ' + escape(f.camera_model) if f.camera_model else ''}</td>"
            f"<td>{escape(f.datetime_original or '-')}</td></tr>"
            for f in exif_findings
        )
        sections.append(f"""
        <h2>Photo metadata</h2>
        <div class="card">
        <p><strong>{len(gps_photos)}</strong> of {len(exif_findings)} scanned photos contain embedded GPS coordinates.</p>
        <table><tr><th>File</th><th>GPS</th><th>Camera</th><th>Date taken</th></tr>{rows}</table>
        </div>""")

    if linkability_findings:
        rows = ""
        for f in linkability_findings:
            from .linkability import risk_label
            label = risk_label(f.score)
            cls = _risk_class(label)
            rows += (f"<tr><td>{escape(f.identity_a)}</td><td>{escape(f.identity_b)}</td>"
                     f"<td>{f.score:.2f}</td><td><span class='tag {cls}'>{escape(label)}</span></td>"
                     f"<td>{escape('; '.join(f.reasons))}</td></tr>")
        sections.append(f"""
        <h2>Identity linkability</h2>
        <div class="card">
        <p>Pairwise similarity between the identifiers you provided. High-scoring pairs are easy for
        an outside observer to connect to each other.</p>
        <table><tr><th>Identity A</th><th>Identity B</th><th>Score</th><th>Risk</th><th>Why</th></tr>{rows}</table>
        </div>""")

    if optout_requests:
        items = "".join(
            f"<li><strong>{escape(r.broker)}</strong> — "
            f"<a href='{escape(r.optout_url)}' target='_blank'>submit removal request</a>"
            f"<details><summary>view generated letter text</summary><pre>{escape(r.letter)}</pre></details></li>"
            for r in optout_requests
        )
        sections.append(f"""
        <h2>Data broker opt-out requests</h2>
        <div class="card">
        <p>Generated letters below. Nothing has been sent yet -- submit each one yourself via the linked form
        (or copy the letter text into it).</p>
        <ul>{items}</ul>
        </div>""")

    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Personal OSINT Self-Audit Report</title>
<style>{CSS}</style></head>
<body>
<h1>Personal Digital Footprint Report</h1>
<p>Generated locally on {datetime.now().strftime('%Y-%m-%d %H:%M')}. This file lives only on your
machine -- nothing in it was sent anywhere except the individual lookups you ran.</p>
{''.join(sections) if sections else '<p>No data collected in this run.</p>'}
<div class="footer">
Generated by <strong>osint-self-audit</strong> (MIT licensed, no account, no telemetry).
Delete this file when you're done with it if it contains sensitive information you don't want to keep on disk.
</div>
</body></html>"""

    with open(output_path, "w") as f:
        f.write(html)
    return output_path
