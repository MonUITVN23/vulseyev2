# PROMPTS.md — Kịch bản Prompt từ A-Z cho Agent (Claude Code)
# VULSEYE HTML Report Improvement
#
# Cách dùng:
#   1. Mở terminal trong thư mục root của repo Vulseye đã clone
#   2. Chạy: claude  (khởi động Claude Code)
#   3. Copy từng PROMPT block bên dưới, paste vào Claude Code theo thứ tự
#   4. Chờ agent hoàn thành, xem kết quả, rồi mới paste prompt tiếp theo
#
# Mỗi prompt được đánh số và có mô tả mục tiêu rõ ràng.
# Prompt có [GATE] = kiểm tra kết quả trước khi đi tiếp.

═══════════════════════════════════════════════════════════════
PROMPT 0 — KHỞI ĐỘNG & NẠP CONTEXT
═══════════════════════════════════════════════════════════════

Đây là session làm việc để cải tiến output của VULSEYE — một công cụ
fuzzing phát hiện lỗ hổng smart contract (Solidity).

Nhiệm vụ cốt lõi: biến 3 file output thô (res.txt, CodeDistance.json,
StateDistance.json) thành một file report.html đẹp, tự đủ, mở được
trên browser mà không cần internet.

Trước khi bắt đầu, hãy:
1. Đọc file SKILL.md ở đường dẫn tôi sẽ cung cấp
2. List cấu trúc thư mục repo hiện tại bằng `find . -maxdepth 3 -not -path './.git/*'`
3. Tìm các file output của VULSEYE: `find . -name "res.txt" -o -name "CodeDistance.json" -o -name "StateDistance.json" 2>/dev/null`
4. Báo cáo ngắn gọn: thấy gì, thiếu gì, sẵn sàng bắt đầu chưa.

SKILL.md đặt tại: [PASTE ĐƯỜNG DẪN TUYỆT ĐỐI ĐẾN SKILL.md]
Ví dụ: /home/user/vulseye-report-skill/SKILL.md

───────────────────────────────────────────────────────────────
► ĐIỀU KIỆN TIẾP TỤC: Agent đã đọc SKILL.md và hiểu cấu trúc repo.


═══════════════════════════════════════════════════════════════
PROMPT 1 — CHẠY VULSEYE VÀ KHÁM PHÁ OUTPUT THỰC TẾ
═══════════════════════════════════════════════════════════════

Chạy VULSEYE với demo contract để lấy output thực tế. Làm các bước sau:

1. Tìm main.sh và demo contract:
   find . -name "main.sh" | head -5
   find . -name "*.sol" | head -10

2. Nếu chưa có output files, chạy VULSEYE:
   cd tools && ./main.sh ../demo/reentrancy.sol 2>&1 | tail -30

3. Sau khi chạy xong (hoặc nếu output đã tồn tại), đọc nội dung:
   cat res.txt
   cat CodeDistance.json | python3 -m json.tool | head -30
   cat StateDistance.json | python3 -m json.tool | head -30

4. Phân tích và báo cáo:
   - Format chính xác của res.txt (có khớp với SKILL.md không?)
   - Schema thực tế của JSON files (fields nào có)
   - Bất kỳ điểm khác biệt nào so với format mẫu trong SKILL.md

QUAN TRỌNG: Nếu VULSEYE chưa được cài đặt hoặc chạy lỗi, hãy báo cáo
lỗi cụ thể. Đừng tự động cài — hỏi tôi trước.

───────────────────────────────────────────────────────────────
[GATE] ► Xem output thực tế. Nếu format khác SKILL.md, ta sẽ điều chỉnh parser.


═══════════════════════════════════════════════════════════════
PROMPT 2 — TẠO output_parser.py
═══════════════════════════════════════════════════════════════

Dựa trên format thực tế của output files vừa khám phá ở Prompt 1,
tạo file output_parser.py ở root repo (cùng cấp với main.sh hoặc tools/).

Yêu cầu:
1. Implement đầy đủ theo skeleton trong SKILL.md
2. QUAN TRỌNG: điều chỉnh regex trong `_parse_block()` để khớp chính xác
   với format res.txt thực tế (không phải format mẫu nếu chúng khác nhau)
3. Thêm self-test ở cuối file:

```python
if __name__ == "__main__":
    import sys
    test_dir = sys.argv[1] if len(sys.argv) > 1 else "."
    data = parse_all(test_dir)
    print(f"Findings: {len(data.findings)}")
    for f in data.findings:
        print(f"  [{f.severity}] {f.vuln_type} — {f.function_name} (Gen #{f.gen_found})")
    print(f"Code distance generations: {len(data.code_distances)}")
    print(f"State distance generations: {len(data.state_distances)}")
    print("✓ Parser OK")
```

