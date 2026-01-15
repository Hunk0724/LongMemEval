# 🚀 快速開始：CoN 壓縮程度實驗

## ✅ 已完成的準備工作

### 1. B+C 測試集（166 題）
- ✅ 已創建: `data/longmemeval_oracle_bc_only.json`
- ✅ B 類（CoT✓ CoN✗）: 90 題
- ✅ C 類（CoT✗ CoN✓）: 76 題
- ✅ 時間節省: 67%

### 2. CoN Prompt 管理系統
- ✅ `prompts/con/origin.txt` - 原始 prompt（~95% 壓縮）
- ✅ `prompts/con/light_4k.txt` - 輕度壓縮（40-50%）
- ✅ `prompts/con/medium_2k.txt` - 中度壓縮（60-70%）
- ✅ `prompts/con/heavy_500.txt` - 重度壓縮（~95%）

### 3. 實驗腳本增強
- ✅ `run_experiment.sh` 支援 `--con-prompt` 參數
- ✅ `run_generation.py` 支援從檔案載入 CoN prompt
- ✅ 自動顯示載入的 prompt 檔案名稱

## 🎯 立即執行實驗

### 方案 A: 使用 B+C 測試集（推薦，快速驗證，166 題）

```bash
# 1. CoN 輕度壓縮（3K-4K tokens）
./run_experiment.sh -d oracle_bc -m fullhistory --model llama3.1:8b-128k -t con \
  --con-prompt prompts/con/light_4k.txt --skip-retrieval

# 2. CoN 中度壓縮（1.5K-2K tokens）
./run_experiment.sh -d oracle_bc -m fullhistory --model llama3.1:8b-128k -t con \
  --con-prompt prompts/con/medium_2k.txt --skip-retrieval

# 3. CoN 重度壓縮（300-500 tokens）
./run_experiment.sh -d oracle_bc -m fullhistory --model llama3.1:8b-128k -t con \
  --con-prompt prompts/con/heavy_500.txt --skip-retrieval
```

### 方案 B: 使用完整測試集（500 題）

找到最佳設定後，在完整測試集上驗證：

```bash
# 使用最佳 prompt 在完整測試集上執行
./run_experiment.sh -d oracle -m fullhistory --model llama3.1:8b-128k -t con \
  --con-prompt prompts/con/light_4k.txt --skip-retrieval
```

## 📊 查看已有結果

```bash
# 查看 CoT 結果（對照組）
ls -lht generation_logs/oracle_fullhistory_none/llama3.1-8b-128k/cot/

# 查看 CoN 結果（原始 prompt）
ls -lht generation_logs/oracle_fullhistory_none/llama3.1-8b-128k/con/

# 查看評估結果
ls -lht evaluation_logs/oracle_fullhistory_none/llama3.1-8b-128k/
```

## 🔍 確認當前 CoN Prompt

```bash
# 查看當前使用的 prompt（如果沒有指定 --con-prompt）
cat prompts/con/origin.txt

# 查看輕度壓縮 prompt
cat prompts/con/light_4k.txt

# 查看中度壓縮 prompt
cat prompts/con/medium_2k.txt
```

## ⚠️ 關鍵提醒

1. **使用 `--skip-retrieval`**: 避免覆蓋檢索結果
   ```bash
   ./run_experiment.sh ... --skip-retrieval
   ```

2. **檢查輸出檔案時間戳**: 同一目錄會有多個檔案
   ```bash
   ls -lht generation_logs/oracle_fullhistory_none/llama3.1-8b-128k/con/
   ```

3. **確認 prompt 載入**: 執行時會顯示
   ```
   ✅ 已載入 CoN prompt: prompts/con/light_4k.txt
   ```

## 📚 詳細文件

- `CON_EXPERIMENT_GUIDE.md` - 完整實驗指南
- `prompts/con/README.md` - CoN Prompt 說明
- `analysis_oracle/BC_TESTSET_README.md` - B+C 測試集說明

## 🎓 下一步

1. 執行實驗（選擇方案 A 或 B）
2. 等待實驗完成
3. 使用 `compare_cot_con.py` 分析結果
4. 根據結果決定是否需要調整 prompt 或在完整測試集上驗證
