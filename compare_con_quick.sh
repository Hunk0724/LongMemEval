#!/bin/bash

# 快速比較 CoT 和多個 CoN 版本在 B+C 測試集上的準確率

set -e

EVAL_DIR="evaluation_logs/oracle_bc_fullhistory_none/llama3.1-8b-128k"

echo "=========================================="
echo "B+C 測試集準確率比較"
echo "=========================================="
echo ""
echo "測試集: longmemeval_oracle_bc_only.json (166 題)"
echo "  - 原 B 類: 90 題（CoT✓ CoN_origin✗）"
echo "  - 原 C 類: 76 題（CoT✗ CoN_origin✓）"
echo "  - CoT 基準線: 54.2%"
echo ""

# 檢查目錄是否存在
if [ ! -d "$EVAL_DIR" ]; then
    echo "錯誤: 評估目錄不存在: $EVAL_DIR"
    exit 1
fi

# 收集所有結果檔案
ALL_RESULTS=""

# 找到 CoT 結果（最新的）
echo "1. 尋找 CoT 結果..."
COT_RESULT=$(ls -t ${EVAL_DIR}/cot/*_eval.jsonl 2>/dev/null | head -1)

if [ -z "$COT_RESULT" ]; then
    echo "⚠️  未找到 CoT 結果（可選）"
else
    echo "✅ CoT 結果: $(basename $COT_RESULT)"
    ALL_RESULTS="$COT_RESULT"
fi

# 找到所有 CoN 結果
echo -e "\n2. 尋找 CoN 結果..."
CON_RESULTS=$(ls -t ${EVAL_DIR}/con/*_eval.jsonl 2>/dev/null)

if [ -z "$CON_RESULTS" ]; then
    echo "錯誤: 找不到 CoN 評估結果"
    echo "請先執行 CoN 實驗："
    echo "  ./run_experiment.sh -d oracle_bc -m fullhistory --model llama3.1:8b-128k -t con \\"
    echo "    --con-prompt prompts/con/3500_4k.txt --skip-retrieval"
    exit 1
fi

echo "✅ 找到 $(echo "$CON_RESULTS" | wc -l) 個 CoN 結果:"
echo "$CON_RESULTS" | while read file; do
    echo "  - $(basename $file)"
done

ALL_RESULTS="$ALL_RESULTS $CON_RESULTS"

# 執行比較
echo -e "\n3. 執行準確率比較..."
python3 analysis_oracle/compare_bc_accuracy.py \
  --results $ALL_RESULTS

echo -e "\n=========================================="
echo "💡 如何解讀結果"
echo "=========================================="
echo ""
echo "準確率說明:"
echo "  - CoT 基準線: 54.2% (90/166，只答對原 B 類)"
echo "  - 理想目標: 100% (166/166，B 類和 C 類都答對)"
echo "  - 次佳目標: > 54.2% (超越 CoT)"
echo ""
echo "如果某個 CoN 版本準確率 > 54.2%，代表:"
echo "  ✅ 找到了更好的壓縮程度"
echo "  ✅ 既減少了資訊遺失（B 類）"
echo "  ✅ 又保持了長文本處理能力（C 類）"
echo ""
echo "使用 --detailed 查看按問題類型的詳細統計:"
echo "  python3 analysis_oracle/compare_bc_accuracy.py --results $ALL_RESULTS --detailed"
echo ""

