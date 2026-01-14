# CoN (Chain-of-Note) 詳解

## 📋 CoN 的具體實現

### 🎯 CoN Prompt（完整版）

```
I will give you a chat history between you and a user, as well as a 
question from the user. Write reading notes to extract all the relevant 
user information relevant to answering the answer. If no relevant 
information is found, just output "empty".


Chat History:
Session Date: {session_date}
Session Content:
{session_content}

Question Date: {question_date}
Question: {question}

Extracted note (information relevant to answering the question):
```

### 📊 實際範例

#### 範例 1：相關的 Session

**輸入**：
```
Chat History:
Session Date: 2023/03/15 (Wed) 10:30
Session Content:
[
  {
    "role": "user", 
    "content": "I've been listening to audiobooks during my daily commute, which takes 45 minutes each way."
  },
  {
    "role": "assistant",
    "content": "That's great! Audiobooks are a wonderful way to make use of commute time. What genres do you enjoy?"
  },
  {
    "role": "user",
    "content": "I really enjoy mystery novels and true crime stories."
  }
]

Question Date: 2023/03/30 (Thu) 20:00
Question: How long is my daily commute to work?

Extracted note (information relevant to answering the question):
```

**CoN 輸出**：
```
The user's daily commute takes 45 minutes each way.
```

#### 範例 2：不相關的 Session

**輸入**：
```
Chat History:
Session Date: 2023/03/20 (Mon) 14:15
Session Content:
[
  {
    "role": "user",
    "content": "What's the weather like today?"
  },
  {
    "role": "assistant",
    "content": "I don't have access to real-time weather information."
  }
]

Question Date: 2023/03/30 (Thu) 20:00
Question: How long is my daily commute to work?

Extracted note (information relevant to answering the question):
```

**CoN 輸出**：
```
empty
```

#### 範例 3：部分相關的 Session

**輸入**：
```
Chat History:
Session Date: 2023/03/18 (Sat) 09:00
Session Content:
[
  {
    "role": "user",
    "content": "I'm thinking about buying a new car. My current car is getting old and the GPS system broke after the first service."
  },
  {
    "role": "assistant",
    "content": "That's frustrating. What kind of car are you considering?"
  },
  {
    "role": "user",
    "content": "Maybe a Tesla or a hybrid. I want something fuel-efficient for my long commute."
  }
]

Question Date: 2023/04/01 (Sat) 16:08
Question: What was the first issue I had with my new car after its first service?

Extracted note (information relevant to answering the question):
```

**CoN 輸出**：
```
The user mentioned that the GPS system broke after the first service of their current (old) car. However, this refers to the old car, not a new car.
```

---

## 🤔 CoN 的優缺點分析

### ✅ 優點

#### 1. **針對性提取**
- 只提取與問題相關的資訊
- 過濾掉無關內容（輸出 "empty"）
- 減少噪音

#### 2. **壓縮 Prompt 長度**
```
原始對話（無 CoN）:
[{"role": "user", "content": "I've been listening to audiobooks during 
my daily commute, which takes 45 minutes each way."}, 
{"role": "assistant", "content": "That's great! Audiobooks are a 
wonderful way to make use of commute time. What genres do you enjoy?"}, 
{"role": "user", "content": "I really enjoy mystery novels and true 
crime stories."}]

→ ~150 tokens

CoN 摘要:
"The user's daily commute takes 45 minutes each way."

→ ~15 tokens
```

**壓縮率**：約 90% 的 token 節省

#### 3. **智能過濾**
- LLM 可以判斷資訊的相關性
- 自動忽略無關的閒聊
- 保留關鍵事實

### ⚠️ 缺點與風險

#### 1. **資訊遺失風險**

**範例：上下文丟失**

原始對話：
```
User: I used to commute 30 minutes, but I moved to a new place.
Assistant: How is the new place?
User: It's great, but now my commute is 45 minutes each way.
```

**理想的 CoN 輸出**：
```
The user's commute changed from 30 minutes to 45 minutes each way after moving.
```

**可能的錯誤 CoN 輸出**：
```
The user's commute is 45 minutes each way.
```
→ 遺失了「從 30 分鐘變成 45 分鐘」的變化資訊

#### 2. **時間資訊遺失**

原始對話：
```
Session Date: 2023/01/15
User: I started taking ukulele lessons with Rachel on Wednesday.

Session Date: 2023/02/20
User: I stopped the ukulele lessons last week.
```

**CoN 可能只提取**：
```
Session 1: The user started taking ukulele lessons with Rachel on Wednesday.
Session 2: The user stopped the ukulele lessons.
```

**問題**：如果問題是 "What did I do with Rachel two months ago?"
- CoN 可能會提取兩個 session 的資訊
- 但可能無法準確判斷「兩個月前」對應哪個 session

#### 3. **多跳推理資訊遺失**

**問題**：需要多個事實組合才能回答

原始對話：
```
Session 1:
User: I have 4 engineers in my team.

Session 2:
User: We just hired a new engineer, Sarah.
```

**問題**：How many engineers do I lead now?

**CoN 可能分別提取**：
```
Session 1: The user has 4 engineers in their team.
Session 2: The user hired a new engineer named Sarah.
```

**風險**：LLM 需要自己推理 4 + 1 = 5，但如果 CoN 沒有明確說明「新增」，可能會混淆

#### 4. **成本高昂**

```
Top-50 檢索結果 × 每個 session 調用 LLM
= 50 次 LLM 調用
= 約 10,000-25,000 tokens

對比：
直接使用原始對話 = 0 次額外調用
```

---

## 💡 CoN 不是「摘要」，而是「針對性提取」

### 關鍵差異

