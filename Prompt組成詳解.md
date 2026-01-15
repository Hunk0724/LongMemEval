# Prompt 組成詳解

## 📋 概述

LLM 的 input prompt 由以下幾個部分組成，受多個參數影響：

1. **System Instruction** - 告訴 LLM 任務是什麼
2. **History Chats** - 檢索到的對話歷史或完整歷史
3. **Current Date** - 問題的日期
4. **Question** - 用戶的問題
5. **Answer Instruction** - 回答的指示（如 CoT）

## 🎯 影響 Prompt 的關鍵參數

### 1. `--cot` (Chain-of-Thought)

**作用**：要求 LLM 逐步推理

**影響**：
- ✅ **有 CoT** (`--cot true`):
  ```
  Answer the question step by step: first extract all the relevant 
  information, and then reason over the information to get the answer.
  
  Answer (step by step):
  ```

- ❌ **無 CoT** (`--cot false`):
  ```
  Answer:
  ```

### 2. `--con` (Chain-of-Note)

**作用**：在檢索到的每個 session 前，先用 LLM 提取相關資訊摘要

**影響**：
- ✅ **有 CoN** (`--con true`):
  ```
  ### Session 1:
  Session Date: 2023/03/15
  Session Content:
  {"session_summary": "User mentioned taking ukulele lessons with Rachel"}
  ```

- ❌ **無 CoN** (`--con false`):
  ```
  ### Session 1:
  Session Date: 2023/03/15
  Session Content:
  [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]
  ```

**CoN Prompt** (用於提取摘要):
```
I will give you a chat history between you and a user, as well as a 
question from the user. Write reading notes to extract all the relevant 
user information relevant to answering the answer. If no relevant 
information is found, just output "empty".

Chat History:
Session Date: 2023/03/15
Session Content: [...]

Question Date: 2023/04/01
Question: What did I do with Rachel?
Extracted note (information relevant to answering the question):
```

### 3. `-e` / `--merge_key_expansion_into_value`

**作用**：是否使用 User Fact Expansion（預先提取的用戶事實）

**選項**：
- `none`: 不使用 fact expansion
- `merge`: 同時提供原始對話 + fact expansion
- `replace`: 只提供 fact expansion，不提供原始對話

**影響**：

#### `none` (預設)
```
I will give you several history chats between you and a user. 
Please answer the question based on the relevant chat history.

History Chats:

### Session 1:
Session Date: 2023/03/15
Session Content:
[{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]
```

#### `merge` (論文最佳設定)
```
I will give you several history chats between you and a user, as well as 
the relevant user facts extracted from the chat history. Please answer 
the question based on the relevant chat history and the user facts.

History Chats:

### Session 1:
Session Date: 2023/03/15
Session Content:
{
  "session_summary_facts": "User's daily commute is 45 minutes each way",
  "original_session": [{"role": "user", "content": "..."}, ...]
}
```

#### `replace`
```
I will give you several facts extracted from history chats between you 
and a user. Please answer the question based on the relevant facts.

History Chats:

### Session 1:
Session Date: 2023/03/15
Session Content:
"User's daily commute is 45 minutes each way"
```

### 4. `-k` / `--topk_context`

**作用**：使用多少個檢索結果

**影響**：
- `-k 10`: 只使用 Top-10 檢索結果
- `-k 50`: 使用 Top-50 檢索結果（論文設定）
- `-k 1000`: Oracle Full History（所有證據）

**範例**：
```bash
# RAG with Top-50
--topk_context 50

# Oracle Full History
--topk_context 1000
```

### 5. `-g` / `--granularity`

**作用**：檢索的粒度

**選項**：
- `turn`: Turn-level（每個 user-assistant 交互）
- `session`: Session-level（整個對話 session）

**影響**：

#### Turn-level
```
### Session 1:
Session Date: 2023/03/15
Session Content:
[{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]

### Session 2:
Session Date: 2023/03/15
Session Content:
[{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]
```
*注意*：雖然是 turn-level 檢索，但會自動擴展成 round（user + assistant）

#### Session-level
```
### Session 1:
Session Date: 2023/03/15
Session Content:
[
  {"role": "user", "content": "..."},
  {"role": "assistant", "content": "..."},
  {"role": "user", "content": "..."},
  {"role": "assistant", "content": "..."}
]
```

