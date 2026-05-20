---
name: vulseye-html-report
description: |
  Skill chuyên biệt để cải tiến output report của VULSEYE — công cụ fuzzing phát hiện lỗ hổng smart contract.
  Trigger skill này BẤT CỨ KHI NÀO người dùng nhắc đến: viết parser, tạo report HTML, cải thiện output,
  đọc res.txt / CodeDistance.json / StateDistance.json, tạo report_generator.py, viết Jinja2 template,
  hoặc bất kỳ thao tác nào liên quan đến output của VULSEYE. Skill bao gồm toàn bộ quy trình:
  đọc output gốc → parse → render HTML report đẹp có chart, findings table, severity badges.
  Luôn dùng skill này khi làm việc trong repo Vulseye hoặc thư mục chứa res.txt / CodeDistance.json.
---

# VULSEYE HTML Report Improvement Skill

## Mục tiêu

Biến 3 file output thô của VULSEYE thành một file `report.html` tự đủ (self-contained), đẹp,
có thể mở trên browser mà không cần internet, phục vụ demo đồ án.

```
res.txt + CodeDistance.json + StateDistance.json
              ↓  (output_parser.py)
         [VulnFinding dataclass]
              ↓  (report_generator.py + templates/report.html.j2)
           report.html  ← sản phẩm cuối
```

---

## Cấu trúc repo VULSEYE gốc cần biết

```
Vulseye/
├── main.sh                     ← entry point, chạy: ./main.sh <contract.sol>
├── demo/
│   ├── reentrancy.sol          ← contract mẫu có lỗi
│   └── suicidal.sol
├── tools/                      ← fuzzer engine (KHÔNG sửa)
├── utils/                      ← custom slither/solcx/crytic (KHÔNG sửa)
└── output/                     ← hoặc cùng thư mục tools/
    ├── res.txt                 ← output gốc: text thô danh sách lỗi
    ├── CodeDistance.json       ← khoảng cách mã theo generation
    └── StateDistance.json      ← khoảng cách trạng thái theo generation
```

## File bạn sẽ tạo mới (đặt ở root repo)

```
Vulseye/
├── output_parser.py            ← [TẠO MỚI] parse res.txt + JSON files
├── report_generator.py         ← [TẠO MỚI] render HTML từ parsed data
├── templates/
│   └── report.html.j2         ← [TẠO MỚI] Jinja2 HTML template
├── demo.sh                    ← [TẠO MỚI] one-command demo script
└── requirements_report.txt    ← [TẠO MỚI] pip deps mới thêm
```

---

## Format của các file output VULSEYE

### res.txt — format mẫu
```
[Reentrancy] withdraw() at line 18-19
  Transaction sequence: setState(35,1) -> deposit(1000) -> withdraw(500)
  SWC: SWC-107
  Time: 16.87s
  Generation: 37

[Suicidal] kill() at line 45
  Transaction sequence: kill()
  SWC: SWC-106
  Time: 4.47s
  Generation: 12
```
> Lưu ý: format thực tế có thể khác nhau giữa các contract. Parser phải robust.

### CodeDistance.json — format mẫu
```json
{
  "1":  {"mean": 95.2, "min": 80.1, "max": 110.3},
  "5":  {"mean": 72.4, "min": 60.2, "max": 88.1},
  "10": {"mean": 55.1, "min": 42.0, "max": 68.4},
  ...
}
```
> Key là generation number (string). Có thể thiếu một số generation.

### StateDistance.json — format tương tự CodeDistance.json

---

## Data Model (Python dataclasses)

```python
# output_parser.py — phần đầu file
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class VulnFinding:
    vuln_type: str           # "Reentrancy", "Suicidal", "Delegatecall", v.v.
    severity: str            # "Critical", "High", "Medium", "Low"
    function_name: str       # "withdraw()", "kill()", v.v.
    location: str            # "line 18-19" hoặc "line 45"
    tx_sequence: list[str]   # ["setState(35,1)", "deposit(1000)", "withdraw(500)"]
    swc_id: str              # "SWC-107"
    time_found: float        # giây
    gen_found: int           # generation number
    description: str = ""    # sinh tự động từ VULN_DESCRIPTIONS

@dataclass
class ReportData:
    contract_path: str
    scan_time: str           # timestamp
    duration: float          # giây
    total_generations: int
    findings: list[VulnFinding]
    code_distances: dict     # {gen: {"mean": float, "min": float, "max": float}}
    state_distances: dict    # tương tự
```

---

## Severity Mapping

