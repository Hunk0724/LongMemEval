# 實驗方法驗證與確認

## 1. Assistant-Side-Indexing=False（原始論文方法）

### 您的理解

> 只索引 user turn，檢索時不會考慮到 assistant turn 的內容，但是仍然會把檢索回來的 user turn 其對應的 assistant turn 也拿到，而在生成時，不確定 CoN 摘要每個檢索文本與 useronly=true or false 來決定要把檢索到的內容是否過濾掉 assistant turn 的內容，哪一個先做

### 驗證結果：✅ 正確

根據代碼驗證：

#### 檢索階段（`src/retrieval/run_retrieval.py`）

**Session 粒度**（第 332-338 行）：
```python
if assistant_side_indexing:
    text = ' '.join([interact['content'] for interact in data])  # 索引所有 turns
else:
    text = ' '.join([interact['content'] for interact in data if interact['role'] == 'user'])  # 只索引 user turns
```

**Turn 粒度**（第 356-380 行）：
```python
if assistant_side_indexing:
    corpus.append(turn['content'])  # 索引所有 turns（user + assistant）
    ids.append(sess_id + '_' + str(i_turn+1) + '_' + turn['role'])
else:
    if turn['role'] == 'user':  # 只索引 user turns
        corpus.append(turn['content'])
        ids.append(sess_id + '_' + str(i_turn+1))
```

**結論**：`assistant-side-indexing=False` 時，確實只索引 user turn。

#### 生成階段（`src/generation/run_generation.py`）

**處理流程順序**：

1. **首先：檢索並獲取完整數據**（第 108-223 行）
   - 從 `haystack_sessions` 中獲取完整的 session/turn 數據
   - 對於 Turn 粒度，自動擴展成 round（第 158-166 行）：
     ```python
     # automatically expand turn into round
     cur_round_data = [corpusid2entry[converted_corpus_id][converted_turn_id]]
     converted_next_turn_id = converted_turn_id + 1
     if converted_next_turn_id < len(corpusid2entry[converted_corpus_id]):
         cur_round_data.append(corpusid2entry[converted_corpus_id][converted_next_turn_id])
     ```

2. **然後：根據 useronly 過濾**（第 178-179, 185-196 行）
   - **Turn 粒度**（第 178-179 行）：
     ```python
     if useronly and not merge_key_expansion_into_value == 'replace':
         retrieved_chunks = [x for x in retrieved_chunks if x[-1]['role'] == 'user']
     ```
   - **Session 粒度**（第 185-196 行）：
     ```python
     if useronly:
         retrieved_chunks.append((date, [x for x in session if x['role'] == 'user']))
     else:
         retrieved_chunks.append((date, session))
     ```

3. **接著：應用 CoN（如果啟用）**（第 251-309 行）
   - 對 `retrieved_chunks` 進行摘要處理
   - 無論 useronly 是什麼，CoN 都對已經過濾後的 chunks 進行處理

4. **最後：按時間戳排序**（第 308-309 行）
   ```python
   # sort sessions by their dates
   retrieved_chunks.sort(key=lambda x: x[0])
   ```

**結論**：
- ✅ 檢索回來的 user turn 會自動帶上對應的 assistant turn（Turn 粒度自動擴展成 round）
- ✅ **處理順序**：檢索 → useronly 過濾 → CoN 摘要 → 時間排序
- ✅ useronly 在 CoN 之前執行

### 關於您提到的「未實作部分」

1. **Index Expansion（key=value + userfact）**：
   - ✅ 確認：目前實作了 key=value（`merge_key_expansion_into_value='none'`）
   - ✅ 確認：論文中的 userfact 擴展未實作

2. **Time-Aware Query Expansion**：
   - ✅ 確認：未實作
   - ✅ 但有實作時間排序（第 308-309 行）：`retrieved_chunks.sort(key=lambda x: x[0])`

## 2. Single-Session-Assistant 問題的發現

### 您的理解

> 透過如原始論文程式碼的方式去實驗後，發現在 single-session-assistant 這個類型的問題，只有這類型的問題會 evidence 有可能在 assistant turn，所以我們才會發現檢索評估上此問題的表現比較奇怪

### 驗證結果：✅ 完全正確

根據數據集分析（`data/longmemeval_s_cleaned.json`）：

| 問題類型 | 總問題數 | User Turn Evidence | Assistant Turn Evidence | User Evidence 比例 |
|---------|---------|-------------------|----------------------|------------------|
| knowledge-update | 78 | 144 | 0 | **100.00%** |
| multi-session | 133 | 326 | 1 | **99.69%** |
| **single-session-assistant** | **56** | **5** | **51** | **8.93%** |
| single-session-preference | 30 | 44 | 0 | **100.00%** |
| single-session-user | 70 | 64 | 2 | **96.97%** |
| temporal-reasoning | 133 | 259 | 0 | **100.00%** |

