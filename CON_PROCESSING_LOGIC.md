# CoN (Chain-of-Note) 處理邏輯說明

## 核心處理邏輯

CoN 的處理邏輯在 `src/generation/run_generation.py` 第 **198-231 行**。

### 關鍵代碼

```python
# optional: if CoN is specified, add an information extraction process before feeding into the model
if con:
    retrieved_chunks_with_notes = []
    for i, cur_item in enumerate(retrieved_chunks):  # ← 關鍵：遍歷每個 chunk
        # ... 提取 chunk_date 和 chunk_entry ...
        
        # 對每個 chunk 調用 LLM 做 CoN 提取
        completion = chat_completions_with_backoff(**kwargs)
        cur_note = completion.choices[0].message['content'].strip()
        chunk_entry_con = {'session_summary': cur_note}
        
        retrieved_chunks_with_notes.append((chunk_date, chunk_entry_con))
    
    retrieved_chunks = retrieved_chunks_with_notes
```

## 處理方式

### 1. Oracle 模式

#### `oracle-session`
- **Chunk 定義**：每個 session 是一個 chunk
  ```python
  retrieved_chunks.append((session_date, session_entry))
  ```
- **CoN 處理**：對**每個 session 獨自做一次 CoN**
- **結果**：每個 session 會有一個獨立的 `session_summary` note

#### `oracle-turn`
- **Chunk 定義**：每個 turn 是一個 chunk
  ```python
  retrieved_chunks += [(session_date, x) for x in session_entry]
  ```
- **CoN 處理**：對**每個 turn 獨自做一次 CoN**
- **結果**：每個 turn 會有一個獨立的 `session_summary` note

### 2. RAG 模式

#### `flat-session`
- **Chunk 定義**：檢索到的每個 session 是一個 chunk
  ```python
  retrieved_chunks.append((corpusid2date[...], corpusid2entry[...]))
  ```
- **CoN 處理**：對**檢索到的每個 session 做一次 CoN**
- **結果**：每個檢索到的 session 會有一個獨立的 `session_summary` note

#### `flat-turn`
- **Chunk 定義**：檢索到的每個 turn/round 是一個 chunk
  ```python
  # 自動擴展 turn 為 round（包含當前 turn 和下一個 turn）
  cur_round_data = [corpusid2entry[...][converted_turn_id]]
  if converted_next_turn_id < len(corpusid2entry[...]):
      cur_round_data.append(corpusid2entry[...][converted_next_turn_id])
  retrieved_chunks.append((corpusid2date[...], cur_round_data))
  ```
- **CoN 處理**：對**檢索到的每個 turn/round 做一次 CoN**
- **結果**：每個檢索到的 turn/round 會有一個獨立的 `session_summary` note

## 回答您的問題

### Q1: Oracle 時使用 CoN 是對每個 session 獨自做 CoN 嗎？

**答案**：取決於 `retriever_type`：
- **`oracle-session`**：✅ 是的，對每個 session 獨自做一次 CoN
- **`oracle-turn`**：❌ 不是，是對每個 turn 獨自做一次 CoN

### Q2: RAG 時不論顆粒度為何，就是對檢索到的每個文本做一次 CoN 嗎？

**答案**：✅ **是的**，不論顆粒度是 session 還是 turn，都是對檢索到的每個 chunk 做一次 CoN。

- **`flat-session`**：對檢索到的每個 session 做一次 CoN
- **`flat-turn`**：對檢索到的每個 turn/round 做一次 CoN

## 重要特點

1. **獨立處理**：每個 chunk 的 CoN 提取是**獨立**的，互不影響
2. **顆粒度由 retriever_type 決定**：
   - `*-session`：以 session 為單位
   - `*-turn`：以 turn/round 為單位
3. **CoN Prompt**：每個 chunk 都會收到相同的 prompt 模板，包含：
   - Session Date
   - Session Content（該 chunk 的內容）
   - Question Date
   - Question
4. **Token 成本**：每個 chunk 都需要一次 LLM API 調用，所以：
   - TopK=50 且 `flat-turn`：最多 50 次 CoN 調用
   - TopK=50 且 `flat-session`：最多 50 次 CoN 調用（但每個 session 可能包含多個 turns）

## 實際執行範例

### 範例 1: Oracle + FullHistory + CoN
```bash
./run_experiment.sh -d oracle -m fullhistory --model llama3.1:8b-128k -t con
```

**配置映射**：
- `-d oracle` → 使用 oracle 數據集
- `-m fullhistory` → METHOD = "fullhistory"
- `-t con` → READING = "con"
- **RETRIEVER_TYPE**: `"orig-session"` (由 `run_experiment.sh` 第 393 行設定)

**CoN 處理方式**：
- 對**每個 session 獨自做一次 CoN**
- 顆粒度：session 級別
- 處理數量：取決於數據集中有多少個 session（可能很多次）
- Token 成本：較高（因為處理所有 session）

### 範例 2: RAG + Turn + CoN
```bash
./run_experiment.sh -d s -m rag -r stella -e userfact -g turn -k 50 --model llama3.1:8b-128k -t con
```

**配置映射**：
- `-d s` → 使用 longmemeval_s_cleaned.json
- `-m rag` → METHOD = "rag"
- `-g turn` → GRANULARITY = "turn"
- `-k 50` → TopK = 50
- `-t con` → READING = "con"
- **RETRIEVER_TYPE**: `"flat-turn"` (由 `run_experiment.sh` 第 389 行設定：`flat-${GRANULARITY}`)

**CoN 處理方式**：
- 對**檢索到的每個 turn/round 做一次 CoN**
- 顆粒度：turn 級別
- 處理數量：最多 50 次（TopK=50）
- Token 成本：固定且可控（最多 50 次 CoN 調用）
- 注意：`flat-turn` 會自動擴展為 round（包含當前 turn + 下一個 turn）

## 理論範例

假設檢索到 3 個 chunks（TopK=3）：

### `flat-session` 模式
```
Chunk 1: Session A (包含 5 個 turns)
  → CoN 調用 1：提取 Session A 的 note

Chunk 2: Session B (包含 3 個 turns)
  → CoN 調用 2：提取 Session B 的 note

Chunk 3: Session C (包含 2 個 turns)
  → CoN 調用 3：提取 Session C 的 note

總計：3 次 CoN 調用
```

### `flat-turn` 模式
```
Chunk 1: Turn 1 (可能包含 Turn 1 + Turn 2)
  → CoN 調用 1：提取 Turn 1 的 note

Chunk 2: Turn 3 (可能包含 Turn 3 + Turn 4)
  → CoN 調用 2：提取 Turn 3 的 note

Chunk 3: Turn 5 (可能包含 Turn 5 + Turn 6)
  → CoN 調用 3：提取 Turn 5 的 note

總計：3 次 CoN 調用
```

## 參考資料

- 代碼位置：`src/generation/run_generation.py` 第 198-231 行
- CoN Prompt 模板：`prompts/con/origin.txt`

