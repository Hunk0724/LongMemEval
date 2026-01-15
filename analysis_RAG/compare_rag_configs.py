#!/usr/bin/env python3
"""
比較四種 RAG 設定在不同問題類型上的表現
生成兩個圖表：
1. 正確率（按問題類型）
2. 平均 input tokens（按問題類型）

四種設定（標籤直接使用 turn/session + cot/con）：
1. rag(turn)+cot  : rag_stella_userfact_turn, turn, CoT
2. rag(session)+cot: rag_stella_userfact_session, session, CoT
3. rag(turn)+con  : rag_stella_userfact_turn, turn, CoN
4. rag(session)+con: rag_stella_userfact_session, session, CoN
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
    if len(sys.argv) < 5:
        print("用法: python3 compare_rag_configs.py <data_file> <rag_userfact_cot_turn_eval_file> <rag_userfact_cot_session_eval_file> <rag_userfact_con_turn_eval_file> <rag_userfact_con_session_eval_file>")
        sys.exit(1)
    data_file = sys.argv[1]
    rag_userfact_cot_turn_eval_file = sys.argv[2]   # rag(turn)+cot
    rag_userfact_cot_session_eval_file = sys.argv[3] # rag(session)+cot
    rag_userfact_con_turn_eval_file = sys.argv[4]   # rag(turn)+con
    rag_userfact_con_session_eval_file = sys.argv[5] # rag(session)+con

    print("載入問題類型...")
    qtype_map = load_question_types(data_file)

    print("載入 RAG + UserFact (CoT, turn) 評估結果...")
    rag_userfact_cot_turn_results = load_eval_results(rag_userfact_cot_turn_eval_file, qtype_map)

    print("載入 RAG + UserFact (CoT, session) 評估結果...")
    rag_userfact_cot_session_results = load_eval_results(rag_userfact_cot_session_eval_file, qtype_map)

    print("載入 RAG + UserFact (CoN, turn) 評估結果...")
    rag_userfact_con_turn_results = load_eval_results(rag_userfact_con_turn_eval_file, qtype_map)

    print("載入 RAG + UserFact (CoN, session) 評估結果...")
    rag_userfact_con_session_results = load_eval_results(rag_userfact_con_session_eval_file, qtype_map)

    all_qtypes = sorted(set(list(rag_userfact_cot_turn_results.keys()) + list(rag_userfact_cot_session_results.keys()) + list(rag_userfact_con_turn_results.keys()) + list(rag_userfact_con_session_results.keys())))

    def overall_acc(res):
        total = sum(res[qtype]['total'] for qtype in res)
        correct = sum(res[qtype]['correct'] for qtype in res)
        return (correct / total * 100) if total > 0 else 0, correct, total

    rag_userfact_cot_turn_acc_overall, _, _ = overall_acc(rag_userfact_cot_turn_results)
    rag_userfact_cot_session_acc_overall, _, _ = overall_acc(rag_userfact_cot_session_results)
    rag_userfact_con_turn_acc_overall, _, _ = overall_acc(rag_userfact_con_turn_results)
    rag_userfact_con_session_acc_overall, _, _ = overall_acc(rag_userfact_con_session_results)

    rag_userfact_cot_turn_acc = []
    rag_userfact_cot_turn_tokens = []
    rag_userfact_cot_session_acc = []
    rag_userfact_cot_session_tokens = []
    rag_userfact_con_turn_acc = []
    rag_userfact_con_turn_tokens = []
    rag_userfact_con_session_acc = []
    rag_userfact_con_session_tokens = []

    for qtype in all_qtypes:
        # UF CoT turn
        ct_total = rag_userfact_cot_turn_results[qtype]['total']
        ct_correct = rag_userfact_cot_turn_results[qtype]['correct']
        rag_userfact_cot_turn_acc.append((ct_correct / ct_total * 100) if ct_total > 0 else 0)
        rag_userfact_cot_turn_tokens.append(rag_userfact_cot_turn_results[qtype]['avg_tokens'])
        # UF CoT session
        cs_total = rag_userfact_cot_session_results[qtype]['total']
        cs_correct = rag_userfact_cot_session_results[qtype]['correct']
        rag_userfact_cot_session_acc.append((cs_correct / cs_total * 100) if cs_total > 0 else 0)
        rag_userfact_cot_session_tokens.append(rag_userfact_cot_session_results[qtype]['avg_tokens'])
        # UF CoN turn
        nt_total = rag_userfact_con_turn_results[qtype]['total']
        nt_correct = rag_userfact_con_turn_results[qtype]['correct']
        rag_userfact_con_turn_acc.append((nt_correct / nt_total * 100) if nt_total > 0 else 0)
        rag_userfact_con_turn_tokens.append(rag_userfact_con_turn_results[qtype]['avg_tokens'])
        # UF CoN session
        ns_total = rag_userfact_con_session_results[qtype]['total']
        ns_correct = rag_userfact_con_session_results[qtype]['correct']
        rag_userfact_con_session_acc.append((ns_correct / ns_total * 100) if ns_total > 0 else 0)
        rag_userfact_con_session_tokens.append(rag_userfact_con_session_results[qtype]['avg_tokens'])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(20, 8))
    x = np.arange(len(all_qtypes))
    width = 0.18

    bars2 = ax1.bar(x - 1.5*width, rag_userfact_cot_turn_acc, width, label=f'rag(turn)+cot ({rag_userfact_cot_turn_acc_overall:.1f}%)', color='#2ecc71', alpha=0.8)
    bars3 = ax1.bar(x - 0.5*width, rag_userfact_cot_session_acc, width, label=f'rag(session)+cot ({rag_userfact_cot_session_acc_overall:.1f}%)', color='#1abc9c', alpha=0.8)
    bars4 = ax1.bar(x + 0.5*width, rag_userfact_con_turn_acc, width, label=f'rag(turn)+con ({rag_userfact_con_turn_acc_overall:.1f}%)', color='#e74c3c', alpha=0.8)
    bars5 = ax1.bar(x + 1.5*width, rag_userfact_con_session_acc, width, label=f'rag(session)+con ({rag_userfact_con_session_acc_overall:.1f}%)', color='#f39c12', alpha=0.8)
    for bars, vals in [(bars2, rag_userfact_cot_turn_acc), (bars3, rag_userfact_cot_session_acc), (bars4, rag_userfact_con_turn_acc), (bars5, rag_userfact_con_session_acc)]:
        for bar, val in zip(bars, vals):
            ax1.text(bar.get_x() + bar.get_width()/2., val + 1, f'{val:.1f}', ha='center', va='bottom', fontsize=7, rotation=0)

    ax1.set_xlabel('Question Type', fontsize=13, fontweight='bold')
    ax1.set_ylabel('Accuracy (%)', fontsize=13, fontweight='bold')
    ax1.set_title('Accuracy by Question Type (RAG Configurations)', fontsize=15, fontweight='bold', pad=40)
    ax1.set_xticks(x)
    ax1.set_xticklabels(all_qtypes, rotation=30, ha='right', fontsize=11)
    ax1.legend(fontsize=10, framealpha=0.9, ncol=2)
    ax1.set_ylim(0, 100)
    ax1.grid(axis='y', alpha=0.3, linestyle='--')

    bars2 = ax2.bar(x - 1.5*width, rag_userfact_cot_turn_tokens, width, label='rag(turn)+cot', color='#2ecc71', alpha=0.8)
    bars3 = ax2.bar(x - 0.5*width, rag_userfact_cot_session_tokens, width, label='rag(session)+cot', color='#1abc9c', alpha=0.8)
    bars4 = ax2.bar(x + 0.5*width, rag_userfact_con_turn_tokens, width, label='rag(turn)+con', color='#e74c3c', alpha=0.8)
    bars5 = ax2.bar(x + 1.5*width, rag_userfact_con_session_tokens, width, label='rag(session)+con', color='#f39c12', alpha=0.8)
    for bars, vals in [(bars2, rag_userfact_cot_turn_tokens), (bars3, rag_userfact_cot_session_tokens), (bars4, rag_userfact_con_turn_tokens), (bars5, rag_userfact_con_session_tokens)]:
        for bar, val in zip(bars, vals):
            ax2.text(bar.get_x() + bar.get_width()/2., val + max(ax2.get_ylim())*0.01, f'{val:.0f}', ha='center', va='bottom', fontsize=7)

    ax2.set_xlabel('Question Type', fontsize=13, fontweight='bold')
    ax2.set_ylabel('Average Prompt Tokens', fontsize=13, fontweight='bold')
    ax2.set_title('Average Prompt Tokens by Question Type', fontsize=15, fontweight='bold', pad=40)
    ax2.set_xticks(x)
    ax2.set_xticklabels(all_qtypes, rotation=30, ha='right', fontsize=11)
    ax2.legend(fontsize=10, framealpha=0.9, ncol=2)
    ax2.grid(axis='y', alpha=0.3, linestyle='--')

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    outfile = os.path.join(os.path.dirname(__file__), 'rag_configs_comparison.png')
    plt.savefig(outfile, dpi=300, bbox_inches='tight')
    print(f"\n✅ 圖表已保存: {outfile}")

    print("\n" + "="*100)
    print("統計摘要")
    print("="*100 + "\n")
    print("整體準確率:")
    print(f"  rag(turn)+cot: {rag_userfact_cot_turn_acc_overall:.1f}%")
    print(f"  rag(session)+cot: {rag_userfact_cot_session_acc_overall:.1f}%")
    print(f"  rag(turn)+con: {rag_userfact_con_turn_acc_overall:.1f}%")
    print(f"  rag(session)+con: {rag_userfact_con_session_acc_overall:.1f}%")

if __name__ == '__main__':
    main()
