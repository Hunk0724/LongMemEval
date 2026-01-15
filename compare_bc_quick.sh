#!/bin/bash

# 快速比較原始 CoT/CoN (500題) 與新 CoN 版本 (166題) 在 B+C 測試集上的準確率

set -e

# 路徑配置
GENERATION_DIR="generation_logs/fullhistory_stella_userfact/llama3.1-8b-128k"
BC_TESTSET="data/longmemeval_oracle_bc_only.json"

echo "=========================================="
echo "B+C 測試集準確率比較"
echo "=========================================="
echo ""
echo "測試集: longmemeval_oracle_bc_only.json"
echo ""

# 檢查測試集是否存在
if [ ! -f "$BC_TESTSET" ]; then
    echo "錯誤: 找不到 B+C 測試集: $BC_TESTSET"
    exit 1
fi

# 檢查目錄是否存在
if [ ! -d "$GENERATION_DIR" ]; then
    echo "錯誤: 生成目錄不存在: $GENERATION_DIR"
    exit 1
fi

# 找到原始 CoT 結果（完整 500 題，最新的）
echo "1. 尋找原始 CoT 結果（500 題）..."
COT_RESULT=$(ls -t ${GENERATION_DIR}/cot/*eval* 2>/dev/null | grep "longmemeval_oracle.json" | grep "eval-results" | head -1)

if [ -z "$COT_RESULT" ]; then
    echo "⚠️  未找到原始 CoT 結果（可選）"
    COT_ARG=""
else
    echo "✅ CoT 結果: $(basename $COT_RESULT)"
    COT_ARG="--cot-result $COT_RESULT"
fi

# 找到原始 CoN 結果（完整 500 題，最新的）
echo -e "\n2. 尋找原始 CoN 結果（500 題）..."
CON_ORIGIN_RESULT=$(ls -t ${GENERATION_DIR}/con/*eval* 2>/dev/null | grep "longmemeval_oracle.json" | grep "eval-results" | head -1)

if [ -z "$CON_ORIGIN_RESULT" ]; then
    echo "⚠️  未找到原始 CoN 結果（可選）"
    CON_ORIGIN_ARG=""
else
    echo "✅ CoN_origin 結果: $(basename $CON_ORIGIN_RESULT)"
    CON_ORIGIN_ARG="--con-origin-result $CON_ORIGIN_RESULT"
fi

# 找到新 CoN 實驗結果（166 題）
echo -e "\n3. 尋找新 CoN 實驗結果（166 題）..."
NEW_CON_RESULTS=$(ls -t ${GENERATION_DIR}/con/*eval* 2>/dev/null | grep "oracle_bc" | grep "eval-results")

if [ -z "$NEW_CON_RESULTS" ]; then
    echo "錯誤: 找不到新 CoN 實驗結果"
    echo ""
    echo "請先執行 CoN 實驗："
    echo "  ./run_experiment.sh -d oracle_bc -m fullhistory --model llama3.1:8b-128k -t con \\"
    echo "    --con-prompt prompts/con/3500_4k.txt --skip-retrieval"
    exit 1
fi

echo "✅ 找到 $(echo "$NEW_CON_RESULTS" | wc -l) 個新 CoN 結果:"
echo "$NEW_CON_RESULTS" | while read file; do
    echo "  - $(basename $file)"
done

# 執行比較
echo -e "\n4. 執行準確率比較..."
python3 analysis_oracle/compare_bc_subset.py \
  --bc-testset "$BC_TESTSET" \
  $COT_ARG \
  $CON_ORIGIN_ARG \
  --new-con-results $NEW_CON_RESULTS

echo -e "\n=========================================="
echo "💡 如何解讀結果"
echo "=========================================="
echo ""
echo "準確率說明:"
echo "  - CoT 基準線: 原 B 類答對數（約 90 題）"
echo "  - CoN_origin: 原 C 類答對數（約 76 題）"
echo "  - 理想目標: 100% (B 類和 C 類都答對)"
echo ""
echo "如果某個新 CoN 版本準確率 > CoT 基準線，代表:"
echo "  ✅ 找到了更好的壓縮程度"
echo "  ✅ 既減少了資訊遺失（B 類）"
echo "  ✅ 又保持了長文本處理能力（C 類）"
echo ""
echo "使用 --detailed 查看按問題類型的詳細統計:"
echo "  python3 analysis_oracle/compare_bc_subset.py \\"
echo "    --bc-testset $BC_TESTSET \\"
echo "    $COT_ARG \\"
echo "    $CON_ORIGIN_ARG \\"
echo "    --new-con-results $NEW_CON_RESULTS \\"
echo "    --detailed"
echo ""

