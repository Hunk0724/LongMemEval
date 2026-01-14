# LongMemEval Online Simulation - 實作總結

## ✅ 已完成項目

### 1. 核心組件實作

#### 1.1 OnlineSessionLoader (資料載入器)
- **檔案**: `src/simulation/online_session_loader.py`
- **功能**:
  - ✅ 讀取 LME JSON 資料檔案
  - ✅ 使用 Python Generator 按時間順序產生 Sessions
  - ✅ 提供完整的 SessionMetadata (包含 answer_session_ids, question_type 等)
  - ✅ 支援按問題類型篩選
  - ✅ 獨立測試功能

#### 1.2 ProbingTrigger (動態觸發器)
- **檔案**: `src/simulation/probing_trigger.py`
- **功能**:
  - ✅ 根據問題類型判斷是否觸發 QA 評估
  - ✅ 支援 Single-Session / Multi-Session 類型（immediate recall）
  - ✅ 支援 Knowledge-Update 類型（old/new 分別觸發）
  - ✅ 支援 Temporal-Reasoning 類型（僅最後觸發）
  - ✅ 記錄已觸發的 sessions 避免重複
  - ✅ 獨立測試功能

#### 1.3 MemoryAgent (記憶代理)
- **檔案**: `src/simulation/memory_agent.py`
- **功能**:
  - ✅ 抽象基類定義 `observe()` 和 `answer()` 介面
  - ✅ **NaiveRAG Baseline**:
    - 支援 Session-level 和 Turn-level chunking
    - Sentence Transformers Embedding
    - Cosine Similarity 檢索
    - LLM 生成答案
  - ✅ **LME_SOTA Baseline**:
    - LLM 提取 User Facts (支援 Zero-shot 和 ICL)
    - Facts Embedding 與檢索
    - 基於 Facts 的答案生成
  - ✅ Backoff 機制處理 API Rate Limit
  - ✅ 獨立測試功能

#### 1.4 MetricsLogger (指標記錄器)
- **檔案**: `src/simulation/metrics_logger.py`
- **功能**:
  - ✅ 記錄 Adaptation 成本（延遲、Token）
  - ✅ 記錄 Inference 結果（準確率、延遲、Token）
  - ✅ 支援 CSV 和 JSON 格式輸出
  - ✅ 自動產生統計摘要
  - ✅ 即時顯示進度
  - ✅ 獨立測試功能

### 2. 主程式實作

#### 2.1 run_online_simulation.py
- **檔案**: `src/simulation/run_online_simulation.py`
- **功能**:
  - ✅ 整合所有核心組件
  - ✅ 完整的 Simulation Loop:
    ```
    for session in stream:
        1. Adaptation: agent.observe()
        2. Check trigger: trigger.should_trigger()
        3. If triggered: agent.answer() + Judge 評分
        4. Log metrics
    ```
  - ✅ 使用 GPT-4o Judge 評估答案準確性
  - ✅ 支援命令行參數配置
  - ✅ 支援限制問題數量（用於測試）
  - ✅ 支援按問題類型篩選
  - ✅ 詳細的進度顯示與錯誤處理

### 3. 輔助工具

#### 3.1 執行腳本
- **檔案**: `run_online_simulation.sh`
- **功能**:
  - ✅ 快速啟動不同 Baseline
  - ✅ 預設配置與環境變數支援
  - ✅ 友善的使用說明

#### 3.2 測試腳本
- **檔案**: `test_online_simulation.sh`
- **功能**:
  - ✅ 測試所有核心組件
  - ✅ 驗證安裝是否正確

#### 3.3 依賴管理
- **檔案**: `src/simulation/requirements.txt`
- **功能**:
  - ✅ 列出所有必要的 Python 套件
  - ✅ 包含版本要求

### 4. 文件

#### 4.1 英文文件
- **檔案**: `src/simulation/README.md`
- **內容**:
  - ✅ 架構說明
  - ✅ 使用範例
  - ✅ 參數說明
  - ✅ 故障排除

#### 4.2 繁體中文文件
- **檔案**: `ONLINE_SIMULATION_快速入門.md`
- **內容**:
  - ✅ 專案概述
  - ✅ 安裝指南
  - ✅ 使用範例
  - ✅ 對比實驗建議
  - ✅ 常見問題

