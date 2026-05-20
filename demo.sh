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
