#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
llm_enricher.py — Tùy chọn: thêm AI explanation cho từng finding
Yêu cầu: ANTHROPIC_API_KEY trong environment
Nếu không có key → trả về description mặc định, không crash
"""

import os
from output_parser import VulnFinding


def is_available() -> bool:
    """Check if Anthropic API is configured."""
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def enrich_finding(finding: VulnFinding, code_snippet: str = "") -> dict:
    """
    Gọi Claude API để tạo explanation chi tiết cho một finding.
    Returns dict with keys: cause, attack, fix (all strings).
    Falls back to empty dict if API unavailable.
    """
    if not is_available():
        return {}

    try:
        import anthropic
        client = anthropic.Anthropic()

        prompt = (
            f"Phân tích lỗ hổng smart contract sau bằng tiếng Việt, ngắn gọn (3-4 câu):\n\n"
            f"Loại lỗi: {finding.vuln_type} (SWC: {finding.swc_id})\n"
            f"Hàm bị ảnh hưởng: {finding.function_name} tại {finding.location}\n"
            f"Code coverage: {finding.code_coverage}%, Branch coverage: {finding.branch_coverage}%\n"
            f"{f'Code: {code_snippet}' if code_snippet else ''}\n\n"
            f"Trả lời theo format chính xác (mỗi mục 1-2 câu):\n"
            f"NGUYÊN NHÂN: [giải thích]\n"
            f"KỊCH BẢN TẤN CÔNG: [mô tả]\n"
            f"FIX ĐỀ XUẤT: [gợi ý cụ thể]"
        )

        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=400,
            messages=[{"role": "user", "content": prompt}]
        )

        text = response.content[0].text
        result = {}
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("NGUYÊN NHÂN:"):
                result["cause"] = line.split(":", 1)[1].strip()
            elif line.startswith("KỊCH BẢN TẤN CÔNG:"):
                result["attack"] = line.split(":", 1)[1].strip()
            elif line.startswith("FIX ĐỀ XUẤT:"):
                result["fix"] = line.split(":", 1)[1].strip()

        return result

    except Exception as e:
        print(f"⚠ LLM enrichment failed for {finding.vuln_type}: {e}")
        return {}


def enrich_all(findings: list, code_snippets: dict = None) -> dict:
    """
    Enrich all findings. Returns {index: {cause, attack, fix}}.
    code_snippets: optional dict mapping vuln_type -> code string.
    """
    if not is_available():
        print("⚠ ANTHROPIC_API_KEY not set — skipping LLM enrichment")
        return {}

    if code_snippets is None:
        code_snippets = {}

    enrichments = {}
    for i, finding in enumerate(findings):
        print(f"  🤖 Enriching [{i+1}/{len(findings)}]: {finding.vuln_type}...")
        snippet = code_snippets.get(finding.vuln_type, "")
        result = enrich_finding(finding, snippet)
        if result:
            enrichments[i] = result

    return enrichments


# Self-test
if __name__ == "__main__":
    print(f"API available: {is_available()}")
    if is_available():
        test = VulnFinding(
            vuln_type="Reentrancy", severity="Critical",
            function_name="demo/reentrancy.sol", location="line 12",
            line_number=12, code_coverage=85.71, branch_coverage=66.67,
            time_found="0:00:15", timestamp="2026-01-01 00:00:00",
            description="Test", swc_id="SWC-107"
        )
        result = enrich_finding(test)
        print(f"Result: {result}")
    else:
        print("Set ANTHROPIC_API_KEY to test LLM enrichment")
