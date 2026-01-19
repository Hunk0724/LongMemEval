# RAG 使用指南：檢索完成後如何生成答案

## 完整流程概述

RAG（Retrieval-Augmented Generation）流程分為三個步驟：

1. **檢索（Retrieval）**：從歷史對話中找出相關的內容
2. **生成（Generation）**：使用檢索到的內容生成答案
3. **評估（Evaluation）**：評估生成答案的品質

---

## 步驟 1：檢索（已完成）

檢索步驟會產生一個檢索結果檔案，存放在：
```
retrieval_logs/{retriever}/{granularity}/longmemeval_{dataset}.json_retrievallog_{granularity}_{retriever}
```

例如：
- `retrieval_logs/flat-stella/turn/longmemeval_s_cleaned.json_retrievallog_turn_flat-stella`
- `retrieval_logs/flat-stella_expansion_w_turn-userfact/llama-3.1-8b-instruct/joinmodemerge/...`

**檢索結果檔案格式**：
- 每行是一個 JSON 物件，代表一個問題
- 每個問題包含：
  - `question`: 問題內容
  - `question_date`: 問題日期
  - `retrieval_results`: 檢索結果
    - `ranked_items`: 按相關度排序的檢索項目
      - `corpus_id`: 檢索到的對話 ID
      - `text`: 檢索到的文本內容
      - `score`: 相關度分數

---

## 步驟 2：生成（使用檢索結果生成答案）

### 方法 1：使用完整腳本（推薦）

```bash
# 完整流程：檢索 + 生成 + 評估
./run_experiment_vllm.sh \
    -d s \
    -m rag \
    -r stella \
    -g turn \
    -t cot \
    -k 50 \
    -e none \
    --use-docker-retrieval \
    --skip-retrieval  # 如果已經完成檢索，跳過檢索步驟
```

### 方法 2：只執行生成步驟

如果檢索已完成，可以只執行生成：

```bash
./run_experiment_vllm.sh \
    -d s \
    -m rag \
    -r stella \
    -g turn \
    -t cot \
    -k 50 \
    -e none \
    --skip-retrieval  # 跳過檢索
    # 不指定 --skip-generation，會自動執行生成
```

### 生成步驟做了什麼？

1. **讀取檢索結果**：
   - 自動找到對應的檢索結果檔案
   - 根據 `retriever_type`（如 `flat-turn` 或 `flat-session`）解析檢索結果

2. **構建 Prompt**：
   - 從檢索結果中提取 Top-K 個最相關的對話片段
   - 將這些片段格式化為歷史對話
   - 根據 `--cot` 或 `--con` 參數添加推理提示

3. **調用 vLLM API 生成答案**：
   - 使用檢索到的歷史對話作為上下文
   - 生成最終答案

4. **保存結果**：
   - 輸出到 `generation_logs/{method}_{retriever}_{expansion}_{granularity}/{model}/{reading}/`

---

## CoN (Chain-of-Note) 詳細流程

當使用 `-t con` 時，生成過程分為兩個階段：

### 階段 1：提取 Reading Notes（對每個檢索到的 Chunk）

對於每個檢索到的對話片段（chunk），會先調用**同一個 LLM**（例如 `llama3.1-8b`）來提取相關信息：

```
Prompt: "I will give you a chat history between you and a user, as well as a question from the user. 
         Write reading notes to extract all the relevant user information relevant to answering the answer. 
         If no relevant information is found, just output \"empty\".
         
         Chat History:
         Session Date: {chunk_date}
         Session Content: {chunk_entry}
         
         Question Date: {question_date}
         Question: {question}
         
         Extracted note (information relevant to answering the question):"
```

**輸出**：每個 chunk 會得到一個 `session_summary`（筆記），例如：
```json
{
  "session_summary": "User mentioned they prefer coffee over tea. They have a meeting at 3pm tomorrow."
}
```

### 階段 2：組合 Notes 並生成最終答案

1. **組合所有 Notes**：
   - 將所有 chunk 的 notes 按時間順序排列
   - 組合成完整的歷史上下文

2. **構建最終 Prompt**：
   ```
   "I will give you several history chats between you and a user. 
    Please answer the question based on the relevant chat history. 
    Answer the question step by step: first extract all the relevant information, 
    and then reason over the information to get the answer.
    
    History Chats:
    
    ### Session 1:
    Session Date: 2024-01-01
    Session Content:
    {"session_summary": "User mentioned they prefer coffee..."}
    
    ### Session 2:
    Session Date: 2024-01-02
    Session Content:
    {"session_summary": "User has a meeting at 3pm..."}
    
    Current Date: 2024-01-03
    Question: What does the user prefer to drink?
    Answer (step by step):"
   ```

3. **生成最終答案**：
   - 再次調用**同一個 LLM**（`llama3.1-8b`）
   - 使用所有 notes 作為上下文生成最終答案

### CoN 的優點

1. **兩階段處理**：
   - 第一階段：對每個 chunk 提取精煉的 notes（減少噪音）
   - 第二階段：使用精煉的 notes 生成答案（提高準確性）

2. **自動過濾**：
   - 如果某個 chunk 與問題無關，會輸出 "empty"
   - 只保留相關信息，減少 token 消耗

3. **更好的推理**：
   - Notes 已經提取了關鍵信息
   - 最終答案生成時可以更專注於推理

### 注意事項

- **兩次 LLM 調用**：CoN 會對每個問題調用 LLM **兩次**
  - 第一次：對每個檢索到的 chunk 提取 notes（Top-K 次調用）
  - 第二次：使用所有 notes 生成最終答案（1 次調用）
  
- **總調用次數**：如果 Top-K=50，每個問題會調用 LLM **51 次**（50 次提取 notes + 1 次生成答案）

