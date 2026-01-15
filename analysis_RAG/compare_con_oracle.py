#!/usr/bin/env python3
"""
比較 RAG+UF+CoN (Turn/Session) 與 Oracle (CoT/CoN) 在不同問題類型上的表現
生成兩個圖表：
1. 正確率（按問題類型）
2. 平均 input tokens（按問題類型）

四種設定：
1. RAG + UserFact + CoN (turn)
2. RAG + UserFact + CoN (session)
3. Oracle CoT
4. Oracle CoN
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
                
                # 正確率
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
    if len(sys.argv) < 5:
        print("用法: python3 compare_con_oracle.py <data_file> <rag_userfact_con_turn_eval_file> <rag_userfact_con_session_eval_file> <oracle_cot_eval_file> <oracle_con_eval_file>")
        print("\n範例:")
        print("  python3 compare_con_oracle.py \\")
        print("    data/longmemeval_s_cleaned.json \\")
        print("    generation_logs/rag_stella_userfact_turn/llama3.1-8b-128k/con/...eval-results-gpt-4o-mini \\")
        print("    generation_logs/rag_stella_userfact_session/llama3.1-8b-128k/con/...eval-results-gpt-4o-mini \\")
        print("    generation_logs/fullhistory_stella_userfact/llama3.1-8b-128k/cot/...eval-results-gpt-4o-mini \\")
        print("    generation_logs/fullhistory_stella_userfact/llama3.1-8b-128k/con/...eval-results-gpt-4o-mini")
        sys.exit(1)
    
    data_file = sys.argv[1]
    rag_userfact_con_turn_eval_file = sys.argv[2]  # RAG + UserFact (CoN, turn)
    rag_userfact_con_session_eval_file = sys.argv[3]  # RAG + UserFact (CoN, session)
    oracle_cot_eval_file = sys.argv[4]  # Oracle (CoT)
    oracle_con_eval_file = sys.argv[5]  # Oracle (CoN)
    
    # 載入問題類型
    print("載入問題類型...")
    qtype_map = load_question_types(data_file)
    
    # 載入評估結果
    print("載入 RAG + UserFact (CoN, turn) 評估結果...")
    rag_userfact_con_turn_results = load_eval_results(rag_userfact_con_turn_eval_file, qtype_map)
    
    print("載入 RAG + UserFact (CoN, session) 評估結果...")
    rag_userfact_con_session_results = load_eval_results(rag_userfact_con_session_eval_file, qtype_map)
    
    print("載入 Oracle (CoT) 評估結果...")
    oracle_cot_results = load_eval_results(oracle_cot_eval_file, qtype_map)
    
    print("載入 Oracle (CoN) 評估結果...")
    oracle_con_results = load_eval_results(oracle_con_eval_file, qtype_map)
    
    # 獲取所有問題類型（按字母順序排序）
    all_qtypes = sorted(set(
        list(rag_userfact_con_turn_results.keys()) + 
        list(rag_userfact_con_session_results.keys()) +
        list(oracle_cot_results.keys()) +
        list(oracle_con_results.keys())
    ))
    
    # 計算整體準確率
    rag_userfact_con_turn_total_all = sum(rag_userfact_con_turn_results[qtype]['total'] for qtype in rag_userfact_con_turn_results)
    rag_userfact_con_turn_correct_all = sum(rag_userfact_con_turn_results[qtype]['correct'] for qtype in rag_userfact_con_turn_results)
    rag_userfact_con_turn_acc_overall = (rag_userfact_con_turn_correct_all / rag_userfact_con_turn_total_all * 100) if rag_userfact_con_turn_total_all > 0 else 0
    
    rag_userfact_con_session_total_all = sum(rag_userfact_con_session_results[qtype]['total'] for qtype in rag_userfact_con_session_results)
    rag_userfact_con_session_correct_all = sum(rag_userfact_con_session_results[qtype]['correct'] for qtype in rag_userfact_con_session_results)
    rag_userfact_con_session_acc_overall = (rag_userfact_con_session_correct_all / rag_userfact_con_session_total_all * 100) if rag_userfact_con_session_total_all > 0 else 0
    
    oracle_cot_total_all = sum(oracle_cot_results[qtype]['total'] for qtype in oracle_cot_results)
    oracle_cot_correct_all = sum(oracle_cot_results[qtype]['correct'] for qtype in oracle_cot_results)
    oracle_cot_acc_overall = (oracle_cot_correct_all / oracle_cot_total_all * 100) if oracle_cot_total_all > 0 else 0
    
    oracle_con_total_all = sum(oracle_con_results[qtype]['total'] for qtype in oracle_con_results)
    oracle_con_correct_all = sum(oracle_con_results[qtype]['correct'] for qtype in oracle_con_results)
    oracle_con_acc_overall = (oracle_con_correct_all / oracle_con_total_all * 100) if oracle_con_total_all > 0 else 0
    
    # 準備數據
    rag_userfact_con_turn_acc = []
    rag_userfact_con_turn_tokens = []
    
    rag_userfact_con_session_acc = []
    rag_userfact_con_session_tokens = []
    
    oracle_cot_acc = []
    oracle_cot_tokens = []
    
    oracle_con_acc = []
    oracle_con_tokens = []
    
    for qtype in all_qtypes:
        # RAG + UserFact (CoN, turn)
        con_turn_total = rag_userfact_con_turn_results[qtype]['total']
        con_turn_correct = rag_userfact_con_turn_results[qtype]['correct']
        rag_userfact_con_turn_acc.append((con_turn_correct / con_turn_total * 100) if con_turn_total > 0 else 0)
        rag_userfact_con_turn_tokens.append(rag_userfact_con_turn_results[qtype]['avg_tokens'])
        
        # RAG + UserFact (CoN, session)
        con_session_total = rag_userfact_con_session_results[qtype]['total']
        con_session_correct = rag_userfact_con_session_results[qtype]['correct']
        rag_userfact_con_session_acc.append((con_session_correct / con_session_total * 100) if con_session_total > 0 else 0)
        rag_userfact_con_session_tokens.append(rag_userfact_con_session_results[qtype]['avg_tokens'])
        
        # Oracle (CoT)
        oracle_cot_total = oracle_cot_results[qtype]['total']
        oracle_cot_correct = oracle_cot_results[qtype]['correct']
        oracle_cot_acc.append((oracle_cot_correct / oracle_cot_total * 100) if oracle_cot_total > 0 else 0)
        oracle_cot_tokens.append(oracle_cot_results[qtype]['avg_tokens'])
        
        # Oracle (CoN)
        oracle_con_total = oracle_con_results[qtype]['total']
        oracle_con_correct = oracle_con_results[qtype]['correct']
        oracle_con_acc.append((oracle_con_correct / oracle_con_total * 100) if oracle_con_total > 0 else 0)
        oracle_con_tokens.append(oracle_con_results[qtype]['avg_tokens'])
    
    # 創建圖表
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(20, 8))
    
    x = np.arange(len(all_qtypes))
    width = 0.2  # 四個配置
    
    # 圖1: 正確率
    bars1 = ax1.bar(x - 1.5*width, rag_userfact_con_turn_acc, width, 
                   label=f'RAG+UF+CoN Turn ({rag_userfact_con_turn_acc_overall:.1f}%)', 
                   color='#3498db', alpha=0.8)  # 藍色
    bars2 = ax1.bar(x - 0.5*width, rag_userfact_con_session_acc, width, 
                   label=f'RAG+UF+CoN Session ({rag_userfact_con_session_acc_overall:.1f}%)', 
                   color='#2ecc71', alpha=0.8)  # 綠色
    bars3 = ax1.bar(x + 0.5*width, oracle_cot_acc, width, 
                   label=f'Oracle CoT ({oracle_cot_acc_overall:.1f}%)', 
                   color='#9b59b6', alpha=0.8, edgecolor='black', linewidth=1.5, hatch='///')  # 紫色
    bars4 = ax1.bar(x + 1.5*width, oracle_con_acc, width, 
                   label=f'Oracle CoN ({oracle_con_acc_overall:.1f}%)', 
                   color='#e74c3c', alpha=0.8, edgecolor='black', linewidth=1.5, hatch='///')  # 紅色
    
    ax1.set_xlabel('Question Type', fontsize=13, fontweight='bold')
    ax1.set_ylabel('Accuracy (%)', fontsize=13, fontweight='bold')
    ax1.set_title('Accuracy by Question Type (RAG+UF+CoN vs Oracle)', fontsize=15, fontweight='bold', pad=40)
    ax1.set_xticks(x)
    ax1.set_xticklabels(all_qtypes, rotation=45, ha='right', fontsize=11)
    ax1.legend(fontsize=9, loc='upper left', ncol=2, framealpha=0.9)
    ax1.grid(axis='y', alpha=0.3, linestyle='--')
    ax1.set_ylim([0, 120])
    
    # 在標題上方添加整體準確率信息
    overall_text = (f'Overall: RAG+UF+CoN Turn {rag_userfact_con_turn_acc_overall:.1f}% | '
                   f'RAG+UF+CoN Session {rag_userfact_con_session_acc_overall:.1f}% | '
                   f'Oracle CoT {oracle_cot_acc_overall:.1f}% | '
                   f'Oracle CoN {oracle_con_acc_overall:.1f}%')
    ax1.text(0.5, 1.03, overall_text, transform=ax1.transAxes, 
            ha='center', va='bottom', fontsize=9, 
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.6))
    
    # 在長條圖上添加數字標籤
    for i, (bar1, bar2, bar3, bar4) in enumerate(zip(bars1, bars2, bars3, bars4)):
        heights = [bar1.get_height(), bar2.get_height(), bar3.get_height(), bar4.get_height()]
        bars = [bar1, bar2, bar3, bar4]
        
        for j, (bar, height) in enumerate(zip(bars, heights)):
            if height > 0:
                label_y = height + 1.5 if height > 10 else height + 2
                # Oracle 使用粗體
                is_oracle = (j >= 2)
                ax1.text(bar.get_x() + bar.get_width()/2., label_y,
                        f'{height:.1f}',
                        ha='center', va='bottom', fontsize=7, rotation=0,
                        weight='bold' if is_oracle else 'normal')
    
    # 圖2: 平均 tokens
    bars5 = ax2.bar(x - 1.5*width, rag_userfact_con_turn_tokens, width, 
                   label='RAG+UF+CoN Turn', color='#3498db', alpha=0.8)  # 藍色
    bars6 = ax2.bar(x - 0.5*width, rag_userfact_con_session_tokens, width, 
                   label='RAG+UF+CoN Session', color='#2ecc71', alpha=0.8)  # 綠色
    bars7 = ax2.bar(x + 0.5*width, oracle_cot_tokens, width, 
                   label='Oracle CoT', color='#9b59b6', alpha=0.8, edgecolor='black', linewidth=1.5, hatch='///')  # 紫色
    bars8 = ax2.bar(x + 1.5*width, oracle_con_tokens, width, 
                   label='Oracle CoN', color='#e74c3c', alpha=0.8, edgecolor='black', linewidth=1.5, hatch='///')  # 紅色
    
    ax2.set_xlabel('Question Type', fontsize=13, fontweight='bold')
    ax2.set_ylabel('Average Input Tokens', fontsize=13, fontweight='bold')
    ax2.set_title('Average Input Tokens by Question Type (RAG+UF+CoN vs Oracle)', fontsize=15, fontweight='bold', pad=20)
    ax2.set_xticks(x)
    ax2.set_xticklabels(all_qtypes, rotation=45, ha='right', fontsize=11)
    ax2.legend(fontsize=9, loc='upper left', ncol=2, framealpha=0.9)
    ax2.grid(axis='y', alpha=0.3, linestyle='--')
    
    # 為 tokens 圖表設置更高的上限
    max_token = max(
        max(rag_userfact_con_turn_tokens) if rag_userfact_con_turn_tokens else [0],
        max(rag_userfact_con_session_tokens) if rag_userfact_con_session_tokens else [0],
        max(oracle_cot_tokens) if oracle_cot_tokens else [0],
        max(oracle_con_tokens) if oracle_con_tokens else [0]
    )
    ax2.set_ylim([0, max_token * 1.15])
    
    # 在長條圖上添加數字標籤
    for i, (bar5, bar6, bar7, bar8) in enumerate(zip(bars5, bars6, bars7, bars8)):
        heights = [bar5.get_height(), bar6.get_height(), bar7.get_height(), bar8.get_height()]
        bars = [bar5, bar6, bar7, bar8]
        
        for j, (bar, height) in enumerate(zip(bars, heights)):
            if height > 0:
                is_oracle = (j >= 2)
                ax2.text(bar.get_x() + bar.get_width()/2., height + max_token * 0.01,
                        f'{height:.0f}',
                        ha='center', va='bottom', fontsize=7,
                        weight='bold' if is_oracle else 'normal')
    
    plt.tight_layout()
    
    # 保存圖表
    output_file = 'analysis_RAG/rag_by_qtype_comparison.png'
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"\n✅ 圖表已保存: {output_file}")
    
    # 打印統計摘要
    print("\n" + "="*100)
    print("統計摘要")
    print("="*100)
    print(f"\n整體準確率:")
    print(f"  RAG + UserFact + CoN (turn): {rag_userfact_con_turn_acc_overall:.1f}% ({rag_userfact_con_turn_correct_all}/{rag_userfact_con_turn_total_all})")
    print(f"  RAG + UserFact + CoN (session): {rag_userfact_con_session_acc_overall:.1f}% ({rag_userfact_con_session_correct_all}/{rag_userfact_con_session_total_all})")
    print(f"  Oracle CoT: {oracle_cot_acc_overall:.1f}% ({oracle_cot_correct_all}/{oracle_cot_total_all})")
    print(f"  Oracle CoN: {oracle_con_acc_overall:.1f}% ({oracle_con_correct_all}/{oracle_con_total_all})")
    print(f"\n  差異 (相對於 RAG+UF+CoN Turn):")
    print(f"    RAG+UF+CoN Session: {rag_userfact_con_session_acc_overall - rag_userfact_con_turn_acc_overall:+.1f}%")
    print(f"    Oracle CoT: {oracle_cot_acc_overall - rag_userfact_con_turn_acc_overall:+.1f}%")
    print(f"    Oracle CoN: {oracle_con_acc_overall - rag_userfact_con_turn_acc_overall:+.1f}%")
    print("\n" + "-"*100)
    print(f"{'Question Type':<25} {'RAG+UF+CoN Turn':<18} {'RAG+UF+CoN Session':<20} {'Oracle CoT':<12} {'Oracle CoN':<12}")
    print("-"*100)
    
    for qtype in all_qtypes:
        con_turn_total = rag_userfact_con_turn_results[qtype]['total']
        con_turn_correct = rag_userfact_con_turn_results[qtype]['correct']
        con_turn_acc_val = (con_turn_correct / con_turn_total * 100) if con_turn_total > 0 else 0
        
        con_session_total = rag_userfact_con_session_results[qtype]['total']
        con_session_correct = rag_userfact_con_session_results[qtype]['correct']
        con_session_acc_val = (con_session_correct / con_session_total * 100) if con_session_total > 0 else 0
        
        oracle_cot_total = oracle_cot_results[qtype]['total']
        oracle_cot_correct = oracle_cot_results[qtype]['correct']
        oracle_cot_acc_val = (oracle_cot_correct / oracle_cot_total * 100) if oracle_cot_total > 0 else 0
        
        oracle_con_total = oracle_con_results[qtype]['total']
        oracle_con_correct = oracle_con_results[qtype]['correct']
        oracle_con_acc_val = (oracle_con_correct / oracle_con_total * 100) if oracle_con_total > 0 else 0
        
        print(f"{qtype:<25} {con_turn_acc_val:>6.1f}%  {con_session_acc_val:>6.1f}%  {oracle_cot_acc_val:>6.1f}%  {oracle_con_acc_val:>6.1f}%")

if __name__ == '__main__':
    main()