```python
SEVERITY_MAP = {
    "Reentrancy":            "Critical",
    "Suicidal":              "Critical",
    "Ether Leaking":         "High",
    "Controlled Delegatecall": "High",
    "Dangerous Delegatecall": "High",
    "Block Dependency":      "Medium",
    "Lock Ether":            "Low",
}
```

---

## Mô tả lỗ hổng tự động (tiếng Việt)

```python
VULN_DESCRIPTIONS = {
    "Reentrancy": (
        "Hàm thực hiện external call trước khi cập nhật state, cho phép "
        "kẻ tấn công gọi lại hàm nhiều lần trong cùng một transaction để rút cạn quỹ."
    ),
    "Suicidal": (
        "Hàm selfdestruct() có thể được gọi bởi bất kỳ ai, "
        "cho phép phá hủy contract và chuyển toàn bộ ETH đến địa chỉ tùy ý."
    ),
    "Ether Leaking": (
        "Contract gửi ETH ra ngoài mà không kiểm soát đúng người nhận, "
        "có thể bị khai thác để rút ETH không hợp lệ."
    ),
    "Dangerous Delegatecall": (
        "delegatecall() sử dụng msg.data hoặc tham số không được kiểm soát, "
        "cho phép thực thi code tùy ý trong context của contract."
    ),
    "Block Dependency": (
        "Logic contract phụ thuộc vào block.timestamp hoặc block.number, "
        "dễ bị miner thao túng để ảnh hưởng đến kết quả."
    ),
    "Lock Ether": (
        "Contract nhận ETH nhưng không có hàm rút ETH, "
        "khiến ETH bị khóa vĩnh viễn trong contract."
    ),
}
```

---

## Fix gợi ý tự động

```python
FIX_SUGGESTIONS = {
    "Reentrancy": "Áp dụng Checks-Effects-Interactions pattern: cập nhật state TRƯỚC khi gọi external call. Hoặc dùng OpenZeppelin ReentrancyGuard.",
    "Suicidal": "Thêm access control (onlyOwner modifier) cho hàm có selfdestruct(). Cân nhắc loại bỏ hoàn toàn.",
    "Ether Leaking": "Kiểm tra chặt chẽ điều kiện và địa chỉ nhận trước khi transfer ETH.",
    "Dangerous Delegatecall": "Whitelist địa chỉ target. Không dùng msg.data trực tiếp làm argument.",
    "Block Dependency": "Dùng Chainlink VRF cho randomness. Tránh dùng block.timestamp làm điều kiện quan trọng.",
    "Lock Ether": "Thêm hàm withdraw() với access control để có thể rút ETH khẩn cấp.",
}
```

---

## Hướng dẫn viết output_parser.py

### Nguyên tắc
- **Robust trước hết**: dùng try/except ở từng block parse, không crash khi format lạ
- **Giá trị mặc định**: nếu không parse được field nào → dùng "Unknown" / 0 / []
- **Log rõ ràng**: in warning khi gặp format không nhận ra, không im lặng

### Skeleton parser

