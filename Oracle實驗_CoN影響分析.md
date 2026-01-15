# Oracle 實驗：CoN 影響分析

## 🔍 重要發現

您的觀察非常正確！**Oracle 實驗中使用 `-t con` 確實會執行 CoN 壓縮**！

---

## 📊 當前 Oracle 實驗配置

### 您已執行的實驗

```bash
./run_experiment.sh -d oracle -m fullhistory --model llama3.1:8b-128k -t con
```

**實際設定**：
- `METHOD`: `fullhistory`
- `RETRIEVER_TYPE`: `orig-session`（在 run_generation.py 中）
- `COT`: `true`
- `CON`: `true` ← **重要！CoN 會執行**
- `TOPK`: `1000`（實際上是所有 evidence sessions）

---

## ⚠️ CoN 在 Oracle 中的影響

### CoN 執行流程（Full History 模式）

```python
# src/generation/run_generation.py, line 197-225

if con:  # 如果 con=true
    for i, cur_item in enumerate(retrieved_chunks):  # 對每個 session
        # 調用 LLM 提取摘要
        con_prompt = """
        Write reading notes to extract all the relevant user information 
        relevant to answering the answer. If no relevant information is 
        found, just output "empty".
        
        Chat History:
        Session Date: {session_date}
        Session Content: {session_content}
        
        Question Date: {question_date}
        Question: {question}
        
        Extracted note (information relevant to answering the question):
        """
        
        cur_note = llm.generate(con_prompt)
        chunk_entry_con = {'session_summary': cur_note}
        retrieved_chunks_with_notes.append((chunk_date, chunk_entry_con))
```

### 關鍵問題

**Oracle 數據集的特性**：
- 只包含**正確的 evidence sessions**
- 每個 session 都是回答問題的關鍵資訊

**CoN 的風險**：
1. ❌ **語意遺失**：LLM 可能無法完美保留原文本的語意
2. ❌ **關鍵資訊遺失**：壓縮過程可能丟失重要細節
3. ❌ **上下文遺失**：對話的連貫性可能被破壞
4. ❌ **時間資訊遺失**：「從 X 變成 Y」可能只保留「Y」

---

## 🎯 建議的對照實驗

### 必做：Oracle + CoT（無 CoN）

```bash
./run_experiment.sh -d oracle -m fullhistory --model llama3.1:8b-128k -t cot
```

**目的**：
- 確認 CoN 是否造成資訊遺失
- 建立 Oracle 的真實上限

**預期**：
- 如果 Oracle (cot) 準確率 > Oracle (con)
  - **證明 CoN 造成了資訊遺失**
  - 這是非常重要的發現！

- 如果 Oracle (cot) 準確率 ≈ Oracle (con)
  - CoN 沒有明顯負面影響
  - 但仍然增加了成本（額外 LLM 調用）

---

## 📊 完整 Oracle 實驗對比

| 實驗 | CoT | CoN | 目的 | 路徑 |
|------|-----|-----|------|------|
| **Oracle (con)** | ✅ | ✅ | 已完成 | `fullhistory_fullhistory_none/.../con/` |
| **Oracle (cot)** | ✅ | ❌ | **建議執行** | `fullhistory_fullhistory_none/.../cot/` |
| **Oracle (direct)** | ❌ | ❌ | 可選 | `fullhistory_fullhistory_none/.../direct/` |

---

## 🔍 為什麼這個對比很重要

### 1. 確認 CoN 的真實影響

**如果 Oracle (cot) > Oracle (con)**：
```
Oracle (cot):  80% 準確率
Oracle (con):  75% 準確率
差異:          5%

結論：CoN 造成了 5% 的準確率損失（在只有正確證據的情況下）
```

這意味著：
- CoN 的語意保留能力不完美
- 即使在理想情況下（只有正確證據），CoN 仍會造成資訊遺失

### 2. 影響 RAG 實驗的解讀

**當前的 RAG 實驗**：
```bash
# 您已執行的
./run_experiment.sh -d s -m rag -r stella -e userfact -g turn -k 50 -t con

# 準確率假設：50%
```

**如果 Oracle (con) < Oracle (cot)**：
```
RAG (con):     50% 準確率
Oracle (con):  75% 準確率
Oracle (cot):  80% 準確率

分析：
- RAG 與 Oracle 的差距：80% - 50% = 30%
  - 其中 5% 是 CoN 造成的
  - 其中 25% 是檢索錯誤 + 噪音造成的

- 如果 RAG 也不用 CoN：
  - 預期準確率：50% + 5% = 55%
```

### 3. 確認「是否有維持原文本的語意」

這正是您提出的核心問題！

**CoN 的理想目標**：
```
原文本（100 tokens）→ CoN 壓縮 → 摘要（20 tokens）
語意保留率：100%
```

**CoN 的實際表現**（需要驗證）：
```
原文本（100 tokens）→ CoN 壓縮 → 摘要（20 tokens）
語意保留率：95%？ 90%？ 85%？

如果 Oracle (cot) vs Oracle (con) 顯示準確率差異，
就能估算語意保留率！
```

---

## 📋 實驗執行計劃

### 階段 1：執行 Oracle (cot)

```bash
./run_experiment.sh -d oracle -m fullhistory --model llama3.1:8b-128k -t cot
```

**預期輸出路徑**：
```
generation_logs/fullhistory_fullhistory_none/llama3.1-8b-128k/cot/
```

**不會與現有實驗衝突**（現有的是 `.../con/`）

---

### 階段 2：對比分析

