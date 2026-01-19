#!/usr/bin/env python3
"""
分析不同 Top-K 值的檢索表現
幫助決定使用哪個 Top-K 值進行生成實驗

使用的指標：
- recall_all@k: 全有或全無指標，= 1 如果所有 evidence sessions 都在 top-k 中
- recall_any@k: 至少一個指標，= 1 如果至少有一個 evidence session 在 top-k 中
- ndcg_any@k: Normalized Discounted Cumulative Gain，考慮排序位置的加權指標
"""

import json
import sys
import os
from collections import defaultdict
import matplotlib.pyplot as plt
import numpy as np

def load_question_types(data_file):
    """
    從原始數據集載入問題類型和 evidence sessions
    
    注意：過濾掉 Abstention (ABS) 題目，與論文評估方式一致
    - ABS 題目的正確答案是「我不知道」，證據可能不存在
    - 計算這些題目的 Recall 會很奇怪（分母可能是 0，或者定義不明）
    """
    qtype_map = {}
    evidence_map = {}
    abs_count = 0
    
    with open(data_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
        for entry in data:
            qid = entry['question_id']
            
            # 過濾掉 Abstention 題目（與論文評估腳本一致）
            if '_abs' in qid:
                abs_count += 1
                continue
            
            qtype = entry.get('question_type', 'unknown')
            qtype_map[qid] = qtype
            
            # 獲取 evidence session IDs
            evidence_sessions = entry.get('haystack_session_ids', [])
            evidence_map[qid] = set(evidence_sessions)
    
    if abs_count > 0:
        print(f"  Filtered out {abs_count} Abstention (ABS) questions (與論文評估方式一致)")
    
    return qtype_map, evidence_map

def detect_useronly_from_results(retrieval_file):
    """
    從檢索結果中檢測是否只索引了 user turn (useronly=True)
    檢測方法：檢查文檔 ID 是否包含 _assistant 或 _user 標記
    如果包含，則表示 useronly=False（索引了所有 turn）
    如果不包含，則表示 useronly=True（只索引了 user turn）
    """
    sample_count = 0
    has_assistant_marker = False
    
    with open(retrieval_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                retrieval_results = entry.get('retrieval_results', {})
                ranked_items = retrieval_results.get('ranked_items', [])
                
                for item in ranked_items[:5]:  # 檢查前 5 個文檔
                    corpus_id = item.get('corpus_id', '')
                    if '_assistant' in corpus_id or '_user' in corpus_id:
                        has_assistant_marker = True
                        break
                
                sample_count += 1
                if sample_count >= 10 or has_assistant_marker:  # 檢查 10 個樣本或找到標記就停止
                    break
            except:
                continue
    
    # 如果找到 _assistant 或 _user 標記，表示 useronly=False
    # 否則表示 useronly=True（預設行為）
    useronly = not has_assistant_marker
    return useronly

def load_retrieval_results(retrieval_file, qtype_map, evidence_map, k_values=[5, 10, 20, 30, 50], granularity='turn'):
    """
    載入檢索結果並使用已計算好的 metrics（recall_all@k）
    
    重點關注 recall_all@k：只有當所有 evidence sessions 都被檢索到時才為 1
    這樣才能清楚分析答題對錯的原因
    """
    results = defaultdict(lambda: {
        'total': 0,
        'by_k': {k: {
            'recall_all': [],
            'recall_any': [],
            'ndcg_any': []
        } for k in k_values}
    })
    
    has_retrieval_results = False
    missing_metrics_count = 0
    
    print(f"Loading retrieval results from {retrieval_file}...")
    print("This may take a while for large files...")
    print(f"Using granularity: {granularity}")
    print("Focus: recall_all@k (all evidence sessions must be retrieved = 1, otherwise = 0)")
    print("Note: Filtering out Abstention (ABS) questions (與論文評估方式一致)")
    
    with open(retrieval_file, 'r', encoding='utf-8') as f:
        line_count = 0
        for line in f:
            line_count += 1
            if line_count % 1000 == 0:
                print(f"  Processed {line_count} lines...", end='\r')
            
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                qid = entry['question_id']
                
                # 過濾掉 Abstention 題目（與論文評估腳本一致）
                if '_abs' in qid:
                    continue
                
                qtype = qtype_map.get(qid, 'unknown')
                
                # 獲取檢索結果
                retrieval_results = entry.get('retrieval_results', {})
                
                if not retrieval_results:
                    continue
                
                has_retrieval_results = True
                
                # 直接使用已計算好的 metrics（與論文評估方式一致）
                metrics = retrieval_results.get('metrics', {})
                granularity_metrics = metrics.get(granularity, {})
                
                if not granularity_metrics:
                    missing_metrics_count += 1
                    continue
                
                # 提取不同 Top-K 的 recall_all@k、recall_any@k 和 ndcg_any@k
                for k in k_values:
                    metric_name_all = f'recall_all@{k}'
                    metric_name_any = f'recall_any@{k}'
                    metric_name_ndcg = f'ndcg_any@{k}'
                    
                    # Recall All: 所有 evidence sessions 都在 top-k 中（重點指標）
                    if metric_name_all in granularity_metrics:
                        recall_all = granularity_metrics[metric_name_all]
                        results[qtype]['by_k'][k]['recall_all'].append(recall_all)
                    
                    # Recall Any: 至少一個 evidence session 在 top-k 中（參考指標）
                    if metric_name_any in granularity_metrics:
                        recall_any = granularity_metrics[metric_name_any]
                        results[qtype]['by_k'][k]['recall_any'].append(recall_any)
                        
                        # 檢測 correct_docs 為空的情況
                        # 如果 recall_all = 1.0 且 recall_any = 0.0，很可能是 correct_docs 為空
                        # 這種情況下，recall_all = 1.0 是誤導性的（因為 all([]) = True）
                        # 注意：對於 session 粒度下的 single-session-assistant，雖然 corpus 包含整個 session，
                        # 但 correct_docs 的構建邏輯（基於 "answer" 標記）可能導致 correct_docs 為空
                        if metric_name_all in granularity_metrics:
                            recall_all_val = granularity_metrics[metric_name_all]
                            if recall_all_val == 1.0 and recall_any == 0.0:
                                # 標記為 correct_docs 為空
                                # 但對於 session 粒度，這可能是評估邏輯的問題，不是檢索失敗
                                results[qtype]['by_k'][k].setdefault('empty_correct_docs', []).append(True)
                            else:
                                results[qtype]['by_k'][k].setdefault('empty_correct_docs', []).append(False)
                        else:
                            results[qtype]['by_k'][k].setdefault('empty_correct_docs', []).append(False)
                    
                    # NDCG Any: 考慮排序位置的加權指標（參考指標）
                    if metric_name_ndcg in granularity_metrics:
                        ndcg_any = granularity_metrics[metric_name_ndcg]
                        results[qtype]['by_k'][k]['ndcg_any'].append(ndcg_any)
                
                results[qtype]['total'] += 1
                
            except (json.JSONDecodeError, KeyError) as e:
                print(f"\nWarning: Failed to parse line {line_count}: {e}", file=sys.stderr)
                continue
    
    print(f"\nFinished processing {line_count} lines")
    
    if not has_retrieval_results:
        print(f"\n錯誤: 文件 {retrieval_file} 不包含 'retrieval_results' 字段")
        return None
    
    if missing_metrics_count > 0:
        print(f"警告: {missing_metrics_count} 個問題缺少 {granularity} metrics")
    
    # 計算平均值
    for qtype in results:
        for k in k_values:
            for metric_type in ['recall_all', 'recall_any', 'ndcg_any']:
                values = results[qtype]['by_k'][k][metric_type]
                if values:
                    results[qtype]['by_k'][k][f'avg_{metric_type}'] = np.mean(values)
                else:
                    results[qtype]['by_k'][k][f'avg_{metric_type}'] = 0.0
    
    return results

def main():
    if len(sys.argv) < 3:
        print("用法: python3 analyze_topk_performance.py <data_file> <retrieval_file> [output_prefix]")
        print("\n範例:")
        print("  python3 analyze_topk_performance.py \\")
        print("    data/longmemeval_s_cleaned.json \\")
        print("    retrieval_logs/flat-stella/turn/longmemeval_s_cleaned.json_retrievallog_turn_flat-stella")
        sys.exit(1)
    
    data_file = sys.argv[1]
    retrieval_file = sys.argv[2]
    output_prefix = sys.argv[3] if len(sys.argv) > 3 else 'topk_analysis'
    granularity = sys.argv[4] if len(sys.argv) > 4 else 'turn'  # 'turn' or 'session'
    
    # 檢測 useronly 參數（從檢索結果自動檢測，或從參數指定）
    useronly = None
    if len(sys.argv) > 5:
        # 第 5 個參數可能是 useronly 或 k_values
        arg5 = sys.argv[5].lower()
        if arg5 in ['true', 'false']:
            useronly = arg5 == 'true'
            print(f"使用指定的 useronly 參數: {useronly}")
        else:
            # 可能是 k_values，稍後處理
            pass
    
    # 如果沒有指定，自動檢測
    if useronly is None:
        print("自動檢測 useronly 參數...")
        useronly = detect_useronly_from_results(retrieval_file)
        print(f"檢測結果: useronly={useronly} (只索引 user turn: {useronly})")
    
    # 要分析的 Top-K 值（根據檢索腳本實際計算的值：1, 3, 5, 10, 30, 50）
    # 我們重點關注 5, 10, 30, 50（與論文評估一致）
    k_values = [5, 10, 30, 50]
    
    # 如果提供了第 6 個參數（或第 5 個參數如果是 k_values），解析為要顯示的 Top-K 值（逗號分隔）
    if len(sys.argv) > 6:
        try:
            k_values = [int(k) for k in sys.argv[6].split(',')]
            print(f"使用自定義 Top-K 值: {k_values}")
        except:
            print(f"警告: 無法解析 Top-K 值 '{sys.argv[6]}'，使用預設值 {k_values}")
    elif len(sys.argv) > 5 and sys.argv[5] not in ['true', 'false']:
        # 第 5 個參數是 k_values
        try:
            k_values = [int(k) for k in sys.argv[5].split(',')]
            print(f"使用自定義 Top-K 值: {k_values}")
        except:
            print(f"警告: 無法解析 Top-K 值 '{sys.argv[5]}'，使用預設值 {k_values}")
    
    # 載入問題類型和 evidence
    print("Loading question types...")
    qtype_map, evidence_map = load_question_types(data_file)
    print(f"Loaded {len(qtype_map)} questions")
    
    # 載入檢索結果（使用已計算好的 metrics）
    results = load_retrieval_results(retrieval_file, qtype_map, evidence_map, k_values, granularity)
    
    if results is None:
        print("\n無法繼續分析，請檢查檢索結果文件格式")
        sys.exit(1)
    
    # 獲取所有問題類型
    all_qtypes = sorted(results.keys())
    
    # 當 useronly=True 時（只索引 user turn），排除 single-session-assistant
    # 因為只索引 user turn 時，無法檢索到 assistant turn 中的 evidence
    if useronly:
        original_count = len(all_qtypes)
        if 'single-session-assistant' in all_qtypes:
            all_qtypes.remove('single-session-assistant')
            print(f"\n⚠️  useronly=True 分析：已排除 'single-session-assistant' 類型")
            print(f"   原因：只索引 user turn，無法檢索到 assistant turn 中的 evidence")
            print(f"   原始問題類型數: {original_count} -> 分析的問題類型數: {len(all_qtypes)}")
            print(f"   建議：對於 single-session-assistant 類型，應使用 useronly=False 進行檢索和分析")
    
    print("\n" + "="*100)
    print(f"Top-K Performance Analysis ({granularity}-level)")
    print("="*100)
    print("\n重點指標: recall_all@k")
    print("  - = 1: 所有 evidence sessions 都被檢索到（檢索完全成功）")
    print("  - = 0: 至少有一個 evidence session 沒被檢索到（檢索失敗）")
    print("  使用此指標可以清楚分析答題對錯的原因")
    print("\n重要說明 - 檢索設定:")
    if useronly:
        print("  ⚠️  useronly=True：只索引 user turn")
        print("     - single-session-assistant 類型的 evidence 可能在 assistant turn 中")
        print("     - 因此對 single-session-assistant 的 recall 會很低（預期行為）")
        print("     - 本分析已自動排除 single-session-assistant 類型")
        print("     - 建議：對於 single-session-assistant 類型，應使用 useronly=False 進行檢索")
    else:
        print("  ✓ useronly=False：索引所有 turn（user 和 assistant）")
        print("     - 適合所有問題類型，包括 single-session-assistant")
    print(f"  粒度: {granularity}")
    print("="*100)
    
    # 計算整體指標（重點關注 recall_all）
    print("\nOverall Performance by Top-K:")
    print(f"{'Metric':<20} ", end='')
    for k in k_values:
        print(f"Top-{k:<8} ", end='')
    print()
    print("-"*100)
    
    # 重點顯示 recall_all
    print(f"{'recall_all@k (重點)':<20} ", end='')
    for k in k_values:
        all_values = []
        for qtype in all_qtypes:
            values = results[qtype]['by_k'][k]['recall_all']
            all_values.extend(values)
        avg = np.mean(all_values) if all_values else 0.0
        print(f"{avg:>8.4f} ", end='')
    print()
    
    # 參考指標
    for metric_type in ['recall_any', 'ndcg_any']:
        print(f"{metric_type:<20} ", end='')
        for k in k_values:
            all_values = []
            for qtype in all_qtypes:
                values = results[qtype]['by_k'][k][metric_type]
                all_values.extend(values)
            avg = np.mean(all_values) if all_values else 0.0
            print(f"{avg:>8.4f} ", end='')
        print()
    
    # 按問題類型顯示（重點關注 recall_all）
    print("\nBy Question Type - Recall All@k (重點指標):")
    print(f"{'Question Type':<30} ", end='')
    for k in k_values:
        print(f"Top-{k:<8} ", end='')
    print()
    print("-"*100)
    
    for qtype in all_qtypes:
        print(f"{qtype:<30} ", end='')
        for k in k_values:
            avg = results[qtype]['by_k'][k].get('avg_recall_all', 0.0)
            print(f"{avg:>8.4f} ", end='')
        print(f"({results[qtype]['total']} questions)", end='')
        
        print()  # 移除 single-session-assistant 的特殊處理（因為已經被排除了）
    
    print("\nBy Question Type - Recall Any:")
    print(f"{'Question Type':<25} ", end='')
    for k in k_values:
        print(f"Top-{k:<8} ", end='')
    print()
    print("-"*100)
    
    for qtype in all_qtypes:
        print(f"{qtype:<25} ", end='')
        for k in k_values:
            avg = results[qtype]['by_k'][k].get('avg_recall_any', 0.0)
            print(f"{avg:>8.4f} ", end='')
        print(f"({results[qtype]['total']} questions)")
    
    print("\nBy Question Type - NDCG Any:")
    print(f"{'Question Type':<25} ", end='')
    for k in k_values:
        print(f"Top-{k:<8} ", end='')
    print()
    print("-"*100)
    
    for qtype in all_qtypes:
        print(f"{qtype:<25} ", end='')
        for k in k_values:
            avg = results[qtype]['by_k'][k].get('avg_ndcg_any', 0.0)
            print(f"{avg:>8.4f} ", end='')
        print(f"({results[qtype]['total']} questions)")
    
    # 創建圖表
    fig, axes = plt.subplots(3, 1, figsize=(14, 12))
    
    # 計算整體平均值（排除 correct_docs 為空的情況）
    overall_metrics = {
        'recall_all': {k: [] for k in k_values},
        'recall_any': {k: [] for k in k_values},
        'ndcg_any': {k: [] for k in k_values}
    }
    
    for qtype in all_qtypes:
        for k in k_values:
            # Check if correct_docs is empty
            # Note: Even for session granularity, if correct_docs is empty (recall_all=1.0 and recall_any=0.0),
            # it should be excluded from overall average calculation because it's misleading
            empty_correct_docs = results[qtype]['by_k'][k].get('empty_correct_docs', [])
            if empty_correct_docs:
                empty_ratio = sum(empty_correct_docs) / len(empty_correct_docs)
                # If more than 50% of questions have empty correct_docs, exclude from overall average
                is_empty = empty_ratio > 0.5
            else:
                recall_all_val = results[qtype]['by_k'][k].get('avg_recall_all', 0.0)
                recall_any_val = results[qtype]['by_k'][k].get('avg_recall_any', 0.0)
                # If recall_all=1.0 and recall_any is very low, correct_docs is likely empty (misleading)
                is_empty = (recall_all_val == 1.0 and recall_any_val < 0.1)
            
            # If correct_docs is empty, exclude from overall average calculation
            if not is_empty:
                overall_metrics['recall_all'][k].extend(results[qtype]['by_k'][k]['recall_all'])
            overall_metrics['recall_any'][k].extend(results[qtype]['by_k'][k]['recall_any'])
            overall_metrics['ndcg_any'][k].extend(results[qtype]['by_k'][k]['ndcg_any'])
    
    # Recall All 圖表
    ax = axes[0]
    x = np.arange(len(k_values))
    width = 0.8 / len(all_qtypes)
    
    bars_list = []
    for idx, qtype in enumerate(all_qtypes):
        y_vals = []
        empty_docs_flags = []  # Record which Top-K values have empty correct_docs
        
        for k in k_values:
            recall_all_val = results[qtype]['by_k'][k].get('avg_recall_all', 0.0)
            recall_any_val = results[qtype]['by_k'][k].get('avg_recall_any', 0.0)
            
            # Check if correct_docs is empty
            # Note: Even for session granularity, if correct_docs is empty (recall_all=1.0 and recall_any=0.0),
            # it should be excluded from overall average calculation because it's misleading
            empty_correct_docs = results[qtype]['by_k'][k].get('empty_correct_docs', [])
            if empty_correct_docs:
                empty_ratio = sum(empty_correct_docs) / len(empty_correct_docs)
                # If more than 50% of questions have empty correct_docs, consider this Top-K not applicable
                is_empty = empty_ratio > 0.5
            else:
                # If no record, use heuristic: recall_all=1.0 and recall_any is very low
                # This indicates correct_docs is empty (misleading recall_all=1.0)
                is_empty = (recall_all_val == 1.0 and recall_any_val < 0.1)
            
            if is_empty:
                # correct_docs is empty, use special value -1 to indicate "not applicable"
                y_vals.append(-1)
                empty_docs_flags.append(True)
            else:
                y_vals.append(recall_all_val)
                empty_docs_flags.append(False)
        
        # Determine color and label based on whether there are empty_docs
        has_empty = any(empty_docs_flags)
        if has_empty:
            label_text = f'{qtype} (partial N/A)'
            bar_color = 'lightgray'  # Use gray to indicate
            alpha_val = 0.6
        else:
            label_text = qtype
            bar_color = None
            alpha_val = 0.8
        
        bars = ax.bar(x + idx * width - width * len(all_qtypes) / 2 + width / 2, 
                      y_vals, width, label=label_text, alpha=alpha_val, color=bar_color)
        bars_list.append(bars)
        
        # Add value labels on top of each bar
        for bar, val, is_empty_flag in zip(bars, y_vals, empty_docs_flags):
            if is_empty_flag:
                # Display "N/A" for not applicable
                ax.text(bar.get_x() + bar.get_width()/2., 0.05,
                       'N/A', ha='center', va='bottom', fontsize=7, 
                       rotation=0, style='italic', color='gray')
            elif val > 0:
                ax.text(bar.get_x() + bar.get_width()/2., val + 0.01,
                       f'{val:.3f}', ha='center', va='bottom', fontsize=7, rotation=0)
    
    ax.set_xlabel('Top-K', fontsize=12)
    ax.set_ylabel('Recall All', fontsize=12)
    ax.set_title('Recall All by Top-K', fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels([f'Top-{k}' for k in k_values])
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize=8)
    ax.grid(axis='y', alpha=0.3)
    # Set Y-axis range to accommodate N/A cases
    ax.set_ylim([-0.1, 1.1])
    # Add a dashed line at Y=0 to indicate N/A region
    ax.axhline(y=0, color='gray', linestyle='--', linewidth=0.5, alpha=0.5)
    
    # Add overall average line with values (excluding cases where correct_docs is empty)
    overall_y = [np.mean(overall_metrics['recall_all'][k]) if overall_metrics['recall_all'][k] else 0.0 
                 for k in k_values]
    line = ax.plot(x, overall_y, 'ko-', linewidth=2, markersize=8, label='Overall', zorder=10)
    # 在整體平均值點上添加數值標籤
    for xi, yi in zip(x, overall_y):
        ax.text(xi, yi + 0.02, f'{yi:.3f}', ha='center', va='bottom', 
               fontsize=9, fontweight='bold', color='black', zorder=11)
    
    # Recall Any 圖表
    ax = axes[1]
    for idx, qtype in enumerate(all_qtypes):
        y_vals = [results[qtype]['by_k'][k].get('avg_recall_any', 0.0) for k in k_values]
        bars = ax.bar(x + idx * width - width * len(all_qtypes) / 2 + width / 2, 
                      y_vals, width, label=qtype, alpha=0.8)
        
        # Add value labels on top of each bar
        for bar, val in zip(bars, y_vals):
            height = bar.get_height()
            if height > 0:
                ax.text(bar.get_x() + bar.get_width()/2., height + 0.01,
                       f'{val:.3f}', ha='center', va='bottom', fontsize=7, rotation=0)
    
    ax.set_xlabel('Top-K', fontsize=12)
    ax.set_ylabel('Recall Any', fontsize=12)
    ax.set_title('Recall Any by Top-K', fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels([f'Top-{k}' for k in k_values])
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize=8)
    ax.grid(axis='y', alpha=0.3)
    ax.set_ylim([0, 1.1])
    
    # Add overall average line with values
    overall_y = [np.mean(overall_metrics['recall_any'][k]) if overall_metrics['recall_any'][k] else 0.0 
                 for k in k_values]
    line = ax.plot(x, overall_y, 'ko-', linewidth=2, markersize=8, label='Overall', zorder=10)
    # Add value labels on overall average points
    for xi, yi in zip(x, overall_y):
        ax.text(xi, yi + 0.02, f'{yi:.3f}', ha='center', va='bottom', 
               fontsize=9, fontweight='bold', color='black', zorder=11)
    
    # NDCG Any 圖表
    ax = axes[2]
    for idx, qtype in enumerate(all_qtypes):
        y_vals = [results[qtype]['by_k'][k].get('avg_ndcg_any', 0.0) for k in k_values]
        bars = ax.bar(x + idx * width - width * len(all_qtypes) / 2 + width / 2, 
                      y_vals, width, label=qtype, alpha=0.8)
        
        # Add value labels on top of each bar
        for bar, val in zip(bars, y_vals):
            height = bar.get_height()
            if height > 0:
                ax.text(bar.get_x() + bar.get_width()/2., height + 0.01,
                       f'{val:.3f}', ha='center', va='bottom', fontsize=7, rotation=0)
    
    ax.set_xlabel('Top-K', fontsize=12)
    ax.set_ylabel('NDCG Any', fontsize=12)
    ax.set_title('NDCG Any by Top-K', fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels([f'Top-{k}' for k in k_values])
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize=8)
    ax.grid(axis='y', alpha=0.3)
    ax.set_ylim([0, 1.1])
    
    # Add overall average line with values
    overall_y = [np.mean(overall_metrics['ndcg_any'][k]) if overall_metrics['ndcg_any'][k] else 0.0 
                 for k in k_values]
    line = ax.plot(x, overall_y, 'ko-', linewidth=2, markersize=8, label='Overall', zorder=10)
    # Add value labels on overall average points
    for xi, yi in zip(x, overall_y):
        ax.text(xi, yi + 0.02, f'{yi:.3f}', ha='center', va='bottom', 
               fontsize=9, fontweight='bold', color='black', zorder=11)
    
    plt.tight_layout()
    
    # Save chart (include granularity and useronly in filename to avoid overwriting and make it clear)
    useronly_label = 'useronly' if useronly else 'allturns'
    output_file = f'analysis_RAG/{output_prefix}_{granularity}_{useronly_label}_topk_performance.png'
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"\nChart saved: {output_file}")
    print(f"  Filename indicates: granularity={granularity}, useronly={useronly}")
    
    # 生成建議（基於 recall_all@k）
    print("\n" + "="*100)
    print("Recommendations (Based on recall_all@k):")
    print("="*100)
    
    # 找到 recall_all 的飽和點
    overall_recall_all = [np.mean(overall_metrics['recall_all'][k]) if overall_metrics['recall_all'][k] else 0.0 
                          for k in k_values]
    overall_recall_any = [np.mean(overall_metrics['recall_any'][k]) if overall_metrics['recall_any'][k] else 0.0 
                          for k in k_values]
    
    print("\nOverall Recall All@k by Top-K (重點指標):")
    for k, val in zip(k_values, overall_recall_all):
        percentage = val * 100
        print(f"  Top-{k}: {val:.4f} ({percentage:.2f}% of questions have all evidence retrieved)")
    
    print("\nOverall Recall Any@k by Top-K (參考指標):")
    for k, val in zip(k_values, overall_recall_any):
        print(f"  Top-{k}: {val:.4f}")
    
    # 找到邊際收益遞減的點（重點關注 recall_all）
    print("\nMarginal Improvement - Recall All@k (重點):")
    for i in range(1, len(k_values)):
        prev_k = k_values[i-1]
        curr_k = k_values[i]
        prev_val = overall_recall_all[i-1]
        curr_val = overall_recall_all[i]
        improvement = curr_val - prev_val
        improvement_pct = improvement * 100
        print(f"  Top-{prev_k} -> Top-{curr_k}: {improvement:+.4f} ({improvement_pct:+.2f}% improvement)")
    
    print("\nMarginal Improvement - Recall Any@k (參考):")
    for i in range(1, len(k_values)):
        prev_k = k_values[i-1]
        curr_k = k_values[i]
        prev_val = overall_recall_any[i-1]
        curr_val = overall_recall_any[i]
        improvement = curr_val - prev_val
        print(f"  Top-{prev_k} -> Top-{curr_k}: {improvement:+.4f}")
    
    # 建議（基於 recall_all@k）
    print("\n" + "="*100)
    print("Suggested Top-K values (Based on recall_all@k):")
    print("="*100)
    
    # 注意：single-session-assistant 已在 useronly=True 時被自動排除
    if useronly:
        print("\n✓ 已自動排除 single-session-assistant 類型（useronly=True 限制）")
        print("  如需分析 single-session-assistant，請使用 useronly=False 進行檢索")
    
    # 找到達到 90% 和 95% recall_all 的最小 Top-K
    target_90_k = None
    target_95_k = None
    for k, val in zip(k_values, overall_recall_all):
        if val >= 0.90 and target_90_k is None:
            target_90_k = k
        if val >= 0.95 and target_95_k is None:
            target_95_k = k
    
    if target_90_k:
        print(f"\n  ✓ Top-{target_90_k}: 達到 90% recall_all@k")
    if target_95_k:
        print(f"  ✓ Top-{target_95_k}: 達到 95% recall_all@k")
    
    print("\n  - For speed (CoN mode):")
    print("    * Top-10: 如果 recall_all@10 >= 0.85，建議使用（速度提升 5 倍）")
    print("    * Top-20: 如果 recall_all@20 >= 0.90，建議使用（速度提升 2.5 倍）")
    print("    * 否則使用 Top-30 或 Top-50（根據 recall_all 值決定）")
    print("\n  - For CoT mode (只有 1 次 API 調用，速度差異不大):")
    print("    * 建議使用 Top-20 或 Top-30（根據 recall_all 值決定）")
    print("    * 如果 recall_all@20 >= 0.90，Top-20 即可")
    print("    * 如果 recall_all@30 >= 0.95，Top-30 更安全")
    print("\n  - 重要: 使用 recall_all@k 可以清楚分析答題對錯的原因")
    print("    * recall_all@k = 1: 檢索完全成功，答錯可能是生成問題")
    print("    * recall_all@k = 0: 檢索失敗，答錯可能是檢索問題")

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("用法: python3 analyze_topk_performance.py <data_file> <retrieval_file> [output_prefix] [granularity] [useronly] [k_values]")
        print("\n參數:")
        print("  data_file: 原始數據集文件（如 data/longmemeval_s_cleaned.json）")
        print("  retrieval_file: 檢索結果文件")
        print("  output_prefix: 輸出文件前綴（可選，預設: topk_analysis）")
        print("  granularity: 檢索粒度（可選，'turn' 或 'session'，預設: 'turn'）")
        print("  useronly: 是否只索引 user turn（可選，'true' 或 'false'，預設: 自動檢測）")
        print("  k_values: 要顯示的 Top-K 值，逗號分隔（可選，預設: 5,10,30,50）")
        print("           可用的值: 1, 3, 5, 10, 30, 50")
        print("\n範例:")
        print("  python3 analyze_topk_performance.py \\")
        print("    data/longmemeval_s_cleaned.json \\")
        print("    retrieval_logs/flat-stella/turn/longmemeval_s_cleaned.json_retrievallog_turn_flat-stella \\")
        print("    stella_turn_topk \\")
        print("    turn \\")
        print("    true \\")
        print("    5,10,30,50")
        print("\n注意:")
        print("  - useronly=true 時會自動排除 single-session-assistant 類型")
        print("  - useronly=false 時會包含所有問題類型（包括 single-session-assistant）")
        print("  - 如果不指定 useronly，會自動從檢索結果中檢測")
        sys.exit(1)
    main()

