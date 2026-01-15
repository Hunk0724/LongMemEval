#!/usr/bin/env python3
"""
生成 RAG Turn vs Session 的分類分布圖（類似 Oracle 的 fig1_category_distribution.png）

分類標準：
A. Easy: Turn 對且 Session 對
B. Info Loss: Turn 對但 Session 錯
C. Structure Gain: Turn 錯但 Session 對
D. Hard: Turn 錯且 Session 錯
"""

import json
import sys
import os
from collections import defaultdict
import matplotlib.pyplot as plt
import numpy as np

# 設定字體
import matplotlib
matplotlib.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Arial Unicode MS', 'SimHei']
matplotlib.rcParams['axes.unicode_minus'] = False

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

def load_eval_results(eval_file):
    """載入評估結果"""
    results = {}
    with open(eval_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                qid = entry['question_id']
                # 檢查多種可能的正確性標記方式
                is_correct = False
                if 'autoeval_label' in entry:
                    is_correct = entry['autoeval_label'].get('label', False)
                elif 'is_correct' in entry:
                    is_correct = entry['is_correct']
                elif 'eval_result' in entry:
                    is_correct = entry['eval_result'].get('is_correct', False)
                
                results[qid] = is_correct
            except json.JSONDecodeError:
                continue
    return results

def categorize_questions_by_type(turn_results, session_results, qtype_map):
    """按問題類型將問題分成四類"""
    type_stats = defaultdict(lambda: {'A': 0, 'B': 0, 'C': 0, 'D': 0, 'total': 0})
    
    all_qids = set(turn_results.keys()) & set(session_results.keys())
    
    for qid in all_qids:
        qtype = qtype_map.get(qid, 'unknown')
        turn_correct = turn_results[qid]
        session_correct = session_results[qid]
        
        type_stats[qtype]['total'] += 1
        
        if turn_correct and session_correct:
            type_stats[qtype]['A'] += 1
        elif turn_correct and not session_correct:
            type_stats[qtype]['B'] += 1
        elif not turn_correct and session_correct:
            type_stats[qtype]['C'] += 1
        else:
            type_stats[qtype]['D'] += 1
    
    return type_stats

def plot_category_distribution_by_type(type_stats, output_file):
    """繪製按問題類型的分類分布圖（類似 fig1_category_distribution.png）"""
    
    # 準備數據
    question_types = sorted(type_stats.keys())
    
    fig, ax = plt.subplots(figsize=(16, 10))
    
    x = np.arange(len(question_types))
    width = 0.18
    
    # 四類的顏色
    colors = {
        'A': '#2ecc71',  # 綠色 - Easy
        'B': '#e74c3c',  # 紅色 - Info Loss
        'C': '#3498db',  # 藍色 - Structure Gain
        'D': '#95a5a6'   # 灰色 - Hard
    }
    
    labels = {
        'A': 'A. Easy (Turn ✓ Session ✓)',
        'B': 'B. Info Loss (Turn ✓ Session ✗)',
        'C': 'C. Structure Gain (Turn ✗ Session ✓)',
        'D': 'D. Hard (Turn ✗ Session ✗)'
    }
    
    # 繪製四組長條
    for i, cat in enumerate(['A', 'B', 'C', 'D']):
        counts = [type_stats[qt][cat] for qt in question_types]
        totals_per_type = [type_stats[qt]['total'] for qt in question_types]
        offset = (i - 1.5) * width
        bars = ax.bar(x + offset, counts, width, label=labels[cat], 
                     color=colors[cat], alpha=0.8, edgecolor='black', linewidth=1)
        
        # 標註數字和比例
        for j, (bar, count, total) in enumerate(zip(bars, counts, totals_per_type)):
            if count > 0:
                height = bar.get_height()
                percentage = count / total * 100 if total > 0 else 0
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{count}\n({percentage:.0f}%)',
                       ha='center', va='bottom', fontsize=7, fontweight='bold')
    
    # 標註總數
    for i, qt in enumerate(question_types):
        total = type_stats[qt]['total']
        ax.text(i, -5, f'Total: {total}', ha='center', fontsize=9, 
               style='italic', color='gray', fontweight='bold')
    
    ax.set_ylabel('Number of Questions', fontsize=13, fontweight='bold')
    ax.set_title('RAG Turn vs Session: Category Distribution by Question Type', 
                fontsize=15, fontweight='bold', pad=20)
    ax.set_xticks(x)
    ax.set_xticklabels(question_types, rotation=30, ha='right', fontsize=11)
    ax.legend(loc='upper right', fontsize=11, framealpha=0.9, ncol=2)
    
    # 計算 y 軸上限
    max_count = max([type_stats[qt][cat] for qt in question_types for cat in ['A','B','C','D']])
    ax.set_ylim(-8, max_count * 1.15)
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    
    plt.tight_layout()
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"✓ 圖表已儲存: {output_file}")
    plt.close()
    
    # 打印統計
    print(f"\n按問題類型的分類統計:")
    print(f"{'Question Type':<25} {'A (Both ✓)':<15} {'B (Turn✓ Session✗)':<20} {'C (Turn✗ Session✓)':<20} {'D (Both ✗)':<15} {'Total':<10}")
    print("-" * 110)
    for qt in question_types:
        stats = type_stats[qt]
        print(f"{qt:<25} {stats['A']:<15} {stats['B']:<20} {stats['C']:<20} {stats['D']:<15} {stats['total']:<10}")
    
    # 總體統計
    total_a = sum(type_stats[qt]['A'] for qt in question_types)
    total_b = sum(type_stats[qt]['B'] for qt in question_types)
    total_c = sum(type_stats[qt]['C'] for qt in question_types)
    total_d = sum(type_stats[qt]['D'] for qt in question_types)
    total_all = sum(type_stats[qt]['total'] for qt in question_types)
    
    print(f"\n總體統計:")
    print(f"  A. Easy (Turn ✓ Session ✓): {total_a} ({total_a/total_all*100:.1f}%)")
    print(f"  B. Info Loss (Turn ✓ Session ✗): {total_b} ({total_b/total_all*100:.1f}%)")
    print(f"  C. Structure Gain (Turn ✗ Session ✓): {total_c} ({total_c/total_all*100:.1f}%)")
    print(f"  D. Hard (Turn ✗ Session ✗): {total_d} ({total_d/total_all*100:.1f}%)")
    print(f"  總計: {total_all}")
    
    net_effect = total_c - total_b
    print(f"\n淨效果: {net_effect:+d} 題")
    if net_effect > 0:
        print(f"  → Session 帶來淨收益")
    elif net_effect < 0:
        print(f"  → Session 造成淨損失")
    else:
        print(f"  → 影響持平")

