#!/usr/bin/env python3
"""
分析 RAG 檢索表現，使用多種指標評估檢索品質
比較有 userfact 和沒有 userfact 的檢索表現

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
    
    Returns:
        (results, available_k_values): results 字典和可用的 k 值列表
    """
    # 先掃描文件以檢測可用的 k 值
    available_k_values = set()
    has_retrieval_results = False
    
    with open(retrieval_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                retrieval_results = entry.get('retrieval_results', {})
                if not retrieval_results:
                    continue
                has_retrieval_results = True
                metrics = retrieval_results.get('metrics', {})
                granularity_metrics = metrics.get(granularity, {})
                
                # 從 metrics 中提取所有 k 值
                for metric_name in granularity_metrics.keys():
                    if '@' in metric_name:
                        try:
                            k = int(metric_name.split('@')[1])
                            available_k_values.add(k)
                        except ValueError:
                            pass
                if available_k_values:
                    break  # 找到第一個有效的 metrics 就足夠了
            except (json.JSONDecodeError, KeyError):
                continue
    
    if not has_retrieval_results:
        print(f"\n錯誤: 文件 {retrieval_file} 不包含 'retrieval_results' 字段")
        return None, []
    
    if not available_k_values:
        print(f"\n警告: 文件 {retrieval_file} 中沒有找到有效的 metrics")
        return None, []
    
    # 按數值排序 k 值
    available_k_values = sorted(list(available_k_values))
    print(f"檢測到可用的 k 值: {available_k_values}")
    
    # 初始化 results，只包含檢測到的 k 值
    results = defaultdict(lambda: {
        'total': 0
    })
    
    # 為每個 k 值初始化列表
    for k in available_k_values:
        for metric_type in ['recall_all', 'recall_any', 'ndcg_any']:
            metric_name = f'{metric_type}@{k}'
            for qtype in qtype_map.values():
                results[qtype][metric_name] = []
    
    missing_metrics_count = 0
    
    with open(retrieval_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                qid = entry['question_id']
                
                # 過濾掉 abstention 問題（_abs 結尾），因為這些問題沒有 ground truth answer location
                if '_abs' in qid:
                    continue
                
                qtype = qtype_map.get(qid, 'unknown')
                
                # 獲取檢索結果
                retrieval_results = entry.get('retrieval_results', {})
                
                if not retrieval_results:
                    continue
                
                # 直接使用已計算好的 metrics
                metrics = retrieval_results.get('metrics', {})
                # 根據粒度選擇 metrics
                granularity_metrics = metrics.get(granularity, {})
                
                if not granularity_metrics:
                    missing_metrics_count += 1
                    continue
                
                # 提取 recall_all@k、recall_any@k 和 ndcg_any@k 指標
                for k in available_k_values:
                    metric_name_all = f'recall_all@{k}'
                    metric_name_any = f'recall_any@{k}'
                    metric_name_ndcg = f'ndcg_any@{k}'
                    if metric_name_all in granularity_metrics:
                        recall_all = granularity_metrics[metric_name_all]
                        results[qtype][metric_name_all].append(recall_all)
                    if metric_name_any in granularity_metrics:
                        recall_any = granularity_metrics[metric_name_any]
                        results[qtype][metric_name_any].append(recall_any)
                        
                        # 檢查異常情況：recall_any < recall_all（理論上不應該發生）
                        if metric_name_all in granularity_metrics:
                            recall_all = granularity_metrics[metric_name_all]
                            if recall_any < recall_all:
                                print(f"警告: 發現異常 metrics (QID: {qid}, QType: {qtype}, K={k}): "
                                      f"recall_any ({recall_any}) < recall_all ({recall_all})。"
                                      f"這可能是舊版本檢索日誌的問題（correct_docs 為空時 all([])=True）。"
                                      f"建議重新生成檢索 metrics。", file=sys.stderr)
                                # 修正異常值：將 recall_all 設為 recall_any（因為 recall_any 應該是正確的）
                                # 或者將兩者都設為 0（如果 recall_any 也是 0）
                                if recall_any == 0.0:
                                    # 如果 recall_any 是 0，那麼 recall_all 也應該是 0
                                    results[qtype][metric_name_all][-1] = 0.0
                                else:
                                    # 如果 recall_any > 0，那麼 recall_all 不應該大於 recall_any
                                    # 將 recall_all 設為 recall_any（保守處理）
                                    results[qtype][metric_name_all][-1] = recall_any
                    if metric_name_ndcg in granularity_metrics:
                        ndcg_any = granularity_metrics[metric_name_ndcg]
                        results[qtype][metric_name_ndcg].append(ndcg_any)
                
                results[qtype]['total'] += 1
                
            except (json.JSONDecodeError, KeyError) as e:
                print(f"Warning: Failed to parse line: {e}", file=sys.stderr)
                continue
    
    if missing_metrics_count > 0:
        print(f"警告: {missing_metrics_count} 個問題缺少 {granularity} metrics")
    
    # 計算平均 recall_all、recall_any 和 ndcg_any
    for qtype in results:
        for k in available_k_values:
            for metric_type in ['recall_all', 'recall_any', 'ndcg_any']:
                metric_name = f'{metric_type}@{k}'
                if results[qtype][metric_name]:
                    results[qtype][f'avg_{metric_name}'] = np.mean(results[qtype][metric_name])
                else:
                    results[qtype][f'avg_{metric_name}'] = 0.0
    
    return results, available_k_values

def main():
    if len(sys.argv) < 4:
        print("用法: python3 analyze_retrieval_metrics.py <data_file> <retrieval_file_none> <retrieval_file_userfact_turn> [retrieval_file_userfact_session] [output_prefix]")
        print("\n範例:")
        print("  python3 analyze_retrieval_metrics.py \\")
        print("    data/longmemeval_s_cleaned.json \\")
        print("    retrieval_logs/flat-stella/turn/...retrievallog_turn_flat-stella \\")
        print("    retrieval_logs/flat-stella_expansion_w_turn-userfact/...retrievallog_turn_flat-stella \\")
        print("    retrieval_logs/flat-stella_expansion_w_session-userfact/...retrievallog_session_flat-stella")
        sys.exit(1)
    
    data_file = sys.argv[1]
    retrieval_file_none = sys.argv[2]  # 沒有 userfact 的檢索結果 (turn)
    retrieval_file_userfact_turn = sys.argv[3]  # 有 userfact 的檢索結果 (turn)
    retrieval_file_userfact_session = sys.argv[4] if len(sys.argv) > 4 else None  # 有 userfact 的檢索結果 (session)
    output_prefix = sys.argv[5] if len(sys.argv) > 5 else 'retrieval_metrics'
    
    # 載入問題類型和 evidence
    print("Loading question types...")
    qtype_map, evidence_map = load_question_types(data_file)
    
    # 載入檢索結果
    print("Loading retrieval results (no userfact, turn)...")
    results_none, k_values_none = load_retrieval_results(retrieval_file_none, qtype_map, evidence_map, granularity='turn')
    
    print("Loading retrieval results (with userfact, turn)...")
    results_userfact_turn, k_values_turn = load_retrieval_results(retrieval_file_userfact_turn, qtype_map, evidence_map, granularity='turn')
    
    results_userfact_session = None
    k_values_session = []
    if retrieval_file_userfact_session:
        print("Loading retrieval results (with userfact, session)...")
        results_userfact_session, k_values_session = load_retrieval_results(retrieval_file_userfact_session, qtype_map, evidence_map, granularity='session')
    
    # 檢查是否成功載入
    if results_none is None or results_userfact_turn is None:
        print("\n無法繼續分析，請檢查檢索結果文件格式")
        sys.exit(1)
    
    # 合併所有可用的 k 值（取交集，確保所有配置都有這些 k 值）
    all_k_sets = [set(k_values_none), set(k_values_turn)]
    if k_values_session:
        all_k_sets.append(set(k_values_session))
    k_values = sorted(list(set.intersection(*all_k_sets))) if all_k_sets else []
    
    if not k_values:
        print("\n錯誤: 沒有找到所有配置共有的 k 值")
        sys.exit(1)
    
    print(f"使用共有的 k 值: {k_values}")
    
    # 獲取所有問題類型
    all_qtypes = sorted(set(list(results_none.keys()) + list(results_userfact_turn.keys()) + 
                           (list(results_userfact_session.keys()) if results_userfact_session else [])))
    
    print("\n" + "="*100)
    print("Retrieval Performance Statistics")
    print("="*100)
    
    print("\nOverall Performance - Recall All (All or Nothing):")
    for k in k_values:
        metric_name = f'recall_all@{k}'
        none_all = []
        userfact_turn_all = []
        userfact_session_all = []
        
        for qtype in all_qtypes:
            if qtype in results_none:
                none_all.extend(results_none[qtype][metric_name])
            if qtype in results_userfact_turn:
                userfact_turn_all.extend(results_userfact_turn[qtype][metric_name])
            if results_userfact_session and qtype in results_userfact_session:
                userfact_session_all.extend(results_userfact_session[qtype][metric_name])
        
        none_avg = np.mean(none_all) if none_all else 0.0
        userfact_turn_avg = np.mean(userfact_turn_all) if userfact_turn_all else 0.0
        userfact_session_avg = np.mean(userfact_session_all) if userfact_session_all else 0.0
        
        print(f"  Recall All@{k}:")
        print(f"    No UserFact: {none_avg:.4f} ({len(none_all)} questions)")
        print(f"    With UserFact (Turn): {userfact_turn_avg:.4f} ({len(userfact_turn_all)} questions)")
        if results_userfact_session:
            print(f"    With UserFact (Session): {userfact_session_avg:.4f} ({len(userfact_session_all)} questions)")
        print(f"    Difference (Turn): {userfact_turn_avg - none_avg:+.4f}")
        if results_userfact_session:
            print(f"    Difference (Session): {userfact_session_avg - none_avg:+.4f}")
    
    print("\nOverall Performance - Recall Any (At Least One):")
    print("  Note: Recall Any may be 0.0 when correct_docs is empty (all 'answer' sessions have has_answer=False)")
    for k in k_values:
        metric_name = f'recall_any@{k}'
        none_any = []
        userfact_turn_any = []
        userfact_session_any = []
        
        for qtype in all_qtypes:
            if qtype in results_none:
                none_any.extend(results_none[qtype][metric_name])
            if qtype in results_userfact_turn:
                userfact_turn_any.extend(results_userfact_turn[qtype][metric_name])
            if results_userfact_session and qtype in results_userfact_session:
                userfact_session_any.extend(results_userfact_session[qtype][metric_name])
        
        none_avg = np.mean(none_any) if none_any else 0.0
        userfact_turn_avg = np.mean(userfact_turn_any) if userfact_turn_any else 0.0
        userfact_session_avg = np.mean(userfact_session_any) if userfact_session_any else 0.0
        
        print(f"  Recall Any@{k}:")
        print(f"    No UserFact: {none_avg:.4f} ({len(none_any)} questions)")
        print(f"    With UserFact (Turn): {userfact_turn_avg:.4f} ({len(userfact_turn_any)} questions)")
        if results_userfact_session:
            print(f"    With UserFact (Session): {userfact_session_avg:.4f} ({len(userfact_session_any)} questions)")
        print(f"    Difference (Turn): {userfact_turn_avg - none_avg:+.4f}")
        if results_userfact_session:
            print(f"    Difference (Session): {userfact_session_avg - none_avg:+.4f}")
    
    print("\nOverall Performance - NDCG Any (Normalized Discounted Cumulative Gain):")
    print("  Note: NDCG considers ranking position - higher scores when relevant docs appear earlier")
    for k in k_values:
        metric_name = f'ndcg_any@{k}'
        none_ndcg = []
        userfact_turn_ndcg = []
        userfact_session_ndcg = []
        
        for qtype in all_qtypes:
            if qtype in results_none:
                none_ndcg.extend(results_none[qtype][metric_name])
            if qtype in results_userfact_turn:
                userfact_turn_ndcg.extend(results_userfact_turn[qtype][metric_name])
            if results_userfact_session and qtype in results_userfact_session:
                userfact_session_ndcg.extend(results_userfact_session[qtype][metric_name])
        
        none_avg = np.mean(none_ndcg) if none_ndcg else 0.0
        userfact_turn_avg = np.mean(userfact_turn_ndcg) if userfact_turn_ndcg else 0.0
        userfact_session_avg = np.mean(userfact_session_ndcg) if userfact_session_ndcg else 0.0
        
        print(f"  NDCG Any@{k}:")
        print(f"    No UserFact: {none_avg:.4f} ({len(none_ndcg)} questions)")
        print(f"    With UserFact (Turn): {userfact_turn_avg:.4f} ({len(userfact_turn_ndcg)} questions)")
        if results_userfact_session:
            print(f"    With UserFact (Session): {userfact_session_avg:.4f} ({len(userfact_session_ndcg)} questions)")
        print(f"    Difference (Turn): {userfact_turn_avg - none_avg:+.4f}")
        if results_userfact_session:
            print(f"    Difference (Session): {userfact_session_avg - none_avg:+.4f}")
    
    print("\nBy Question Type - Recall All:")
    print(f"{'Question Type':<25} ", end='')
    for k in k_values:
        if results_userfact_session:
            print(f"{'NoUF/UF-T/UF-S@{k}':<20} ", end='')
        else:
            print(f"{'NoUF/UF@{k}':<15} ", end='')
    print()
    print("-"*120)
    
    for qtype in all_qtypes:
        print(f"{qtype:<25} ", end='')
        for k in k_values:
            metric_name = f'recall_all@{k}'
            none_val = results_none[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_none else 0.0
            userfact_turn_val = results_userfact_turn[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_userfact_turn else 0.0
            if results_userfact_session:
                userfact_session_val = results_userfact_session[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_userfact_session else 0.0
                print(f"{none_val:.4f}/{userfact_turn_val:.4f}/{userfact_session_val:.4f}  ", end='')
            else:
                print(f"{none_val:.4f}/{userfact_turn_val:.4f}  ", end='')
        print()
    
    print("\nBy Question Type - Recall Any:")
    print(f"{'Question Type':<25} ", end='')
    for k in k_values:
        if results_userfact_session:
            print(f"{'NoUF/UF-T/UF-S@{k}':<20} ", end='')
        else:
            print(f"{'NoUF/UF@{k}':<15} ", end='')
    print()
    print("-"*120)
    
    for qtype in all_qtypes:
        print(f"{qtype:<25} ", end='')
        for k in k_values:
            metric_name = f'recall_any@{k}'
            none_val = results_none[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_none else 0.0
            userfact_turn_val = results_userfact_turn[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_userfact_turn else 0.0
            if results_userfact_session:
                userfact_session_val = results_userfact_session[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_userfact_session else 0.0
                print(f"{none_val:.4f}/{userfact_turn_val:.4f}/{userfact_session_val:.4f}  ", end='')
            else:
                print(f"{none_val:.4f}/{userfact_turn_val:.4f}  ", end='')
        print()
    
    print("\nBy Question Type - NDCG Any:")
    print(f"{'Question Type':<25} ", end='')
    for k in k_values:
        if results_userfact_session:
            print(f"{'NoUF/UF-T/UF-S@{k}':<20} ", end='')
        else:
            print(f"{'NoUF/UF@{k}':<15} ", end='')
    print()
    print("-"*120)
    
    for qtype in all_qtypes:
        print(f"{qtype:<25} ", end='')
        for k in k_values:
            metric_name = f'ndcg_any@{k}'
            none_val = results_none[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_none else 0.0
            userfact_turn_val = results_userfact_turn[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_userfact_turn else 0.0
            if results_userfact_session:
                userfact_session_val = results_userfact_session[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_userfact_session else 0.0
                print(f"{none_val:.4f}/{userfact_turn_val:.4f}/{userfact_session_val:.4f}  ", end='')
            else:
                print(f"{none_val:.4f}/{userfact_turn_val:.4f}  ", end='')
        print()
    
    # 創建圖表 - 動態適應 k 值數量：3行（recall_all, recall_any, ndcg_any），每行 k 個子圖
    num_k = len(k_values)
    fig, axes = plt.subplots(3, num_k, figsize=(5 * num_k, 15))
    
    # 計算 overall 平均值（用於標示）
    overall_recall_all = {}
    overall_recall_any = {}
    overall_ndcg_any = {}
    
    for k in k_values:
        # Recall All overall
        metric_name = f'recall_all@{k}'
        none_all = []
        userfact_turn_all = []
        userfact_session_all = []
        for qtype in all_qtypes:
            if qtype in results_none:
                none_all.extend(results_none[qtype][metric_name])
            if qtype in results_userfact_turn:
                userfact_turn_all.extend(results_userfact_turn[qtype][metric_name])
            if results_userfact_session and qtype in results_userfact_session:
                userfact_session_all.extend(results_userfact_session[qtype][metric_name])
        overall_recall_all[k] = {
            'none': np.mean(none_all) if none_all else 0.0,
            'userfact_turn': np.mean(userfact_turn_all) if userfact_turn_all else 0.0,
            'userfact_session': np.mean(userfact_session_all) if userfact_session_all else 0.0
        }
        
        # Recall Any overall
        metric_name = f'recall_any@{k}'
        none_any = []
        userfact_turn_any = []
        userfact_session_any = []
        for qtype in all_qtypes:
            if qtype in results_none:
                none_any.extend(results_none[qtype][metric_name])
            if qtype in results_userfact_turn:
                userfact_turn_any.extend(results_userfact_turn[qtype][metric_name])
            if results_userfact_session and qtype in results_userfact_session:
                userfact_session_any.extend(results_userfact_session[qtype][metric_name])
        overall_recall_any[k] = {
            'none': np.mean(none_any) if none_any else 0.0,
            'userfact_turn': np.mean(userfact_turn_any) if userfact_turn_any else 0.0,
            'userfact_session': np.mean(userfact_session_any) if userfact_session_any else 0.0
        }
        
        # NDCG Any overall
        metric_name = f'ndcg_any@{k}'
        none_ndcg = []
        userfact_turn_ndcg = []
        userfact_session_ndcg = []
        for qtype in all_qtypes:
            if qtype in results_none:
                none_ndcg.extend(results_none[qtype][metric_name])
            if qtype in results_userfact_turn:
                userfact_turn_ndcg.extend(results_userfact_turn[qtype][metric_name])
            if results_userfact_session and qtype in results_userfact_session:
                userfact_session_ndcg.extend(results_userfact_session[qtype][metric_name])
        overall_ndcg_any[k] = {
            'none': np.mean(none_ndcg) if none_ndcg else 0.0,
            'userfact_turn': np.mean(userfact_turn_ndcg) if userfact_turn_ndcg else 0.0,
            'userfact_session': np.mean(userfact_session_ndcg) if userfact_session_ndcg else 0.0
        }
    
    # Recall All 圖表
    for idx, k in enumerate(k_values):
        ax = axes[0, idx]
        metric_name = f'recall_all@{k}'
        
        x = np.arange(len(all_qtypes))
        if results_userfact_session:
            width = 0.25
        else:
            width = 0.35
        
        none_vals = [results_none[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_none else 0.0 
                    for qtype in all_qtypes]
        userfact_turn_vals = [results_userfact_turn[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_userfact_turn else 0.0 
                             for qtype in all_qtypes]
        
        if results_userfact_session:
            userfact_session_vals = [results_userfact_session[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_userfact_session else 0.0 
                                    for qtype in all_qtypes]
            bars1 = ax.bar(x - width, none_vals, width, label='No UserFact', color='#3498db', alpha=0.8)
            bars2 = ax.bar(x, userfact_turn_vals, width, label='UF Turn', color='#e74c3c', alpha=0.8)
            bars3 = ax.bar(x + width, userfact_session_vals, width, label='UF Session', color='#f39c12', alpha=0.8)
        else:
            bars1 = ax.bar(x - width/2, none_vals, width, label='No UserFact', color='#3498db', alpha=0.8)
            bars2 = ax.bar(x + width/2, userfact_turn_vals, width, label='With UserFact', color='#e74c3c', alpha=0.8)
            bars3 = []
        
        ax.set_xlabel('Question Type', fontsize=10)
        ax.set_ylabel(f'Recall All@{k}', fontsize=10)
        ax.set_title(f'Recall All@{k} by Question Type', fontsize=11, fontweight='bold', pad=20)
        ax.set_xticks(x)
        ax.set_xticklabels(all_qtypes, rotation=45, ha='right', fontsize=8)
        ax.legend(fontsize=8)
        ax.grid(axis='y', alpha=0.3)
        ax.set_ylim([0, 1.1])
        
        # 添加 overall 平均值標示
        if results_userfact_session:
            overall_text = (f'Overall: NoUF {overall_recall_all[k]["none"]:.4f} | '
                           f'UF-T {overall_recall_all[k]["userfact_turn"]:.4f} | '
                           f'UF-S {overall_recall_all[k]["userfact_session"]:.4f}')
        else:
            overall_text = (f'Overall: NoUF {overall_recall_all[k]["none"]:.4f} | '
                           f'UF {overall_recall_all[k]["userfact_turn"]:.4f}')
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
        if bars3:
            for i, bar3 in enumerate(bars3):
                height3 = bar3.get_height()
                if height3 > 0:
                    ax.text(bar3.get_x() + bar3.get_width()/2., height3 + 0.02,
                           f'{height3:.3f}', ha='center', va='bottom', fontsize=6)
    
    # Recall Any 圖表
    for idx, k in enumerate(k_values):
        ax = axes[1, idx]
        metric_name = f'recall_any@{k}'
        
        x = np.arange(len(all_qtypes))
        if results_userfact_session:
            width = 0.25
        else:
            width = 0.35
        
        none_vals = [results_none[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_none else 0.0 
                    for qtype in all_qtypes]
        userfact_turn_vals = [results_userfact_turn[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_userfact_turn else 0.0 
                             for qtype in all_qtypes]
        
        if results_userfact_session:
            userfact_session_vals = [results_userfact_session[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_userfact_session else 0.0 
                                    for qtype in all_qtypes]
            bars1 = ax.bar(x - width, none_vals, width, label='No UserFact', color='#3498db', alpha=0.8)
            bars2 = ax.bar(x, userfact_turn_vals, width, label='UF Turn', color='#e74c3c', alpha=0.8)
            bars3 = ax.bar(x + width, userfact_session_vals, width, label='UF Session', color='#f39c12', alpha=0.8)
        else:
            bars1 = ax.bar(x - width/2, none_vals, width, label='No UserFact', color='#3498db', alpha=0.8)
            bars2 = ax.bar(x + width/2, userfact_turn_vals, width, label='With UserFact', color='#e74c3c', alpha=0.8)
            bars3 = []
        
        ax.set_xlabel('Question Type', fontsize=10)
        ax.set_ylabel(f'Recall Any@{k}', fontsize=10)
        ax.set_title(f'Recall Any@{k} by Question Type', fontsize=11, fontweight='bold', pad=20)
        ax.set_xticks(x)
        ax.set_xticklabels(all_qtypes, rotation=45, ha='right', fontsize=8)
        ax.legend(fontsize=8)
        ax.grid(axis='y', alpha=0.3)
        ax.set_ylim([0, 1.1])
        
        # 添加 overall 平均值標示
        if results_userfact_session:
            overall_text = (f'Overall: NoUF {overall_recall_any[k]["none"]:.4f} | '
                           f'UF-T {overall_recall_any[k]["userfact_turn"]:.4f} | '
                           f'UF-S {overall_recall_any[k]["userfact_session"]:.4f}')
        else:
            overall_text = (f'Overall: NoUF {overall_recall_any[k]["none"]:.4f} | '
                           f'UF {overall_recall_any[k]["userfact_turn"]:.4f}')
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
        if bars3:
            for i, bar3 in enumerate(bars3):
                height3 = bar3.get_height()
                if height3 > 0:
                    ax.text(bar3.get_x() + bar3.get_width()/2., height3 + 0.02,
                           f'{height3:.3f}', ha='center', va='bottom', fontsize=6)
    
    # NDCG Any 圖表
    for idx, k in enumerate(k_values):
        ax = axes[2, idx]
        metric_name = f'ndcg_any@{k}'
        
        x = np.arange(len(all_qtypes))
        if results_userfact_session:
            width = 0.25
        else:
            width = 0.35
        
        none_vals = [results_none[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_none else 0.0 
                    for qtype in all_qtypes]
        userfact_turn_vals = [results_userfact_turn[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_userfact_turn else 0.0 
                             for qtype in all_qtypes]
        
        if results_userfact_session:
            userfact_session_vals = [results_userfact_session[qtype].get(f'avg_{metric_name}', 0.0) if qtype in results_userfact_session else 0.0 
                                    for qtype in all_qtypes]
            bars1 = ax.bar(x - width, none_vals, width, label='No UserFact', color='#3498db', alpha=0.8)
            bars2 = ax.bar(x, userfact_turn_vals, width, label='UF Turn', color='#e74c3c', alpha=0.8)
            bars3 = ax.bar(x + width, userfact_session_vals, width, label='UF Session', color='#f39c12', alpha=0.8)
        else:
            bars1 = ax.bar(x - width/2, none_vals, width, label='No UserFact', color='#3498db', alpha=0.8)
            bars2 = ax.bar(x + width/2, userfact_turn_vals, width, label='With UserFact', color='#e74c3c', alpha=0.8)
            bars3 = []
        
        ax.set_xlabel('Question Type', fontsize=10)
        ax.set_ylabel(f'NDCG Any@{k}', fontsize=10)
        ax.set_title(f'NDCG Any@{k} by Question Type', fontsize=11, fontweight='bold', pad=20)
        ax.set_xticks(x)
        ax.set_xticklabels(all_qtypes, rotation=45, ha='right', fontsize=8)
        ax.legend(fontsize=8)
        ax.grid(axis='y', alpha=0.3)
        ax.set_ylim([0, 1.1])
        
        # 添加 overall 平均值標示
        if results_userfact_session:
            overall_text = (f'Overall: NoUF {overall_ndcg_any[k]["none"]:.4f} | '
                           f'UF-T {overall_ndcg_any[k]["userfact_turn"]:.4f} | '
                           f'UF-S {overall_ndcg_any[k]["userfact_session"]:.4f}')
        else:
            overall_text = (f'Overall: NoUF {overall_ndcg_any[k]["none"]:.4f} | '
                           f'UF {overall_ndcg_any[k]["userfact_turn"]:.4f}')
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
        if bars3:
            for i, bar3 in enumerate(bars3):
                height3 = bar3.get_height()
                if height3 > 0:
                    ax.text(bar3.get_x() + bar3.get_width()/2., height3 + 0.02,
                           f'{height3:.3f}', ha='center', va='bottom', fontsize=6)
    
    plt.tight_layout()
    
    # 保存圖表
    output_file = f'analysis_RAG/{output_prefix}_recall_all.png'
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"\nChart saved: {output_file}")

if __name__ == '__main__':
    main()

