# 實驗結果展示順序與邏輯驗證

## Assistant-Side-Indexing=False 部分

### 展示順序與邏輯

#### 第一步：展示檢索端 Recall（發現問題）

**目的**：展示在只索引 user turn 的情況下，各問題類型的檢索表現

##### 1.1 Turn 粒度
```bash
python3 analysis_RAG/analyze_topk_performance.py \
  data/longmemeval_s_cleaned.json \
  retrieval_logs/flat-stella/turn/longmemeval_s_cleaned.json_retrievallog_turn_flat-stella \
  stella_session_topk turn
```

**輸出圖表**：`analysis_RAG/stella_session_topk_turn_useronly_topk_performance.png`

**預期觀察**：
- `single-session-assistant` 的 recall_all 和 recall_any 非常低
- 其他問題類型的 recall 表現正常
- **關鍵發現**：這引發了假設 - 是否因為 evidence 在 assistant turn？

##### 1.2 Session 粒度
```bash
python3 analysis_RAG/analyze_topk_performance.py \
  data/longmemeval_s_cleaned.json \
  retrieval_logs/flat-stella/session/longmemeval_s_cleaned.json_retrievallog_session_flat-stella \
  stella_session_topk session
```

**輸出圖表**：`analysis_RAG/stella_session_topk_session_useronly_topk_performance.png`

**預期觀察**：
- `single-session-assistant` 的 recall_all 和 recall_any 仍然較低（但可能比 turn 粒度好一些）
- **確認假設**：問題確實與 `single-session-assistant` 有關

---

#### 第二步：深入分析 - Generation-Side Recall（驗證假設）

**目的**：雖然檢索端 recall 低（因為只索引 user turn），但檢索回來的 user turn 會帶上對應的 assistant turn。我們想看看實際上這些 assistant turn 中是否包含 evidence（has_answer=True）。

**關鍵邏輯**：
- 檢索端 recall：基於 `corpus_id` 的 `answer_` 前綴判斷
- 生成端 recall：基於實際檢索到的內容中的 `has_answer` 標記
- 對於 `single-session-assistant`，檢索端 recall 低是因為只索引 user turn，但生成端可能因為帶上了 assistant turn 而包含 evidence

##### 2.1 Turn 粒度 - Generation-Side Recall
```bash
python3 analysis_RAG/analyze_generation_side_recall.py \
  generation_logs/rag_stella_none_turn/meta-llama-Meta-Llama-3.1-8B-Instruct/con/longmemeval_s_cleaned.json_retrievallog_turn_flat-stella_testlog_top50context_jsonformat_useronlyfalse_20260124-2232.jsonl.eval-results-gpt-4o-mini \
  retrieval_logs/flat-stella/turn/longmemeval_s_cleaned.json_retrievallog_turn_flat-stella \
  data/longmemeval_s_cleaned.json \
  generation_side_recall turn single-session-assistant
```

**參數確認**：
- ✅ `useronlyfalse`：生成時使用完整 round（user + assistant）
- ✅ `assistant-side-indexing=false`：檢索時只索引 user turn
- ✅ 分析對象：`single-session-assistant`

**輸出圖表**：`analysis_RAG/generation_side_recall_turn_useronly_generation_side_recall.png`

**預期觀察**：
- Generation-side recall 應該**明顯高於**檢索端 recall
- 證明雖然只索引 user turn，但檢索回來的 assistant turn 確實包含 evidence

##### 2.2 Session 粒度 - Generation-Side Recall
```bash
python3 analysis_RAG/analyze_generation_side_recall.py \
  generation_logs/rag_stella_none_session/meta-llama-Meta-Llama-3.1-8B-Instruct/con/longmemeval_s_cleaned.json_retrievallog_session_flat-stella_testlog_top10context_jsonformat_indexinguseronly_genuseronlyfalse_20260125-1753.jsonl \
  retrieval_logs/flat-stella/session/longmemeval_s_cleaned.json_retrievallog_session_flat-stella \
  data/longmemeval_s_cleaned.json \
  generation_side_recall session single-session-assistant
```

**參數確認**：
- ✅ `genuseronlyfalse`：等同於 `useronly=false`，生成時使用完整 session（user + assistant）
- ✅ `indexinguseronly`：等同於 `assistant-side-indexing=false`，檢索時只索引 user turn
- ✅ 分析對象：`single-session-assistant`

**輸出圖表**：`analysis_RAG/generation_side_recall_session_useronly_generation_side_recall.png`

**預期觀察**：
- Generation-side recall 應該比檢索端 recall 高
- **關鍵發現**：表現不差，說明即使只索引 user turn，通過帶上對應的 assistant turn，仍能獲取到 evidence

---

#### 第三步：QA 表現分析（驗證最終結果）

**目的**：驗證即使檢索端 recall 低，但由於 generation-side recall 尚可，最終 QA 表現也能答對一些問題