4. Sau khi tạo xong, chạy self-test:
   python3 output_parser.py [THAY BẰNG THƯ MỤC CHỨA OUTPUT FILES]

5. Nếu có lỗi, fix ngay và chạy lại. Chỉ báo cáo "xong" khi self-test pass.

───────────────────────────────────────────────────────────────
[GATE] ► Chạy `python3 output_parser.py` phải in ra findings đúng, không có traceback.


═══════════════════════════════════════════════════════════════
PROMPT 3 — TẠO JINJA2 TEMPLATE
═══════════════════════════════════════════════════════════════

Tạo thư mục templates/ và file templates/report.html.j2.

Template phải có đủ 5 section theo SKILL.md:
  a. Header: tên contract, timestamp, tổng số findings
  b. Summary cards: 4 cards Critical/High/Medium/Low với số đếm
  c. Charts: 2 charts — donut (vuln type distribution) + line (distances)
  d. Findings: expandable cards với code location, tx sequence, fix suggestion
  e. Footer

Yêu cầu kỹ thuật bắt buộc:
- Tất cả CSS nằm trong 1 thẻ <style> ở <head> (không link external CSS)
- Chart.js được inject qua {{ chartjs_src }} (không dùng CDN link)
- Màu severity: Critical=#E63946, High=#F4A261, Medium=#E9C46A, Low=#2A9D8F
- Findings expand/collapse bằng JS thuần (onclick toggle display)
- Xử lý trường hợp không có findings: hiển thị "✓ Không tìm thấy lỗ hổng nào"
- Chart distances: nếu data rỗng thì ẩn chart, hiện text "Không có dữ liệu"

Sau khi tạo xong template, validate cú pháp Jinja2:
```python
from jinja2 import Environment, FileSystemLoader
env = Environment(loader=FileSystemLoader("templates"))
tmpl = env.get_template("report.html.j2")
print("✓ Template syntax OK")
```

───────────────────────────────────────────────────────────────
[GATE] ► Template syntax valid, không có Jinja2 error khi load.


═══════════════════════════════════════════════════════════════
PROMPT 4 — TẠO report_generator.py VÀ CHẠY THỬ LẦN ĐẦU
═══════════════════════════════════════════════════════════════

Cài dependency trước:
pip install jinja2 requests

Sau đó tạo report_generator.py theo skeleton trong SKILL.md.

QUAN TRỌNG — xử lý Chart.js caching:
- Tạo thư mục .report_cache/ để lưu chartjs_cache.js
- Nếu không có internet, vẫn generate được report (dùng cache hoặc fallback)

Sau khi tạo xong, chạy lần đầu:
python3 report_generator.py \
    --output-dir [THƯ MỤC CHỨA res.txt] \
    --contract demo/reentrancy.sol \
    --out report.html

Kiểm tra kết quả:
1. `ls -la report.html` — file tồn tại, size > 50KB (có nhúng Chart.js)
2. `grep -c "findings" report.html` — có ít nhất 1 occurrence
3. `python3 -c "from html.parser import HTMLParser; p=HTMLParser(); p.feed(open('report.html').read()); print('HTML valid')"` — không có lỗi parse

Nếu có lỗi ở bước nào, debug và fix trước khi báo cáo xong.

───────────────────────────────────────────────────────────────
[GATE] ► report.html tồn tại, size hợp lý, không có Python traceback.


═══════════════════════════════════════════════════════════════
PROMPT 5 — VISUAL CHECK & FIX TEMPLATE
═══════════════════════════════════════════════════════════════

Mở report.html bằng browser (nếu có display):
  xdg-open report.html      # Linux desktop
  open report.html          # macOS

Nếu không có display (server/WSL), dùng cách khác để kiểm tra:
1. Kiểm tra HTML structure:
   grep -n "class=\"finding-card\|summary-card\|chart-container\|report-header" report.html

2. Kiểm tra Chart.js data được inject đúng:
   grep -o "labels.*\[.*\]" report.html | head -c 200

3. Kiểm tra findings được render:
   python3 -c "
   from html.parser import HTMLParser
   class Counter(HTMLParser):
       def __init__(self): super().__init__(); self.cards = 0
       def handle_starttag(self, tag, attrs):
           if any('finding-card' in v for k,v in attrs if isinstance(v,str)):
               self.cards += 1
   c = Counter()
   c.feed(open('report.html').read())
   print(f'Finding cards found: {c.cards}')
   "