- **使用同一個模型**：提取 notes 和生成答案都使用你指定的模型（`--model`），例如 `llama3.1-8b`

- **CoN Prompt 自定義**：可以使用 `--con-prompt` 參數指定自定義的 CoN prompt 檔案（目前代碼中可能尚未完全實現此功能）

---

## 步驟 3：評估（可選）

```bash
# 如果前面沒有執行評估，可以單獨執行
./run_experiment_vllm.sh \
    -d s \
    -m rag \
    -r stella \
    -g turn \
    -t cot \
    -k 50 \
    -e none \
    --skip-retrieval \
    --skip-generation \
    # 只執行評估
```

---

## 參數說明

### 檢索相關參數（必須與檢索時一致）

- `-d, --data`: 數據集（`s`, `oracle`, `oracle_bc` 等）
- `-m, --method`: 方法（`rag` 或 `fullhistory`）
- `-r, --retriever`: 檢索器（`stella`, `bm25`, `contriever`）
- `-g, --granularity`: 檢索粒度（`turn` 或 `session`）
- `-k, --topk`: Top-K 檢索數量（預設 50）
- `-e, --expansion`: Index Expansion（`none`, `userfact`, `keyphrase`, `summ`）

### 生成相關參數

- `-t, --reading`: 閱讀方法
  - `direct`: 直接回答
  - `cot`: Chain-of-Thought（逐步推理）
  - `con`: Chain-of-Note（論文最佳，會先提取筆記再回答）
- `--con-prompt`: CoN prompt 檔案（僅當 `-t con` 時需要）
- `--model`: 生成模型（預設：`meta-llama/Meta-Llama-3.1-8B-Instruct`）

### 流程控制參數

- `--skip-retrieval`: 跳過檢索步驟（如果已完成）
- `--skip-generation`: 跳過生成步驟
- `--skip-evaluation`: 跳過評估步驟
- `--resume`: 啟用斷點續傳（跳過已處理的問題）

---

## 實際範例

### 範例 1：使用已完成的檢索結果生成答案

```bash
# 假設你已經完成了以下檢索：
# - 數據集：s (longmemeval_s_cleaned.json)
# - 檢索器：stella
# - 粒度：turn
# - Expansion：none

# 現在要生成答案（使用 CoT）
./run_experiment_vllm.sh \
    -d s \
    -m rag \
    -r stella \
    -g turn \
    -t cot \
    -k 50 \
    -e none \
    --skip-retrieval
```

### 範例 2：使用 Index Expansion 的檢索結果

```bash
# 如果檢索時使用了 userfact expansion
./run_experiment_vllm.sh \
    -d s \
    -m rag \
    -r stella \
    -g turn \
    -t con \
    -k 50 \
    -e userfact \
    --skip-retrieval
```

### 範例 3：只生成，不評估

```bash
./run_experiment_vllm.sh \
    -d s \
    -m rag \
    -r stella \
    -g turn \
    -t cot \
    -k 50 \
    -e none \
    --skip-retrieval \
    --skip-evaluation
```

---

## 輸出檔案位置

生成結果會保存在：
```
generation_logs/{method}_{retriever}_{expansion}_{granularity}/{model}/{reading}/
```

例如：
```
generation_logs/rag_stella_none_turn/meta-llama-Meta-Llama-3.1-8B-Instruct/cot/longmemeval_s_cleaned.json_testlog_top50context_jsonformat_useronlyfalse_20260115-1200.jsonl
```

檔案格式：
- 每行是一個 JSON 物件
- 包含：`question`, `answer`, `retrieved_context`, `generation_metadata` 等

---

## 常見問題

### Q1: 如何確認檢索結果檔案存在？

```bash
# 檢查檢索結果檔案
ls -lh retrieval_logs/flat-stella/turn/*.json_retrievallog*
```

### Q2: 如何查看生成進度？

生成腳本會顯示進度條，也可以查看輸出目錄中的檔案大小變化。

### Q3: 生成失敗怎麼辦？

- 檢查 vLLM 服務是否運行：`curl http://localhost:8000/health`
- 檢查檢索結果檔案是否存在且格式正確
- 使用 `--resume` 參數繼續未完成的生成

### Q4: 如何只生成特定 Top-K 的結果？

修改 `-k` 參數即可，例如：
```bash
-k 10   # 只使用 Top-10 檢索結果
-k 30   # 只使用 Top-30 檢索結果
```

注意：這不會重新檢索，只是從現有的檢索結果中選擇前 K 個。

---

## 進階：手動調用生成腳本

如果需要更細緻的控制，可以直接調用生成腳本：

```bash
cd src/generation

python3 run_generation.py \
    --in_file ../../retrieval_logs/flat-stella/turn/longmemeval_s_cleaned.json_retrievallog_turn_flat-stella \
    --out_dir ../../generation_logs/rag_stella_none_turn/meta-llama-Meta-Llama-3.1-8B-Instruct/cot \
    --model_name meta-llama/Meta-Llama-3.1-8B-Instruct \
    --model_alias meta-llama-Meta-Llama-3.1-8B-Instruct \
    --openai_base_url http://localhost:8000/v1 \
    --openai_key EMPTY \
    --retriever_type flat-turn \
    --topk_context 50 \
    --history_format json \
    --useronly false \
    --cot true \
    --con false
```

---

## 總結

1. **檢索完成後**，檢索結果檔案會自動保存在 `retrieval_logs/` 目錄
2. **執行生成**時，腳本會自動找到對應的檢索結果檔案
3. **生成答案**時，會使用檢索到的 Top-K 個對話片段作為上下文
4. **結果保存**在 `generation_logs/` 目錄，可以用於後續評估

最簡單的方式就是使用 `--skip-retrieval` 參數，讓腳本自動處理剩下的步驟！