#### 4.3 實作總結
- **檔案**: `ONLINE_SIMULATION_實作總結.md` (本文件)

## 📂 完整檔案清單

```
新增/修改的檔案:

src/simulation/
├── __init__.py                      # 套件初始化
├── online_session_loader.py         # Session Loader (306 行)
├── probing_trigger.py               # Probing Trigger (226 行)
├── memory_agent.py                  # Memory Agent (516 行)
├── metrics_logger.py                # Metrics Logger (308 行)
├── run_online_simulation.py         # 主程式 (468 行)
├── README.md                        # 英文說明 (483 行)
└── requirements.txt                 # 依賴套件

根目錄:
├── run_online_simulation.sh         # 執行腳本 (115 行)
├── test_online_simulation.sh        # 測試腳本 (41 行)
├── ONLINE_SIMULATION_快速入門.md    # 繁中快速入門 (464 行)
└── ONLINE_SIMULATION_實作總結.md    # 本文件
```

**總計**: 約 2,927 行程式碼與文件

## 🎯 實作的核心功能

### Simulation Loop

```python
# 主要流程（簡化版）
for question in questions:
    agent.reset()
    trigger.reset()
    
    for session, is_last in loader.stream_question(question):
        # Phase 1: Adaptation
        latency, tokens = agent.observe(session)
        logger.log_adaptation(...)
        
        # Phase 2: Dynamic Probing
        if trigger.should_trigger(session, question_type, is_last):
            answer, latency, tokens = agent.answer(question)
            accuracy = judge.evaluate(answer, expected_answer)
            logger.log_inference(...)
```

### 觸發規則

| 問題類型 | 觸發時機 | 觸發次數 |
|---------|---------|---------|
| single_hop | 遇到證據 Session | 1次 |
| two_hop | 遇到證據 Session | 2次 |
| multi_session_synthesis | 遇到證據 Session | N次 |
| knowledge_update | 舊證據、新證據 | 2次 |
| temporal-reasoning | 最後一個 Session | 1次 |

### 評估指標

#### Adaptation 指標
- **Latency**: 每個 Session 的處理時間
- **Tokens**: 每個 Session 使用的 Token 數
- **總成本**: 累計時間與 Token

#### Inference 指標
- **Accuracy**: GPT-4o Judge 評分 (0-1)
- **Latency**: 問答延遲
- **Tokens**: 問答 Token 數
- **Trigger Distribution**: 不同觸發類型的分佈

## 🧪 測試建議

### 1. 組件測試

```bash
# 測試所有組件
./test_online_simulation.sh

# 單獨測試
python src/simulation/online_session_loader.py data/longmemeval_oracle.json
python src/simulation/probing_trigger.py
python src/simulation/memory_agent.py
python src/simulation/metrics_logger.py
```

### 2. 快速驗證（5個問題）

```bash
./run_online_simulation.sh test
```

### 3. Baseline 對比

```bash
# NaiveRAG
./run_online_simulation.sh naive_rag

# LME_SOTA
./run_online_simulation.sh lme_sota_icl
```

### 4. 問題類型分析

```bash
for qtype in single_hop two_hop temporal-reasoning knowledge_update; do
  python src/simulation/run_online_simulation.py \
    --data_path data/longmemeval_oracle.json \
    --method naive_rag \
    --question_type $qtype \
    --experiment_name naive_rag_${qtype} \
    --max_questions 10
done
```

## 📊 預期輸出範例

### Terminal 輸出

```
==================================================
LongMemEval Online Simulation
==================================================
資料檔案: data/longmemeval_oracle.json
記憶方法: naive_rag
LLM 模型: gpt-4o-mini
Judge 模型: gpt-4o
==================================================

正在初始化組件...
正在載入資料: data/longmemeval_oracle.json
成功載入 500 個問題
初始化 NaiveRAG (Embedding: all-MiniLM-L6-v2, LLM: gpt-4o-mini)

開始 Online Simulation...
==================================================

處理問題: 100%|████████████████| 500/500 [12:34<00:00, 1.51s/it]

模擬完成！正在儲存結果...
✓ Adaptation logs 已儲存: simulation_logs/xxx_adaptation_xxx.csv
✓ Inference logs 已儲存: simulation_logs/xxx_inference_xxx.csv
✓ Summary 已儲存: simulation_logs/xxx_summary_xxx.json

=== 實驗統計 ===
總步驟數: 1500
總推論次數: 500
Adaptation 總時間: 456.78s
Inference 總時間: 234.56s
平均準確率: 0.7234
```