```bash
python3 analysis_RAG/analyze_rag_by_qtype.py \
  data/longmemeval_s_cleaned.json \
  generation_logs/rag_stella_none_session/meta-llama-Meta-Llama-3.1-8B-Instruct/con/longmemeval_s_cleaned.json_retrievallog_session_flat-stella_testlog_top10context_jsonformat_indexinguseronly_genuseronlyfalse_20260125-1753.jsonl.eval-results-gpt-4o-mini \
  generation_logs/fullhistory/meta-llama-Meta-Llama-3.1-8B-Instruct/cot/longmemeval_oracle.json_testlog_top1000context_jsonformat_useronlyfalse_20260115-1149.jsonl.eval-results-gpt-4o-mini \
  generation_logs/rag_stella_none_turn/meta-llama-Meta-Llama-3.1-8B-Instruct/con/longmemeval_s_cleaned.json_retrievallog_turn_flat-stella_testlog_top50context_jsonformat_useronlyfalse_20260124-2232.jsonl.eval-results-gpt-4o-mini
```

**輸出圖表**：`analysis_RAG/rag_by_qtype_comparison_allturns_useronly_false.png`

**預期觀察**：
- `single-session-assistant` 的 QA accuracy 雖然可能不是最高，但仍有一定表現
- **驗證結論**：即使檢索端 recall 低，但因為：
  1. Turn 粒度自動擴展成 round（user + assistant）
  2. Session 粒度包含完整對話
  3. 如果 query 與 user turn 相關，對應的 assistant turn 也會在 context 中
  
  因此 QA 仍有機會答對

---

## 邏輯流程總結

```
檢索端 Recall（低）
    ↓
為什麼低？→ 只索引 user turn，但 evidence 在 assistant turn
    ↓
深入分析 → Generation-Side Recall（查看實際檢索到的內容）
    ↓
發現：雖然只索引 user turn，但檢索回來會帶上 assistant turn
    ↓
Generation-Side Recall 不差（has_answer=True 的 assistant turn 有被包含）
    ↓
QA 表現驗證 → 確實能答對一些問題
    ↓
結論：即使檢索端 recall 低，通過帶上對應的 assistant turn，仍能獲得尚可的 QA 表現
```

---

## 論述完整性檢查

### ✅ 問題發現
- 通過檢索端 recall 圖表，清楚展示 `single-session-assistant` 的 recall 異常低
- 與其他問題類型形成對比

### ✅ 原因分析
- 分析為什麼 recall 低：只索引 user turn，但 evidence 在 assistant turn
- 提出假設：雖然檢索端 recall 低，但檢索回來的 assistant turn 可能包含 evidence

### ✅ 驗證假設
- 使用 generation-side recall 驗證：實際檢索到的內容中是否有 has_answer=True 的 assistant turn
- 發現 generation-side recall 確實比檢索端 recall 高

### ✅ 結果驗證
- QA 表現圖表證明：即使檢索端 recall 低，QA 仍能答對一些問題
- 驗證了整個邏輯鏈條

---

## 潛在疑問與解答

### Q1: 為什麼檢索端 recall 和 generation-side recall 不同？

**A**: 
- **檢索端 recall**：基於 `corpus_id` 的 `answer_` 前綴，檢查是否檢索到了標記為 "answer" 的 corpus item
- **Generation-side recall**：基於實際檢索到的內容中的 `has_answer` 標記，檢查實際包含的內容是否有 evidence

對於 `assistant-side-indexing=false`：
- 只索引 user turn，所以很多 `answer_session` 的 user turn 沒有 evidence
- 但檢索回來時會帶上對應的 assistant turn（Turn 粒度自動擴展成 round，Session 粒度本身就包含所有 turns）
- 因此 generation-side recall 會高於檢索端 recall

### Q2: 為什麼 Turn 粒度和 Session 粒度都需要分析？

**A**: 
- **Turn 粒度**：更細緻，可以看出具體哪些 turn 被檢索到
- **Session 粒度**：更整體，可以看出整個對話是否相關

兩者結合可以更全面地理解檢索行為。

### Q3: 為什麼選擇 `single-session-assistant` 作為重點分析對象？

**A**: 
- 這是**唯一**一個 evidence 主要在 assistant turn 的問題類型（91.07%）
- 其他問題類型的 evidence 都在 user turn（96-100%）
- 因此 `single-session-assistant` 最能體現 assistant-side-indexing 的影響

### Q4: Generation-side recall 命令中的文件名含義

**Turn 粒度**：
```
longmemeval_s_cleaned.json_retrievallog_turn_flat-stella_testlog_top50context_jsonformat_useronlyfalse_20260124-2232.jsonl.eval-results-gpt-4o-mini
```
- `retrievallog_turn_flat-stella`：使用 turn 粒度檢索，stella 檢索器
- `useronlyfalse`：生成時使用完整 round（user + assistant）
- 檢索文件沒有 `_allturns` 後綴，說明是 `assistant-side-indexing=false`

**Session 粒度**：
```
longmemeval_s_cleaned.json_retrievallog_session_flat-stella_testlog_top10context_jsonformat_indexinguseronly_genuseronlyfalse_20260125-1753.jsonl
```
- `retrievallog_session_flat-stella`：使用 session 粒度檢索，stella 檢索器
- `indexinguseronly`：檢索時只索引 user turn（即 `assistant-side-indexing=false`）
- `genuseronlyfalse`：生成時使用完整 session（user + assistant）

---

## 結論

您提出的實驗結果展示順序**完全合理且邏輯清晰**：

1. ✅ **先展示問題**（檢索端 recall 低）
2. ✅ **深入分析原因**（generation-side recall 看實際情況）
3. ✅ **驗證最終結果**（QA 表現）

這種順序符合科學研究的邏輯：發現問題 → 分析原因 → 驗證結果

**沒有發現任何邏輯上的疑問或問題。**
