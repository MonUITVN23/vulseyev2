# CHANGES.md — Đóng góp đồ án: Cải tiến Output VULSEYE

## Tổng quan

Biến output thô của VULSEYE (`res.txt`, `distance.txt`) thành file `report.html`
tự đủ (self-contained), đẹp, mở được trên browser mà không cần internet.

**Before:** 9 dòng plain text (541 bytes)
**After:** Rich HTML report (228 KB) với charts, severity cards, coverage bars

## Files đã tạo mới

| File | Mô tả |
|------|-------|
| `output_parser.py` | Parse res.txt (timestamp + vuln + coverage + time) và distance.txt (Python list literals) |
| `report_generator.py` | Render HTML report từ parsed data, nhúng Chart.js inline, cache offline |
| `templates/report.html.j2` | Jinja2 template: dark theme, donut chart, line chart, coverage bars, expandable findings |
| `demo.sh` | One-command demo script: chạy VULSEYE + mở report |
| `requirements_report.txt` | pip dependencies: jinja2, requests |
| `llm_enricher.py` | (Tùy chọn) AI explanation cho findings via Anthropic API |
| `.report_cache/` | Cache Chart.js cho offline use |
| `CHANGES.md` | File này |

## Files đã sửa

| File | Thay đổi |
|------|---------|
| `tools/main.sh` | Thêm block HTML report generation sau `distance_cmp.py`, trước `rm.sh` |

## Tính năng HTML Report

- **Header**: Contract path, scan time, duration, generations, findings badge
- **Summary Cards**: 4 severity cards (Critical/High/Medium/Low) với fade-in animation
- **Donut Chart**: Phân bố severity bằng Chart.js (self-contained)
- **Bar Chart CSS**: Phân bố loại lỗ hổng (CSS thuần, không cần JS)
- **Line Chart**: Code & State Distance giảm dần theo generation
- **Findings Cards**: Expand/collapse, mô tả lỗ hổng, SWC-ID, coverage progress bars, gợi ý fix
- **Coverage Bars**: Gradient progress bars cho code coverage & branch coverage
- **Scroll-to-top**: FAB button xuất hiện khi scroll xuống
- **Print-friendly**: CSS riêng cho in ấn, auto-expand findings
- **Responsive**: Tương thích mobile
- **Offline**: Không cần internet để xem report

## Khác biệt format so với SKILL.md

| Mục | SKILL.md | Thực tế (source code) |
|-----|---------|----------------------|
| res.txt | `[VulnType] func() at line X` | `timestamp vuln has been detected in line:X of file` |
| Distance | `CodeDistance.json {gen: {mean,min,max}}` | `distance.txt` Python list literals |
| Distance JSON | Output của fuzzer | Input cho fuzzer (PC offset → distance) |

## Final Checklist Results

| # | Check | Result |
|---|-------|--------|
| 1 | Parser self-test | ✅ 2 findings, 80 generations |
| 2 | Report generation | ✅ 227.6 KB |
| 3 | File size > 50KB | ✅ 233,093 bytes |
| 4 | No external CDN | ✅ 0 references |
| 5 | Clean contract fallback | ✅ "Không tìm thấy" |
| 6 | HTML validity | ✅ Parse OK |
| 7 | Findings expand/collapse | ✅ JS onclick toggle |
