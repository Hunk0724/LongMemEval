#!/usr/bin/env python3
"""
比較兩種配置在不同 TopK 下的表現
- RAG Baseline + CoN
- RAG+UF+CoN
"""

import json
import sys
import os
import glob
import matplotlib.pyplot as plt
import numpy as np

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
    if config_name == 'rag_baseline_con':
        search_dir = f"{base_dir}/rag_stella_none/{model_alias}/{reading_method}"
    elif config_name == 'rag_uf_con':
        search_dir = f"{base_dir}/rag_stella_userfact_turn/{model_alias}/{reading_method}"
    else:
        search_dir = f"{base_dir}/*/{model_alias}/{reading_method}"
    
    pattern = f"{search_dir}/*top{topk}context*.jsonl"
    files = glob.glob(pattern)
    if files:
        return max(files, key=os.path.getmtime)
    return None

def analyze_config(config_name, topks, base_gen_dir, model_alias, reading_method, eval_model):
    """分析單個配置"""
    results_by_topk = {}
    
    for topk in topks:
        gen_file = find_generation_files(base_gen_dir, config_name, model_alias, reading_method, topk)
        if not gen_file:
            continue
        
        eval_file = f"{gen_file}.eval-results-{eval_model}"
        if not os.path.exists(eval_file):
            continue
        
        gen_results = load_generation_results(gen_file)
        eval_results = load_eval_results(eval_file)
        
        total_questions = 0
        correct_questions = 0
        total_prompt_tokens = 0
        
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
        
        if total_questions > 0:
            accuracy = correct_questions / total_questions * 100
            avg_prompt_tokens = total_prompt_tokens / total_questions
            
            results_by_topk[topk] = {
                'accuracy': accuracy,
                'avg_prompt_tokens': avg_prompt_tokens,
                'total_questions': total_questions,
                'correct_questions': correct_questions,
            }
    
    return results_by_topk

