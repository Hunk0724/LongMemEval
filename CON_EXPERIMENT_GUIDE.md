# CoN 壓縮程度實驗指南

## 🎯 實驗目標

驗證 **CoN 壓縮程度** 對答題準確率的影響，找到最佳的壓縮設定。

## 📊 背景資料

從 Oracle 實驗（500 題）分析發現：

| 類別 | 數量 | CoT | CoN | 說明 |
|------|------|-----|-----|------|
| A 類（強勢區） | 258 題 | ✅ | ✅ | 兩者都對 |
| **B 類（壓縮受災區）** | **90 題** | ✅ | ❌ | **CoN 資訊遺失** |
| **C 類（結構獲益區）** | **76 題** | ❌ | ✅ | **CoN 幫助長文本** |
| D 類（推理盲區） | 76 題 | ❌ | ❌ | 兩者都錯 |

**關鍵發現**:
- B 類：CoN 過度壓縮（~95%），導致數字、時間等關鍵資訊遺失
- C 類：CoT 的 prompt 平均 6K-7K tokens，CoN 壓縮到 ~500 tokens 後反而答對

## 🔬 實驗設計

### 階段 1: 快速驗證（B+C 測試集，166 題）

使用 `data/longmemeval_oracle_bc_only.json`，只測試 B 類和 C 類，節省 67% 時間。

```bash
# 1. CoT（對照組）- 如果還沒跑過
./run_experiment.sh -d oracle -m fullhistory --model llama3.1:8b-128k -t cot --skip-retrieval

# 2. CoN 輕度壓縮（3K-4K tokens）
./run_experiment.sh -d oracle -m fullhistory --model llama3.1:8b-128k -t con \
  --con-prompt prompts/con/light_4k.txt --skip-retrieval

# 3. CoN 中度壓縮（1.5K-2K tokens）
./run_experiment.sh -d oracle -m fullhistory --model llama3.1:8b-128k -t con \
  --con-prompt prompts/con/medium_2k.txt --skip-retrieval

# 4. CoN 重度壓縮（300-500 tokens）- 如果還沒跑過
./run_experiment.sh -d oracle -m fullhistory --model llama3.1:8b-128k -t con \
  --con-prompt prompts/con/heavy_500.txt --skip-retrieval
```

### 階段 2: 完整驗證（500 題）

找到最佳設定後，在完整測試集上驗證：

```bash
./run_experiment.sh -d oracle -m fullhistory --model llama3.1:8b-128k -t con \
  --con-prompt prompts/con/[最佳設定].txt --skip-retrieval
```

## 📝 實驗記錄

### 實驗 1: CoT（對照組）

```bash
./run_experiment.sh -d oracle -m fullhistory --model llama3.1:8b-128k -t cot --skip-retrieval
```

**結果**:
- B 類準確率: 100% (90/90)
- C 類準確率: 0% (0/76)
- 總準確率: 54.2% (90/166)

**輸出路徑**: `generation_logs/oracle_fullhistory_none/llama3.1-8b-128k/cot/`

---

### 實驗 2: CoN 輕度壓縮（3K-4K tokens）

```bash
./run_experiment.sh -d oracle -m fullhistory --model llama3.1:8b-128k -t con \
  --con-prompt prompts/con/light_4k.txt --skip-retrieval
```

**預期**:
- B 類準確率: ↑（減少資訊遺失）
- C 類準確率: 保持（仍能處理長文本）
- 總準確率: > 54.2%

**實際結果**: _待填寫_

**輸出路徑**: `generation_logs/oracle_fullhistory_none/llama3.1-8b-128k/con/`

---

### 實驗 3: CoN 中度壓縮（1.5K-2K tokens）

```bash
./run_experiment.sh -d oracle -m fullhistory --model llama3.1:8b-128k -t con \
  --con-prompt prompts/con/medium_2k.txt --skip-retrieval
```

**預期**:
- B 類準確率: ↑（部分減少資訊遺失）
- C 類準確率: 保持或略降
- 總準確率: ≥ 54.2%

**實際結果**: _待填寫_

**輸出路徑**: `generation_logs/oracle_fullhistory_none/llama3.1-8b-128k/con/`

---

### 實驗 4: CoN 重度壓縮（300-500 tokens）