4. Dựa trên kết quả, fix các vấn đề phổ biến:
   - Findings không hiển thị: kiểm tra Jinja2 loop
   - Chart không có data: kiểm tra json.dumps(chart_data) trong generator
   - CSS bị thiếu: kiểm tra <style> tag trong template

Báo cáo: những gì hoạt động đúng, những gì cần fix.

───────────────────────────────────────────────────────────────
[GATE] ► Findings cards render đúng số lượng. Charts có data. CSS không bị thiếu.


═══════════════════════════════════════════════════════════════
PROMPT 6 — TEST VỚI NHIỀU CONTRACT
═══════════════════════════════════════════════════════════════

Test pipeline với 3 tình huống khác nhau để đảm bảo robustness:

TEST 1 — Contract có lỗi (đã có output):
python3 report_generator.py --output-dir [OUTPUT_DIR] --contract demo/reentrancy.sol --out test_report_1.html
→ Kỳ vọng: report có findings, chart có data

TEST 2 — Simulate contract sạch (tạo res.txt rỗng):
mkdir -p /tmp/clean_test
touch /tmp/clean_test/res.txt
echo '{"1": {"mean": 10.0}}' > /tmp/clean_test/CodeDistance.json
echo '{}' > /tmp/clean_test/StateDistance.json
python3 report_generator.py --output-dir /tmp/clean_test --contract clean_contract.sol --out test_report_2.html
→ Kỳ vọng: hiển thị "Không tìm thấy lỗ hổng"

TEST 3 — Simulate thiếu JSON files:
mkdir -p /tmp/no_json_test
cp [OUTPUT_DIR]/res.txt /tmp/no_json_test/
python3 report_generator.py --output-dir /tmp/no_json_test --contract test.sol --out test_report_3.html
→ Kỳ vọng: report vẫn generate được, chart section hiển thị "Không có dữ liệu distance"

Sau 3 test, báo cáo kết quả từng test. Fix bất kỳ crash nào trước khi đi tiếp.

───────────────────────────────────────────────────────────────
[GATE] ► Cả 3 test đều generate report.html thành công, không có Python traceback.


═══════════════════════════════════════════════════════════════
PROMPT 7 — TÍCH HỢP VÀO main.sh
═══════════════════════════════════════════════════════════════

Tích hợp report_generator.py vào cuối pipeline VULSEYE.

Bước 1: Xác định chính xác file main.sh và cấu trúc output:
  cat tools/main.sh | tail -30   # xem phần cuối
  # Tìm biến lưu output directory trong main.sh
  grep -n "res.txt\|output\|OUT\|RESULT" tools/main.sh

Bước 2: Tìm đúng vị trí để append (cuối main.sh, sau khi fuzzing xong):
Thêm đoạn sau vào cuối main.sh (thay thế paths cho phù hợp):

```bash
# ══════════════════════════════════════════════
# HTML REPORT GENERATION — thêm bởi đồ án CTLA
# ══════════════════════════════════════════════
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPORT_SCRIPT="$SCRIPT_DIR/../report_generator.py"
REPORT_OUT="$SCRIPT_DIR/report.html"

if [ -f "$REPORT_SCRIPT" ]; then
    echo ""
    echo "📄 Generating HTML report..."
    python3 "$REPORT_SCRIPT" \
        --output-dir "$SCRIPT_DIR" \
        --contract "${1:-unknown}" \
        --out "$REPORT_OUT" 2>&1
    
    if [ -f "$REPORT_OUT" ]; then
        echo "✓ HTML Report: $REPORT_OUT"
        echo "  Open with: xdg-open $REPORT_OUT"
    fi
fi
```

Bước 3: Test toàn bộ pipeline end-to-end:
  cd tools && ./main.sh ../demo/reentrancy.sol

Bước 4: Verify pipeline tự động sinh report:
  ls -la report.html
  wc -c report.html    # phải > 50000 bytes

───────────────────────────────────────────────────────────────
[GATE] ► `./main.sh demo/reentrancy.sol` tự động sinh report.html ở cuối.


═══════════════════════════════════════════════════════════════
PROMPT 8 — TẠO demo.sh VÀ requirements_report.txt
═══════════════════════════════════════════════════════════════

Tạo 2 file cuối cùng:

FILE 1 — demo.sh (ở root repo):
```bash
#!/bin/bash
# demo.sh — Chạy VULSEYE và mở report trong 1 lệnh
# Dùng cho demo đồ án: ./demo.sh [contract.sol]
set -e

CONTRACT="${1:-demo/reentrancy.sol}"
echo "════════════════════════════════════"
echo "  VULSEYE + HTML Report Demo"
echo "  Contract: $CONTRACT"
echo "════════════════════════════════════"
echo ""

# Chạy VULSEYE (main.sh đã tích hợp report generator)
cd tools && ./main.sh "../$CONTRACT"
cd ..

# Mở browser
REPORT="tools/report.html"
if [ -f "$REPORT" ]; then
    echo ""
    echo "🌐 Opening report in browser..."
    if command -v xdg-open &>/dev/null; then
        xdg-open "$REPORT"
    elif command -v open &>/dev/null; then
        open "$REPORT"
    else
        echo "  Browser not found. Open manually: $REPORT"
    fi
fi
```

FILE 2 — requirements_report.txt:
```
# Dependencies bổ sung cho HTML Report Generator
# Cài: pip install -r requirements_report.txt
jinja2>=3.1.0
requests>=2.28.0
```

Sau khi tạo xong:
chmod +x demo.sh
pip install -r requirements_report.txt
./demo.sh demo/reentrancy.sol

───────────────────────────────────────────────────────────────
[GATE] ► `./demo.sh` chạy toàn bộ pipeline, mở browser (hoặc in đường dẫn).


═══════════════════════════════════════════════════════════════
PROMPT 9 — POLISH: CẢI THIỆN VISUAL CHẤT LƯỢNG CAO
═══════════════════════════════════════════════════════════════

Cải thiện visual quality của report.html. Áp dụng các thay đổi sau
vào templates/report.html.j2:

THÊM 1 — Transaction sequence visualization:
Thay vì hiển thị raw text "tx1 -> tx2 -> tx3", render như flow diagram:
  [tx1] → [tx2] → [tx3]
Dùng inline-block spans với border, arrow characters →

THÊM 2 — Summary bar chart (thêm vào section charts):
Vẽ horizontal bar chart đơn giản bằng CSS thuần (không cần Chart.js)
cho phân bố loại lỗ hổng:
  Reentrancy    ████████████ 2
  Suicidal      ██████       1

THÊM 3 — Timestamp và metadata rõ ràng hơn trong header:
  Contract: demo/reentrancy.sol
  Scan started: 2025-01-15 14:32:07
  Duration: 48.3s  |  Generations: 80  |  Findings: 3

THÊM 4 — Print-friendly CSS:
```css
@media print {
  .finding-body { display: block !important; }
  .expand-icon { display: none; }
  .report-header { -webkit-print-color-adjust: exact; }
}
```

Sau mỗi thay đổi, regenerate và validate:
python3 report_generator.py --output-dir [OUTPUT_DIR] --contract demo/reentrancy.sol --out report.html

───────────────────────────────────────────────────────────────
[GATE] ► Visual improvements áp dụng thành công, không break existing functionality.


═══════════════════════════════════════════════════════════════
PROMPT 10 — KIỂM TRA CUỐI & CHUẨN BỊ BÁO CÁO ĐỒ ÁN
═══════════════════════════════════════════════════════════════

Chạy checklist cuối cùng theo SKILL.md:

1. Chạy toàn bộ pipeline lần cuối từ đầu:
   cd tools && ./main.sh ../demo/reentrancy.sol 2>&1 | tail -20

2. Verify file output:
   ls -lh report.html
   echo "File size: $(wc -c < report.html) bytes"

3. Kiểm tra self-contained (không cần internet):
   grep -c "cdn.jsdelivr\|cdnjs\|unpkg" report.html
   # Kết quả phải là 0 (không có external CDN links trong HTML output)

4. Kiểm tra test contract sạch vẫn hoạt động:
   mkdir -p /tmp/final_test && touch /tmp/final_test/res.txt
   echo '{}' > /tmp/final_test/CodeDistance.json
   echo '{}' > /tmp/final_test/StateDistance.json
   python3 report_generator.py --output-dir /tmp/final_test --out /tmp/final_clean.html
   grep -c "Không tìm thấy" /tmp/final_clean.html   # phải >= 1

5. Tạo ảnh so sánh before/after để dùng trong báo cáo:
   a. Chụp/lưu nội dung res.txt gốc: cat [OUTPUT_DIR]/res.txt > before_output.txt
   b. Ghi kích thước: echo "Before: $(wc -l < before_output.txt) lines plain text"
   c. Ghi kích thước after: echo "After: $(wc -c < report.html) bytes rich HTML"

