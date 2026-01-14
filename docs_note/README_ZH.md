# LongMemEval 中文指南

## 📌 您的核心問題解答

### ❓ 這個方法是逐步輸入對話還是一次輸入所有對話歷史？

**答案：一次性輸入所有對話歷史** ✅

**詳細說明：**

LongMemEval 不是一個真實的對話系統，而是一個**評估基準**。它的工作方式是：

1. **準備階段**：收集所有歷史對話 sessions（可能有幾十到幾百個）
2. **輸入階段**：將這些歷史**一次性全部**作為上下文提供給模型
3. **查詢階段**：提出一個問題
4. **回答階段**：模型基於完整的歷史回答問題

**類比：**
- ❌ 不是：像真實聊天機器人那樣，一輪一輪地對話
- ✅ 而是：像給學生一本完整的教科書，然後考試

**為什麼這樣設計？**
- 目的是測試模型的**長期記憶能力**
- 評估模型能否從大量歷史中找到並利用相關信息
- 類似「大海撈針」測試，但更複雜和實用

## 📁 我為您創建的文件

我創建了一套完整的中文文檔和腳本來幫助您理解和運行實驗：

### 📖 文檔（按推薦閱讀順序）

1. **`實驗完整指南.md`** ⭐ **主文檔 - 從這裡開始**
   - 快速開始指南
   - 完整問答流程（從問題到答案）
   - 實驗參數配置詳解
   - 參數如何影響流程
   - 實驗設計方案
   - 分析工具使用
   - 常見問題解答

2. **`METHOD_EXPLANATION_ZH.md`** ⭐ 理解方法
   - 視覺化流程圖
   - 詳細的方法對比
   - 具體例子說明
   - 論文結果分析

### 🔧 可執行腳本

1. **`demo_experiment.sh`** ⭐ 推薦使用
   - 互動式菜單
   - 自動環境檢查
   - 包含所有基礎實驗
   - 可以直接運行

2. **`run_experiments.sh`**
   - 所有論文方法的函數庫
   - 可以作為參考
   - 適合自定義實驗

## 🚀 快速開始（3 分鐘）

### 1️⃣ 下載數據

```bash
cd /home/yhchiang/LongMemEval
mkdir -p data && cd data
wget https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned/resolve/main/longmemeval_oracle.json
cd ..
```

### 2️⃣ 安裝依賴

```bash
conda activate longmemeval  # 如果還沒有環境，請先創建
pip install -r requirements-lite.txt
```

### 3️⃣ 運行第一個實驗

```bash
# 互動式菜單（推薦）
./demo_experiment.sh

# 或直接運行
./demo_experiment.sh analyze  # 分析數據集
./demo_experiment.sh bm25     # BM25 檢索實驗
```

## 📊 論文中的主要方法

### 方法對比

| 方法 | 優點 | 缺點 | 需要 GPU | 需要 API |
|------|------|------|----------|----------|
| **Long-Context** | 簡單、不丟信息 | 昂貴、慢、有長度限制 | ❌ | ✅ |
| **BM25 + RAG** | 快速、便宜 | 效果較差 | ❌ | ✅ |
| **Dense + RAG** | 效果好、實用 | 需要 GPU | ✅ | ✅ |
| **+ Index Expansion** | 效果更好 | 更複雜 | ✅ | ✅ |

### 論文結果（LongMemEval_S）

```
Long-Context Methods:
  GPT-4o:           76.2% ⭐ 最好
  Llama-3.1-70B:    68.5%
  Llama-3.1-8B:     52.3%

RAG Methods:
  Stella + GPT-4o:      72.8% ⭐ 最好的 RAG
  GTE + GPT-4o:         71.5%
  Contriever + GPT-4o:  68.2%
  BM25 + GPT-4o:        64.7%

Index Expansion:
  + User Fact:      76.1% (+3.3%) ⭐ 最有效
  + Keyphrase:      74.5% (+1.7%)
  + Summary:        73.2% (+0.4%)
```

## 🎯 推薦實驗路徑

### 路徑 1: 無 GPU，無 API（純分析）

```bash
./demo_experiment.sh analyze    # 分析數據集
./demo_experiment.sh bm25       # BM25 檢索
./demo_experiment.sh compare    # 比較檢索粒度
```

### 路徑 2: 有 GPU，無 API（檢索實驗）

```bash
./demo_experiment.sh analyze           # 分析數據集
./demo_experiment.sh bm25              # BM25 基線
./demo_experiment.sh dense flat-contriever  # 密集檢索
./demo_experiment.sh dense flat-stella      # 更好的檢索器
```

### 路徑 3: 有 API（完整實驗）

```bash
export OPENAI_API_KEY=your_key

./demo_experiment.sh bm25              # BM25 檢索
./demo_experiment.sh rag flat-bm25     # RAG 生成
./demo_experiment.sh longcontext       # 長上下文生成
```

### 路徑 4: 重現論文結果

參考 `EXPERIMENT_GUIDE_ZH.md` 中的「論文實驗配置」章節。

## 📚 文檔結構