### 6. `-t` / `--history_format`

**作用**：歷史對話的格式

**選項**：
- `json`: JSON 格式（論文設定）
- `nl`: Natural Language 格式

**影響**：

#### JSON 格式
```json
[
  {"role": "user", "content": "How long is my commute?"},
  {"role": "assistant", "content": "Your commute is 45 minutes each way."}
]
```

#### Natural Language 格式
```
user: How long is my commute?

assistant: Your commute is 45 minutes each way.
```

### 7. `--useronly`

**作用**：是否只保留 user 的訊息

**影響**：
- `true`: 只保留 user 的訊息（會過濾掉 assistant 的回覆）
- `false`: 保留 user 和 assistant 的訊息（論文設定）

## 📊 完整 Prompt 範例

### 範例 1：RAG + CoT + User Fact (論文最佳設定)

**命令**：
```bash
./run_experiment.sh -d s -m rag -r stella -e userfact \
  -g turn -k 50 \
  --model "llama3.1:8b-128k" \
  --cot true \
  -t json
```

**生成的 Prompt**：
```
I will give you several history chats between you and a user, as well as 
the relevant user facts extracted from the chat history. Please answer 
the question based on the relevant chat history and the user facts. 
Answer the question step by step: first extract all the relevant 
information, and then reason over the information to get the answer.


History Chats:

### Session 1:
Session Date: 2023/03/15 (Wed) 10:30
Session Content:
{"session_summary_facts": "The user listens to audiobooks during their daily commute. The user's daily commute takes 45 minutes each way.", "original_session": [{"role": "user", "content": "I've been listening to audiobooks during my daily commute, which takes 45 minutes each way."}, {"role": "assistant", "content": "That's great! Audiobooks are a wonderful way to make use of commute time. What genres do you enjoy?"}]}

### Session 2:
Session Date: 2023/03/20 (Mon) 14:15
Session Content:
{"session_summary_facts": "The user is interested in mystery novels.", "original_session": [{"role": "user", "content": "I really enjoy mystery novels."}, {"role": "assistant", "content": "Mystery novels are fascinating! Have you tried any Agatha Christie books?"}]}

... (up to 50 sessions)

Current Date: 2023/03/30 (Thu) 20:00
Question: How long is my daily commute to work?
Answer (step by step):
```

### 範例 2：Oracle Full History + CoT

**命令**：
```bash
./run_experiment.sh -d oracle -m fullhistory \
  --model "llama3.1:8b-128k" \
  --cot true
```

**生成的 Prompt**：
```
I will give you several history chats between you and a user. Please 
answer the question based on the relevant chat history. Answer the 
question step by step: first extract all the relevant information, and 
then reason over the information to get the answer.


History Chats:

### Session 1:
Session Date: 2023/03/15 (Wed) 10:30
Session Content:
[{"role": "user", "content": "I've been listening to audiobooks during my daily commute, which takes 45 minutes each way."}, {"role": "assistant", "content": "That's great! Audiobooks are a wonderful way to make use of commute time."}]

### Session 2:
Session Date: 2023/03/20 (Mon) 14:15
Session Content:
[{"role": "user", "content": "What was the first issue I had with my new car?"}, {"role": "assistant", "content": "The GPS system was not functioning correctly."}]

Current Date: 2023/04/01 (Sat) 16:08
Question: What was the first issue I had with my new car after its first service?
Answer (step by step):
```

### 範例 3：RAG + CoN (Chain-of-Note)

**命令**：
```bash
./run_experiment.sh -d s -m rag -r stella -e userfact \
  -g turn -k 50 \
  --model "llama3.1:8b-128k" \
  --con true
```

**生成的 Prompt**：
```
I will give you several history chats between you and a user, as well as 
the relevant user facts extracted from the chat history. Please answer 
the question based on the relevant chat history and the user facts.


History Chats:

### Session 1:
Session Date: 2023/03/15 (Wed) 10:30
Session Content:
{"session_summary": "The user mentioned their daily commute is 45 minutes each way and they listen to audiobooks during the commute."}

### Session 2:
Session Date: 2023/03/20 (Mon) 14:15
Session Content:
{"session_summary": "empty"}

### Session 3:
Session Date: 2023/03/22 (Wed) 09:00
Session Content:
{"session_summary": "The user had an issue with their car's GPS system after the first service."}

... (up to 50 sessions)

Current Date: 2023/03/30 (Thu) 20:00
Question: How long is my daily commute to work?
Answer:
```

