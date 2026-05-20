#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
output_parser.py — Parse VULSEYE output files (res.txt, distance.txt)
Format: dựa trên source code thực tế từ detectors/__init__.py và distance_cmp.py
"""

import re
import ast
from pathlib import Path
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


# ─── Data Model ───────────────────────────────────────────────

@dataclass
class VulnFinding:
    vuln_type: str           # "Reentrancy", "Suicidal", etc.
    severity: str            # "Critical", "High", "Medium", "Low"
    function_name: str       # file path of contract
    location: str            # "line:12" etc.
    line_number: int         # 12
    code_coverage: float     # 85.71
    branch_coverage: float   # 66.67
    time_found: str          # "0:00:15.666667"
    timestamp: str           # "2026-05-21 00:30:28.123456"
    description: str = ""
    swc_id: str = ""


@dataclass
class ReportData:
    contract_path: str
    scan_time: str
    duration: str
    total_generations: int
    findings: list           # list[VulnFinding]
    code_distances: list     # list[float] per generation
    state_distances: list    # list[float/int] per generation


# ─── Severity & Description Maps ─────────────────────────────

SEVERITY_MAP = {
    "Reentrancy":                      "Critical",
    "Suicidal":                        "Critical",
    "Arbitrary-Send-Ether":            "High",
    "Arbitrary memory access":         "High",
    "Controlled-Delegatecall":         "High",
    "Dangerous-Delegatecall":          "High",
    "Timestamp-Dependency / BlockNumber-Dependency": "Medium",
    "Block Dependency":                "Medium",
    "Integer overflow / underflow":    "Medium",
    "Assertion failure":               "Medium",
    "Transaction order dependency":    "Medium",
    "Unchecked return value":          "Medium",
    "Lock Ether":                      "Low",
}

SWC_MAP = {
    "Reentrancy":                      "SWC-107",
    "Suicidal":                        "SWC-106",
    "Arbitrary-Send-Ether":            "SWC-105",
    "Arbitrary memory access":         "SWC-124",
    "Controlled-Delegatecall":         "SWC-112",
    "Dangerous-Delegatecall":          "SWC-112",
    "Timestamp-Dependency / BlockNumber-Dependency": "SWC-116",
    "Block Dependency":                "SWC-116",
    "Integer overflow / underflow":    "SWC-101",
    "Assertion failure":               "SWC-110",
    "Transaction order dependency":    "SWC-114",
    "Unchecked return value":          "SWC-104",
    "Lock Ether":                      "SWC-132",
}

VULN_DESCRIPTIONS = {
    "Reentrancy": (
        "Hàm thực hiện external call trước khi cập nhật state, cho phép "
        "kẻ tấn công gọi lại hàm nhiều lần trong cùng một transaction để rút cạn quỹ."
    ),
    "Suicidal": (
        "Hàm selfdestruct() có thể được gọi bởi bất kỳ ai, "
        "cho phép phá hủy contract và chuyển toàn bộ ETH đến địa chỉ tùy ý."
    ),
    "Arbitrary-Send-Ether": (
        "Contract gửi ETH ra ngoài mà không kiểm soát đúng người nhận, "
        "có thể bị khai thác để rút ETH không hợp lệ."
    ),
    "Arbitrary memory access": (
        "Contract cho phép truy cập bộ nhớ tùy ý, "
        "kẻ tấn công có thể đọc/ghi dữ liệu nhạy cảm."
    ),
    "Controlled-Delegatecall": (
        "delegatecall() sử dụng tham số không được kiểm soát, "
        "cho phép thực thi code tùy ý trong context của contract."
    ),
    "Dangerous-Delegatecall": (
        "delegatecall() sử dụng msg.data hoặc tham số không được kiểm soát, "
        "cho phép thực thi code tùy ý trong context của contract."
    ),
    "Timestamp-Dependency / BlockNumber-Dependency": (
        "Logic contract phụ thuộc vào block.timestamp hoặc block.number, "
        "dễ bị miner thao túng để ảnh hưởng đến kết quả."
    ),
    "Block Dependency": (
        "Logic contract phụ thuộc vào block.timestamp hoặc block.number, "
        "dễ bị miner thao túng để ảnh hưởng đến kết quả."
    ),
    "Integer overflow / underflow": (
        "Phép tính số học vượt quá giới hạn kiểu dữ liệu, "
        "có thể dẫn đến sai lệch số dư hoặc logic."
    ),
    "Assertion failure": (
        "Assertion trong contract bị vi phạm, "
        "cho thấy logic không nhất quán hoặc có lỗ hổng tiềm ẩn."
    ),
    "Transaction order dependency": (
        "Kết quả phụ thuộc vào thứ tự transaction, "
        "dễ bị front-running attack."
    ),
    "Unchecked return value": (
        "Giá trị trả về của external call không được kiểm tra, "
        "có thể bỏ qua lỗi và tiếp tục thực thi sai."
    ),
    "Lock Ether": (
        "Contract nhận ETH nhưng không có hàm rút ETH, "
        "khiến ETH bị khóa vĩnh viễn trong contract."
    ),
}

FIX_SUGGESTIONS = {
    "Reentrancy": "Áp dụng Checks-Effects-Interactions pattern: cập nhật state TRƯỚC khi gọi external call. Hoặc dùng OpenZeppelin ReentrancyGuard.",
    "Suicidal": "Thêm access control (onlyOwner modifier) cho hàm có selfdestruct(). Cân nhắc loại bỏ hoàn toàn.",
    "Arbitrary-Send-Ether": "Kiểm tra chặt chẽ điều kiện và địa chỉ nhận trước khi transfer ETH.",
    "Arbitrary memory access": "Validate tất cả memory offset trước khi truy cập. Dùng SafeMath cho tính toán index.",
    "Controlled-Delegatecall": "Whitelist địa chỉ target. Không dùng msg.data trực tiếp làm argument.",
    "Dangerous-Delegatecall": "Whitelist địa chỉ target. Không dùng msg.data trực tiếp làm argument.",
    "Timestamp-Dependency / BlockNumber-Dependency": "Dùng Chainlink VRF cho randomness. Tránh dùng block.timestamp làm điều kiện quan trọng.",
    "Block Dependency": "Dùng Chainlink VRF cho randomness. Tránh dùng block.timestamp làm điều kiện quan trọng.",
    "Integer overflow / underflow": "Dùng SafeMath library hoặc Solidity ≥0.8.0 với built-in overflow checks.",
    "Assertion failure": "Review logic điều kiện assertion. Đảm bảo pre-conditions luôn thỏa mãn.",
    "Transaction order dependency": "Dùng commit-reveal scheme hoặc mutex pattern để ngăn front-running.",
    "Unchecked return value": "Kiểm tra return value của mọi external call. Dùng require() thay vì bỏ qua.",
    "Lock Ether": "Thêm hàm withdraw() với access control để có thể rút ETH khẩn cấp.",
}


# ─── Parser Functions ─────────────────────────────────────────

def parse_res(path: str) -> list:
    """Parse res.txt → list of VulnFinding. Format thực tế từ detectors/__init__.py"""
    findings = []
    try:
        content = Path(path).read_text(encoding='utf-8', errors='replace')
    except FileNotFoundError:
        print(f"⚠ File not found: {path}")
        return []

    if not content.strip():
        return []

    lines = content.strip().splitlines()

    # Pattern: timestamp + vuln_name + line + file
    # Example: "2026-05-21 00:30:28.123456      Reentrancy has been detected in line:12 of demo/reentrancy.sol"
    finding_pattern = re.compile(
        r'^(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\.\d+)\s+'
        r'(.+?)\s+has been detected in line:(\S+)\s+of\s+(.+)$'
    )
    coverage_pattern = re.compile(
        r'code coverage:([\d.]+)%\s+branch coverage:\s*([\d.]+)%'
    )
    time_pattern = re.compile(
        r'detecting takes:\s*(.+)$'
    )

    i = 0
    while i < len(lines):
        line = lines[i].strip()

        # Skip separator lines and start fuzzing lines
        if not line or '===' in line or 'start fuzzing' in line:
            i += 1
            continue

        match = finding_pattern.match(line)
        if match:
            timestamp = match.group(1)
            vuln_type = match.group(2).strip()
            line_num_str = match.group(3)
            contract_file = match.group(4).strip()

            try:
                line_number = int(line_num_str)
            except ValueError:
                line_number = 0

            code_cov, branch_cov = 0.0, 0.0
            time_found = "unknown"

            # Parse coverage line (next line)
            if i + 1 < len(lines):
                cov_match = coverage_pattern.search(lines[i + 1])
                if cov_match:
                    code_cov = float(cov_match.group(1))
                    branch_cov = float(cov_match.group(2))

            # Parse time line (line after coverage)
            if i + 2 < len(lines):
                time_match = time_pattern.search(lines[i + 2])
                if time_match:
                    time_found = time_match.group(1).strip()

            severity = SEVERITY_MAP.get(vuln_type, "Medium")
            description = VULN_DESCRIPTIONS.get(vuln_type, "Lỗ hổng bảo mật được phát hiện qua fuzzing.")
            swc_id = SWC_MAP.get(vuln_type, "Unknown")

            findings.append(VulnFinding(
                vuln_type=vuln_type,
                severity=severity,
                function_name=contract_file,
                location=f"line {line_number}",
                line_number=line_number,
                code_coverage=code_cov,
                branch_coverage=branch_cov,
                time_found=time_found,
                timestamp=timestamp,
                description=description,
                swc_id=swc_id,
            ))
            i += 3  # Skip the 3-line block
        else:
            i += 1

    return findings


def parse_distances(path: str) -> tuple:
    """Parse distance.txt → (code_distances, state_distances) as lists."""
    code_dist = []
    state_dist = []
    try:
        content = Path(path).read_text(encoding='utf-8', errors='replace')
    except FileNotFoundError:
        print(f"⚠ File not found: {path}")
        return code_dist, state_dist

    if not content.strip():
        return code_dist, state_dist

    lines = content.strip().splitlines()
    for i, line in enumerate(lines):
        if line.strip().startswith('code distance:') and i + 1 < len(lines):
            try:
                code_dist = ast.literal_eval(lines[i + 1].strip())
            except (ValueError, SyntaxError) as e:
                print(f"⚠ Failed to parse code distance: {e}")
        elif line.strip().startswith('state distance:') and i + 1 < len(lines):
            try:
                state_dist = ast.literal_eval(lines[i + 1].strip())
            except (ValueError, SyntaxError) as e:
                print(f"⚠ Failed to parse state distance: {e}")

    return code_dist, state_dist


def _extract_scan_metadata(path: str) -> tuple:
    """Extract contract path and start time from res.txt header."""
    contract_path = "unknown"
    scan_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        content = Path(path).read_text(encoding='utf-8', errors='replace')
    except FileNotFoundError:
        return contract_path, scan_time

    # Pattern: "timestamp      start fuzzing contract:demo/reentrancy.sol"
    start_pattern = re.compile(
        r'^(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\.\d+)\s+start fuzzing contract:(.+)$'
    )
    for line in content.splitlines():
        match = start_pattern.match(line.strip())
        if match:
            scan_time = match.group(1).split('.')[0]  # Remove microseconds
            contract_path = match.group(2).strip()
            break

    return contract_path, scan_time


def parse_all(output_dir: str, contract_path: str = "") -> ReportData:
    """Entry point: parse all VULSEYE output files from a directory."""
    d = Path(output_dir)
    res_path = str(d / "res.txt")
    dist_path = str(d / "distance.txt")

    findings = parse_res(res_path)
    code_dist, state_dist = parse_distances(dist_path)

    auto_contract, scan_time = _extract_scan_metadata(res_path)
    if not contract_path:
        contract_path = auto_contract

    # Compute duration from last finding
    duration = "N/A"
    if findings:
        duration = findings[-1].time_found

    total_gen = max(len(code_dist), len(state_dist), 0)

    return ReportData(
        contract_path=contract_path,
        scan_time=scan_time,
        duration=duration,
        total_generations=total_gen,
        findings=findings,
        code_distances=code_dist,
        state_distances=state_dist,
    )


# ─── Self-test ────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    test_dir = sys.argv[1] if len(sys.argv) > 1 else "."
    data = parse_all(test_dir)
    print(f"Contract: {data.contract_path}")
    print(f"Scan time: {data.scan_time}")
    print(f"Duration: {data.duration}")
    print(f"Findings: {len(data.findings)}")
    for f in data.findings:
        print(f"  [{f.severity}] {f.vuln_type} — {f.location} ({f.swc_id})")
        print(f"    Coverage: code={f.code_coverage}% branch={f.branch_coverage}%")
        print(f"    Time: {f.time_found}")
    print(f"Code distance generations: {len(data.code_distances)}")
    print(f"State distance generations: {len(data.state_distances)}")
    print("✓ Parser OK")
