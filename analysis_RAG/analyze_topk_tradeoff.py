#!/usr/bin/env python3
"""
分析不同 TopK 值下的 Accuracy vs Token Cost trade-off
繪製 Accuracy vs Input Tokens 圖表
支持指定配置（rag_baseline_con 或 rag_uf_con）
"""

import json
import sys
import os
import glob
from collections import defaultdict
import matplotlib.pyplot as plt
import numpy as np

def load_data(data_file):
    """載入數據文件"""
    with open(data_file, 'r', encoding='utf-8') as f:
        return json.load(f)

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

def load_generation_results(gen_file):
    """載入生成結果，提取 tokens"""
    results = {}
    with open(gen_file, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                try:
                    data = json.loads(line)
                    qid = data.get('question_id')
                    if qid:
                        # 提取 prompt tokens
                        tokens_info = data.get('tokens', {}) or data.get('usage', {})
                        prompt_tokens = tokens_info.get('prompt_tokens', 0) or tokens_info.get('prompt_token_count', 0)
                        results[qid] = {
                            'prompt_tokens': prompt_tokens,
                            'total_tokens': tokens_info.get('total_tokens', 0),
                        }
                except:
                    pass
    return results

def find_generation_files(base_dir, config_name, model_alias, reading_method, topk):
    """找到對應 TopK 的生成文件"""
    # 根據配置名稱確定目錄
    if config_name == 'rag_baseline_con':
        search_dir = f"{base_dir}/rag_stella_none/{model_alias}/{reading_method}"
    elif config_name == 'rag_uf_con':
        search_dir = f"{base_dir}/rag_stella_userfact_turn/{model_alias}/{reading_method}"
    else:
        # 嘗試所有可能的目錄
        search_dir = f"{base_dir}/*/{model_alias}/{reading_method}"
    
    pattern = f"{search_dir}/*top{topk}context*.jsonl"
    files = glob.glob(pattern)
    if files:
        # 返回最新的文件
        return max(files, key=os.path.getmtime)
    return None

def main():
    # 支持命令行參數指定配置
    config_name = sys.argv[1] if len(sys.argv) > 1 else 'rag_baseline_con'
    
    data_file = 'data/longmemeval_s_cleaned.json'
    base_gen_dir = 'generation_logs'
    model_alias = 'llama3.1-8b-128k'
    reading_method = 'con'
    eval_model = 'gpt-4o-mini'
    
    topks = [5, 10, 20, 30, 40, 50]
    
    # 配置名稱映射
    config_labels = {
        'rag_baseline_con': 'RAG Baseline + CoN',
        'rag_uf_con': 'RAG+UF+CoN',
    }
    config_label = config_labels.get(config_name, config_name)
    
    print('='*80)
    print(f'TopK 實驗分析：Accuracy vs Token Cost ({config_label})')
    print('='*80)
    print()
    
    # 載入數據
    data = load_data(data_file)
    qid_to_qtype = {entry['question_id']: entry['question_type'] for entry in data}
    
    # 收集每個 TopK 的結果
    results_by_topk = {}
    
    for topk in topks:
        print(f'處理 TopK = {topk}...')
        
        # 找到生成文件
        gen_file = find_generation_files(base_gen_dir, config_name, model_alias, reading_method, topk)
        if not gen_file:
            print(f'  警告: 未找到 TopK={topk} 的生成文件')
            continue
        
        # 找到評估文件
        eval_file = f"{gen_file}.eval-results-{eval_model}"
        if not os.path.exists(eval_file):
            print(f'  警告: 未找到 TopK={topk} 的評估文件: {eval_file}')
            continue
        
        # 載入結果
        gen_results = load_generation_results(gen_file)
        eval_results = load_eval_results(eval_file)
        
        # 計算統計
        total_questions = 0
        correct_questions = 0
        total_prompt_tokens = 0
        prompt_tokens_list = []
        
        for qid in eval_results.keys():
            if qid not in gen_results:
                continue
            
            total_questions += 1
            is_correct = eval_results[qid].get('is_correct', False) or \
                        eval_results[qid].get('autoeval_label', {}).get('label', False)
            if is_correct:
                correct_questions += 1
            
            prompt_tokens = gen_results[qid]['prompt_tokens']
            total_prompt_tokens += prompt_tokens
            prompt_tokens_list.append(prompt_tokens)
        
        if total_questions > 0:
            accuracy = correct_questions / total_questions * 100
            avg_prompt_tokens = total_prompt_tokens / total_questions
            
            results_by_topk[topk] = {
                'accuracy': accuracy,
                'avg_prompt_tokens': avg_prompt_tokens,
                'total_questions': total_questions,
                'correct_questions': correct_questions,
                'prompt_tokens_list': prompt_tokens_list,
            }
            
            print(f'  Accuracy: {accuracy:.1f}% ({correct_questions}/{total_questions})')
            print(f'  平均 Prompt Tokens: {avg_prompt_tokens:.0f}')
        print()
    
    # 繪製圖表
    if not results_by_topk:
        print('錯誤: 沒有找到任何結果')
        return
    
    print('='*80)
    print('繪製圖表...')
    print('='*80)
    print()
    
    topks_sorted = sorted(results_by_topk.keys())
    accuracies = [results_by_topk[k]['accuracy'] for k in topks_sorted]
    avg_tokens = [results_by_topk[k]['avg_prompt_tokens'] for k in topks_sorted]
    
    # 創建圖表
    fig, ax = plt.subplots(figsize=(10, 6))
    
    # 繪製線條和點
    ax.plot(avg_tokens, accuracies, 'o-', linewidth=2, markersize=8, color='#2ecc71')
    
    # 標註每個點
    for i, (topk, acc, tokens) in enumerate(zip(topks_sorted, accuracies, avg_tokens)):
        ax.annotate(f'TopK={topk}', 
                   (tokens, acc),
                   xytext=(5, 5), textcoords='offset points',
                   fontsize=9, alpha=0.7)
    
    ax.set_xlabel('Average Input Tokens', fontsize=12, fontweight='bold')
    ax.set_ylabel('Accuracy (%)', fontsize=12, fontweight='bold')
    ax.set_title(f'Accuracy vs Token Cost ({config_label})', fontsize=14, fontweight='bold', pad=20)
    ax.grid(True, alpha=0.3, linestyle='--')
    ax.set_ylim([0, 100])
    
    # 添加統計信息
    stats_text = f"Configuration: {config_label}\n"
    stats_text += f"Experiments: {len(topks_sorted)} TopK values\n"
    stats_text += f"Questions: {results_by_topk[topks_sorted[0]]['total_questions']}"
    ax.text(0.02, 0.98, stats_text, transform=ax.transAxes,
            fontsize=9, verticalalignment='top',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    plt.tight_layout()
    
    # 保存圖表
    output_file = f'analysis_RAG/accuracy_vs_tokens_topk_{config_name}.png'
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f'圖表已保存: {output_file}')
    
    # 打印統計摘要
    print()
    print('='*80)
    print('統計摘要')
    print('='*80)
    print(f"{'TopK':<8} {'Accuracy':<12} {'Avg Tokens':<15} {'Correct/Total':<15}")
    print('-'*80)
    
    for topk in topks_sorted:
        r = results_by_topk[topk]
        print(f"{topk:<8} {r['accuracy']:>6.1f}%     {r['avg_prompt_tokens']:>10.0f}      {r['correct_questions']:>4}/{r['total_questions']:<4}")
    
    print()
    print('='*80)
    print('Trade-off 分析')
    print('='*80)
    print()
    
    # 找出最佳 trade-off 點（accuracy/tokens 比率最高）
    best_ratio = 0
    best_topk = None
    for topk in topks_sorted:
        r = results_by_topk[topk]
        if r['avg_prompt_tokens'] > 0:
            ratio = r['accuracy'] / r['avg_prompt_tokens'] * 1000  # 每 1000 tokens 的準確率
            if ratio > best_ratio:
                best_ratio = ratio
                best_topk = topk
    
    if best_topk:
        r = results_by_topk[best_topk]
        print(f'最佳效率點 (Accuracy/Tokens 比率最高):')
        print(f'  TopK = {best_topk}')
        print(f'  Accuracy = {r["accuracy"]:.1f}%')
        print(f'  Avg Tokens = {r["avg_prompt_tokens"]:.0f}')
        print(f'  效率比率 = {best_ratio:.2f} (每 1000 tokens 的準確率)')
        print()
    
    # 找出準確率最高的點
    best_acc = max(accuracies)
    best_acc_topk = topks_sorted[accuracies.index(best_acc)]
    print(f'最高準確率:')
    print(f'  TopK = {best_acc_topk}')
    print(f'  Accuracy = {best_acc:.1f}%')
    print(f'  Avg Tokens = {results_by_topk[best_acc_topk]["avg_prompt_tokens"]:.0f}')
    print()
    
    # 找出 tokens 最少的點（準確率不低於最高準確率的 95%）
    threshold = best_acc * 0.95
    min_tokens = float('inf')
    min_tokens_topk = None
    for topk in topks_sorted:
        r = results_by_topk[topk]
        if r['accuracy'] >= threshold and r['avg_prompt_tokens'] < min_tokens:
            min_tokens = r['avg_prompt_tokens']
            min_tokens_topk = topk
    
    if min_tokens_topk:
        r = results_by_topk[min_tokens_topk]
        print(f'最省 tokens (準確率 ≥ {threshold:.1f}%):')
        print(f'  TopK = {min_tokens_topk}')
        print(f'  Accuracy = {r["accuracy"]:.1f}%')
        print(f'  Avg Tokens = {r["avg_prompt_tokens"]:.0f}')
        print(f'  節省 tokens: {results_by_topk[best_acc_topk]["avg_prompt_tokens"] - r["avg_prompt_tokens"]:.0f}')

if __name__ == '__main__':
    main()
