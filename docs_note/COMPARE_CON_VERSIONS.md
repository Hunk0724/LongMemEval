# 比較不同 CoN 版本的結果

## 🎯 使用場景

當您執行了多個不同 CoN prompt 的實驗後，需要比較它們與 CoT 的表現差異。

## 📝 執行步驟

### 1. 找到評估結果檔案

```bash
# 查看 CoT 結果
ls -lht evaluation_logs/oracle_bc_fullhistory_none/llama3.1-8b-128k/cot/

# 查看 CoN 結果（會有多個不同 prompt 的版本）
ls -lht evaluation_logs/oracle_bc_fullhistory_none/llama3.1-8b-128k/con/
```

### 2. 使用比較腳本

#### 方法 A: 比較 CoT vs 單一 CoN 版本

```bash
python3 analysis_oracle/compare_cot_con.py \
  --cot-result evaluation_logs/oracle_bc_fullhistory_none/llama3.1-8b-128k/cot/longmemeval_oracle_bc_only.json_testlog_..._eval.jsonl \
  --con-result evaluation_logs/oracle_bc_fullhistory_none/llama3.1-8b-128k/con/longmemeval_oracle_bc_only.json_testlog_...con3500_4k..._eval.jsonl
```

#### 方法 B: 比較 CoT vs 多個 CoN 版本（推薦）

```bash
python3 analysis_oracle/compare_multiple_con.py \
  --cot-result evaluation_logs/oracle_bc_fullhistory_none/llama3.1-8b-128k/cot/longmemeval_oracle_bc_only.json_testlog_..._eval.jsonl \
  --con-results \
    evaluation_logs/oracle_bc_fullhistory_none/llama3.1-8b-128k/con/longmemeval_oracle_bc_only.json_testlog_...conorigin..._eval.jsonl \
    evaluation_logs/oracle_bc_fullhistory_none/llama3.1-8b-128k/con/longmemeval_oracle_bc_only.json_testlog_...con3500_4k..._eval.jsonl \
    evaluation_logs/oracle_bc_fullhistory_none/llama3.1-8b-128k/con/longmemeval_oracle_bc_only.json_testlog_...con2500_3k..._eval.jsonl \
  --con-names "CoN_origin" "CoN_3500-4k" "CoN_2500-3k"
```

**注意**: 如果不指定 `--con-names`，腳本會自動從檔名中提取 CoN 版本名稱。

### 3. 使用萬用字元簡化指令

```bash
# 設定變數
EVAL_DIR="evaluation_logs/oracle_bc_fullhistory_none/llama3.1-8b-128k"

# 找到 CoT 結果（最新的）
COT_RESULT=$(ls -t ${EVAL_DIR}/cot/*_eval.jsonl | head -1)

# 找到所有 CoN 結果
CON_RESULTS=$(ls -t ${EVAL_DIR}/con/*_eval.jsonl)

# 執行比較
python3 analysis_oracle/compare_multiple_con.py \
  --cot-result "$COT_RESULT" \
  --con-results $CON_RESULTS
```

## 📊 輸出結果

### 1. 比較表格

```
類別                 說明                            CoN_origin      CoN_3500-4k     CoN_2500-3k    
----------------------------------------------------------------------------------------------------
A_Easy               兩者都對                         258             270             265            
B_InfoLoss           CoT✓ CoN✗（資訊遺失）             90              60              75             
C_StructureGain      CoT✗ CoN✓（結構獲益）             76              80              78             
D_Hard               兩者都錯                         76              56              58             
----------------------------------------------------------------------------------------------------
總計                                                  500             466             476            
準確率                                                66.8%           75.1%           72.1%          
```

### 2. 詳細統計

每個 CoN 版本會顯示：
- 各類別的題數和百分比
- 按問題類型的分布

### 3. 輸出檔案

會在 `analysis_oracle/` 目錄下生成：

```
CoN_origin_A_Easy_questions.jsonl
CoN_origin_B_InfoLoss_questions.jsonl
CoN_origin_C_StructureGain_questions.jsonl
CoN_origin_D_Hard_questions.jsonl

CoN_3500-4k_A_Easy_questions.jsonl
CoN_3500-4k_B_InfoLoss_questions.jsonl
...
```

## 🔍 分析重點

### 觀察指標

1. **B 類（資訊遺失）變化**:
   - 如果 B 類減少 → CoN 壓縮程度改善，減少資訊遺失
   - 目標：B 類越少越好

2. **C 類（結構獲益）變化**:
   - 如果 C 類保持或增加 → CoN 仍能處理長文本
   - 目標：C 類保持高水平

3. **總準確率**:
   - 計算公式：(A 類 + C 類) / 總題數
   - 目標：> 54.2%（超越 CoT）

### 理想結果

| 類別 | CoT | CoN_origin | CoN_3500-4k（理想） |
|------|-----|-----------|-------------------|
| A 類 | 258 | 258 | 258+ |
| **B 類** | 0 | **90** | **↓ 接近 0** |
| **C 類** | 0 | **76** | **↑ 保持 76** |
| D 類 | 76 | 76 | 76 |
| **準確率** | 54.2% | 45.8% | **> 54.2%** |

## 💡 使用範例

### 完整流程

```bash
# 1. 執行實驗
./run_experiment.sh -d oracle_bc -m fullhistory --model llama3.1:8b-128k -t con \
  --con-prompt prompts/con/3500_4k.txt --skip-retrieval

# 2. 等待實驗完成

# 3. 找到評估結果
EVAL_DIR="evaluation_logs/oracle_bc_fullhistory_none/llama3.1-8b-128k"
ls -lht ${EVAL_DIR}/con/

# 4. 比較結果
python3 analysis_oracle/compare_multiple_con.py \
  --cot-result ${EVAL_DIR}/cot/longmemeval_oracle_bc_only.json_testlog_top1000context_jsonformat_useronlyfalse_20241216-XXXX_eval.jsonl \
  --con-results \
    ${EVAL_DIR}/con/longmemeval_oracle_bc_only.json_testlog_top1000context_jsonformat_useronlyfalse_conorigin_20241216-XXXX_eval.jsonl \
    ${EVAL_DIR}/con/longmemeval_oracle_bc_only.json_testlog_top1000context_jsonformat_useronlyfalse_con3500_4k_20241216-XXXX_eval.jsonl \
  --con-names "CoN_origin" "CoN_3500-4k"
```

## ⚠️ 注意事項

1. **檔名中的 CoN prompt 標記**: 
   - 新版本的檔名會包含 `_conXXX`，例如 `_con3500_4k`
   - 這讓您可以輕鬆識別使用了哪個 prompt

2. **確保使用相同測試集**:
   - 所有比較的結果都應該來自相同的測試集（oracle_bc）
   - 檔名中應該都包含 `longmemeval_oracle_bc_only.json`

3. **時間戳對應**:
   - 記錄每次實驗的執行時間
   - 使用 `ls -lht` 按時間排序，確認對應關係

4. **自動提取 CoN 版本名稱**:
   - 如果不指定 `--con-names`，腳本會從檔名中自動提取
   - 檔名格式：`..._con<版本名稱>_testlog_...`
   - 提取結果：`CoN_<版本名稱>`

## 📚 相關工具

- `compare_cot_con.py` - 比較單一 CoT vs CoN
- `compare_multiple_con.py` - 比較 CoT vs 多個 CoN（本文件）
- `analyze_info_loss.py` - 深入分析 B 類（資訊遺失）
- `analyze_structure_gain.py` - 深入分析 C 類（結構獲益）