## 🔍 Prompt 長度控制

### Max Retrieval Length

**參數**：`max_retrieval_length` (在代碼中設定)

**作用**：限制 History Chats 部分的最大 token 數

**實現**：
```python
if len(tokens) > max_retrieval_length:
    print('Truncating from {} to {}'.format(len(tokens), max_retrieval_length))
    truncated_tokens = tokens[:max_retrieval_length]
    history_string = tokenizer.decode(truncated_tokens)
```

**預設值**：
- RAG: 通常不會超過限制（Top-50 已經過濾）
- Oracle: 可能需要截斷（完整歷史可能很長）

## 💡 關鍵洞察

### 1. Turn-level 自動擴展成 Round

即使使用 turn-level 檢索，代碼會自動將單個 user turn 擴展成 user + assistant 的 round：

```python
cur_round_data = [corpusid2entry[converted_corpus_id][converted_turn_id]]
converted_next_turn_id = converted_turn_id + 1
if converted_next_turn_id < len(corpusid2entry[converted_corpus_id]):
    cur_round_data.append(corpusid2entry[converted_corpus_id][converted_next_turn_id])
```

這意味著即使檢索的是 user 的 turn，LLM 也能看到對應的 assistant 回覆。

### 2. User Fact 的位置

當使用 `merge` 模式時，user fact 會放在 `session_summary_facts` 欄位中，與原始對話並列：

```json
{
  "session_summary_facts": "...",
  "original_session": [...]
}
```

### 3. CoN 的額外成本

使用 CoN 時，每個檢索到的 session 都需要額外調用一次 LLM 來生成摘要：

- Top-50 檢索 → 需要 50 次額外的 LLM 調用
- 這會顯著增加成本和延遲

### 4. Session 排序

檢索到的 sessions 會按照日期排序（從舊到新）：

```python
retrieved_chunks.sort(key=lambda x: x[0])
```

這確保 LLM 看到的是時間順序的對話歷史。

## 🎯 論文的最佳設定

根據論文，最佳設定是：

```bash
./run_experiment.sh -d s -m rag -r stella -e userfact \
  -g turn -k 50 \
  --model "llama3.1:8b-128k" \
  --cot true \
  -t json
```

**對應的 Prompt 特徵**：
- ✅ CoT: 要求逐步推理
- ✅ User Fact (merge): 提供原始對話 + 提取的事實
- ✅ Turn-level: 細粒度檢索（但自動擴展成 round）
- ✅ Top-50: 平衡 recall 和 context 長度
- ✅ JSON 格式: 結構化的對話表示

## 📈 不同設定的 Prompt 長度對比

| 設定 | 平均 Prompt Tokens | 說明 |
|------|-------------------|------|
| Oracle Full History | 321 | 只包含證據，非常短 |
| RAG Top-50 (無 fact) | ~2,000 | 標準 RAG |
| RAG Top-50 (有 fact) | ~2,400 | 多了 user fact |
| RAG Top-50 + CoN | ~1,500 | CoN 壓縮了內容 |

## 🛠️ 如何查看實際的 Prompt

### 方法 1：從生成檔案中讀取（需要重新跑實驗）

```python
import json

with open('generation_logs/xxx.jsonl') as f:
    entry = json.loads(f.readline())
    print(entry['prompt'])
```

### 方法 2：從錯誤案例中查看

```python
import json

errors = [json.loads(line) for line in open('error_analysis.jsonl')]
case = errors[0]

if 'prompt' in case:
    print(case['prompt'])
else:
    print("此案例沒有 prompt（需要重新跑實驗）")
```

### 方法 3：手動構建（用於測試）

參考 `prepare_prompt` 函數的邏輯，手動構建 prompt 進行測試。

## 🎯 總結

Prompt 的組成受以下參數影響：

1. **CoT** (`--cot`) - 是否要求逐步推理
2. **CoN** (`--con`) - 是否先提取摘要
3. **User Fact** (`-e userfact`) - 是否使用預提取的事實
4. **Top-K** (`-k`) - 使用多少個檢索結果
5. **Granularity** (`-g`) - Turn 還是 Session 級別
6. **Format** (`-t`) - JSON 還是自然語言
7. **User Only** (`--useronly`) - 是否只保留 user 訊息