```bash
./run_experiment.sh -d oracle -m fullhistory --model llama3.1:8b-128k -t con \
  --con-prompt prompts/con/heavy_500.txt --skip-retrieval
```

**結果**:
- B 類準確率: 0% (0/90)
- C 類準確率: 100% (76/76)
- 總準確率: 45.8% (76/166)

**輸出路徑**: `generation_logs/oracle_fullhistory_none/llama3.1-8b-128k/con/`

---

## 📊 結果分析

### 比較不同壓縮程度

```bash
# 使用現有的分析工具
python3 analysis_oracle/compare_cot_con.py \
  --cot-result evaluation_logs/oracle_fullhistory_none/llama3.1-8b-128k/cot/..._eval.jsonl \
  --con-result evaluation_logs/oracle_fullhistory_none/llama3.1-8b-128k/con/..._eval.jsonl
```

### 預期結果表格

| 實驗組 | B 類準確率 | C 類準確率 | 總準確率 | 平均 Tokens | 說明 |
|--------|-----------|-----------|---------|------------|------|
| CoT | 100% | 0% | 54.2% | ~6K-7K | 基準線 |
| CoN_light | ？ | ？ | ？ | ~3K-4K | 期望最佳 |
| CoN_medium | ？ | ？ | ？ | ~1.5K-2K | 次佳 |
| CoN_heavy | 0% | 100% | 45.8% | ~300-500 | 當前設定 |

## ⚠️ 重要注意事項

### 1. 使用 `--skip-retrieval`

由於所有實驗都使用 `oracle fullhistory`，檢索結果相同，因此：

```bash
# 第一次執行（生成檢索結果）
./run_experiment.sh -d oracle -m fullhistory --model llama3.1:8b-128k -t cot

# 後續執行（跳過檢索，避免覆蓋）
./run_experiment.sh -d oracle -m fullhistory --model llama3.1:8b-128k -t con \
  --con-prompt prompts/con/light_4k.txt --skip-retrieval
```

### 2. 輸出目錄說明

**所有 CoN 實驗的輸出都在同一目錄**:
```
generation_logs/oracle_fullhistory_none/llama3.1-8b-128k/con/
```

但每次執行會生成**帶時間戳的新檔案**，例如：
- `longmemeval_oracle_testlog_top50context_jsonformat_useronly_false_20241216-1200.jsonl`
- `longmemeval_oracle_testlog_top50context_jsonformat_useronly_false_20241216-1230.jsonl`

**如何區分不同 prompt**:
- 檢查檔案的修改時間
- 或在執行時記錄時間戳
- 或使用 `--resume` 參數確保使用相同檔案

### 3. Prompt 檔案內容確認

執行前可以查看 prompt 內容：

```bash
cat prompts/con/light_4k.txt
cat prompts/con/medium_2k.txt
cat prompts/con/heavy_500.txt
```

### 4. 檢查實驗進度

```bash
# 查看生成日誌
ls -lht generation_logs/oracle_fullhistory_none/llama3.1-8b-128k/con/

# 查看評估結果
ls -lht evaluation_logs/oracle_fullhistory_none/llama3.1-8b-128k/con/

# 即時監控進度（如果使用 tmux）
tmux attach -t [session_name]
```

## 🎓 結論與建議

### 成功標準

- **理想**: 找到一個壓縮程度，使得 B 類和 C 類都能答對（總準確率 100%）
- **次佳**: 總準確率 > 54.2%（超越 CoT）
- **可接受**: 總準確率 ≥ 54.2%（持平 CoT）

### 後續步驟

1. **如果找到最佳設定**: 在完整 500 題測試集上驗證
2. **如果所有設定都失敗**: 
   - 考慮動態壓縮（根據文本長度調整）
   - 考慮選擇性壓縮（只壓縮長文本）
   - 分析為何 CoN 無法同時處理 B 類和 C 類

3. **如果結果接近**: 考慮其他因素
   - 推理時間
   - Token 成本
   - 實際部署可行性

## 📚 相關文件

- `prompts/con/README.md` - CoN Prompt 詳細說明
- `analysis_oracle/BC_TESTSET_README.md` - B+C 測試集說明
- `analysis_oracle/COMPREHENSIVE_SUMMARY.md` - 完整分析報告
- `analysis_oracle/TEXT_LENGTH_ANALYSIS.md` - 文本長度分析

