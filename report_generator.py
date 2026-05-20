#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
report_generator.py — Render VULSEYE HTML report from parsed output data.
Produces a single self-contained HTML file that works offline.
"""

import argparse
import json
import os
import requests
from pathlib import Path
from collections import Counter
from jinja2 import Environment, FileSystemLoader

from output_parser import parse_all, FIX_SUGGESTIONS, SEVERITY_MAP
from llm_enricher import enrich_all, is_available as llm_available

CHARTJS_CDN = "https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"
SCRIPT_DIR = Path(__file__).parent
CACHE_DIR = SCRIPT_DIR / ".report_cache"


def load_inline_js(url: str) -> str:
    """Download Chart.js once, cache for offline use."""
    CACHE_DIR.mkdir(exist_ok=True)
    cache_file = CACHE_DIR / "chart.umd.min.js"

    if cache_file.exists():
        return cache_file.read_text(encoding="utf-8")

    try:
        print("📥 Downloading Chart.js for offline embedding...")
        src = requests.get(url, timeout=20).text
        cache_file.write_text(src, encoding="utf-8")
        print(f"✓ Cached to {cache_file}")
        return src
    except Exception as e:
        print(f"⚠ Could not download Chart.js: {e}")
        return "/* Chart.js unavailable — charts will not render */"


def generate_report(output_dir: str, contract_path: str, out_path: str, use_llm: bool = False):
    """Main entry: parse data → render template → write HTML."""
    data = parse_all(output_dir, contract_path)

    # Prepare chart data (generation labels + distance values)
    n_gens = max(len(data.code_distances), len(data.state_distances))
    labels = list(range(1, n_gens + 1))
    chart_data = {
        "labels": labels,
        "code": data.code_distances,
        "state": [float(v) for v in data.state_distances],
    }

    # Severity counts
    sev_counts = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
    for f in data.findings:
        sev_counts[f.severity] = sev_counts.get(f.severity, 0) + 1

    # Vulnerability type counts and CSS class mapping
    vuln_type_counts = Counter(f.vuln_type for f in data.findings)
    max_vuln_count = max(vuln_type_counts.values()) if vuln_type_counts else 1

    severity_class = {}
    for vtype in vuln_type_counts:
        sev = SEVERITY_MAP.get(vtype, "Medium").lower()
        severity_class[vtype] = sev

    # LLM enrichment (optional)
    llm_enrichments = {}
    if use_llm:
        if llm_available():
            print("🤖 Running LLM enrichment...")
            llm_enrichments = enrich_all(data.findings)
            print(f"✓ Enriched {len(llm_enrichments)}/{len(data.findings)} findings")
        else:
            print("⚠ --use-llm specified but ANTHROPIC_API_KEY not set, skipping")

    # Load template
    templates_dir = SCRIPT_DIR / "templates"
    env = Environment(loader=FileSystemLoader(str(templates_dir)))
    tmpl = env.get_template("report.html.j2")

    # Render
    html = tmpl.render(
        data=data,
        fix_suggestions=FIX_SUGGESTIONS,
        chart_data=json.dumps(chart_data),
        sev_counts=sev_counts,
        sev_counts_json=json.dumps(sev_counts),
        vuln_type_counts=dict(vuln_type_counts),
        max_vuln_count=max_vuln_count,
        severity_class=severity_class,
        chartjs_src=load_inline_js(CHARTJS_CDN),
        llm_enrichments=llm_enrichments,
    )

    Path(out_path).write_text(html, encoding="utf-8")
    size_kb = Path(out_path).stat().st_size / 1024
    print(f"✓ Report saved: {out_path} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="VULSEYE HTML Report Generator")
    ap.add_argument("--output-dir", default=".", help="Directory containing res.txt and distance.txt")
    ap.add_argument("--contract", default="", help="Contract file path (optional, auto-detected from res.txt)")
    ap.add_argument("--out", default="report.html", help="Output HTML file path")
    ap.add_argument("--use-llm", action="store_true", default=False, help="Enable AI explanation (requires ANTHROPIC_API_KEY)")
    args = ap.parse_args()

    generate_report(args.output_dir, args.contract, args.out, use_llm=args.use_llm)
