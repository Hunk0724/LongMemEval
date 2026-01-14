# 🎯 如何比較不同 CoN 版本的結果

## 📋 背景說明

### 測試集組成

`longmemeval_oracle_bc_only.json` (166 題) 包含：
- **原 B 類（90 題）**: CoT✓ CoN_origin✗ - 原本 CoN 因資訊遺失而答錯
- **原 C 類（76 題）**: CoT✗ CoN_origin✓ - 原本 CoN 因長文本處理而答對

### 比較目標

測試不同 CoN prompt（如 3500_4k）是否能：
1. **減少資訊遺失** - 讓原 B 類的題目答對
2. **保持長文本處理能力** - 讓原 C 類的題目繼續答對

### 成功標準

| 準確率 | 說明 |
|--------|------|
| **100%** | 理想：B 類和 C 類都答對 |
| **> 54.2%** | 成功：超越 CoT 基準線 |
| **54.2%** | 持平：與 CoT 相同（只答對 B 類） |
| **45.8%** | 失敗：與 CoN_origin 相同（只答對 C 類） |

---

## 🚀 快速比較（推薦）

### 一鍵比較所有版本

```bash
./compare_con_quick.sh
```

**輸出範例**：

```
B+C 測試集準確率比較（166 題）
================================================================================
版本                      正確       總題數     準確率          說明
--------------------------------------------------------------------------------
CoT（基準線）              90         166        54.2%          只答對原 B 類（90 題）
CoN_3500_4k               120        166        72.3%          ✅ 顯著優於 CoT
CoN_2500_3k               105        166        63.3%          ✓ 略優於 CoT
CoN_origin                76         166        45.8%          ✗ 低於 CoT

🏆 最佳版本: CoN_3500_4k (72.3%)

📊 目標達成情況:
   - CoT 基準線: 54.2% (90/166)
   - 最佳 CoN: 72.3%
   ✅ 超越 CoT 基準線 +18.1%
```

---

## 📊 詳細比較

### 方法 1: 查看按問題類型的統計

```bash
python3 analysis_oracle/compare_bc_accuracy.py \
  --results evaluation_logs/oracle_bc_fullhistory_none/llama3.1-8b-128k/*/*.jsonl \
  --detailed
```

### 方法 2: 手動指定檔案

```bash
python3 analysis_oracle/compare_bc_accuracy.py \
  --results \
    evaluation_logs/oracle_bc_fullhistory_none/llama3.1-8b-128k/cot/..._eval.jsonl \
    evaluation_logs/oracle_bc_fullhistory_none/llama3.1-8b-128k/con/...con3500_4k..._eval.jsonl \
    evaluation_logs/oracle_bc_fullhistory_none/llama3.1-8b-128k/con/...con2500_3k..._eval.jsonl \
  --names "CoT" "CoN_3500-4k" "CoN_2500-3k"
```

---

## 🔍 如何解讀結果

### 情況 1: 準確率 100%（理想）

```
CoN_3500_4k: 166/166 = 100%
```

**解讀**：
- ✅ B 類 90 題全對（沒有資訊遺失）
- ✅ C 類 76 題全對（保持長文本處理能力）
- ✅ 找到了完美的壓縮程度！

**下一步**：在完整測試集（500 題）上驗證

---

### 情況 2: 準確率 > 54.2%（成功）

```
CoN_3500_4k: 120/166 = 72.3%
```

**解讀**：
- ✅ 超越 CoT 基準線（54.2%）
- ✅ 部分 B 類答對了（減少資訊遺失）
- ✅ 大部分 C 類仍答對（保持長文本處理能力）
- ✅ 找到了更好的壓縮程度！

**下一步**：
1. 分析還有哪些題目答錯（可能需要進一步調整）
2. 在完整測試集（500 題）上驗證

---

### 情況 3: 準確率 ≈ 54.2%（持平）

```
CoN_3500_4k: 92/166 = 55.4%
```

**解讀**：
- ○ 與 CoT 基準線接近
- ○ 可能：B 類大部分答對，C 類部分答錯
- ○ 或：B 類和 C 類都有部分改善

**下一步**：
1. 使用 `--detailed` 查看按問題類型的分布
2. 嘗試其他壓縮程度

---

### 情況 4: 準確率 < 54.2%（失敗）

```
CoN_3500_4k: 80/166 = 48.2%
```

**解讀**：
- ✗ 未達到 CoT 基準線
- ✗ 可能：B 類改善不多，C 類反而變差
- ✗ 這個壓縮程度不理想

**下一步**：
1. 嘗試其他壓縮程度（更輕或更重）
2. 檢查是否有其他問題（模型、prompt 格式等）

---

## 📈 完整工作流程範例

### 步驟 1: 執行多個 CoN 實驗

```bash
# CoN 3500-4k
./run_experiment.sh -d oracle_bc -m fullhistory --model llama3.1:8b-128k -t con \
  --con-prompt prompts/con/3500_4k.txt --skip-retrieval

# CoN 2500-3k
./run_experiment.sh -d oracle_bc -m fullhistory --model llama3.1:8b-128k -t con \
  --con-prompt prompts/con/2500_3k.txt --skip-retrieval

# CoN 1500-2k
./run_experiment.sh -d oracle_bc -m fullhistory --model llama3.1:8b-128k -t con \
  --con-prompt prompts/con/1500_2k.txt --skip-retrieval
```

### 步驟 2: 快速比較

```bash
./compare_con_quick.sh
```

### 步驟 3: 查看詳細統計

```bash
python3 analysis_oracle/compare_bc_accuracy.py \
  --results evaluation_logs/oracle_bc_fullhistory_none/llama3.1-8b-128k/con/*_eval.jsonl \
  --detailed
```

### 步驟 4: 選擇最佳版本並在完整測試集上驗證

```bash
# 假設 3500_4k 表現最好
./run_experiment.sh -d oracle -m fullhistory --model llama3.1:8b-128k -t con \
  --con-prompt prompts/con/3500_4k.txt --skip-retrieval
```

---

## 💡 常見問題

### Q1: 為什麼只看準確率就夠了？

**A**: 因為測試集已經是 B+C 類，準確率直接反映了：
- B 類改善程度（減少資訊遺失）
- C 類保持程度（維持長文本處理能力）

不需要再細分 A、B、C、D 類。

### Q2: 如果想知道具體是哪些題目答對/答錯？

**A**: 使用 `--detailed` 參數查看按問題類型的分布：

```bash
python3 analysis_oracle/compare_bc_accuracy.py \
  --results evaluation_logs/.../con/*_eval.jsonl \
  --detailed
```

### Q3: 如果多個 CoN 版本準確率接近，如何選擇？

**A**: 考慮其他因素：
1. **推理時間** - 更短的 prompt 推理更快
2. **穩定性** - 查看按問題類型的分布是否均衡
3. **成本** - 更短的 prompt 成本更低

### Q4: 檔名中的 `_con3500_4k` 是什麼意思？

**A**: 這是 CoN prompt 的標識：
- `con3500_4k` = 使用 `prompts/con/3500_4k.txt`
- `conorigin` = 使用 `prompts/con/origin.txt`
- 系統自動從 prompt 檔名提取並加入檔名中

---

## 📚 相關文件

- `RUN_CON_EXPERIMENTS.md` - 如何執行實驗
- `prompts/con/README.md` - CoN Prompt 說明
- `analysis_oracle/BC_TESTSET_README.md` - B+C 測試集說明
- `COMPARE_CON_VERSIONS.md` - 進階比較方法（含 A、B、C、D 分類）

