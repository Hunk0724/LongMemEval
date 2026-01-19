#!/usr/bin/env python3
"""
分析 RAG 設定在不同問題類型上的表現（靈活版本）
可以根據現有的評估結果檔案生成圖表，不需要所有檔案都存在

生成兩個圖表：
1. 正確率（按問題類型）
2. 平均 input tokens（按問題類型）

支援的設定：
- RAG baseline (CoT/CoN)
- RAG + UserFact (CoT/CoN)
- Oracle (CoT/CoN)
"""

import json
import sys
import os
from collections import defaultdict
import matplotlib.pyplot as plt
import numpy as np

# 添加項目根目錄到路徑
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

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
    """載入評估結果，如果檔案不存在或沒有 autoeval_label 則返回 None"""
    if not eval_file or eval_file.upper() in ['N/A', 'NA', '-', '']:
        return None
    
    if not os.path.exists(eval_file):
        print(f"Warning: 檔案不存在: {eval_file}", file=sys.stderr)
        return None
    
    results = defaultdict(lambda: {'correct': 0, 'total': 0, 'tokens': []})
    has_eval_label = False
    
    with open(eval_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                qid = entry['question_id']
                qtype = qtype_map.get(qid, 'unknown')
                
                # 檢查是否有 autoeval_label
                if 'autoeval_label' in entry:
                    has_eval_label = True
                    is_correct = entry.get('autoeval_label', {}).get('label', False)
                    if is_correct:
                        results[qtype]['correct'] += 1
                    results[qtype]['total'] += 1
                
                # Tokens
                prompt_tokens = entry.get('tokens', {}).get('prompt_token_count', 0)
                if prompt_tokens > 0:
                    results[qtype]['tokens'].append(prompt_tokens)
            except json.JSONDecodeError as e:
                print(f"Warning: Failed to parse line: {e}", file=sys.stderr)
                continue
    
    if not has_eval_label:
        print(f"Warning: 檔案沒有 autoeval_label，可能尚未評估: {eval_file}", file=sys.stderr)
        return None
    
    # 計算平均 tokens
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
    if len(sys.argv) < 2:
        print("用法: python3 analyze_rag_by_qtype.py <data_file> [eval_file1] [eval_file2] ...")
        print("")
        print("參數說明:")
        print("  data_file: 原始數據集檔案 (例如: data/longmemeval_s_cleaned.json)")
        print("  eval_file: 評估結果檔案 (.jsonl)，可以有多個")
        print("            使用 'N/A' 或 '-' 表示該檔案不存在")
        print("")
        print("範例:")
        print("  python3 analyze_rag_by_qtype.py data/longmemeval_s_cleaned.json \\")
        print("    generation_logs/rag_stella_none_session/.../con/...jsonl \\")
        print("    generation_logs/fullhistory/.../cot/...jsonl")
        print("")
        print("或者使用舊格式（6個檔案，可用 N/A 表示缺失）:")
        print("  python3 analyze_rag_by_qtype.py <data_file> <rag_baseline> <rag_userfact_cot> <rag_userfact_con> <oracle_cot> <oracle_con>")
        sys.exit(1)
    
    data_file = sys.argv[1]
    
    # 載入問題類型
    print("載入問題類型...")
    qtype_map = load_question_types(data_file)
    
    # 定義實驗配置（名稱、標籤、顏色、是否為 Oracle）
    experiments = []
    
    if len(sys.argv) == 7:
        # 舊格式：6個固定參數
        exp_configs = [
            ('rag_baseline', 'RAG Baseline', '#3498db', False),
            ('rag_userfact_cot', 'RAG+UF+CoT', '#2ecc71', False),
            ('rag_userfact_con', 'RAG+UF+CoN', '#e74c3c', False),
            ('oracle_cot', 'Oracle CoT', '#9b59b6', True),
            ('oracle_con', 'Oracle CoN', '#f39c12', True),
        ]
        
        for i, (key, label, color, is_oracle) in enumerate(exp_configs):
            eval_file = sys.argv[i + 2] if i + 2 < len(sys.argv) else None
            experiments.append({
                'key': key,
                'label': label,
                'color': color,
                'is_oracle': is_oracle,
                'file': eval_file
            })
    else:
        # 新格式：動態參數，自動推斷實驗類型
        for i, eval_file in enumerate(sys.argv[2:]):
            if eval_file.upper() in ['N/A', 'NA', '-', '']:
                continue
            
            # 從檔案路徑推斷實驗類型
            label = f"Experiment {i+1}"
            color = plt.cm.tab10(i % 10)
            is_oracle = 'fullhistory' in eval_file or 'oracle' in eval_file.lower()
            
            # 識別粒度（session 或 turn）
            granularity = ''
            if '/session/' in eval_file or '_session' in eval_file:
                granularity = ' (Session)'
            elif '/turn/' in eval_file or '_turn' in eval_file:
                granularity = ' (Turn)'
            
            # 識別閱讀方法（CoT 或 CoN）
            reading_method = ''
            if '/con/' in eval_file or '_con' in eval_file:
                reading_method = 'CoN'
            elif '/cot/' in eval_file or '_cot' in eval_file:
                reading_method = 'CoT'
            
            if 'rag' in eval_file.lower():
                if 'userfact' in eval_file.lower():
                    if reading_method:
                        label = f'RAG+UF+{reading_method}{granularity}'
                    else:
                        label = f'RAG+UF{granularity}'
                else:
                    if reading_method:
                        label = f'RAG Baseline ({reading_method}){granularity}'
                    else:
                        label = f'RAG Baseline{granularity}'
            elif is_oracle:
                if reading_method:
                    label = f'Oracle {reading_method}{granularity}'
                else:
                    label = f'Oracle{granularity}'
            
            experiments.append({
                'key': f'exp_{i}',
                'label': label,
                'color': color,
                'is_oracle': is_oracle,
                'file': eval_file
            })
    
    # 載入評估結果
    all_results = {}
    for exp in experiments:
        if exp['file']:
            print(f"載入 {exp['label']} 評估結果...")
            results = load_eval_results(exp['file'], qtype_map)
            if results:
                all_results[exp['key']] = {
                    'results': results,
                    'exp': exp
                }
            else:
                print(f"  跳過 {exp['label']}（檔案不存在或尚未評估）")
    
    if not all_results:
        print("錯誤: 沒有可用的評估結果檔案！")
        sys.exit(1)
    
    # 獲取所有問題類型
    all_qtypes = set()
    for exp_data in all_results.values():
        all_qtypes.update(exp_data['results'].keys())
    all_qtypes = sorted(all_qtypes)
    
    # 計算整體準確率
    exp_stats = {}
    for exp_key, exp_data in all_results.items():
        results = exp_data['results']
        total_all = sum(results[qtype]['total'] for qtype in results)
        correct_all = sum(results[qtype]['correct'] for qtype in results)
        acc_overall = (correct_all / total_all * 100) if total_all > 0 else 0
        exp_stats[exp_key] = {
            'total': total_all,
            'correct': correct_all,
            'acc': acc_overall
        }
    
    # 準備數據
    exp_data_list = []
    for exp_key, exp_data in all_results.items():
        acc_list = []
        tokens_list = []
        counts_list = []
        
        for qtype in all_qtypes:
            results = exp_data['results']
            # 使用 get 方法安全地獲取值，如果不存在則使用默認值
            qtype_data = results.get(qtype, {'total': 0, 'correct': 0, 'avg_tokens': 0})
            total = qtype_data.get('total', 0)
            correct = qtype_data.get('correct', 0)
            avg_tokens = qtype_data.get('avg_tokens', 0)
            acc_list.append((correct / total * 100) if total > 0 else 0)
            tokens_list.append(avg_tokens)
            counts_list.append(f"{correct}/{total}")
            # 記錄是否有數據
            if 'has_data' not in exp_data:
                exp_data['has_data'] = []
            exp_data['has_data'].append(total > 0)
        
        exp_data_list.append({
            'key': exp_key,
            'exp': exp_data['exp'],
            'acc': acc_list,
            'tokens': tokens_list,
            'counts': counts_list,
            'stats': exp_stats[exp_key],
            'has_data': exp_data.get('has_data', [True] * len(all_qtypes))
        })
    
    # 創建圖表
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(20, 8))
    
    x = np.arange(len(all_qtypes))
    n_exps = len(exp_data_list)
    width = 0.8 / n_exps if n_exps > 0 else 0.16
    offset = (n_exps - 1) * width / 2 if n_exps > 1 else 0
    
    # 圖1: 正確率
    bars_list = []
    for i, exp_data in enumerate(exp_data_list):
        exp = exp_data['exp']
        x_pos = x - offset + i * width
        label = f"{exp['label']} ({exp_data['stats']['acc']:.1f}%)"
        
        if exp['is_oracle']:
            bar = ax1.bar(x_pos, exp_data['acc'], width, label=label, 
                         color=exp['color'], alpha=0.8, 
                         edgecolor='black', linewidth=1.5, hatch='///')
        else:
            bar = ax1.bar(x_pos, exp_data['acc'], width, label=label, 
                         color=exp['color'], alpha=0.8)
        bars_list.append(bar)
        
        # 添加數字標籤（包括 N/A 標籤）
        for j, (b, height, has_data) in enumerate(zip(bar, exp_data['acc'], exp_data['has_data'])):
            if not has_data:
                # 沒有數據時顯示 N/A
                ax1.text(b.get_x() + b.get_width()/2., 2,
                        'N/A',
                        ha='center', va='bottom', fontsize=7,
                        style='italic', color='gray',
                        weight='bold' if exp['is_oracle'] else 'normal')
            elif height > 0:
                label_y = height + 1.5 if height > 10 else height + 2
                ax1.text(b.get_x() + b.get_width()/2., label_y,
                        f'{height:.1f}',
                        ha='center', va='bottom', fontsize=7,
                        weight='bold' if exp['is_oracle'] else 'normal')
    
    ax1.set_xlabel('Question Type', fontsize=13, fontweight='bold')
    ax1.set_ylabel('Accuracy (%)', fontsize=13, fontweight='bold')
    ax1.set_title('Accuracy by Question Type', fontsize=15, fontweight='bold', pad=40)
    ax1.set_xticks(x)
    ax1.set_xticklabels(all_qtypes, rotation=45, ha='right', fontsize=11)
    ax1.legend(fontsize=9, loc='upper left', ncol=2, framealpha=0.9)
    ax1.grid(axis='y', alpha=0.3, linestyle='--')
    ax1.set_ylim([0, 120])
    
    # 添加整體準確率信息
    overall_text = ' | '.join([f"{exp_data['exp']['label']} {exp_data['stats']['acc']:.1f}%" 
                               for exp_data in exp_data_list])
    ax1.text(0.5, 1.03, f'Overall: {overall_text}', transform=ax1.transAxes, 
            ha='center', va='bottom', fontsize=9, 
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.6))
    
    # 圖2: 平均 tokens
    bars_list2 = []
    for i, exp_data in enumerate(exp_data_list):
        exp = exp_data['exp']
        x_pos = x - offset + i * width
        
        if exp['is_oracle']:
            bar = ax2.bar(x_pos, exp_data['tokens'], width, label=exp['label'], 
                         color=exp['color'], alpha=0.8, 
                         edgecolor='black', linewidth=1.5, hatch='///')
        else:
            bar = ax2.bar(x_pos, exp_data['tokens'], width, label=exp['label'], 
                         color=exp['color'], alpha=0.8)
        bars_list2.append(bar)
        
        # 添加數字標籤（包括 N/A 標籤）
        max_token = max(max(tokens) for tokens in [exp_data['tokens'] for exp_data in exp_data_list] if tokens)
        for j, (b, height, has_data) in enumerate(zip(bar, exp_data['tokens'], exp_data['has_data'])):
            if not has_data:
                # 沒有數據時顯示 N/A
                ax2.text(b.get_x() + b.get_width()/2., max_token * 0.02,
                        'N/A',
                        ha='center', va='bottom', fontsize=7,
                        style='italic', color='gray',
                        weight='bold' if exp['is_oracle'] else 'normal')
            elif height > 0:
                ax2.text(b.get_x() + b.get_width()/2., height + max_token * 0.01,
                        f'{height:.0f}',
                        ha='center', va='bottom', fontsize=7,
                        weight='bold' if exp['is_oracle'] else 'normal')
    
    ax2.set_xlabel('Question Type', fontsize=13, fontweight='bold')
    ax2.set_ylabel('Average Input Tokens', fontsize=13, fontweight='bold')
    ax2.set_title('Average Input Tokens by Question Type', fontsize=15, fontweight='bold', pad=20)
    ax2.set_xticks(x)
    ax2.set_xticklabels(all_qtypes, rotation=45, ha='right', fontsize=11)
    ax2.legend(fontsize=9, loc='upper left', ncol=2, framealpha=0.9)
    ax2.grid(axis='y', alpha=0.3, linestyle='--')
    
    max_token = max(max(tokens) for tokens in [exp_data['tokens'] for exp_data in exp_data_list] if tokens)
    ax2.set_ylim([0, max_token * 1.15])
    
    plt.tight_layout()
    
    # 保存圖表
    output_file = 'analysis_RAG/rag_by_qtype_comparison.png'
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"\n圖表已保存: {output_file}")
    
    # 打印統計摘要
    print("\n" + "="*100)
    print("統計摘要")
    print("="*100)
    print(f"\n整體準確率:")
    for exp_data in exp_data_list:
        stats = exp_data['stats']
        print(f"  {exp_data['exp']['label']}: {stats['acc']:.1f}% ({stats['correct']}/{stats['total']})")
    
    print("\n" + "-"*100)
    header = f"{'Question Type':<25}"
    for exp_data in exp_data_list:
        header += f" {exp_data['exp']['label']:<20}"
    print(header)
    print("-"*100)
    
    for qtype_idx, qtype in enumerate(all_qtypes):
        row = f"{qtype:<25}"
        for exp_data in exp_data_list:
            results = all_results[exp_data['key']]['results']
            qtype_data = results.get(qtype, {'total': 0, 'correct': 0})
            total = qtype_data.get('total', 0)
            correct = qtype_data.get('correct', 0)
            has_data = exp_data['has_data'][qtype_idx]
            if not has_data:
                row += f" {'N/A':>6}"
            else:
                acc_val = (correct / total * 100) if total > 0 else 0
                row += f" {acc_val:>6.1f}%"
        print(row)

if __name__ == '__main__':
    main()