| 特性 | 傳統摘要 | CoN (Chain-of-Note) |
|------|---------|---------------------|
| **目標** | 壓縮所有資訊 | 只提取相關資訊 |
| **輸入** | 只有文本 | 文本 + 問題 |
| **輸出** | 文本的簡化版 | 與問題相關的事實 |
| **無關內容** | 仍會保留 | 輸出 "empty" |
| **上下文** | 保留 | 可能遺失 |

### 範例對比

**原始對話**：
```
User: I went to Paris last month for vacation.
Assistant: That sounds wonderful! What did you enjoy most?
User: The Eiffel Tower was amazing, and I tried some delicious croissants.
Assistant: French pastries are the best!
User: Yes! I also visited the Louvre museum.
```

**傳統摘要**：
```
The user visited Paris last month, enjoyed the Eiffel Tower, tried 
croissants, and visited the Louvre museum.
```
→ 保留所有資訊，但仍然很長

**CoN（針對問題："Where did I go on my most recent vacation?"）**：
```
The user went to Paris last month for vacation.
```
→ 只提取回答問題所需的資訊

**CoN（針對問題："What museums did I visit recently?"）**：
```
The user visited the Louvre museum in Paris last month.
```
→ 針對不同問題，提取不同的資訊

---

## 📊 CoN 的實際效果

### 論文中的發現

根據 LongMemEval 論文的實驗：

| 方法 | 準確率 | 平均 Prompt Tokens |
|------|--------|-------------------|
| RAG (無 CoN) | 52.8% | ~2,400 |
| RAG + CoN | ? | ~1,500 |

**觀察**：
- CoN 壓縮了約 40% 的 tokens
- 但準確率可能下降（因為資訊遺失）

### 什麼時候 CoN 有效？

#### ✅ 適合使用 CoN 的場景

1. **簡單事實查詢**
   - "What is my daily commute time?"
   - "Where do I live?"
   - 單一事實，容易提取

2. **檢索結果噪音多**
   - Top-50 中很多無關 sessions
   - CoN 可以過濾掉 "empty" 的 sessions

3. **Token 預算有限**
   - 需要壓縮 prompt 長度
   - 願意犧牲一些準確率

#### ❌ 不適合使用 CoN 的場景

1. **複雜推理問題**
   - "How many engineers do I lead now?" (需要計算)
   - "Which event happened first?" (需要時間推理)

2. **需要完整上下文**
   - "Summarize our conversation about..."
   - 需要看到完整的對話流程

3. **多跳推理**
   - 需要組合多個事實
   - CoN 可能遺失連接資訊

---

## 🔍 CoN 的改進空間

### 當前 CoN 的問題

```python
con_prompt = """
Write reading notes to extract all the relevant user information 
relevant to answering the answer. If no relevant information is 
found, just output "empty".
"""
```

**問題**：
- 沒有明確要求保留時間資訊
- 沒有要求保留上下文
- 沒有要求保留變化資訊

### 可能的改進

#### 改進 1：明確要求保留關鍵資訊

```python
improved_con_prompt = """
Write reading notes to extract all the relevant user information 
relevant to answering the question. 

IMPORTANT:
- Preserve temporal information (dates, time references)
- Preserve changes or updates (from X to Y)
- Preserve relationships between facts
- If no relevant information is found, output "empty"

Chat History:
...
"""
```

#### 改進 2：結構化輸出

```python
structured_con_prompt = """
Extract relevant information in the following format:

Key Facts: [list of facts]
Temporal Info: [dates, time references]
Changes: [any updates or changes mentioned]
Relationships: [connections between facts]

If no relevant information, output "empty"
"""
```

#### 改進 3：保留原始對話作為備份

```python
# 在 prompt 中同時提供 CoN 摘要和原始對話
prompt = f"""
History Chats:

Session 1:
Summary: {con_summary_1}
Original: {original_session_1}  # 作為備份

Session 2:
Summary: {con_summary_2}
Original: {original_session_2}
"""
```

---

## 🎯 總結與建議

### CoN 的本質

CoN 不是「摘要」，而是：
- ✅ **針對性資訊提取**（Question-aware extraction）
- ✅ **智能過濾**（Filter out irrelevant sessions）
- ⚠️ **有損壓縮**（Lossy compression）

### 資訊遺失風險

**是的，CoN 確實有資訊遺失的風險**：
1. 上下文遺失
2. 時間資訊遺失
3. 變化資訊遺失
4. 多跳推理的連接資訊遺失

### 論文為什麼不用 CoN 作為最佳設定？

```bash
# 論文最佳設定
--con false  # 不使用 CoN
--cot true   # 使用 CoT
```

**可能原因**：
1. CoN 的資訊遺失風險太高
2. CoN 的額外成本（50 次 LLM 調用）不值得
3. 實驗發現 CoN 沒有顯著提升準確率

### 建議

1. **預設不使用 CoN**（論文最佳設定）
2. **只在特定場景使用**：
   - Token 預算非常有限
   - 檢索結果噪音特別多
   - 問題類型簡單（單一事實查詢）

3. **如果要使用 CoN，考慮改進 prompt**：
   - 明確要求保留時間資訊
   - 要求保留變化資訊
   - 或者同時保留原始對話作為備份

---

## 📋 CoN Prompt 的完整代碼位置

```python
# src/generation/run_generation.py, line 198
con_prompt = "I will give you a chat history between you and a user, as well as a question from the user. Write reading notes to extract all the relevant user information relevant to answering the answer. If no relevant information is found, just output \"empty\". \n\n\nChat History:\nSession Date: {}\nSession Content:\n{}\n\nQuestion Date: {}\nQuestion: {}\nExtracted note (information relevant to answering the question):"
```

您可以修改這個 prompt 來改進 CoN 的效果！