```python
import re, json
from pathlib import Path
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

# ... (dataclasses và maps từ phần trên)

def parse_res(path: str) -> list[VulnFinding]:
    """Parse res.txt → list of VulnFinding. Robust với mọi format."""
    findings = []
    try:
        content = Path(path).read_text(encoding='utf-8', errors='replace')
    except FileNotFoundError:
        return []  # contract sạch, không có lỗi
    
    # Split theo block — mỗi finding cách nhau bằng blank line
    blocks = [b.strip() for b in re.split(r'\n\s*\n', content) if b.strip()]
    
    for block in blocks:
        finding = _parse_block(block)
        if finding:
            findings.append(finding)
    
    return findings

def _parse_block(block: str) -> Optional[VulnFinding]:
    """Parse một block text thành VulnFinding."""
    lines = block.strip().splitlines()
    if not lines:
        return None
    
    # Dòng đầu: [VulnType] function() at line X
    header_match = re.match(r'\[(.+?)\]\s+(.+?)\s+at\s+(.+)', lines[0])
    if not header_match:
        return None  # không nhận ra format
    
    vuln_type = header_match.group(1).strip()
    func_name = header_match.group(2).strip()
    location  = header_match.group(3).strip()
    
    # Parse các dòng còn lại
    tx_seq, swc_id, time_found, gen_found = [], "Unknown", 0.0, 0
    
    for line in lines[1:]:
        line = line.strip()
        if line.startswith("Transaction sequence:"):
            raw = line.split(":", 1)[1].strip()
            tx_seq = [t.strip() for t in raw.split("->")]
        elif line.startswith("SWC:"):
            swc_id = line.split(":", 1)[1].strip()
        elif line.startswith("Time:"):
            try:
                time_found = float(re.search(r'[\d.]+', line).group())
            except: pass
        elif line.startswith("Generation:"):
            try:
                gen_found = int(re.search(r'\d+', line).group())
            except: pass
    
    severity = SEVERITY_MAP.get(vuln_type, "Medium")
    description = VULN_DESCRIPTIONS.get(vuln_type, "Lỗ hổng bảo mật được phát hiện qua fuzzing.")
    
    return VulnFinding(
        vuln_type=vuln_type, severity=severity,
        function_name=func_name, location=location,
        tx_sequence=tx_seq, swc_id=swc_id,
        time_found=time_found, gen_found=gen_found,
        description=description
    )

def parse_distances(code_path: str, state_path: str) -> tuple[dict, dict]:
    """Parse JSON distance files. Trả về (code_dist, state_dist)."""
    def _load(path):
        try:
            return json.loads(Path(path).read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            return {}
    return _load(code_path), _load(state_path)

def parse_all(output_dir: str, contract_path: str = "") -> ReportData:
    """Entry point chính: parse toàn bộ output VULSEYE."""
    d = Path(output_dir)
    findings = parse_res(str(d / "res.txt"))
    code_d, state_d = parse_distances(
        str(d / "CodeDistance.json"),
        str(d / "StateDistance.json")
    )
    duration = max((f.time_found for f in findings), default=0)
    total_gen = max(
        (int(k) for k in {**code_d, **state_d}.keys() if k.isdigit()),
        default=80
    )
    return ReportData(
        contract_path=contract_path,
        scan_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        duration=duration,
        total_generations=total_gen,
        findings=findings,
        code_distances=code_d,
        state_distances=state_d
    )
```

---

## Hướng dẫn viết report_generator.py

### Nguyên tắc
- Nhúng Chart.js inline (tải 1 lần khi generate, không cần internet khi xem)
- Output phải là **1 file HTML duy nhất**, mở được trên mọi browser
- Dùng Jinja2 template (tách logic với presentation)

### Skeleton generator

```python
# report_generator.py
import argparse, json, requests
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from output_parser import parse_all, FIX_SUGGESTIONS

CHARTJS_CDN = "https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"

def load_inline_js(url: str, cache_path: str = ".chartjs_cache.js") -> str:
    """Tải Chart.js một lần, cache lại để offline."""
    cache = Path(cache_path)
    if cache.exists():
        return cache.read_text()
    try:
        src = requests.get(url, timeout=15).text
        cache.write_text(src)
        return src
    except Exception:
        return "/* Chart.js unavailable */"

def generate_report(output_dir: str, contract_path: str, out_path: str):
    data = parse_all(output_dir, contract_path)
    
    # Chuẩn bị chart data
    gens = sorted(set(
        [int(k) for k in data.code_distances.keys() if k.isdigit()] +
        [int(k) for k in data.state_distances.keys() if k.isdigit()]
    ))
    chart_data = {
        "labels": gens,
        "code": [data.code_distances.get(str(g), {}).get("mean") for g in gens],
        "state": [data.state_distances.get(str(g), {}).get("mean") for g in gens],
    }
    
    # Đếm severity
    sev_counts = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
    for f in data.findings:
        sev_counts[f.severity] = sev_counts.get(f.severity, 0) + 1
    
    env = Environment(loader=FileSystemLoader("templates"))
    tmpl = env.get_template("report.html.j2")
    
    html = tmpl.render(
        data=data,
        fix_suggestions=FIX_SUGGESTIONS,
        chart_data=json.dumps(chart_data),
        sev_counts=sev_counts,
        chartjs_src=load_inline_js(CHARTJS_CDN),
    )
    
    Path(out_path).write_text(html, encoding="utf-8")
    print(f"✓ Report saved: {out_path}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--output-dir", default=".", help="Thư mục chứa res.txt, *.json")
    ap.add_argument("--contract", default="", help="Đường dẫn contract đã scan")
    ap.add_argument("--out", default="report.html", help="Tên file output HTML")
    args = ap.parse_args()
    generate_report(args.output_dir, args.contract, args.out)
```

---

## Hướng dẫn viết template Jinja2

### Cấu trúc templates/report.html.j2