```bash
python3 src/evaluation/compare_experiments.py \
  --ref data/longmemeval_oracle.json \
  --inputs \
    "Oracle(con):generation_logs/fullhistory_fullhistory_none/llama3.1-8b-128k/con/xxx.jsonl" \
    "Oracle(cot):generation_logs/fullhistory_fullhistory_none/llama3.1-8b-128k/cot/xxx.jsonl" \
  --output_dir comparison_results/oracle_con_vs_cot
```

---

### 階段 3：詳細錯誤分析

如果發現 `Oracle (cot) > Oracle (con)`，進行詳細分析：

```bash
# 找出 Oracle (con) 答錯但 Oracle (cot) 答對的案例
python3 src/evaluation/export_error_cases.py \
  --eval_file generation_logs/fullhistory_fullhistory_none/llama3.1-8b-128k/con/xxx.eval-results-gpt-4o-mini \
  --gen_file generation_logs/fullhistory_fullhistory_none/llama3.1-8b-128k/con/xxx.jsonl \
  --ref_file data/longmemeval_oracle.json \
  --output_file analysis_results/oracle_con_errors.jsonl
```

然後手動檢查這些案例的 CoN 摘要，看是否有語意遺失。

---

## 🔬 預期發現

### 情況 A：CoN 造成明顯損失

```
Oracle (cot):  80% 準確率
Oracle (con):  75% 準確率
差異:          5%
```

**結論**：
- ❌ CoN 的語意保留能力不足
- ❌ 即使在理想情況下（只有正確證據），仍會造成資訊遺失
- 💡 **不建議使用 CoN**（論文也沒用）

**影響**：
- 您之前的 RAG (con) 實驗可能低估了真實性能
- 需要重新執行 RAG (cot) 來獲得公平對比

---

### 情況 B：CoN 沒有明顯影響

```
Oracle (cot):  80% 準確率
Oracle (con):  79.5% 準確率
差異:          0.5%（統計誤差範圍內）
```

**結論**：
- ✅ CoN 的語意保留能力良好
- ⚠️ 但仍然增加了成本（額外 LLM 調用）

**影響**：
- CoN 可以作為一個可選的優化（壓縮 tokens）
- 但考慮到成本，可能不值得

---

### 情況 C：CoN 反而更好（不太可能）

```
Oracle (cot):  78% 準確率
Oracle (con):  80% 準確率
差異:          +2%
```

**結論**：
- ✅ CoN 的「針對性提取」反而幫助模型聚焦
- ✅ 過濾掉無關資訊的效果 > 資訊遺失的負面影響

**影響**：
- 這將是一個意外的發現
- 但考慮到 Oracle 只有正確證據，這種情況不太可能

---

## 💡 關鍵洞察

### 您提出的核心問題

> "我也不確定經過 con 後的文本，它們'是否有維持原文本的語意'，這個'是否有維持原文本的語意'似乎就是壓縮的重點，讓 question 能夠拿到必要的資訊來回答"

**這正是 CoN 的核心挑戰！**

**理想的壓縮**：
```
原文本：
"I've been listening to audiobooks during my daily commute, 
which takes 45 minutes each way."

CoN 摘要：
"The user's daily commute is 45 minutes each way."

語意保留：✅ 100%
```

**有問題的壓縮**：
```
原文本：
"I used to commute 30 minutes, but I moved to a new place. 
Now my commute is 45 minutes each way."

CoN 摘要：
"The user's commute is 45 minutes each way."

語意保留：❌ 70%（遺失了「從 30 分鐘變成 45 分鐘」的變化資訊）
```

---

## 🎯 行動建議

### 立即執行

```bash
./run_experiment.sh -d oracle -m fullhistory --model llama3.1:8b-128k -t cot
```

**理由**：
1. ✅ 確認 CoN 的真實影響
2. ✅ 建立 Oracle 的真實上限
3. ✅ 為 RAG 實驗提供更準確的參考基準
4. ✅ 驗證「語意保留」的假設

---

### 對比分析

執行完成後，比較：
- Oracle (con) vs Oracle (cot)
- 如果有差異，分析錯誤案例

---

### 根據結果決定後續

**如果 CoN 造成損失**：
- 重新執行所有 RAG 實驗（使用 `-t cot`）
- 更新實驗結論

**如果 CoN 沒有影響**：
- 當前的實驗結果仍然有效
- 但考慮到成本，仍然不建議使用 CoN

---

## 📊 完整實驗矩陣（更新）

| 實驗 | Dataset | Method | Expansion | Reading | 狀態 | 目的 |
|------|---------|--------|-----------|---------|------|------|
| **Oracle (con)** | oracle | fullhistory | none | con | ✅ 已完成 | 當前上限 |
| **Oracle (cot)** | oracle | fullhistory | none | cot | 🔲 **建議執行** | **真實上限** |
| **RAG Baseline (cot)** | s | rag | none | cot | 🔲 需要執行 | 基準線 |
| **RAG +UserFact (cot)** | s | rag | userfact | cot | 🔲 需要執行 | 論文最佳 |
| **RAG +UserFact (con)** | s | rag | userfact | con | ✅ 已完成 | 壓縮版本 |

---

## 🎯 總結

### 您的觀察完全正確

1. ✅ Oracle 實驗確實使用了 CoN
2. ✅ CoN 可能造成語意遺失
3. ✅ 需要執行 Oracle (cot) 來確認真實上限
4. ✅ 這是一個非常重要的對照實驗

### 建議立即執行

```bash
./run_experiment.sh -d oracle -m fullhistory --model llama3.1:8b-128k -t cot
```

這將幫助您：
- 確認 CoN 的真實影響
- 驗證「語意保留」的假設
- 為所有實驗提供更準確的參考基準

**這是一個非常關鍵的實驗！** 🎯

