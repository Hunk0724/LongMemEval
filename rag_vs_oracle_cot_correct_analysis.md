# RAG 表現分析（以 Oracle CoT 答對題目為基準）

## 分析說明

本分析以 **Oracle CoT 答對的題目**為基準，檢視 RAG Turn 和 Session 在這些題目上的表現。

### 分類定義

1. **Easy Wins** (綠色): Turn 對 且 Session 對 - 兩個都能解，隨便選
2. **Fragmentation Gap** (藍色): Turn 錯 但 Session 對 - 需要大顆粒，Session 勝
3. **Noise Gap** (紅色): Session 錯 但 Turn 對 - 需要小顆粒去噪，Turn 勝
4. **Hard Retrieval** (灰色): Turn 錯 且 Session 錯 - 即使 Oracle 對，RAG 也檢索不到或干擾太強

---

## 統計表格

| Question Type | Total | Easy Wins | Fragmentation Gap | Noise Gap | Hard Retrieval |
|---------------|-------|-----------|-------------------|-----------|----------------|
| `knowledge-update` | 56 | 38 | 4 | 7 | 7 |
| `multi-session` | 60 | 23 | 13 | 9 | 15 |
| `single-session-assistant` | 55 | 37 | 11 | 4 | 3 |
| `single-session-preference` | 14 | 6 | 0 | 1 | 7 |
| `single-session-user` | 62 | 52 | 1 | 7 | 2 |
| `temporal-reasoning` | 70 | 21 | 12 | 10 | 27 |

---

## 視覺化圖表

![RAG vs Oracle CoT Correct](rag_vs_oracle_cot_correct_stacked.png)

## 關鍵發現

### 整體統計

- **總題數** (Oracle CoT 答對): 317
- **Easy Wins**: 177 (55.8%)
- **Fragmentation Gap**: 41 (12.9%)
- **Noise Gap**: 38 (12.0%)
- **Hard Retrieval**: 61 (19.2%)

### 各問題類型分析

#### knowledge-update

- 總數: 56
- Easy Wins: 38 (67.9%)
- Fragmentation Gap: 4 (7.1%)
- Noise Gap: 7 (12.5%)
- Hard Retrieval: 7 (12.5%)

#### multi-session

- 總數: 60
- Easy Wins: 23 (38.3%)
- Fragmentation Gap: 13 (21.7%)
- Noise Gap: 9 (15.0%)
- Hard Retrieval: 15 (25.0%)

#### single-session-assistant

- 總數: 55
- Easy Wins: 37 (67.3%)
- Fragmentation Gap: 11 (20.0%)
- Noise Gap: 4 (7.3%)
- Hard Retrieval: 3 (5.5%)

#### single-session-preference

- 總數: 14
- Easy Wins: 6 (42.9%)
- Fragmentation Gap: 0 (0.0%)
- Noise Gap: 1 (7.1%)
- Hard Retrieval: 7 (50.0%)

#### single-session-user

- 總數: 62
- Easy Wins: 52 (83.9%)
- Fragmentation Gap: 1 (1.6%)
- Noise Gap: 7 (11.3%)
- Hard Retrieval: 2 (3.2%)

#### temporal-reasoning

- 總數: 70
- Easy Wins: 21 (30.0%)
- Fragmentation Gap: 12 (17.1%)
- Noise Gap: 10 (14.3%)
- Hard Retrieval: 27 (38.6%)

