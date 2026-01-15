#!/usr/bin/env python3
"""
全面分析 RAG 表現：檢索、生成、準確率等多個面向
"""

import json
import sys
import os
from collections import defaultdict

def load_data(data_file):
    """載入數據文件"""
    with open(data_file, 'r', encoding='utf-8') as f:
        return json.load(f)

def load_retrieval_results(retrieval_file):
    """載入檢索結果"""
    results = {}
    with open(retrieval_file, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                try:
                    data = json.loads(line)
                    qid = data.get('question_id')
                    if qid:
                        results[qid] = data
                except:
                    pass
    return results

def load_eval_results(eval_file):
    """載入評估結果"""
    results = {}
    with open(eval_file, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                try:
                    data = json.loads(line)
                    qid = data.get('question_id')
                    if qid:
                        results[qid] = data
                except:
                    pass
    return results

def analyze_retrieval_by_qtype(retrieval_results, data):
    """按問題類型分析檢索表現"""
    qid_to_qtype = {entry['question_id']: entry['question_type'] for entry in data}
    
    stats_by_qtype = defaultdict(lambda: {
        'count': 0,
        'recall_all_5': [],
        'recall_any_5': [],
        'recall_all_10': [],
        'recall_any_10': [],
        'recall_all_30': [],
        'recall_any_30': [],
        'recall_all_50': [],
        'recall_any_50': [],
    })
    
    for qid, entry in retrieval_results.items():
        qtype = qid_to_qtype.get(qid)
        if not qtype:
            continue
        
        rr = entry.get('retrieval_results', {})
        if not rr:
            continue
        
        metrics = rr.get('metrics', {}).get('turn', {})
        stats = stats_by_qtype[qtype]
        stats['count'] += 1
        stats['recall_all_5'].append(metrics.get('recall_all@5', 0.0))
        stats['recall_any_5'].append(metrics.get('recall_any@5', 0.0))
        stats['recall_all_10'].append(metrics.get('recall_all@10', 0.0))
        stats['recall_any_10'].append(metrics.get('recall_any@10', 0.0))
        stats['recall_all_30'].append(metrics.get('recall_all@30', 0.0))
        stats['recall_any_30'].append(metrics.get('recall_any@30', 0.0))
        stats['recall_all_50'].append(metrics.get('recall_all@50', 0.0))
        stats['recall_any_50'].append(metrics.get('recall_any@50', 0.0))
    
    return stats_by_qtype

def analyze_accuracy_by_qtype(eval_results, data):
    """按問題類型分析準確率"""
    qid_to_qtype = {entry['question_id']: entry['question_type'] for entry in data}
    
    stats_by_qtype = defaultdict(lambda: {'correct': 0, 'total': 0})
    
    for qid, entry in eval_results.items():
        qtype = qid_to_qtype.get(qid)
        if not qtype:
            continue
        
        stats = stats_by_qtype[qtype]
        stats['total'] += 1
        is_correct = entry.get('is_correct', False) or entry.get('autoeval_label', {}).get('label', False)
        if is_correct:
            stats['correct'] += 1
    
    return stats_by_qtype

def analyze_retrieval_accuracy_correlation(retrieval_results, eval_results, data):
    """分析檢索表現與準確率的相關性"""
    qid_to_qtype = {entry['question_id']: entry['question_type'] for entry in data}
    
    correlations = []
    
    for qid in retrieval_results.keys():
        if qid not in eval_results:
            continue
        
        qtype = qid_to_qtype.get(qid)
        if not qtype:
            continue
        
        rr = retrieval_results[qid].get('retrieval_results', {})
        if not rr:
            continue
        
        metrics = rr.get('metrics', {}).get('turn', {})
        recall_all_5 = metrics.get('recall_all@5', 0.0)
        recall_any_5 = metrics.get('recall_any@5', 0.0)
        
        eval_entry = eval_results[qid]
        is_correct = eval_entry.get('is_correct', False) or eval_entry.get('autoeval_label', {}).get('label', False)
        
        correlations.append({
            'qtype': qtype,
            'recall_all_5': recall_all_5,
            'recall_any_5': recall_any_5,
            'is_correct': is_correct,
        })
    
    return correlations

def main():
    data_file = 'data/longmemeval_s_cleaned.json'
    retrieval_file_no_uf = 'retrieval_logs/flat-stella/turn/longmemeval_s_cleaned.json_retrievallog_turn_flat-stella'
    retrieval_file_with_uf = 'retrieval_logs/flat-stella_expansion_w_turn-userfact/llama-3.1-8b-instruct/joinmodemerge/longmemeval_s_cleaned.json_retrievallog_turn_flat-stella'
    
    eval_files = [
        ('RAG Baseline (CoT)', 'generation_logs/rag_stella_none/llama3.1-8b-128k/cot/longmemeval_s_cleaned.json_retrievallog_turn_flat-stella_testlog_top50context_jsonformat_useronlyfalse_20251215-0653.jsonl.eval-results-gpt-4o-mini'),
        ('RAG+UF+CoT', 'generation_logs/rag_stella_userfact_turn/llama3.1-8b-128k/cot/longmemeval_s_cleaned.json_retrievallog_turn_flat-stella_testlog_top50context_jsonformat_useronlyfalse_20251215-0646.jsonl.eval-results-gpt-4o-mini'),
        ('RAG+UF+CoN', 'generation_logs/rag_stella_userfact_turn/llama3.1-8b-128k/con/longmemeval_s_cleaned.json_retrievallog_turn_flat-stella_testlog_top50context_jsonformat_useronlyfalse_20251215-1518.jsonl.eval-results-gpt-4o-mini'),
    ]
    
    print('='*80)
    print('RAG 全面分析（修正後）')
    print('='*80)
    print()
    
    # 載入數據
    print('載入數據...')
    data = load_data(data_file)
    retrieval_no_uf = load_retrieval_results(retrieval_file_no_uf)
    retrieval_with_uf = load_retrieval_results(retrieval_file_with_uf)
    print(f'數據: {len(data)} 個問題')
    print(f'檢索結果（無 UserFact）: {len(retrieval_no_uf)} 個問題')
    print(f'檢索結果（有 UserFact）: {len(retrieval_with_uf)} 個問題')
    print()
    
    # 1. 檢索表現分析
    print('='*80)
    print('1. 檢索表現分析（按問題類型）')
    print('='*80)
    print()
    
    print('無 UserFact:')
    stats_no_uf = analyze_retrieval_by_qtype(retrieval_no_uf, data)
    for qtype in sorted(stats_no_uf.keys()):
        stats = stats_no_uf[qtype]
        if stats['count'] > 0:
            print(f'  {qtype}:')
            print(f'    問題數: {stats["count"]}')
            print(f'    Recall All@5: {sum(stats["recall_all_5"])/len(stats["recall_all_5"]):.4f}')
            print(f'    Recall Any@5: {sum(stats["recall_any_5"])/len(stats["recall_any_5"]):.4f}')
            print(f'    Recall All@10: {sum(stats["recall_all_10"])/len(stats["recall_all_10"]):.4f}')
            print(f'    Recall Any@10: {sum(stats["recall_any_10"])/len(stats["recall_any_10"]):.4f}')
    
    print()
    print('有 UserFact:')
    stats_with_uf = analyze_retrieval_by_qtype(retrieval_with_uf, data)
    for qtype in sorted(stats_with_uf.keys()):
        stats = stats_with_uf[qtype]
        if stats['count'] > 0:
            print(f'  {qtype}:')
            print(f'    問題數: {stats["count"]}')
            print(f'    Recall All@5: {sum(stats["recall_all_5"])/len(stats["recall_all_5"]):.4f}')
            print(f'    Recall Any@5: {sum(stats["recall_any_5"])/len(stats["recall_any_5"]):.4f}')
            print(f'    Recall All@10: {sum(stats["recall_all_10"])/len(stats["recall_all_10"]):.4f}')
            print(f'    Recall Any@10: {sum(stats["recall_any_10"])/len(stats["recall_any_10"]):.4f}')
    
    print()
    print('='*80)
    print('2. 準確率分析（按問題類型）')
    print('='*80)
    print()
    
    for config_name, eval_file in eval_files:
        if not os.path.exists(eval_file):
            print(f'{config_name}: 文件不存在')
            continue
        
        print(f'載入評估結果: {config_name}...')
        eval_results = load_eval_results(eval_file)
        accuracy_stats = analyze_accuracy_by_qtype(eval_results, data)
        
        print(f'{config_name}:')
        overall_correct = 0
        overall_total = 0
        for qtype in sorted(accuracy_stats.keys()):
            stats = accuracy_stats[qtype]
            if stats['total'] > 0:
                acc = stats['correct'] / stats['total'] * 100
                overall_correct += stats['correct']
                overall_total += stats['total']
                print(f'  {qtype:<30} {acc:>6.1f}% ({stats["correct"]}/{stats["total"]})')
        
        if overall_total > 0:
            overall_acc = overall_correct / overall_total * 100
            print(f'  整體準確率: {overall_acc:.1f}% ({overall_correct}/{overall_total})')
        print()
    
    # 3. 檢索與準確率相關性
    print('='*80)
    print('3. 檢索表現與準確率相關性')
    print('='*80)
    print()
    
    for config_name, eval_file in eval_files:
        if not os.path.exists(eval_file):
            continue
        
        eval_results = load_eval_results(eval_file)
        
        # 使用對應的檢索結果
        if 'none' in config_name.lower() or 'baseline' in config_name.lower():
            retrieval_results = retrieval_no_uf
        else:
            retrieval_results = retrieval_with_uf
        
        correlations = analyze_retrieval_accuracy_correlation(retrieval_results, eval_results, data)
        
        # 按問題類型分析
        print(f'{config_name}:')
        by_qtype = defaultdict(lambda: {'with_recall': [], 'without_recall': []})
        for corr in correlations:
            if corr['recall_any_5'] > 0:
                by_qtype[corr['qtype']]['with_recall'].append(corr['is_correct'])
            else:
                by_qtype[corr['qtype']]['without_recall'].append(corr['is_correct'])
        
        for qtype in sorted(by_qtype.keys()):
            stats = by_qtype[qtype]
            with_recall = stats['with_recall']
            without_recall = stats['without_recall']
            
            if with_recall or without_recall:
                print(f'  {qtype}:')
                if with_recall:
                    acc_with = sum(with_recall) / len(with_recall) * 100
                    print(f'    有檢索到 (Recall Any@5 > 0): {acc_with:.1f}% ({sum(with_recall)}/{len(with_recall)})')
                if without_recall:
                    acc_without = sum(without_recall) / len(without_recall) * 100
                    print(f'    未檢索到 (Recall Any@5 = 0): {acc_without:.1f}% ({sum(without_recall)}/{len(without_recall)})')
        print()

if __name__ == '__main__':
    main()


