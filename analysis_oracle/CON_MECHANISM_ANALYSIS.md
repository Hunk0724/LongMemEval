# CoN (Chain-of-Note) 工作機制詳細分析

## 📋 概述

本文檔詳細說明 CoN 如何處理 sessions，包括：
1. 是否單獨對每個 session 操作
2. 使用的 prompt 是什麼
3. 是否會參考其他 session

---

## 🔍 CoN 處理流程

### 1. 整體流程

```
原始數據 → 檢索 Sessions → 對每個 Session 單獨進行 CoN 壓縮 → 組合壓縮結果 → 生成最終 Prompt
```

### 2. 關鍵代碼分析

從 `src/generation/run_generation.py` 的代碼（第198-231行）可以看到：

```python
if con:
    # 使用 CoN prompt template
    con_prompt = con_prompt_template  # 或預設值
    
    retrieved_chunks_with_notes = []
    # 對每個 session 單獨處理
    for i, cur_item in enumerate(retrieved_chunks):
        # 提取當前 session 的信息
        (chunk_date, chunk_entry) = cur_item
        
        # 為當前 session 構建 prompt
        kwargs = {
            'model': con_model,
            'messages': [{
                "role": "user", 
                "content": con_prompt.format(
                    chunk_date,           # 當前 session 的日期
                    json.dumps(chunk_entry),  # 當前 session 的內容
                    question_date_string,      # 問題日期
                    question_string            # 問題內容
                )
            }],
            'n': 1,
            'temperature': 0,
            'max_tokens': 500,
        }
        
        # 單獨調用 LLM 生成 session_summary
        completion = chat_completions_with_backoff(**kwargs)
        cur_note = completion.choices[0].message['content'].strip()
        
        # 保存壓縮結果
        chunk_entry_con = {'session_summary': cur_note}
        retrieved_chunks_with_notes.append((chunk_date, chunk_entry_con))
    
    retrieved_chunks = retrieved_chunks_with_notes
```

---

## 📝 CoN Prompt 模板

### 預設 Prompt（`prompts/con/origin.txt`）

```
I will give you a chat history between you and a user, as well as a question from the user. 
Write reading notes to extract all the relevant user information relevant to answering the answer. 
If no relevant information is found, just output "empty". 


Chat History:
Session Date: {}
Session Content:
{}

Question Date: {}
Question: {}
Extracted note (information relevant to answering the question):
```

### Prompt 組成部分

1. **指示語**: 要求提取與問題相關的用戶信息
2. **Chat History**: 
   - `Session Date`: **當前 session 的日期**（只有一個）
   - `Session Content`: **當前 session 的完整內容**（只有一個 session）
3. **Question**: 要回答的問題
4. **輸出要求**: 提取相關信息，如果沒有則輸出 "empty"

### 關鍵特點

✅ **只包含當前 session**: Prompt 中只包含一個 session 的內容  
✅ **不包含其他 sessions**: 不會看到其他 session 的信息  
✅ **包含問題**: 每個 session 的壓縮都會參考同一個問題  

---

## 🔄 處理流程詳解

### 步驟 1: 檢索 Sessions

假設一個問題有 3 個相關的 evidence sessions：

```
Session 1: 2023/04/10 (Mon) 14:47
  - [完整的對話內容，包含多個 turns]

Session 2: 2023/04/10 (Mon) 17:15
  - [完整的對話內容，包含多個 turns]

Session 3: 2023/04/10 (Mon) 17:50
  - [完整的對話內容，包含多個 turns]
```

### 步驟 2: 對每個 Session 單獨進行 CoN 壓縮

#### Session 1 的 CoN 調用

**輸入 Prompt**:
```
I will give you a chat history between you and a user, as well as a question from the user. 
Write reading notes to extract all the relevant user information relevant to answering the answer. 
If no relevant information is found, just output "empty". 

Chat History:
Session Date: 2023/04/10 (Mon) 14:47
Session Content:
[Session 1 的完整對話內容]

Question Date: 2023/04/10 (Mon) 23:07
Question: What was the first issue I had with my new car after its first service?
Extracted note (information relevant to answering the question):
```

**LLM 輸出**:
```
The user mentioned that their first issue with their new car after its first service 
was a problem with the GPS system on March 22nd...
```

**結果**: `session_summary_1`

#### Session 2 的 CoN 調用

**輸入 Prompt**:
```
I will give you a chat history between you and a user, as well as a question from the user. 
Write reading notes to extract all the relevant user information relevant to answering the answer. 
If no relevant information is found, just output "empty". 

Chat History:
Session Date: 2023/04/10 (Mon) 17:15
Session Content:
[Session 2 的完整對話內容]

Question Date: 2023/04/10 (Mon) 23:07
Question: What was the first issue I had with my new car after its first service?
Extracted note (information relevant to answering the question):
```

**LLM 輸出**:
```
empty
```

**結果**: `session_summary_2 = "empty"`

#### Session 3 的 CoN 調用

**輸入 Prompt**:
```
I will give you a chat history between you and a user, as well as a question from the user. 
Write reading notes to extract all the relevant user information relevant to answering the answer. 
If no relevant information is found, just output "empty". 

Chat History:
Session Date: 2023/04/10 (Mon) 17:50
Session Content:
[Session 3 的完整對話內容]

Question Date: 2023/04/10 (Mon) 23:07
Question: What was the first issue I had with my new car after its first service?
Extracted note (information relevant to answering the question):
```

**LLM 輸出**:
```
empty
```

