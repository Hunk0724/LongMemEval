# B+C 類測試集使用說明

## 📋 測試集概述

- **檔案**: `data/longmemeval_oracle_bc_only.json`
- **格式**: JSON 數組（與原始測試集格式一致）
- **題目數**: 166 題
- **B 類（CoT✓ CoN✗）**: 90 題
- **C 類（CoT✗ CoN✓）**: 76 題

## 🎯 使用目的

這個測試集專門用於驗證 **CoN 壓縮程度** 的影響：

- **B 類**: 測試是否能減少「過度壓縮」導致的資訊遺失
- **C 類**: 測試是否仍能保持「長文本修復」的效果

## 🔬 實驗設計

### 實驗組

1. **CoT（對照組）**: 無壓縮
2. **CoN_light（輕度壓縮）**: 壓縮到 ~4K tokens（保留 50-60%）
3. **CoN_medium（中度壓縮）**: 壓縮到 ~2K tokens（保留 30-40%）
4. **CoN_heavy（重度壓縮）**: 壓縮到 ~500 tokens（保留 5-10%，當前設定）

### 觀察指標

| 實驗組 | B 類準確率 | C 類準確率 | 總準確率 | 說明 |
|--------|-----------|-----------|---------|------|
| CoT | 100% | 0% | 54.2% | 基準線 |
| CoN_light | ? | ? | ? | 期望：B↑ C保持 |
| CoN_medium | ? | ? | ? | 期望：B↑ C保持 |
| CoN_heavy | 0% | 100% | 45.8% | 當前結果 |

### 成功標準

- **理想結果**: 找到一個壓縮程度，使得 B 類和 C 類都能答對（總準確率 > 54.2%）
- **次佳結果**: B 類準確率提升，C 類準確率略降，但總準確率提升
- **失敗結果**: 所有壓縮程度都導致 B 類或 C 類大量失敗

## 🚀 執行實驗

### 1. 使用 B+C 測試集執行實驗

```bash
# 修改測試集路徑為 B+C 測試集
./run_experiment.sh -d oracle_bc -m fullhistory --model llama3.1:8b-128k -t cot
./run_experiment.sh -d oracle_bc -m fullhistory --model llama3.1:8b-128k -t con
```

### 2. 修改 CoN 壓縮程度（需要修改代碼）

在 `src/generation/run_generation.py` 中修改 CoN prompt，例如：

```python
# 輕度壓縮版本
con_prompt = "Write detailed reading notes (approximately 3000-4000 tokens) to extract all relevant user information..."

# 中度壓縮版本
con_prompt = "Write concise reading notes (approximately 1500-2000 tokens) to extract key user information..."
```

### 3. 分析結果

```bash
# 使用現有的分析工具
python3 analysis_oracle/compare_cot_con.py \
  --cot-result evaluation_logs/oracle_bc_fullhistory_cot/..._eval.jsonl \
  --con-result evaluation_logs/oracle_bc_fullhistory_con/..._eval.jsonl
```

## 📊 預期時間成本

- **完整測試集**: 500 題 × 3 種設定 = 1500 次推理
- **B+C 測試集**: 166 題 × 3 種設定 = 498 次推理
- **時間節省**: 約 66.8%

## ⚠️ 注意事項

1. **Oracle 模式**: 這個測試集使用 Oracle Full History，每個問題都包含完整的對話歷史
2. **結果可推廣性**: 在 B+C 上的結果應該能代表整體趨勢
3. **最終驗證**: 找到最佳設定後，仍建議在完整測試集上驗證
