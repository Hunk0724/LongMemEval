# 🚀 執行 CoN 壓縮程度實驗

## 📋 實驗設計

**核心原則**: 保持 CoN prompt 內容完全一致，僅改變輸出長度限制，以純粹測試長度對準確率的影響。

### Prompt 差異對比

所有 prompt 的基礎內容相同：
```
I will give you a chat history between you and a user, as well as a question from the user. 
Write reading notes to extract all the relevant user information relevant to answering the answer. 
If no relevant information is found, just output "empty".
```

**唯一差異**：長度限制

| Prompt 檔案 | 長度限制 |
|------------|---------|
| `origin.txt` | 無限制（實際 ~500 tokens） |
| `light_4k.txt` | **3000-4000 tokens** |
| `medium_2k.txt` | **1500-2000 tokens** |
| `heavy_500.txt` | **300-500 tokens** |

## 🎯 使用 B+C 測試集（166 題）

### 為什麼使用 B+C 測試集？

- **B 類（90 題）**: CoT✓ CoN✗ - 測試是否能減少資訊遺失
- **C 類（76 題）**: CoT✗ CoN✓ - 測試是否能保持長文本處理能力
- **時間節省**: 67%（166 題 vs 500 題）
- **聚焦關鍵**: 排除 A 類（兩者都對）和 D 類（兩者都錯）

## 📝 執行指令

### 實驗 1: 輕度壓縮（3K-4K tokens）

```bash
./run_experiment.sh -d oracle_bc -m fullhistory --model llama3.1:8b-128k -t con \
  --con-prompt prompts/con/light_4k.txt --skip-retrieval
```

**預期**:
- B 類準確率: ↑（減少資訊遺失）
- C 類準確率: 保持高（仍能處理長文本）
- 總準確率: > 54.2%（超越 CoT）

---

### 實驗 2: 中度壓縮（1.5K-2K tokens）

```bash
./run_experiment.sh -d oracle_bc -m fullhistory --model llama3.1:8b-128k -t con \
  --con-prompt prompts/con/medium_2k.txt --skip-retrieval
```

**預期**:
- B 類準確率: ↑（部分減少資訊遺失）
- C 類準確率: 保持或略降
- 總準確率: ≥ 54.2%（持平或超越 CoT）

---

### 實驗 3: 重度壓縮（300-500 tokens）

```bash
./run_experiment.sh -d oracle_bc -m fullhistory --model llama3.1:8b-128k -t con \
  --con-prompt prompts/con/heavy_500.txt --skip-retrieval
```

**已知結果**（完整測試集）:
- B 類準確率: 0%
- C 類準確率: 100%
- 總準確率: 45.8%

---

## 📊 分析結果

### 查看輸出檔案

```bash
# 查看生成的檔案（按時間排序）
ls -lht generation_logs/oracle_bc_fullhistory_none/llama3.1-8b-128k/con/

# 查看評估結果
ls -lht evaluation_logs/oracle_bc_fullhistory_none/llama3.1-8b-128k/con/
```

### 使用分析工具

```bash
# 比較不同壓縮程度（需要指定正確的檔案）
python3 analysis_oracle/compare_cot_con.py \
  --cot-result evaluation_logs/oracle_bc_fullhistory_none/llama3.1-8b-128k/cot/..._eval.jsonl \
  --con-result evaluation_logs/oracle_bc_fullhistory_none/llama3.1-8b-128k/con/..._eval.jsonl
```

### 預期結果表格

| 實驗組 | B 類準確率 | C 類準確率 | 總準確率 | 平均輸出長度 |
|--------|-----------|-----------|---------|-------------|
| CoT（對照） | 100% | 0% | 54.2% | ~6K-7K tokens |
| CoN_light | ？ | ？ | ？ | ~3K-4K tokens |
| CoN_medium | ？ | ？ | ？ | ~1.5K-2K tokens |
| CoN_heavy | 0% | 100% | 45.8% | ~300-500 tokens |

## ⚠️ 重要注意事項

### 1. 使用 `--skip-retrieval`

因為使用 `oracle fullhistory` 模式，檢索結果相同，後續實驗應該跳過檢索：

```bash
./run_experiment.sh ... --skip-retrieval
```

### 2. 輸出檔案命名

所有實驗的輸出都在同一目錄，但檔案名稱包含時間戳：

```
generation_logs/oracle_bc_fullhistory_none/llama3.1-8b-128k/con/
├── longmemeval_oracle_bc_only_testlog_..._20241216-1200.jsonl  (light_4k)
├── longmemeval_oracle_bc_only_testlog_..._20241216-1230.jsonl  (medium_2k)
└── longmemeval_oracle_bc_only_testlog_..._20241216-1300.jsonl  (heavy_500)
```

**建議**: 記錄每次執行的時間，以便後續分析時對應正確的檔案。

### 3. 確認 Prompt 載入

執行時會顯示：
```
✅ 已載入 CoN prompt: prompts/con/light_4k.txt
```

### 4. 查看 Prompt 內容

```bash
# 查看所有 prompt
cat prompts/con/origin.txt
cat prompts/con/light_4k.txt
cat prompts/con/medium_2k.txt
cat prompts/con/heavy_500.txt
```

## 🎓 成功標準

- **理想**: 找到一個長度設定，使得 B 類和 C 類都能答對（總準確率 100%）
- **次佳**: 總準確率 > 54.2%（超越 CoT）
- **可接受**: 總準確率 ≥ 54.2%（持平 CoT）

## 📈 後續步驟

### 如果找到最佳設定

在完整測試集（500 題）上驗證：

```bash
./run_experiment.sh -d oracle -m fullhistory --model llama3.1:8b-128k -t con \
  --con-prompt prompts/con/[最佳設定].txt --skip-retrieval
```

### 如果所有設定都失敗

考慮：
1. **動態長度**: 根據輸入文本長度調整輸出長度
2. **選擇性壓縮**: 只對長文本使用 CoN
3. **混合策略**: 根據問題類型選擇是否使用 CoN

## 📚 相關文件

- `prompts/con/README.md` - CoN Prompt 詳細說明
- `analysis_oracle/BC_TESTSET_README.md` - B+C 測試集說明
- `CON_EXPERIMENT_GUIDE.md` - 完整實驗指南
- `analysis_oracle/COMPREHENSIVE_SUMMARY.md` - 分析報告

