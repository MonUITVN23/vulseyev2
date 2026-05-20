# AGENT_CONTEXT.md
# File này agent đọc ĐẦU TIÊN khi bắt đầu mỗi session làm việc.
# Môi trường: Claude Code + Ubuntu/Linux

## Nhiệm vụ tổng quát

Cải tiến output của VULSEYE (smart contract fuzzer) từ plain text → HTML report đẹp.
Làm việc trong repo đã clone: SCFuzzing/Vulseye

## Môi trường

- OS: Ubuntu/Linux
- Agent: Claude Code (có quyền đọc/ghi file, chạy bash, chạy Python)
- Python: 3.10+ (dùng conda env tên `vulseye` nếu có)
- Editor không dùng — agent tự tạo/sửa file bằng tool

## Nguyên tắc làm việc

1. **Đọc SKILL.md trước khi làm bất cứ thứ gì** — SKILL.md là nguồn sự thật
2. **Không sửa code gốc VULSEYE** — chỉ thêm file mới và append vào main.sh
3. **Test sau mỗi bước** — không chuyển sang bước tiếp nếu bước hiện tại chưa pass
4. **Báo lỗi ngay** — nếu format output thực tế khác SKILL.md, báo và hỏi trước khi tiếp
5. **Giữ đơn giản** — không thêm dependency nào ngoài jinja2 và requests

## Files sẽ tạo (KHÔNG được tạo file nào ngoài danh sách này)

```
[repo_root]/output_parser.py
[repo_root]/report_generator.py
[repo_root]/templates/report.html.j2
[repo_root]/demo.sh
[repo_root]/requirements_report.txt
[repo_root]/CHANGES.md
[repo_root]/.report_cache/   ← thư mục cache Chart.js
```

## Nếu gặp format output khác SKILL.md

Ưu tiên format THỰC TẾ từ repo, không phải format mẫu trong SKILL.md.
Điều chỉnh parser regex cho phù hợp, ghi chú sự khác biệt vào CHANGES.md.