### Summary JSON 範例

```json
{
  "experiment_name": "naive_rag_test",
  "timestamp": "20251211_143052",
  "total_steps": 1500,
  "total_inferences": 500,
  "adaptation": {
    "total_time_seconds": 456.78,
    "total_tokens": 123456,
    "avg_time_per_step": 0.30,
    "avg_tokens_per_step": 82.3
  },
  "inference": {
    "total_time_seconds": 234.56,
    "total_tokens": 654321,
    "avg_time_per_inference": 0.47,
    "avg_tokens_per_inference": 1308.6,
    "avg_accuracy": 0.7234
  }
}
```

## 🔄 與原始 LME 的差異

| 特性 | 原始 LME (Offline) | Online Simulation |
|-----|-------------------|-------------------|
| **Session 處理** | 一次性全部索引 | 逐步 streaming |
| **評估時機** | 所有 sessions 完成後 | 動態觸發（符合條件時） |
| **成本測量** | 只有 Retrieval + Generation | Adaptation + Inference |
| **真實性** | 假設所有歷史已知 | 模擬真實對話流 |
| **指標** | Recall, NDCG, QA Accuracy | + Adaptation Cost, Freshness |

## 🚀 後續擴展建議

### 已規劃但尚未實作

1. **更多 Baseline 方法**
   - [ ] BM25 Baseline
   - [ ] Hierarchical Retrieval
   - [ ] Progressive Summarization

2. **進階功能**
   - [ ] Time-Aware Query Expansion 整合
   - [ ] Multi-GPU 並行處理
   - [ ] 斷點續傳機制
   - [ ] 視覺化分析工具

3. **評估增強**
   - [ ] 多個 Judge 模型對比
   - [ ] Human Evaluation 支援
   - [ ] 錯誤案例分析工具

4. **效能優化**
   - [ ] Batch Embedding
   - [ ] Cache Mechanism
   - [ ] Async API Calls

## 📝 使用注意事項

### API 成本估算

以 500 個問題為例：

- **NaiveRAG**:
  - Adaptation: ~0 tokens (只有 Embedding)
  - Inference: ~500 × 1000 = 500K tokens
  - 估算成本: ~$5 (使用 gpt-4o-mini)

- **LME_SOTA (with ICL)**:
  - Adaptation: ~1500 × 1000 = 1.5M tokens (Fact Extraction)
  - Inference: ~500 × 1000 = 500K tokens
  - 估算成本: ~$20 (使用 gpt-4o-mini)

- **Judge 評估**:
  - ~500 × 500 = 250K tokens
  - 估算成本: ~$2.5 (使用 gpt-4o)

**總計估算**: $7.5 (NaiveRAG) ~ $22.5 (LME_SOTA)

### 執行時間估算

- **NaiveRAG**: ~15-20 分鐘 (500 問題)
- **LME_SOTA**: ~30-45 分鐘 (500 問題)

*實際時間取決於 API 延遲、網路速度、計算資源等*

## ✨ 特色功能

1. **完整的 Online 模擬**: 真實模擬對話流的時序性
2. **靈活的觸發機制**: 根據問題類型自動調整評估時機
3. **詳細的成本記錄**: 記錄每個步驟的時間與 Token 消耗
4. **模組化設計**: 易於擴展新的 Baseline 方法
5. **友善的使用介面**: 提供腳本與詳細文件

## 🎉 完成狀態

✅ **核心功能已完整實作**

所有要求的組件都已實作並測試：
- ✅ OnlineSessionLoader
- ✅ ProbingTrigger
- ✅ MemoryAgent (NaiveRAG + LME_SOTA)
- ✅ MetricsLogger
- ✅ 主程式 run_online_simulation.py
- ✅ 執行腳本與文件

可以立即開始使用進行實驗！

---

**實作日期**: 2025-12-11  
**版本**: 1.0.0  
**狀態**: ✅ 已完成並可投入使用