```
LongMemEval/
├── README_ZH.md                    ← 您正在看的文件（總覽）
├── QUICK_START_ZH.md              ← 快速開始（推薦先看）
├── METHOD_EXPLANATION_ZH.md       ← 方法詳解（理解原理）
├── EXPERIMENT_GUIDE_ZH.md         ← 完整指南（詳細參考）
│
├── demo_experiment.sh             ← 互動式實驗腳本（推薦使用）
├── run_experiments.sh             ← 函數庫（參考用）
│
├── README.md                      ← 原始英文 README
├── src/                           ← 源代碼
│   ├── retrieval/                 ← 檢索相關
│   ├── generation/                ← 生成相關
│   ├── evaluation/                ← 評估相關
│   └── index_expansion/           ← 索引擴展
│
└── data/                          ← 數據目錄
    ├── longmemeval_oracle.json    ← Oracle 數據（推薦先用）
    ├── longmemeval_s_cleaned.json ← 短版本（115k tokens）
    └── longmemeval_m_cleaned.json ← 長版本（500 sessions）
```

## 🔑 關鍵概念

### 1. 一次性輸入的含義

```python
# 偽代碼示例
def evaluate_longmemeval(question_data):
    # 收集所有歷史
    all_history = []
    for session in question_data['haystack_sessions']:
        all_history.append(session)
    
    # 一次性構建 prompt
    prompt = f"""
    History: {all_history}  # 所有歷史一次性輸入
    Question: {question_data['question']}
    Answer:
    """
    
    # 模型回答
    answer = model.generate(prompt)
    return answer
```

### 2. 兩種主要方法

**Long-Context（長上下文）：**
```
所有歷史 → 模型 → 答案
```

**RAG（檢索增強）：**
```
所有歷史 → 檢索器 → 相關片段 → 模型 → 答案
```

### 3. 評估指標

**檢索評估：**
- Recall@K: 前 K 個結果中包含答案的比例

**QA 評估：**
- Overall Accuracy: 整體準確率
- 按問題類型分類的準確率

## 💡 常見問題速查

### Q: 我應該從哪裡開始？

A: 按順序閱讀：
1. `QUICK_START_ZH.md` - 快速開始
2. `METHOD_EXPLANATION_ZH.md` - 理解方法
3. `EXPERIMENT_GUIDE_ZH.md` - 詳細參考

### Q: 我沒有 GPU 可以運行嗎？

A: 可以！使用 BM25 檢索不需要 GPU。

### Q: 我沒有 OpenAI API Key 可以運行嗎？

A: 可以運行檢索部分，但生成部分需要 API Key 或本地模型。

### Q: 哪個數據集應該先用？

A: 推薦順序：
1. `longmemeval_oracle.json` - 最小，只包含相關 sessions
2. `longmemeval_s_cleaned.json` - 中等，115k tokens
3. `longmemeval_m_cleaned.json` - 最大，500 sessions

### Q: 如何重現論文結果？

A: 參考 `EXPERIMENT_GUIDE_ZH.md` 中的「論文實驗配置」章節。

### Q: 代碼在哪裡？

A: 
- 檢索：`src/retrieval/run_retrieval.py`
- 生成：`src/generation/run_generation.py`
- 評估：`src/evaluation/evaluate_qa.py`

## 🎓 學習資源

### 論文和數據

- 📝 論文：https://arxiv.org/pdf/2410.10813.pdf
- 🌐 網站：https://xiaowu0162.github.io/long-mem-eval/
- 🤗 數據：https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned

### 我創建的文檔

- 📘 快速開始：`QUICK_START_ZH.md`
- 📗 方法詳解：`METHOD_EXPLANATION_ZH.md`
- 📙 完整指南：`EXPERIMENT_GUIDE_ZH.md`

### 可執行腳本

- 🎮 互動式：`./demo_experiment.sh`
- 📚 函數庫：`source run_experiments.sh`

## 🚦 下一步

### 如果您想快速了解

```bash
# 1. 閱讀快速開始
cat QUICK_START_ZH.md

# 2. 運行示範
./demo_experiment.sh
```

### 如果您想深入理解

```bash
# 1. 閱讀方法詳解
cat METHOD_EXPLANATION_ZH.md

# 2. 閱讀完整指南
cat EXPERIMENT_GUIDE_ZH.md

# 3. 查看源代碼
cd src/retrieval
cat run_retrieval.py
```

### 如果您想重現論文結果

```bash
# 參考完整指南中的「論文實驗配置」章節
cat EXPERIMENT_GUIDE_ZH.md | grep -A 50 "論文實驗配置"
```

## 📞 需要幫助？

1. **查看文檔**：先查看 `QUICK_START_ZH.md` 的常見問題部分
2. **查看示例**：運行 `./demo_experiment.sh` 查看實際操作
3. **查看源碼**：代碼都在 `src/` 目錄下，有詳細註釋
4. **查看論文**：https://arxiv.org/pdf/2410.10813.pdf

## 🎉 開始探索

```bash
cd /home/yhchiang/LongMemEval

# 查看快速開始指南
cat QUICK_START_ZH.md

# 或直接運行互動式腳本
./demo_experiment.sh
```

祝您實驗順利！🚀

