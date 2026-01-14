# CoT 和 CoN Prompt 組成結構說明

## 📋 概述

本文檔詳細說明 CoT (Chain-of-Thought) 和 CoN (Chain-of-Note) 兩種方法的 prompt 組成結構，以及它們之間的差異。

## 🎯 核心結論

**CoT 和 CoN 的最終 prompt 只有一個差異：History Chats 部分**

```
┌─────────────────────────────────────────────────────────┐
│                    CoT Prompt                            │
├─────────────────────────────────────────────────────────┤
│ 1. 開頭指示 (Instruction)          ✅ 相同              │
│ 2. History Chats                    🔴 差異：Raw Sessions │
│    - Session 1: [完整對話 JSON]                         │
│    - Session 2: [完整對話 JSON]                         │
│ 3. Current Date                     ✅ 相同              │
│ 4. Question                         ✅ 相同              │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│                    CoN Prompt                            │
├─────────────────────────────────────────────────────────┤
│ 1. 開頭指示 (Instruction)          ✅ 相同              │
│ 2. History Chats                    🔴 差異：CoN Summaries │
│    - Session 1: {"session_summary": "..."}              │
│    - Session 2: {"session_summary": "empty"}           │
│ 3. Current Date                     ✅ 相同              │
│ 4. Question                         ✅ 相同              │
└─────────────────────────────────────────────────────────┘
```

**除了 History Chats 部分，其他所有部分都完全相同！**

## 🔍 Prompt 組成結構

### 共同結構

CoT 和 CoN 的 prompt 都包含以下四個主要部分：

```
1. 開頭指示 (Instruction)
2. History Chats (多個 Sessions)  ← 唯一的差異在這裡！
3. Current Date
4. Question
```

---

## 📝 CoT Prompt 結構

### 1. 開頭指示 (Instruction)

```
I will give you several history chats between you and a user. 
Please answer the question based on the relevant chat history. 
Answer the question step by step: first extract all the relevant 
information, and then reason over the information to get the answer.
```

**說明**: 指示 LLM 如何處理歷史對話並回答問題。

### 2. History Chats

每個 Session 的格式：

```
### Session N:
Session Date: YYYY/MM/DD (Day) HH:MM
Session Content:

[完整的對話 JSON 數組]
```

**Session Content 內容**:
- 包含完整的對話歷史
- 格式為 JSON 數組，每個元素包含 `role` 和 `content`
- 例如：
  ```json
  [
    {"role": "user", "content": "..."},
    {"role": "assistant", "content": "..."},
    ...
  ]
  ```

**特點**:
- ✅ 保留所有原始對話內容
- ✅ 包含完整的上下文信息
- ❌ 文本長度較大（通常數千到上萬 tokens）

### 3. Current Date

```
Current Date: YYYY/MM/DD (Day) HH:MM
```

**說明**: 當前日期，用於時間相關的推理。

### 4. Question

```
Question: [問題內容]
Answer (step by step):
```

**說明**: 要回答的問題。

---

## 📝 CoN Prompt 結構

### 1. 開頭指示 (Instruction)

**與 CoT 完全相同**

```
I will give you several history chats between you and a user. 
Please answer the question based on the relevant chat history. 
Answer the question step by step: first extract all the relevant 
information, and then reason over the information to get the answer.
```

### 2. History Chats

每個 Session 的格式：

```
### Session N:
Session Date: YYYY/MM/DD (Day) HH:MM
Session Content:

{"session_summary": "[壓縮後的摘要]"}
```

**Session Content 內容**:
- 只包含壓縮後的摘要（`session_summary`）
- 格式為 JSON 對象
- 如果該 session 無相關信息，則為 `{"session_summary": "empty"}`

**特點**:
- ✅ 大幅減少文本長度（通常只有數百 tokens）
- ✅ 只保留與問題相關的核心信息
- ❌ 可能丟失部分細節信息

### 3. Current Date

**與 CoT 完全相同**

```
Current Date: YYYY/MM/DD (Day) HH:MM
```

### 4. Question

**與 CoT 完全相同**

```
Question: [問題內容]
Answer (step by step):
```

---

## 🔄 對比總結

### 相同部分

| 部分 | CoT | CoN | 說明 |
|------|-----|-----|------|
| 開頭指示 | ✅ | ✅ | 完全相同 |
| Current Date | ✅ | ✅ | 完全相同 |
| Question | ✅ | ✅ | 完全相同 |

### 不同部分（唯一差異）

