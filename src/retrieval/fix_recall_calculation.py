#!/usr/bin/env python3
"""
修正檢索結果中的 recall 指標計算
使用更嚴謹的評估方法（清理前綴後比較）來修正 session 粒度檢索的 recall 計算

使用方法:
    python3 fix_recall_calculation.py <retrieval_log_file> <output_file> [granularity]
    
範例:
    python3 fix_recall_calculation.py \
        retrieval_logs/flat-stella_expansion_w_session-userfact/.../longmemeval_s_cleaned.json_retrievallog_session_flat-stella \
        retrieval_logs/.../longmemeval_s_cleaned.json_retrievallog_session_flat-stella.fixed \
        session
"""

import json
import sys
import os

# 添加項目根目錄到路徑
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from src.retrieval.eval_utils import evaluate_retrieval, evaluate_retrieval_session_normalized, evaluate_retrieval_turn2session

def fix_recall_calculation(retrieval_file, output_file, granularity='session'):
    """
    使用更嚴謹的評估方法修正 recall 計算
    
    對於 session 粒度，使用 evaluate_retrieval_session_normalized，
    該函數會清理 answer_/noans_ 前綴後再比較，確保與索引邏輯一致。
    """
    fixed_data = []
    
    with open(retrieval_file, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            try:
                entry = json.loads(line)
                
                # 獲取原始數據
                ranked_items = entry.get('retrieval_results', {}).get('ranked_items', [])
                corpus_ids = [item.get('corpus_id', '') for item in ranked_items]
                answer_session_ids = entry.get('answer_session_ids', [])
                
                # 重新計算 correct_docs（原始邏輯）
                correct_docs = list(set([doc_id for doc_id in corpus_ids if "answer" in doc_id]))
                
                # 重新計算 rankings（基於原始順序）
                rankings = list(range(len(ranked_items)))
                
                # 重新計算 metrics
                metrics = {}
                for k in [1, 3, 5, 10, 30, 50]:
                    if granularity == 'session':
                        # 對於 session 粒度，檢查是否使用了舊索引邏輯（有 noans_ 版本的答案 session）
                        # 如果使用舊索引邏輯，需要用清理前綴的方法評估
                        # 如果使用新索引邏輯（已修正），可以直接用原始評估方法
                        has_old_indexing = False
                        for ans_sid in answer_session_ids:
                            if ans_sid.startswith('answer_'):
                                clean_sid = ans_sid.replace('answer_', '')
                                noans_version = 'noans_' + clean_sid
                                if noans_version in corpus_ids:
                                    has_old_indexing = True
                                    break
                        
                        if has_old_indexing:
                            # 使用清理前綴後的評估方法（處理舊索引邏輯）
                            recall_any, recall_all, ndcg_any = evaluate_retrieval_session_normalized(
                                rankings, correct_docs, corpus_ids, answer_session_ids, k=k
                            )
                        else:
                            # 使用原始評估方法（新索引邏輯，索引已正確）
                            recall_any, recall_all, ndcg_any = evaluate_retrieval(rankings, correct_docs, corpus_ids, k=k)
                    else:
                        # 對於 turn 粒度，使用原始評估方法
                        recall_any, recall_all, ndcg_any = evaluate_retrieval(rankings, correct_docs, corpus_ids, k=k)
                    
                    metrics.update({
                        f'recall_any@{k}': recall_any,
                        f'recall_all@{k}': recall_all,
                        f'ndcg_any@{k}': ndcg_any
                    })
                
                # 如果粒度是 turn，也計算 session 粒度的 metrics
                if granularity == 'turn':
                    session_metrics = {}
                    for k in [1, 3, 5, 10, 30, 50]:
                        recall_any, recall_all, ndcg_any = evaluate_retrieval_turn2session(rankings, correct_docs, corpus_ids, k=k)
                        session_metrics.update({
                            f'recall_any@{k}': recall_any,
                            f'recall_all@{k}': recall_all,
                            f'ndcg_any@{k}': ndcg_any
                        })
                    entry['retrieval_results']['metrics']['session'] = session_metrics
                
                # 更新 entry
                entry['retrieval_results']['metrics'][granularity] = metrics
                fixed_data.append(entry)
                
            except Exception as e:
                print(f"Warning: Failed to process entry: {e}", file=sys.stderr)
                import traceback
                traceback.print_exc()
                continue
    
    # 寫入修正後的結果
    with open(output_file, 'w', encoding='utf-8') as f:
        for entry in fixed_data:
            print(json.dumps(entry, ensure_ascii=False), file=f)
    
    print(f"✅ 已修正 {len(fixed_data)} 個條目的 recall 指標")
    print(f"   輸出文件: {output_file}")
    print(f"   使用評估方法: {'evaluate_retrieval_session_normalized' if granularity == 'session' else 'evaluate_retrieval'}")

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    
    retrieval_file = sys.argv[1]
    output_file = sys.argv[2]
    granularity = sys.argv[3] if len(sys.argv) > 3 else 'session'
    
    fix_recall_calculation(retrieval_file, output_file, granularity)