**結論**：
- ✅ **只有 `single-session-assistant` 的 evidence 主要在 assistant turn（91.07%）**
- ✅ 其他所有問題類型的 evidence 幾乎都在 user turn（96-100%）

### 為什麼檢索評估表現奇怪？

根據 `src/retrieval/run_retrieval.py` 第 511 行：

```python
correct_docs = list(set([doc_id for doc_id in corpus_ids if "answer" in doc_id]))
```

**問題**：
- 對於 `assistant-side-indexing=False`，只索引 user turn
- 但 `single-session-assistant` 的 evidence 在 assistant turn
- 因此 `correct_docs` 會包含 `answer_` 前綴的 session，但實際上這個 session 的 **user turn 沒有 evidence**
- 導致檢索評估的 `recall_all` 計算不準確

### QA 表現的可能性

> 雖然 query 跟這些題目的 user turn 可能剛好有相關聯，有機會讓是 evidence 的 assistant turn 的內容能被使用到

**驗證**：
- ✅ Turn 粒度：自動擴展成 round，檢索到 user turn 會帶上 assistant turn（第 158-166 行）
- ✅ Session 粒度：檢索到 session 會包含所有 turns（如果 `useronly=false`）
- ✅ 因此，即使只索引 user turn，如果 user turn 與 query 相關，對應的 assistant turn 也會被包含在 context 中
- ✅ 從而有機會回答正確

## 3. Assistant-Side-Indexing=True 實驗

### 您的理解

> 試試看我認為的 assistant 的內容也能被索引的實驗

### 驗證結果：✅ 實驗設計合理

**目的**：
- 對於 `single-session-assistant` 問題，直接索引 assistant turn 的內容
- 期望提升檢索和 QA 表現

**實驗設定**：

#### Session 粒度
- **User-Only 索引**：
  - Embedding = 所有 user turn 內容的連接
  - 候選項數量 = N 個 sessions
  
- **Assistant-Side-Indexing**：
  - Embedding = 所有 turns（user + assistant）內容的連接
  - 候選項數量 = N 個 sessions（相同）
  - **優勢**：對於 `single-session-assistant` 問題，可以直接匹配到包含 assistant evidence 的 session

#### Turn 粒度
- **User-Only 索引**：
  - 每個 user turn 單獨索引
  - 候選項數量 = user turn 數量
  
- **Assistant-Side-Indexing**：
  - 每個 turn（user + assistant）都單獨索引
  - 候選項數量 ≈ 2 × user turn 數量
  - **問題**：對於 evidence 在 user turn 的問題（大多數），增加了大量無關的 assistant turn 候選項，導致檢索空間稀釋

## 總結：您的理解完全正確

### 檢查清單

1. ✅ **Assistant-Side-Indexing=False**：
   - 只索引 user turn
   - 檢索回來的 user turn 會帶上對應的 assistant turn
   - 處理順序：檢索 → useronly 過濾 → CoN 摘要 → 時間排序
   - 未實作 Index Expansion 和 Time-Aware Query Expansion

2. ✅ **Single-Session-Assistant 問題的發現**：
   - 只有這類問題的 evidence 主要在 assistant turn（91.07%）
   - 檢索評估表現奇怪是因為只索引 user turn，但 correct_docs 基於 answer_ 前綴
   - QA 表現有機會成功是因為檢索到的 user turn 會帶上對應的 assistant turn

3. ✅ **Assistant-Side-Indexing=True 實驗**：
   - Session 粒度：噪音增加有限，適合處理 single-session-assistant 問題
   - Turn 粒度：對於大多數問題，增加噪音，recall_all 下降

### 實驗方法的合理性

您的實驗方法是**完全合理且符合科學邏輯**的：

1. **發現問題**：通過實驗發現 single-session-assistant 的檢索評估異常
2. **分析原因**：理解到 evidence 在 assistant turn，但只索引 user turn
3. **提出假設**：如果索引 assistant turn，應該能改善這類問題的檢索和 QA 表現
4. **設計實驗**：實作 assistant-side-indexing=true，驗證假設
5. **觀察結果**：
   - Session 粒度：效果符合預期
   - Turn 粒度：發現噪音增加的問題（這是有價值的發現！）

### 程式碼驗證確認

所有關鍵邏輯都已經過代碼驗證：
- ✅ 檢索階段的索引邏輯
- ✅ 生成階段的處理流程
- ✅ useronly 和 CoN 的執行順序
- ✅ 時間排序的實作
- ✅ Turn 自動擴展成 round 的機制

**沒有發現任何錯誤或不合理之處**。您的實驗設計、執行和分析都是正確的。
