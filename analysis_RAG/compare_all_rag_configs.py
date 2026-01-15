#!/usr/bin/env python3
"""
Enhanced visualization for RAG configuration comparison
Improvements:
- Better color scheme with distinct colors
- Improved legend placement and formatting
- Clearer axis labels and titles
- Better spacing and layout
- Enhanced readability with optimized fonts
"""

import json
import sys
import os
from collections import defaultdict
import matplotlib.pyplot as plt
import numpy as np

# Set style
plt.style.use('seaborn-v0_8-darkgrid')
plt.rcParams['font.size'] = 10
plt.rcParams['axes.labelsize'] = 12
plt.rcParams['axes.titlesize'] = 14
plt.rcParams['legend.fontsize'] = 9
plt.rcParams['figure.titlesize'] = 16

def load_question_types(data_file):
    """從原始數據集載入問題類型"""
    qtype_map = {}
    with open(data_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
        for entry in data:
            qid = entry['question_id']
            qtype = entry.get('question_type', 'unknown')
            qtype_map[qid] = qtype
    return qtype_map

def load_eval_results(eval_file, qtype_map):
    """載入評估結果"""
    results = defaultdict(lambda: {'correct': 0, 'total': 0, 'tokens': []})
    
    if not os.path.exists(eval_file):
        print(f"警告: 文件不存在: {eval_file}", file=sys.stderr)
        return results
    
    with open(eval_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                qid = entry['question_id']
                qtype = qtype_map.get(qid, 'unknown')
                
                is_correct = entry.get('autoeval_label', {}).get('label', False)
                if is_correct:
                    results[qtype]['correct'] += 1
                results[qtype]['total'] += 1
                
                prompt_tokens = entry.get('tokens', {}).get('prompt_token_count', 0)
                if prompt_tokens > 0:
                    results[qtype]['tokens'].append(prompt_tokens)
            except json.JSONDecodeError as e:
                print(f"Warning: Failed to parse line: {e}", file=sys.stderr)
                continue
    
    for qtype in results:
        tokens_list = results[qtype]['tokens']
        if tokens_list:
            results[qtype]['avg_tokens'] = np.mean(tokens_list)
            results[qtype]['median_tokens'] = np.median(tokens_list)
        else:
            results[qtype]['avg_tokens'] = 0
            results[qtype]['median_tokens'] = 0
    
    return results

def main():
    if len(sys.argv) < 9:
        print("用法: python3 compare_all_rag_configs.py <data_file> <rag_baseline_eval> <rag_uf_cot_turn_eval> <rag_uf_con_turn_eval> <rag_uf_cot_session_eval> <rag_uf_con_session_eval> <oracle_cot_eval> <oracle_con_eval>")
        sys.exit(1)
    
    data_file = sys.argv[1]
    rag_baseline_eval = sys.argv[2]
    rag_uf_cot_turn_eval = sys.argv[3]
    rag_uf_con_turn_eval = sys.argv[4]
    rag_uf_cot_session_eval = sys.argv[5]
    rag_uf_con_session_eval = sys.argv[6]
    oracle_cot_eval = sys.argv[7]
    oracle_con_eval = sys.argv[8]
    
    # 載入問題類型
    print("載入問題類型...")
    qtype_map = load_question_types(data_file)
    
    # 載入評估結果
    print("載入評估結果...")
    rag_baseline_results = load_eval_results(rag_baseline_eval, qtype_map)
    rag_uf_cot_turn_results = load_eval_results(rag_uf_cot_turn_eval, qtype_map)
    rag_uf_con_turn_results = load_eval_results(rag_uf_con_turn_eval, qtype_map)
    rag_uf_cot_session_results = load_eval_results(rag_uf_cot_session_eval, qtype_map)
    rag_uf_con_session_results = load_eval_results(rag_uf_con_session_eval, qtype_map)
    oracle_cot_results = load_eval_results(oracle_cot_eval, qtype_map)
    oracle_con_results = load_eval_results(oracle_con_eval, qtype_map)
    
    # 獲取所有問題類型
    all_qtypes = sorted(set(
        list(rag_baseline_results.keys()) + 
        list(rag_uf_cot_turn_results.keys()) + 
        list(rag_uf_con_turn_results.keys()) +
        list(rag_uf_cot_session_results.keys()) +
        list(rag_uf_con_session_results.keys()) +
        list(oracle_cot_results.keys()) +
        list(oracle_con_results.keys())
    ))
    
    # 計算整體準確率
    def calc_overall_acc(results):
        total = sum(results[qtype]['total'] for qtype in results)
        correct = sum(results[qtype]['correct'] for qtype in results)
        return (correct / total * 100) if total > 0 else 0, correct, total
    
    cot_turn_acc, cot_turn_correct, cot_turn_total = calc_overall_acc(rag_uf_cot_turn_results)
    con_turn_acc, con_turn_correct, con_turn_total = calc_overall_acc(rag_uf_con_turn_results)
    oracle_cot_acc, oracle_cot_correct, oracle_cot_total = calc_overall_acc(oracle_cot_results)
    
    # 準備數據
    configs = {
        'cot_turn': {'acc': [], 'tokens': [], 'results': rag_uf_cot_turn_results},
        'con_turn': {'acc': [], 'tokens': [], 'results': rag_uf_con_turn_results},
        'oracle_cot': {'acc': [], 'tokens': [], 'results': oracle_cot_results}
    }
    
    for qtype in all_qtypes:
        for config_key in configs:
            results = configs[config_key]['results']
            total = results[qtype]['total']
            correct = results[qtype]['correct']
            configs[config_key]['acc'].append((correct / total * 100) if total > 0 else 0)
            configs[config_key]['tokens'].append(results[qtype].get('avg_tokens', 0))
    
    # 創建圖表 - 使用更大的畫布和更好的子圖比例
    fig = plt.figure(figsize=(26, 10))
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 10], width_ratios=[1, 1], 
                          hspace=0.35, wspace=0.25, top=0.92, bottom=0.08, left=0.06, right=0.98)
    
    # 整體標題和統計信息
    fig.suptitle('RAG Configuration Performance Comparison', 
                 fontsize=18, fontweight='bold', y=0.98)
    
    # 創建子圖
    ax_stats = fig.add_subplot(gs[0, :])
    ax1 = fig.add_subplot(gs[1, 0])
    ax2 = fig.add_subplot(gs[1, 1])
    
    # 隱藏統計信息軸
    ax_stats.axis('off')
    
    # 添加整體統計信息
    stats_text = (
        f'Overall Accuracy: '
        f'Baseline {baseline_acc:.1f}% | '
        f'CoT-Turn {cot_turn_acc:.1f}% | '
        f'CoN-Turn {con_turn_acc:.1f}% | '
        f'CoT-Session {cot_session_acc:.1f}% | '
        f'CoN-Session {con_session_acc:.1f}% | '
        f'Oracle-CoT {oracle_cot_acc:.1f}% | '
        f'Oracle-CoN {oracle_con_acc:.1f}%'
    )
    ax_stats.text(0.5, 0.3, stats_text, transform=ax_stats.transAxes,
                 ha='center', va='center', fontsize=11,
                 bbox=dict(boxstyle='round,pad=0.8', facecolor='#f0f0f0', 
                          edgecolor='#666666', linewidth=1.5, alpha=0.9))
    
    x = np.arange(len(all_qtypes))
    width = 0.115
    
    # 改進的配色方案
    colors = {
        'baseline': '#7f8c8d',      # 灰色
        'cot_turn': '#27ae60',       # 綠色
        'con_turn': '#e67e22',       # 橙色
        'cot_session': '#16a085',    # 青綠色
        'con_session': '#d35400',    # 深橙色
        'oracle_cot': '#8e44ad',     # 紫色
        'oracle_con': '#c0392b'      # 深紅色
    }
    
    # 圖1: 正確率
    bar_positions = {
        'baseline': x - 3*width,
        'cot_turn': x - 2*width,
        'con_turn': x - width,
        'cot_session': x,
        'con_session': x + width,
        'oracle_cot': x + 2*width,
        'oracle_con': x + 3*width
    }
    
    bars = {}
    bars['baseline'] = ax1.bar(bar_positions['baseline'], configs['baseline']['acc'], 
                               width, label=f'Baseline ({baseline_acc:.1f}%)', 
                               color=colors['baseline'], alpha=0.85, edgecolor='black', linewidth=0.5)
    
    bars['cot_turn'] = ax1.bar(bar_positions['cot_turn'], configs['cot_turn']['acc'], 
                               width, label=f'UF+CoT-Turn ({cot_turn_acc:.1f}%)', 
                               color=colors['cot_turn'], alpha=0.85, edgecolor='black', linewidth=0.5)
    
    bars['con_turn'] = ax1.bar(bar_positions['con_turn'], configs['con_turn']['acc'], 
                               width, label=f'UF+CoN-Turn ({con_turn_acc:.1f}%)', 
                               color=colors['con_turn'], alpha=0.85, edgecolor='black', linewidth=0.5)
    
    bars['cot_session'] = ax1.bar(bar_positions['cot_session'], configs['cot_session']['acc'], 
                                  width, label=f'UF+CoT-Session ({cot_session_acc:.1f}%)', 
                                  color=colors['cot_session'], alpha=0.75, hatch='///', 
                                  edgecolor='black', linewidth=0.8)
    
    bars['con_session'] = ax1.bar(bar_positions['con_session'], configs['con_session']['acc'], 
                                  width, label=f'UF+CoN-Session ({con_session_acc:.1f}%)', 
                                  color=colors['con_session'], alpha=0.75, hatch='///', 
                                  edgecolor='black', linewidth=0.8)
    
    bars['oracle_cot'] = ax1.bar(bar_positions['oracle_cot'], configs['oracle_cot']['acc'], 
                                 width, label=f'Oracle-CoT ({oracle_cot_acc:.1f}%)', 
                                 color=colors['oracle_cot'], alpha=0.85, hatch='...', 
                                 edgecolor='black', linewidth=1.2)
    
    bars['oracle_con'] = ax1.bar(bar_positions['oracle_con'], configs['oracle_con']['acc'], 
                                 width, label=f'Oracle-CoN ({oracle_con_acc:.1f}%)', 
                                 color=colors['oracle_con'], alpha=0.85, hatch='...', 
                                 edgecolor='black', linewidth=1.2)
    
    ax1.set_xlabel('Question Type', fontsize=13, fontweight='bold', labelpad=10)
    ax1.set_ylabel('Accuracy (%)', fontsize=13, fontweight='bold', labelpad=10)
    ax1.set_title('Accuracy by Question Type', fontsize=15, fontweight='bold', pad=15)
    ax1.set_xticks(x)
    
    # 改進的 x 軸標籤
    x_labels = [qtype.replace('-', '\n').replace('_', ' ').title() for qtype in all_qtypes]
    ax1.set_xticklabels(x_labels, fontsize=10, ha='center')
    
    ax1.legend(fontsize=9, loc='upper left', ncol=2, framealpha=0.95, 
              edgecolor='black', fancybox=True, shadow=True)
    ax1.grid(axis='y', alpha=0.3, linestyle='--', linewidth=0.8)
    ax1.set_ylim([0, 110])
    ax1.set_axisbelow(True)
    
    # 添加數值標籤（選擇性）
    for config_key in bars:
        for i, bar in enumerate(bars[config_key]):
            height = bar.get_height()
            if height > 15:  # 只標註大於15%的值
                ax1.text(bar.get_x() + bar.get_width()/2., height + 1.5,
                        f'{height:.0f}',
                        ha='center', va='bottom', fontsize=7, fontweight='bold')
    
    # 圖2: 平均 tokens
    bars2 = {}
    bars2['baseline'] = ax2.bar(bar_positions['baseline'], configs['baseline']['tokens'], 
                                width, label='Baseline', 
                                color=colors['baseline'], alpha=0.85, edgecolor='black', linewidth=0.5)
    
    bars2['cot_turn'] = ax2.bar(bar_positions['cot_turn'], configs['cot_turn']['tokens'], 
                                width, label='UF+CoT-Turn', 
                                color=colors['cot_turn'], alpha=0.85, edgecolor='black', linewidth=0.5)
    
    bars2['con_turn'] = ax2.bar(bar_positions['con_turn'], configs['con_turn']['tokens'], 
                                width, label='UF+CoN-Turn', 
                                color=colors['con_turn'], alpha=0.85, edgecolor='black', linewidth=0.5)
    
    bars2['cot_session'] = ax2.bar(bar_positions['cot_session'], configs['cot_session']['tokens'], 
                                   width, label='UF+CoT-Session', 
                                   color=colors['cot_session'], alpha=0.75, hatch='///', 
                                   edgecolor='black', linewidth=0.8)
    
    bars2['con_session'] = ax2.bar(bar_positions['con_session'], configs['con_session']['tokens'], 
                                   width, label='UF+CoN-Session', 
                                   color=colors['con_session'], alpha=0.75, hatch='///', 
                                   edgecolor='black', linewidth=0.8)
    
    bars2['oracle_cot'] = ax2.bar(bar_positions['oracle_cot'], configs['oracle_cot']['tokens'], 
                                  width, label='Oracle-CoT', 
                                  color=colors['oracle_cot'], alpha=0.85, hatch='...', 
                                  edgecolor='black', linewidth=1.2)
    
    bars2['oracle_con'] = ax2.bar(bar_positions['oracle_con'], configs['oracle_con']['tokens'], 
                                  width, label='Oracle-CoN', 
                                  color=colors['oracle_con'], alpha=0.85, hatch='...', 
                                  edgecolor='black', linewidth=1.2)
    
    ax2.set_xlabel('Question Type', fontsize=13, fontweight='bold', labelpad=10)
    ax2.set_ylabel('Average Input Tokens', fontsize=13, fontweight='bold', labelpad=10)
    ax2.set_title('Average Input Tokens by Question Type', fontsize=15, fontweight='bold', pad=15)
    ax2.set_xticks(x)
    ax2.set_xticklabels(x_labels, fontsize=10, ha='center')
    ax2.legend(fontsize=9, loc='upper left', ncol=2, framealpha=0.95,
              edgecolor='black', fancybox=True, shadow=True)
    ax2.grid(axis='y', alpha=0.3, linestyle='--', linewidth=0.8)
    ax2.set_axisbelow(True)
    
    # 設置 y 軸範圍
    all_token_lists = [configs[k]['tokens'] for k in configs]
    max_token = max(max(tokens) if tokens else [0] for tokens in all_token_lists)
    ax2.set_ylim([0, max_token * 1.12])
    
    # 添加數值標籤（選擇性）
    for config_key in bars2:
        for i, bar in enumerate(bars2[config_key]):
            height = bar.get_height()
            if height > max_token * 0.15:  # 只標註較高的值
                ax2.text(bar.get_x() + bar.get_width()/2., height + max_token * 0.015,
                        f'{height:.0f}',
                        ha='center', va='bottom', fontsize=7, fontweight='bold')
    
    # 保存圖表
    output_file = 'analysis_RAG/all_rag_configs_comparison_enhanced.png'
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    plt.savefig(output_file, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"\n✅ Enhanced chart saved: {output_file}")
    
    # 打印統計摘要
    print("\n" + "="*120)
    print("統計摘要 (Statistics Summary)")
    print("="*120)
    print(f"\n整體準確率 (Overall Accuracy):")
    print(f"  Baseline:            {baseline_acc:>6.1f}% ({baseline_correct}/{baseline_total})")
    print(f"  UF+CoT-Turn:         {cot_turn_acc:>6.1f}% ({cot_turn_correct}/{cot_turn_total})  [{cot_turn_acc - baseline_acc:+.1f}% vs Baseline]")
    print(f"  UF+CoN-Turn:         {con_turn_acc:>6.1f}% ({con_turn_correct}/{con_turn_total})  [{con_turn_acc - baseline_acc:+.1f}% vs Baseline]")
    print(f"  UF+CoT-Session:      {cot_session_acc:>6.1f}% ({cot_session_correct}/{cot_session_total})  [{cot_session_acc - baseline_acc:+.1f}% vs Baseline]")
    print(f"  UF+CoN-Session:      {con_session_acc:>6.1f}% ({con_session_correct}/{con_session_total})  [{con_session_acc - baseline_acc:+.1f}% vs Baseline]")
    print(f"  Oracle-CoT:          {oracle_cot_acc:>6.1f}% ({oracle_cot_correct}/{oracle_cot_total})")
    print(f"  Oracle-CoN:          {oracle_con_acc:>6.1f}% ({oracle_con_correct}/{oracle_con_total})")
    
    print("\n" + "-"*140)
    print(f"{'Question Type':<30} {'Baseline':<11} {'UF+CoT-T':<11} {'UF+CoN-T':<11} {'UF+CoT-S':<11} {'UF+CoN-S':<11} {'Oracle-CoT':<11} {'Oracle-CoN':<11}")
    print("-"*140)
    
    for qtype in all_qtypes:
        def get_acc(results, qtype):
            total = results[qtype]['total']
            correct = results[qtype]['correct']
            return (correct / total * 100) if total > 0 else 0
        
        baseline_val = get_acc(rag_baseline_results, qtype)
        cot_turn_val = get_acc(rag_uf_cot_turn_results, qtype)
        con_turn_val = get_acc(rag_uf_con_turn_results, qtype)
        cot_session_val = get_acc(rag_uf_cot_session_results, qtype)
        con_session_val = get_acc(rag_uf_con_session_results, qtype)
        oracle_cot_val = get_acc(oracle_cot_results, qtype)
        oracle_con_val = get_acc(oracle_con_results, qtype)
        
        print(f"{qtype:<30} {baseline_val:>6.1f}%    {cot_turn_val:>6.1f}%    {con_turn_val:>6.1f}%    {cot_session_val:>6.1f}%    {con_session_val:>6.1f}%    {oracle_cot_val:>6.1f}%    {oracle_con_val:>6.1f}%")
    
    print("="*140 + "\n")

if __name__ == '__main__':
    main()