def main():
    if len(sys.argv) < 5:
        print("用法: python3 create_rag_turn_vs_session_category_distribution.py <data_file> <turn_eval_file> <session_eval_file> <output_file>")
        print("\n範例:")
        print("  python3 create_rag_turn_vs_session_category_distribution.py \\")
        print("    data/longmemeval_s_cleaned.json \\")
        print("    generation_logs/rag_stella_userfact_turn/llama3.1-8b-128k/con/...eval-results-gpt-4o-mini \\")
        print("    generation_logs/rag_stella_userfact_session/llama3.1-8b-128k/con/...eval-results-gpt-4o-mini \\")
        print("    analysis_RAG/rag_turn_vs_session_category_distribution.png")
        sys.exit(1)
    
    data_file = sys.argv[1]
    turn_eval_file = sys.argv[2]
    session_eval_file = sys.argv[3]
    output_file = sys.argv[4]
    
    print("載入問題類型...")
    qtype_map = load_question_types(data_file)
    print(f"  找到 {len(qtype_map)} 題")
    
    print("載入 RAG Turn 評估結果...")
    turn_results = load_eval_results(turn_eval_file)
    print(f"  找到 {len(turn_results)} 題")
    
    print("載入 RAG Session 評估結果...")
    session_results = load_eval_results(session_eval_file)
    print(f"  找到 {len(session_results)} 題")
    
    print("\n按問題類型分類...")
    type_stats = categorize_questions_by_type(turn_results, session_results, qtype_map)
    
    print("\n生成圖表...")
    plot_category_distribution_by_type(type_stats, output_file)

if __name__ == '__main__':
    main()