**結果**: `session_summary_3 = "empty"`

### 步驟 3: 組合壓縮結果

將所有 session 的壓縮結果組合起來，形成最終的 prompt：

```
### Session 1:
Session Date: 2023/04/10 (Mon) 14:47
Session Content:

{"session_summary": "The user mentioned that their first issue..."}

### Session 2:
Session Date: 2023/04/10 (Mon) 17:15
Session Content:

{"session_summary": "empty"}

### Session 3:
Session Date: 2023/04/10 (Mon) 17:50
Session Content:

{"session_summary": "empty"}
```

---

## ✅ 關鍵結論

### 1. 是否單獨對每個 session 操作？

**答案：是的！**

- ✅ 每個 session **單獨調用一次 LLM**
- ✅ 每個 session 的壓縮是**獨立進行的**
- ✅ 使用 `for` 循環遍歷所有 sessions，每次處理一個

### 2. 用什麼 prompt 做的？

**答案：使用 `prompts/con/origin.txt` 模板**

Prompt 結構：
- 指示語：要求提取相關信息
- **只包含當前 session 的日期和內容**
- 包含問題（所有 session 使用同一個問題）
- 要求輸出提取的筆記

### 3. 是否每次操作不會參考到其他 session？

**答案：是的，不會參考其他 session！**

- ✅ 每個 session 的 CoN prompt **只包含該 session 的內容**
- ✅ LLM 在壓縮時**看不到其他 session 的信息**
- ✅ 每個 session 的壓縮是**完全獨立的**

---

## 🔍 實際案例驗證

讓我們看一個實際的例子來驗證這個機制：

### 問題
"What was the first issue I had with my new car after its first service?"

### 3 個 Sessions

**Session 1** (2023/04/10 14:47):
- 包含關於 GPS 問題的討論
- CoN 壓縮後：`"The user mentioned that their first issue... was a problem with the GPS system"`

**Session 2** (2023/04/10 17:15):
- 包含關於路旅行的討論
- CoN 壓縮後：`"empty"`（無相關信息）

**Session 3** (2023/04/10 17:50):
- 包含關於汽車保養的討論
- CoN 壓縮後：`"empty"`（無相關信息）

### 觀察

1. **Session 1 的壓縮**：
   - 只看到 Session 1 的內容
   - 不知道 Session 2 和 Session 3 的存在
   - 成功提取了 GPS 問題的信息

2. **Session 2 的壓縮**：
   - 只看到 Session 2 的內容
   - 不知道 Session 1 和 Session 3 的存在
   - 判斷為無相關信息，輸出 "empty"

3. **Session 3 的壓縮**：
   - 只看到 Session 3 的內容
   - 不知道 Session 1 和 Session 2 的存在
   - 判斷為無相關信息，輸出 "empty"

---

## 💡 這種設計的影響

### 優點

1. **並行處理**: 理論上可以並行處理多個 sessions（雖然當前實現是串行的）
2. **獨立判斷**: 每個 session 獨立判斷是否相關，不會被其他 session 干擾
3. **簡化邏輯**: 不需要考慮 session 之間的關係

### 缺點

1. **無法利用跨 session 的上下文**: 
   - 如果問題需要比較多個 session 的信息，CoN 無法做到
   - 例如：問題問 "哪個 session 中提到的信息更早？"

2. **可能的信息丟失**:
   - 如果一個 session 的信息需要結合另一個 session 才能理解，可能會被錯誤地標記為 "empty"
   - 例如：Session 1 提到 "那個問題"，Session 2 才說明 "那個問題" 是什麼

3. **無法識別時序關係**:
   - 每個 session 獨立壓縮，無法識別信息更新的順序
   - 這可能是 B 類問題（Info Loss）的原因之一

---

## 📊 與 CoT 的對比

| 特性 | CoT | CoN |
|------|-----|-----|
| Session 處理 | 所有 sessions 一起處理 | 每個 session 單獨處理 |
| 上下文 | 可以看到所有 sessions | 每個 session 只能看到自己 |
| 跨 session 推理 | ✅ 可以 | ❌ 不可以 |
| 時序理解 | ✅ 可以 | ❌ 不可以 |
| 壓縮程度 | 無壓縮 | 極端壓縮（~3-10%） |

---

## 🔧 如何驗證

您可以通過以下方式驗證這個機制：

1. **查看生成日誌**: 檢查是否有多次 LLM 調用（每個 session 一次）
2. **查看 CoN prompt**: 確認每個 prompt 只包含一個 session
3. **分析壓縮結果**: 觀察不同 session 的壓縮結果是否獨立

---

## 📁 相關文件

- **CoN Prompt 模板**: `prompts/con/origin.txt`
- **生成代碼**: `src/generation/run_generation.py` (第198-231行)
- **生成日誌**: `generation_logs/.../con/...jsonl`
- **分析報告**: `analysis_oracle/cot_success_con_fail_samples.md`

---

## 🎯 總結

CoN 的工作機制：

1. ✅ **單獨處理**: 每個 session 單獨調用 LLM 進行壓縮
2. ✅ **獨立判斷**: 每個 session 的壓縮不參考其他 session
3. ✅ **相同 prompt**: 所有 session 使用相同的 prompt 模板
4. ✅ **相同問題**: 所有 session 的壓縮都參考同一個問題

這種設計導致 CoN 無法進行跨 session 的推理，這可能是某些問題類型（如 temporal-reasoning、multi-session）表現較差的原因。

