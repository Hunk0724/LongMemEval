# 檢索功能使用指南

## 1. Docker 檢索（GPU 加速）

### 基本使用

使用 `--use-docker-retrieval` 參數來在 Docker 中執行檢索（推薦用於 Stella 等需要 GPU 的檢索器）：

```bash
./run_experiment_vllm.sh \
  -d s \
  -m rag \
  -r stella \
  -g turn \
  -k 50 \
  -e none \
  --use-docker-retrieval
```

### Docker 檢索的工作原理

1. **自動檢查**：腳本會檢查 Docker 是否運行，以及 `vllm/vllm-gb10-cuda13` 映像是否存在
2. **環境設置**：
   - 掛載項目目錄到容器內的 `/workspace/LongMemEval`
   - 掛載 HuggingFace 緩存目錄
   - 設置 CUDA 環境變數
3. **套件安裝**：自動安裝必要的 Python 套件（rank_bm25, nltk, numpy, sentence-transformers 等）
4. **執行檢索**：在容器內執行 `run_retrieval.py`，使用 GPU 加速

### 手動執行 Docker 檢索

如果需要手動執行 Docker 檢索：

```bash
bash src/utils/run_retrieval_docker.sh \
  --in_file data/longmemeval_s_cleaned.json \
  --retriever flat-stella \
  --granularity turn \
  --cache_dir model_cache/ \
  --out_dir retrieval_logs/flat-stella/turn/ \
  --useronly true
```

## 2. 包含 Assistant Turn 的檢索

### 預設行為

預設情況下，檢索系統只索引 **user turn**（`--useronly true`）。這是論文中的標準設定。

### 包含 Assistant Turn

要同時索引 user 和 assistant turn，使用 `--useronly false`：

```bash
./run_experiment_vllm.sh \
  -d s \
  -m rag \
  -r stella \
  -g turn \
  -k 50 \
  -e none \
  --use-docker-retrieval \
  --useronly false
```

### 不同粒度的行為

#### Session 粒度 (`-g session`)
- `--useronly true`（預設）：只連接 user turn 的內容
- `--useronly false`：連接 user 和 assistant turn 的內容

#### Turn 粒度 (`-g turn`)
- `--useronly true`（預設）：只索引 user turn
- `--useronly false`：索引所有 turn（user 和 assistant）

### 使用場景

**包含 assistant turn 的適用場景：**
1. **single-session-assistant 問題**：這些問題的答案可能在 assistant turn 中
2. **對話理解**：需要理解完整的對話上下文
3. **實驗對比**：比較 user-only 和包含 assistant 的檢索效果

**注意事項：**
- 包含 assistant turn 會增加索引大小和檢索時間
- 對於大多數問題類型，user-only 已經足夠（這是論文的標準設定）
- 建議先用 user-only 進行實驗，然後再嘗試包含 assistant turn

## 3. 完整範例

### 範例 1：標準檢索（User-only, Docker）
```bash
./run_experiment_vllm.sh \
  -d s \
  -m rag \
  -r stella \
  -g turn \
  -k 50 \
  -e none \
  --use-docker-retrieval
```

### 範例 2：包含 Assistant Turn 的檢索
```bash
./run_experiment_vllm.sh \
  -d s \
  -m rag \
  -r stella \
  -g turn \
  -k 50 \
  -e none \
  --use-docker-retrieval \
  --useronly false
```

### 範例 3：只執行檢索（跳過生成和評估）
```bash
./run_experiment_vllm.sh \
  -d s \
  -m rag \
  -r stella \
  -g turn \
  -k 50 \
  -e none \
  --use-docker-retrieval \
  --useronly false \
  --skip-generation \
  --skip-evaluation
```

## 4. 輸出目錄

檢索結果會保存在：
- **User-only**: `retrieval_logs/{retriever}/{granularity}/`
- **包含 Assistant**: 同樣的目錄（檔案內容會不同）

## 5. 技術細節

### 程式碼修改

1. **`src/retrieval/run_retrieval.py`**:
   - 添加 `--useronly` 參數（預設 `True`）
   - 修改 `process_item_flat_index()` 函數以支援包含 assistant turn

2. **`run_experiment_vllm.sh`**:
   - 添加 `--useronly` 參數支援
   - 傳遞參數到檢索腳本

3. **`src/retrieval/run_retrieval.sh`**:
   - 添加 `useronly` 參數支援（第 9 個參數）

### ID 生成規則

當 `--useronly false` 時：
- **Session 粒度**：ID 保持為 session ID
- **Turn 粒度**：ID 格式為 `{session_id}_{turn_number}_{role}`（例如：`session_1_2_user` 或 `session_1_2_assistant`）

## 6. 故障排除

### Docker 檢索失敗

1. **檢查 Docker 是否運行**：
   ```bash
   sudo docker info
   ```

2. **檢查映像是否存在**：
   ```bash
   sudo docker images | grep vllm-gb10-cuda13
   ```

3. **檢查 GPU 是否可用**：
   ```bash
   sudo docker run --rm --runtime nvidia --gpus all nvidia/cuda:13.0-base-ubuntu22.04 nvidia-smi
   ```

### 檢索結果異常

- 檢查 `--useronly` 參數是否正確傳遞
- 檢查輸出目錄是否有寫入權限
- 查看檢索日誌檔案中的錯誤訊息