6. Tạo CHANGES.md ghi lại những gì đã làm:
   (agent tạo file này tự động, tóm tắt các file đã tạo và lý do)

Báo cáo kết quả cuối: mọi thứ pass hay còn vấn đề gì.

───────────────────────────────────────────────────────────────
[GATE CUỐI] ► Toàn bộ checklist pass. Sản phẩm sẵn sàng demo.


═══════════════════════════════════════════════════════════════
PROMPT 11 — [TÙY CHỌN] DEBUG KHI GẶP VẤN ĐỀ
═══════════════════════════════════════════════════════════════

Chỉ dùng prompt này khi gặp lỗi ở một bước nào đó.
Copy lỗi cụ thể và paste vào đây:

---
Tôi gặp lỗi sau ở Prompt [SỐ]:

[PASTE TRACEBACK HOẶC ERROR MESSAGE Ở ĐÂY]

File nào đang chạy: [TÊN FILE]
Output directory: [ĐƯỜNG DẪN]
Python version: [CHẠY: python3 --version]
---

Agent: khi nhận debug request này, hãy:
1. Đọc lại SKILL.md phần liên quan
2. Kiểm tra format thực tế của file gây lỗi
3. Fix cụ thể, không refactor toàn bộ
4. Chạy lại test để xác nhận fix hoạt động
5. Giải thích ngắn gọn root cause là gì


═══════════════════════════════════════════════════════════════
PROMPT 12 — [TÙY CHỌN] MỞ RỘNG: THÊM LLM EXPLANATION
═══════════════════════════════════════════════════════════════

Sau khi pipeline cơ bản hoạt động, thêm tính năng dùng Anthropic API
để tự động giải thích lỗ hổng bằng ngôn ngữ tự nhiên.

Tạo file llm_enricher.py:

```python
# llm_enricher.py — Tùy chọn: thêm AI explanation cho từng finding
import anthropic
from output_parser import VulnFinding

def enrich_finding(finding: VulnFinding, code_snippet: str = "") -> dict:
    """Gọi Claude API để tạo explanation chi tiết."""
    client = anthropic.Anthropic()
    
    prompt = f"""Phân tích lỗ hổng smart contract sau bằng tiếng Việt, ngắn gọn (3-4 câu):

Loại lỗi: {finding.vuln_type} (SWC: {finding.swc_id})
Hàm bị ảnh hưởng: {finding.function_name} tại {finding.location}
Transaction sequence: {' → '.join(finding.tx_sequence)}
{f'Code: {code_snippet}' if code_snippet else ''}

Trả lời theo format:
NGUYÊN NHÂN: [1-2 câu]
KỊCH BẢN TẤN CÔNG: [1-2 câu]
FIX ĐỀ XUẤT: [1 câu cụ thể]"""
    
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=300,
        messages=[{"role": "user", "content": prompt}]
    )
    
    text = response.content[0].text
    # Parse response
    result = {}
    for line in text.splitlines():
        if line.startswith("NGUYÊN NHÂN:"):
            result["cause"] = line.split(":", 1)[1].strip()
        elif line.startswith("KỊCH BẢN TẤN CÔNG:"):
            result["attack"] = line.split(":", 1)[1].strip()
        elif line.startswith("FIX ĐỀ XUẤT:"):
            result["fix"] = line.split(":", 1)[1].strip()
    return result
```

Sau đó tích hợp vào report_generator.py:
- Import llm_enricher
- Thêm flag --use-llm (default: False để không bắt buộc có API key)
- Nếu flag bật, enrich từng finding trước khi render template

Cài dependency: pip install anthropic

Cần có ANTHROPIC_API_KEY trong environment.

═══════════════════════════════════════════════════════════════
KẾT THÚC PROMPTS
═══════════════════════════════════════════════════════════════

Sau khi hoàn thành Prompt 10, bạn có:
  ✓ output_parser.py    — parse 3 file output VULSEYE
  ✓ report_generator.py — render HTML từ parsed data
  ✓ templates/
  │   └── report.html.j2 — Jinja2 template đẹp, self-contained
  ✓ demo.sh             — 1 lệnh chạy toàn bộ pipeline
  ✓ requirements_report.txt
  ✓ main.sh (đã sửa)    — tự động sinh report sau mỗi lần fuzz
  ✓ CHANGES.md          — ghi lại đóng góp của đồ án
