#!/usr/bin/env python3
"""
分析 RAG 檢索表現：只比較 UserFact Turn 和 UserFact Session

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
    """從原始數據集載入問題類型和 evidence sessions"""
    qtype_map = {}
    evidence_map = {}
    with open(data_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
        for entry in data:
            qid = entry['question_id']
            qtype = entry.get('question_type', 'unknown')
            qtype_map[qid] = qtype
            
            # 獲取 evidence session IDs
            evidence_sessions = entry.get('haystack_session_ids', [])
            evidence_map[qid] = set(evidence_sessions)
    
    return qtype_map, evidence_map

def load_retrieval_results(retrieval_file, qtype_map, evidence_map, granularity='turn'):
    """
    載入檢索結果並提取 recall_all@k 指標
    
    檢索文件格式應包含：
    - question_id
    - retrieval_results.metrics.{granularity}.recall_all@k (已計算好的指標)
    
    Args:
        granularity: 'turn' 或 'session'，指定要使用的 metrics 粒度
    """
    results = defaultdict(lambda: {
        'recall_all@5': [],
        'recall_all@10': [],
        'recall_all@30': [],
        'recall_all@50': [],
        'recall_any@5': [],
        'recall_any@10': [],
        'recall_any@30': [],
        'recall_any@50': [],
        'ndcg_any@5': [],
        'ndcg_any@10': [],
        'ndcg_any@30': [],
        'ndcg_any@50': [],
        'total': 0
    })
    
    has_retrieval_results = False
    missing_metrics_count = 0
    
    with open(retrieval_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                qid = entry['question_id']
                qtype = qtype_map.get(qid, 'unknown')
                
                # 獲取檢索結果
                retrieval_results = entry.get('retrieval_results', {})
                
                if not retrieval_results:
                    continue
                
                has_retrieval_results = True
                
                # 直接使用已計算好的 metrics
                metrics = retrieval_results.get('metrics', {})
                # 根據粒度選擇 metrics
                granularity_metrics = metrics.get(granularity, {})
                
                if not granularity_metrics:
                    missing_metrics_count += 1
                    continue
                
                # 提取 recall_all@k、recall_any@k 和 ndcg_any@k 指標
                for k in [5, 10, 30, 50]:
                    metric_name_all = f'recall_all@{k}'
                    metric_name_any = f'recall_any@{k}'
                    metric_name_ndcg = f'ndcg_any@{k}'
                    if metric_name_all in granularity_metrics:
                        recall_all = granularity_metrics[metric_name_all]
                        results[qtype][metric_name_all].append(recall_all)
                    if metric_name_any in granularity_metrics:
                        recall_any = granularity_metrics[metric_name_any]
                        results[qtype][metric_name_any].append(recall_any)
                    if metric_name_ndcg in granularity_metrics:
                        ndcg_any = granularity_metrics[metric_name_ndcg]
                        results[qtype][metric_name_ndcg].append(ndcg_any)
                
                results[qtype]['total'] += 1
                
            except json.JSONDecodeError as e:
                print(f"Warning: Failed to parse JSON: {e}", file=sys.stderr)
                continue
            except Exception as e:
                print(f"Warning: Failed to process entry: {e}", file=sys.stderr)
                continue
    
    if not has_retrieval_results:
        print(f"Warning: No retrieval results found in {retrieval_file}", file=sys.stderr)
    
    if missing_metrics_count > 0:
        print(f"Warning: {missing_metrics_count} entries missing metrics for granularity '{granularity}'", file=sys.stderr)
    
    # 計算平均值
    for qtype in results:
        for metric_name in ['recall_all@5', 'recall_all@10', 'recall_all@30', 'recall_all@50',
                           'recall_any@5', 'recall_any@10', 'recall_any@30', 'recall_any@50',
                           'ndcg_any@5', 'ndcg_any@10', 'ndcg_any@30', 'ndcg_any@50']:
            values = results[qtype][metric_name]
            if values:
                results[qtype][f'avg_{metric_name}'] = np.mean(values)
            else:
                results[qtype][f'avg_{metric_name}'] = 0.0
    
    return results

def main():
    if len(sys.argv) < 4:
        print("用法: python3 analyze_retrieval_metrics_turn_vs_session.py <data_file> <retrieval_file_userfact_turn> <retrieval_file_userfact_session> [output_prefix]")
        sys.exit(1)
    
    data_file = sys.argv[1]
    retrieval_file_userfact_turn = sys.argv[2]  # 有 userfact 的檢索結果 (turn)
    retrieval_file_userfact_session = sys.argv[3]  # 有 userfact 的檢索結果 (session)
    output_prefix = sys.argv[4] if len(sys.argv) > 4 else 'retrieval_metrics_turn_vs_session'
    
    print("Loading question types...")
    qtype_map, evidence_map = load_question_types(data_file)
    
    print("Loading retrieval results (with userfact, turn)...")
    results_userfact_turn = load_retrieval_results(retrieval_file_userfact_turn, qtype_map, evidence_map, granularity='turn')
    
    print("Loading retrieval results (with userfact, session)...")
    results_userfact_session = load_retrieval_results(retrieval_file_userfact_session, qtype_map, evidence_map, granularity='session')
    
    # 計算整體統計
    all_qtypes = sorted(set(list(results_userfact_turn.keys()) + list(results_userfact_session.keys())))
    all_qtypes = [qtype for qtype in all_qtypes if qtype != 'unknown']
    
    k_values = [5, 10, 30, 50]
    
    # 計算整體平均值
    overall_recall_all = {k: {'userfact_turn': 0.0, 'userfact_session': 0.0} for k in k_values}
    overall_recall_any = {k: {'userfact_turn': 0.0, 'userfact_session': 0.0} for k in k_values}
    overall_ndcg_any = {k: {'userfact_turn': 0.0, 'userfact_session': 0.0} for k in k_values}
    
    total_turn = sum(results_userfact_turn[qtype]['total'] for qtype in all_qtypes)
    total_session = sum(results_userfact_session[qtype]['total'] for qtype in all_qtypes)
    
    for k in k_values:
        for qtype in all_qtypes:
            turn_count = results_userfact_turn[qtype]['total']
            session_count = results_userfact_session[qtype]['total']
            
            if turn_count > 0:
                overall_recall_all[k]['userfact_turn'] += results_userfact_turn[qtype].get(f'avg_recall_all@{k}', 0.0) * turn_count
                overall_recall_any[k]['userfact_turn'] += results_userfact_turn[qtype].get(f'avg_recall_any@{k}', 0.0) * turn_count
                overall_ndcg_any[k]['userfact_turn'] += results_userfact_turn[qtype].get(f'avg_ndcg_any@{k}', 0.0) * turn_count
            
            if session_count > 0:
                overall_recall_all[k]['userfact_session'] += results_userfact_session[qtype].get(f'avg_recall_all@{k}', 0.0) * session_count
                overall_recall_any[k]['userfact_session'] += results_userfact_session[qtype].get(f'avg_recall_any@{k}', 0.0) * session_count
                overall_ndcg_any[k]['userfact_session'] += results_userfact_session[qtype].get(f'avg_ndcg_any@{k}', 0.0) * session_count
        
        if total_turn > 0:
            overall_recall_all[k]['userfact_turn'] /= total_turn
            overall_recall_any[k]['userfact_turn'] /= total_turn
            overall_ndcg_any[k]['userfact_turn'] /= total_turn
        
        if total_session > 0:
            overall_recall_all[k]['userfact_session'] /= total_session
            overall_recall_any[k]['userfact_session'] /= total_session
            overall_ndcg_any[k]['userfact_session'] /= total_session
    
    # 打印統計信息
    print("\n" + "="*80)
    print("Retrieval Performance Statistics (UserFact Turn vs Session)")
    print("="*80)
    
    print("\nOverall Performance - Recall All (All or Nothing):")
    for k in k_values:
        print(f"  Recall All@{k}:")
        print(f"    UserFact Turn:    {overall_recall_all[k]['userfact_turn']:.4f} ({total_turn} questions)")
        print(f"    UserFact Session:  {overall_recall_all[k]['userfact_session']:.4f} ({total_session} questions)")
        diff = overall_recall_all[k]['userfact_session'] - overall_recall_all[k]['userfact_turn']
        print(f"    Difference:        {diff:+.4f}")
    
    print("\nOverall Performance - Recall Any (At Least One):")
    for k in k_values:
        print(f"  Recall Any@{k}:")
        print(f"    UserFact Turn:    {overall_recall_any[k]['userfact_turn']:.4f} ({total_turn} questions)")
        print(f"    UserFact Session:  {overall_recall_any[k]['userfact_session']:.4f} ({total_session} questions)")
        diff = overall_recall_any[k]['userfact_session'] - overall_recall_any[k]['userfact_turn']
        print(f"    Difference:        {diff:+.4f}")
    
    print("\nOverall Performance - NDCG Any (Normalized Discounted Cumulative Gain):")
    for k in k_values:
        print(f"  NDCG Any@{k}:")
        print(f"    UserFact Turn:    {overall_ndcg_any[k]['userfact_turn']:.4f} ({total_turn} questions)")
        print(f"    UserFact Session:  {overall_ndcg_any[k]['userfact_session']:.4f} ({total_session} questions)")
        diff = overall_ndcg_any[k]['userfact_session'] - overall_ndcg_any[k]['userfact_turn']
        print(f"    Difference:        {diff:+.4f}")
    
    # 繪製圖表
    fig, axes = plt.subplots(3, 4, figsize=(20, 15))
    fig.suptitle('Retrieval Performance: UserFact Turn vs Session', fontsize=16, fontweight='bold', y=0.995)
    
    # Recall All 圖表
    for idx, k in enumerate(k_values):
        ax = axes[0, idx]
        metric_name = f'recall_all@{k}'
        
        x = np.arange(len(all_qtypes))
        width = 0.35
        
        userfact_turn_vals = [results_userfact_turn[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_userfact_turn else 0.0 
                             for qtype in all_qtypes]
        userfact_session_vals = [results_userfact_session[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_userfact_session else 0.0 
                                for qtype in all_qtypes]
        
        bars1 = ax.bar(x - width/2, userfact_turn_vals, width, label='UF Turn', color='#e74c3c', alpha=0.8)
        bars2 = ax.bar(x + width/2, userfact_session_vals, width, label='UF Session', color='#2ecc71', alpha=0.8)
        
        ax.set_xlabel('Question Type', fontsize=10)
        ax.set_ylabel(f'Recall All@{k}', fontsize=10)
        ax.set_title(f'Recall All@{k} by Question Type', fontsize=11, fontweight='bold', pad=20)
        ax.set_xticks(x)
        ax.set_xticklabels(all_qtypes, rotation=45, ha='right', fontsize=8)
        ax.legend(fontsize=8)
        ax.grid(axis='y', alpha=0.3)
        ax.set_ylim([0, 1.1])
        
        # 添加 overall 平均值標示
        overall_text = (f'Overall: UF-T {overall_recall_all[k]["userfact_turn"]:.4f} | '
                       f'UF-S {overall_recall_all[k]["userfact_session"]:.4f}')
        ax.text(0.5, 1.02, overall_text, transform=ax.transAxes, 
                ha='center', va='bottom', fontsize=8, 
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.6))
        
        # 添加數值標籤
        for i, bar1 in enumerate(bars1):
            height1 = bar1.get_height()
            if height1 > 0:
                ax.text(bar1.get_x() + bar1.get_width()/2., height1 + 0.02,
                       f'{height1:.3f}', ha='center', va='bottom', fontsize=6)
        for i, bar2 in enumerate(bars2):
            height2 = bar2.get_height()
            if height2 > 0:
                ax.text(bar2.get_x() + bar2.get_width()/2., height2 + 0.02,
                       f'{height2:.3f}', ha='center', va='bottom', fontsize=6)
    
    # Recall Any 圖表
    for idx, k in enumerate(k_values):
        ax = axes[1, idx]
        metric_name = f'recall_any@{k}'
        
        x = np.arange(len(all_qtypes))
        width = 0.35
        
        userfact_turn_vals = [results_userfact_turn[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_userfact_turn else 0.0 
                             for qtype in all_qtypes]
        userfact_session_vals = [results_userfact_session[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_userfact_session else 0.0 
                                for qtype in all_qtypes]
        
        bars1 = ax.bar(x - width/2, userfact_turn_vals, width, label='UF Turn', color='#e74c3c', alpha=0.8)
        bars2 = ax.bar(x + width/2, userfact_session_vals, width, label='UF Session', color='#2ecc71', alpha=0.8)
        
        ax.set_xlabel('Question Type', fontsize=10)
        ax.set_ylabel(f'Recall Any@{k}', fontsize=10)
        ax.set_title(f'Recall Any@{k} by Question Type', fontsize=11, fontweight='bold', pad=20)
        ax.set_xticks(x)
        ax.set_xticklabels(all_qtypes, rotation=45, ha='right', fontsize=8)
        ax.legend(fontsize=8)
        ax.grid(axis='y', alpha=0.3)
        ax.set_ylim([0, 1.1])
        
        # 添加 overall 平均值標示
        overall_text = (f'Overall: UF-T {overall_recall_any[k]["userfact_turn"]:.4f} | '
                       f'UF-S {overall_recall_any[k]["userfact_session"]:.4f}')
        ax.text(0.5, 1.02, overall_text, transform=ax.transAxes, 
                ha='center', va='bottom', fontsize=8, 
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.6))
        
        # 添加數值標籤
        for i, bar1 in enumerate(bars1):
            height1 = bar1.get_height()
            if height1 > 0:
                ax.text(bar1.get_x() + bar1.get_width()/2., height1 + 0.02,
                       f'{height1:.3f}', ha='center', va='bottom', fontsize=6)
        for i, bar2 in enumerate(bars2):
            height2 = bar2.get_height()
            if height2 > 0:
                ax.text(bar2.get_x() + bar2.get_width()/2., height2 + 0.02,
                       f'{height2:.3f}', ha='center', va='bottom', fontsize=6)
    
    # NDCG Any 圖表
    for idx, k in enumerate(k_values):
        ax = axes[2, idx]
        metric_name = f'ndcg_any@{k}'
        
        x = np.arange(len(all_qtypes))
        width = 0.35
        
        userfact_turn_vals = [results_userfact_turn[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_userfact_turn else 0.0 
                             for qtype in all_qtypes]
        userfact_session_vals = [results_userfact_session[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_userfact_session else 0.0 
                                for qtype in all_qtypes]
        
        bars1 = ax.bar(x - width/2, userfact_turn_vals, width, label='UF Turn', color='#e74c3c', alpha=0.8)
        bars2 = ax.bar(x + width/2, userfact_session_vals, width, label='UF Session', color='#2ecc71', alpha=0.8)
        
        ax.set_xlabel('Question Type', fontsize=10)
        ax.set_ylabel(f'NDCG Any@{k}', fontsize=10)
        ax.set_title(f'NDCG Any@{k} by Question Type', fontsize=11, fontweight='bold', pad=20)
        ax.set_xticks(x)
        ax.set_xticklabels(all_qtypes, rotation=45, ha='right', fontsize=8)
        ax.legend(fontsize=8)
        ax.grid(axis='y', alpha=0.3)
        ax.set_ylim([0, 1.1])
        
        # 添加 overall 平均值標示
        overall_text = (f'Overall: UF-T {overall_ndcg_any[k]["userfact_turn"]:.4f} | '
                       f'UF-S {overall_ndcg_any[k]["userfact_session"]:.4f}')
        ax.text(0.5, 1.02, overall_text, transform=ax.transAxes, 
                ha='center', va='bottom', fontsize=8, 
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.6))
        
        # 添加數值標籤
        for i, bar1 in enumerate(bars1):
            height1 = bar1.get_height()
            if height1 > 0:
                ax.text(bar1.get_x() + bar1.get_width()/2., height1 + 0.02,
                       f'{height1:.3f}', ha='center', va='bottom', fontsize=6)
        for i, bar2 in enumerate(bars2):
            height2 = bar2.get_height()
            if height2 > 0:
                ax.text(bar2.get_x() + bar2.get_width()/2., height2 + 0.02,
                       f'{height2:.3f}', ha='center', va='bottom', fontsize=6)
    
    plt.tight_layout()
    
    # 保存圖表
    output_file = f'analysis_RAG/{output_prefix}_recall_all.png'
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"\nChart saved: {output_file}")

if __name__ == '__main__':
    main()