```
1. <head>: meta + embedded CSS (tất cả style trong 1 <style> tag)
2. <body>:
   a. .report-header     → tên contract, timestamp, badge tổng findings
   b. .summary-cards     → 4 cards: Critical / High / Medium / Low
   c. .charts-section    → 2 charts: donut (vuln types) + line (distances)
   d. .findings-section  → findings table, mỗi row expand ra detail
   e. .footer            → VULSEYE branding + generated by
3. <script>:
   a. Inline Chart.js src: {{ chartjs_src }}
   b. Chart initialization dùng {{ chart_data }}
   c. toggleCard() function cho expand/collapse
```

### Jinja2 loops quan trọng

```jinja2
{# Severity badge color #}
{% set sev_colors = {
  "Critical": "#E63946",
  "High": "#F4A261",
  "Medium": "#E9C46A",
  "Low": "#2A9D8F"
} %}

{# Findings loop #}
{% for f in data.findings %}
<div class="finding-card" id="finding-{{ loop.index }}">
  <div class="finding-header" onclick="toggle({{ loop.index }})">
    <span class="sev-badge" style="background:{{ sev_colors[f.severity] }}20;
          color:{{ sev_colors[f.severity] }}">{{ f.severity }}</span>
    <span class="finding-title">{{ f.vuln_type }} — {{ f.function_name }}</span>
    <span class="finding-meta">{{ f.swc_id }} · {{ f.location }} · Gen #{{ f.gen_found }}</span>
  </div>
  <div class="finding-body" id="body-{{ loop.index }}" style="display:none">
    <p>{{ f.description }}</p>
    <div class="tx-seq">
      {% for tx in f.tx_sequence %}{{ tx }}{% if not loop.last %} → {% endif %}{% endfor %}
    </div>
    <div class="fix-box">{{ fix_suggestions.get(f.vuln_type, '') }}</div>
  </div>
</div>
{% else %}
<div class="no-findings">✓ Không tìm thấy lỗ hổng nào.</div>
{% endfor %}
```

---

## Tích hợp vào main.sh

Thêm vào **cuối** file `tools/main.sh` (hoặc `main.sh` ở root):

```bash
# === HTML REPORT GENERATION (cải tiến đồ án) ===
CONTRACT_PATH="$1"
OUTPUT_DIR="$(dirname "$0")"   # thư mục chứa main.sh
REPORT_OUT="report.html"

echo ""
echo "📄 Generating HTML report..."
python3 "$(dirname "$0")/../report_generator.py" \
    --output-dir "$OUTPUT_DIR" \
    --contract "$CONTRACT_PATH" \
    --out "$OUTPUT_DIR/$REPORT_OUT"

if [ $? -eq 0 ]; then
    echo "✓ Report: $OUTPUT_DIR/$REPORT_OUT"
else
    echo "⚠ Report generation failed. Check output_parser.py"
fi
```

---

## Checklist hoàn thành

Trước khi demo, kiểm tra tất cả:

- [ ] `python3 output_parser.py` chạy không lỗi (chạy self-test)
- [ ] `python3 report_generator.py` sinh ra `report.html`
- [ ] `report.html` mở được trên Chrome/Firefox không cần internet
- [ ] Chart line vẽ đúng Code Distance và State Distance giảm dần
- [ ] Findings expand/collapse khi click
- [ ] Contract sạch (no bugs) → hiển thị "Không tìm thấy lỗ hổng"
- [ ] `./demo.sh` chạy toàn bộ pipeline trong 1 lệnh

---

## Xử lý các tình huống khó

### res.txt có format khác với mẫu
Thêm fallback parser: nếu regex header không match, thử split theo `[` và `]`
rồi extract gì được. Đừng bỏ qua block — log warning và giữ lại với type="Unknown".

### CodeDistance.json rỗng hoặc không tồn tại
Chart vẫn render, nhưng hiển thị "Không có dữ liệu distance" thay vì crash.
Line chart đơn giản ẩn đi, thay bằng text note.

### Contract sạch không có res.txt
`parse_res()` trả về `[]` → report hiển thị section "No vulnerabilities found" màu xanh.

### Chart.js không tải được (offline hoàn toàn)
Dùng cached version từ `.chartjs_cache.js`. Nếu cả cache cũng không có,
hiển thị bảng số thay chart (fallback HTML table từ dict distances).

---

## Dependencies cần thêm

```
# requirements_report.txt
jinja2>=3.1.0
requests>=2.28.0
```

Cài: `pip install -r requirements_report.txt`

Không thêm dependency nào khác — giữ đơn giản để dễ deploy.