def main():
    base_gen_dir = 'generation_logs'
    model_alias = 'llama3.1-8b-128k'
    reading_method = 'con'
    eval_model = 'gpt-4o-mini'
    topks = [5, 10, 20, 30, 40, 50]
    
    print('='*80)
    print('TopK 配置比較：RAG Baseline + CoN vs RAG+UF+CoN')
    print('='*80)
    print()
    
    # 分析兩種配置
    print('分析 RAG Baseline + CoN...')
    baseline_results = analyze_config('rag_baseline_con', topks, base_gen_dir, model_alias, reading_method, eval_model)
    print(f'  找到 {len(baseline_results)} 個 TopK 結果')
    print()
    
    print('分析 RAG+UF+CoN...')
    uf_results = analyze_config('rag_uf_con', topks, base_gen_dir, model_alias, reading_method, eval_model)
    print(f'  找到 {len(uf_results)} 個 TopK 結果')
    print()
    
    # 找出共同的 TopK 值
    common_topks = sorted(set(baseline_results.keys()) & set(uf_results.keys()))
    
    if not common_topks:
        print('錯誤: 沒有找到共同的 TopK 結果')
        return
    
    # 繪製比較圖表
    print('='*80)
    print('繪製比較圖表...')
    print('='*80)
    print()
    
    baseline_acc = [baseline_results[k]['accuracy'] for k in common_topks]
    baseline_tokens = [baseline_results[k]['avg_prompt_tokens'] for k in common_topks]
    uf_acc = [uf_results[k]['accuracy'] for k in common_topks]
    uf_tokens = [uf_results[k]['avg_prompt_tokens'] for k in common_topks]
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
    
    # 圖1: Accuracy vs Tokens
    ax1.plot(baseline_tokens, baseline_acc, 'o-', linewidth=2, markersize=8, 
             label='RAG Baseline + CoN', color='#3498db')
    ax1.plot(uf_tokens, uf_acc, 's-', linewidth=2, markersize=8, 
             label='RAG+UF+CoN', color='#e74c3c')
    
    # 標註 TopK 值
    for topk, tokens, acc in zip(common_topks, baseline_tokens, baseline_acc):
        ax1.annotate(f'{topk}', (tokens, acc), xytext=(5, 5), 
                    textcoords='offset points', fontsize=8, alpha=0.7)
    
    ax1.set_xlabel('Average Input Tokens', fontsize=12, fontweight='bold')
    ax1.set_ylabel('Accuracy (%)', fontsize=12, fontweight='bold')
    ax1.set_title('Accuracy vs Token Cost', fontsize=14, fontweight='bold', pad=20)
    ax1.legend(fontsize=10)
    ax1.grid(True, alpha=0.3, linestyle='--')
    ax1.set_ylim([0, 100])
    
    # 圖2: TopK vs Accuracy
    ax2.plot(common_topks, baseline_acc, 'o-', linewidth=2, markersize=8, 
             label='RAG Baseline + CoN', color='#3498db')
    ax2.plot(common_topks, uf_acc, 's-', linewidth=2, markersize=8, 
             label='RAG+UF+CoN', color='#e74c3c')
    
    ax2.set_xlabel('TopK', fontsize=12, fontweight='bold')
    ax2.set_ylabel('Accuracy (%)', fontsize=12, fontweight='bold')
    ax2.set_title('Accuracy vs TopK', fontsize=14, fontweight='bold', pad=20)
    ax2.legend(fontsize=10)
    ax2.grid(True, alpha=0.3, linestyle='--')
    ax2.set_ylim([0, 100])
    ax2.set_xticks(common_topks)
    
    plt.tight_layout()
    
    output_file = 'analysis_RAG/topk_configs_comparison.png'
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f'圖表已保存: {output_file}')
    
    # 打印比較表格
    print()
    print('='*80)
    print('比較表格 (TopK=50)')
    print('='*80)
    print()
    
    if 50 in common_topks:
        baseline_50 = baseline_results[50]
        uf_50 = uf_results[50]
        
        print(f"{'配置':<25} {'Accuracy':<12} {'Avg Tokens':<15} {'Correct/Total':<15}")
        print('-'*80)
        print(f"{'RAG Baseline + CoN':<25} {baseline_50['accuracy']:>6.1f}%     {baseline_50['avg_prompt_tokens']:>10.0f}      {baseline_50['correct_questions']:>4}/{baseline_50['total_questions']:<4}")
        print(f"{'RAG+UF+CoN':<25} {uf_50['accuracy']:>6.1f}%     {uf_50['avg_prompt_tokens']:>10.0f}      {uf_50['correct_questions']:>4}/{uf_50['total_questions']:<4}")
        print()
        
        acc_diff = uf_50['accuracy'] - baseline_50['accuracy']
        token_diff = uf_50['avg_prompt_tokens'] - baseline_50['avg_prompt_tokens']
        
        print(f'差異:')
        print(f'  Accuracy: {acc_diff:+.1f}%')
        print(f'  Avg Tokens: {token_diff:+.0f}')
        print()
    
    # 所有 TopK 的比較
    print('='*80)
    print('所有 TopK 的比較')
    print('='*80)
    print()
    print(f"{'TopK':<8} {'Baseline Acc':<15} {'UF Acc':<15} {'Acc Diff':<12} {'Baseline Tokens':<18} {'UF Tokens':<15} {'Token Diff':<12}")
    print('-'*100)
    
    for topk in common_topks:
        b = baseline_results[topk]
        u = uf_results[topk]
        acc_diff = u['accuracy'] - b['accuracy']
        token_diff = u['avg_prompt_tokens'] - b['avg_prompt_tokens']
        
        print(f"{topk:<8} {b['accuracy']:>6.1f}%        {u['accuracy']:>6.1f}%        {acc_diff:>+6.1f}%      {b['avg_prompt_tokens']:>10.0f}            {u['avg_prompt_tokens']:>10.0f}      {token_diff:>+8.0f}")

if __name__ == '__main__':
    main()