| 部分 | CoT | CoN | 差異 |
|------|-----|-----|------|
| **History Chats** | **Raw Sessions（完整對話）** | **CoN Session Summaries（壓縮摘要）** | **這是唯一的差異！** |
| Session Content 格式 | 完整對話 JSON 數組 | 壓縮摘要 JSON 對象 | 格式不同 |
| 文本長度 | 大（數千-上萬 tokens） | 小（數百 tokens） | 壓縮比通常 3-10% |
| 信息完整性 | 完整 | 可能丟失細節 | CoN 可能丟失非核心信息 |

**關鍵點**：除了 History Chats 部分，CoT 和 CoN 的 prompt 結構完全相同！

---

## 📊 實際案例對比

### 案例：單個 Session 的問題

**CoT Prompt**:
```
### Session 1:
Session Date: 2023/05/28 (Sun) 15:55
Session Content:

[{"role": "user", "content": "How do Indie music artists..."}, 
 {"role": "assistant", "content": "As an AI language model..."}, 
 ...]
```
- **長度**: 3123 字符
- **Tokens**: ~825 tokens

**CoN Prompt**:
```
### Session 1:
Session Date: 2023/05/28 (Sun) 15:55
Session Content:

{"session_summary": "Extracted note:\n* The user is referring to...\n* The last message from the assistant was: \"10. Revolution Hall\""}
```
- **長度**: 480 字符
- **Tokens**: ~251 tokens
- **壓縮比**: 30.4%

---

## 🔧 Prompt 生成流程

### CoT 流程

1. **載入原始數據**: 從數據集載入問題和相關的 evidence sessions
2. **構建 Prompt**:
   - 添加開頭指示
   - 對每個 evidence session，添加完整的對話內容
   - 添加 Current Date
   - 添加 Question
3. **發送給 LLM**: 直接使用完整 prompt 生成回答

### CoN 流程

1. **載入原始數據**: 從數據集載入問題和相關的 evidence sessions
2. **壓縮階段** (對每個 session):
   - 使用 CoN prompt 模板調用 LLM
   - LLM 生成 `session_summary`
   - 如果無相關信息，返回 `"empty"`
3. **構建最終 Prompt**:
   - 添加開頭指示
   - 對每個 evidence session，添加壓縮後的 `session_summary`
   - 添加 Current Date
   - 添加 Question
4. **發送給 LLM**: 使用壓縮後的 prompt 生成回答

---

## 📁 相關文件

- **生成日誌**: `generation_logs/.../cot/...jsonl` 和 `generation_logs/.../con/...jsonl`
- **評估結果**: `generation_logs/.../cot/...eval-results-gpt-4o-mini` 和 `generation_logs/.../con/...eval-results-gpt-4o-mini`
- **Prompt 結構分析**: `analysis_oracle/prompt_structure_analysis.txt`
- **樣本問題詳細分析**: `analysis_oracle/sample_questions_detailed.txt`

---

## 💡 關鍵洞察

### 核心差異

**CoT 和 CoN 的最終 prompt 只有一個差異：History Chats 部分**

| 部分 | CoT | CoN |
|------|-----|-----|
| 開頭指示 | ✅ 相同 | ✅ 相同 |
| **History Chats** | **Raw Sessions（完整對話）** | **CoN Session Summaries（壓縮摘要）** |
| Current Date | ✅ 相同 | ✅ 相同 |
| Question | ✅ 相同 | ✅ 相同 |

**換句話說**：
- CoT 的 History Chats = 原始 sessions 的完整對話內容
- CoN 的 History Chats = 經過 CoN 壓縮後的 session summaries

除了 History Chats 部分，其他所有部分都完全相同！

### 其他重要洞察

1. **CoN 的壓縮是在生成最終 prompt 之前進行的**：
   - 對每個 session 單獨調用 LLM 進行壓縮
   - 每個 session 的壓縮是獨立的，不參考其他 session
   - 將所有壓縮結果組合起來形成最終 prompt

2. **壓縮效果顯著**：
   - 通常可以將 tokens 減少 70-95%
   - 但可能導致信息丟失（B 類問題）

3. **評估流程**：
   - 生成日誌（`.jsonl`）包含 `hypothesis`（LLM 的輸出）
   - 評估腳本讀取 `hypothesis`，與正確答案一起發送給 GPT-4o-mini 進行評估
   - 評估結果保存在 `.eval-results-gpt-4o-mini` 文件中

---

## 🔍 如何查看 Prompt 結構

使用以下腳本分析 prompt 結構：

```bash
python3 analysis_oracle/analyze_prompt_structure.py \
  <cot_gen_file> \
  <con_gen_file> \
  [question_id]
```

這會生成詳細的 prompt 結構分析報告。

