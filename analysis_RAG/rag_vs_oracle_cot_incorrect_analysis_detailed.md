# RAG 在 Oracle CoT 答錯題目中的表現分析

本報告分析在 Oracle CoT 答錯的題目中，RAG Turn 和 Session 配置的表現情況。
**重要**：本報告使用檢索日誌中的 `recall_all@50` 指標來判斷是否檢索到所有 evidence。

## 分類說明

- **Turn: Success, Session: Success** (Both ✓): Turn 和 Session 都答對
- **Turn: Success, Session: Fail**: Turn 答對但 Session 答錯
- **Turn: Fail, Session: Success**: Turn 答錯但 Session 答對
- **Turn: Fail (Not Retrieval)**: Turn 答錯且 `recall_all@50 < 1.0`（未檢索到所有 evidence）
- **Session: Fail (Not Retrieval)**: Session 答錯且 `recall_all@50 < 1.0`（未檢索到所有 evidence）
- **Both: Fail (Not Retrieval)**: Turn 和 Session 都答錯且都 `recall_all@50 < 1.0`（都未檢索到所有 evidence）
- **Turn: Fail, Session: Fail (Retrieved)**: Turn 和 Session 都答錯但都 `recall_all@50 = 1.0`（都檢索到所有 evidence）

## 統計總覽

| Question Type | Both ✓ | Turn Only | Session Only | Turn not retrieval | Session not retrieval | Both not retrieval | Both ✗ (retrieved) | Total |
|---------------|--------|-----------|--------------|-------------------|----------------------|---------------------|---------------------|-------|
| knowledge-update | 13 | 2 | 5 | 0 | 0 | 0 | 2 | 22 |
| multi-session | 10 | 11 | 18 | 0 | 0 | 0 | 34 | 73 |
| single-session-assistant | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| single-session-preference | 1 | 1 | 1 | 0 | 0 | 0 | 13 | 16 |
| single-session-user | 2 | 1 | 4 | 0 | 0 | 0 | 1 | 8 |
| temporal-reasoning | 9 | 10 | 7 | 3 | 0 | 0 | 34 | 63 |


## 圖表

![RAG Performance on Oracle CoT Incorrect Questions](rag_vs_oracle_cot_incorrect_stacked_detailed.png)

## 觀察

從統計結果可以看出：

1. **檢索系統表現**：大部分題目都能成功檢索到所有 evidence（`recall_all@50 = 1.0`），但仍有少數題目存在檢索失敗的情況。

2. **檢索失敗的情況**：有少數題目的 `recall_all@50 < 1.0`，這表明：
   - 某些 answer_sessions 對應的所有 turns 沒有都在 Top-50 中
   - 這可能導致 RAG 系統無法獲得完整的相關信息

3. **兩者都錯但都檢索到的情況**：有相當數量的題目是"兩者都錯但都檢索到所有 evidence"的情況，這表明：
   - 檢索系統能夠成功檢索到所有相關信息
   - 但 RAG 系統在理解或推理上存在困難
   - 這與 Oracle CoT 答錯的情況類似，可能是問題本身較難或需要更複雜的推理

## 結論

本分析顯示了：
- 檢索系統在大部分題目上能夠成功檢索到所有 evidence（`recall_all@50 = 1.0`）
- 但仍有一些題目存在檢索失敗的情況（`recall_all@50 < 1.0`）
- 當 RAG 系統在檢索到所有 evidence 的情況下仍然答錯時，問題可能出在理解或推理階段，而非檢索階段