了解這些參數如何影響 prompt，可以幫助您：
- 理解為什麼某些問題答錯了
- 設計更好的 prompt 策略
- 優化 token 使用和成本


---

## 📋 快速參考表

### 常見實驗配置的 Prompt 對比

| 實驗配置 | System Instruction | History Format | CoT | CoN | User Fact | Top-K | 平均 Tokens |
|---------|-------------------|----------------|-----|-----|-----------|-------|------------|
| **Oracle Full History** | "based on relevant chat history" | JSON | ✅ | ❌ | ❌ | 1000 | ~321 |
| **RAG (論文最佳)** | "based on chat history and user facts" | JSON | ✅ | ❌ | ✅ (merge) | 50 | ~2,400 |
| **RAG (無 fact)** | "based on relevant chat history" | JSON | ✅ | ❌ | ❌ | 50 | ~2,000 |
| **RAG + CoN** | "based on chat history and user facts" | JSON | ❌ | ✅ | ✅ (merge) | 50 | ~1,500 |
| **RAG (只用 fact)** | "based on relevant facts" | JSON | ✅ | ❌ | ✅ (replace) | 50 | ~1,800 |

### Prompt 模板對比

#### 1. Oracle Full History
```
I will give you several history chats between you and a user. 
Please answer the question based on the relevant chat history. 
Answer the question step by step: first extract all the relevant 
information, and then reason over the information to get the answer.

History Chats:
[所有證據的完整對話]

Current Date: 2023/04/01
Question: What was my first issue with my car?
Answer (step by step):
```

#### 2. RAG (論文最佳設定)
```
I will give you several history chats between you and a user, as well as 
the relevant user facts extracted from the chat history. Please answer 
the question based on the relevant chat history and the user facts. 
Answer the question step by step: first extract all the relevant 
information, and then reason over the information to get the answer.

History Chats:
[Top-50 檢索結果 + User Facts]

Current Date: 2023/04/01
Question: What was my first issue with my car?
Answer (step by step):
```

#### 3. RAG + CoN
```
I will give you several history chats between you and a user, as well as 
the relevant user facts extracted from the chat history. Please answer 
the question based on the relevant chat history and the user facts.

History Chats:
[Top-50 檢索結果的摘要]

Current Date: 2023/04/01
Question: What was my first issue with my car?
Answer:
```

### 實驗命令對照表

| 實驗名稱 | 完整命令 |
|---------|---------|
| **Oracle Full History** | `./run_experiment.sh -d oracle -m fullhistory --model "llama3.1:8b-128k" --eval-model "gpt-4o-mini"` |
| **RAG (論文最佳)** | `./run_experiment.sh -d s -m rag -r stella -e userfact -g turn -k 50 --model "llama3.1:8b-128k" --eval-model "gpt-4o-mini" -t con` |
| **RAG (無 fact)** | `./run_experiment.sh -d s -m rag -r stella -g turn -k 50 --model "llama3.1:8b-128k" --eval-model "gpt-4o-mini"` |
| **RAG + Time-Aware** | `./run_experiment.sh -d s -m rag -r stella -e userfact -g turn -k 50 --model "llama3.1:8b-128k" --eval-model "gpt-4o-mini" -t con --time-aware` |
| **RAG + CoN** | `./run_experiment.sh -d s -m rag -r stella -e userfact -g turn -k 50 --model "llama3.1:8b-128k" --eval-model "gpt-4o-mini" -t con --con true` |

### 參數解釋

| 參數 | 說明 | 預設值 | 論文設定 |
|------|------|--------|---------|
| `-d` | Dataset (s=small, oracle=只有證據) | - | s |
| `-m` | Method (rag, fullhistory) | - | rag |
| `-r` | Retriever (stella, bm25) | - | stella |
| `-e` | Expansion (userfact) | none | userfact |
| `-g` | Granularity (turn, session) | - | turn |
| `-k` | Top-K | - | 50 |
| `-t` | History format (json, nl) | json | json (con) |
| `--cot` | Chain-of-Thought | true | true |
| `--con` | Chain-of-Note | false | false |
| `--time-aware` | Time-Aware filtering | false | false |
| `--useronly` | Only user messages | false | false |

