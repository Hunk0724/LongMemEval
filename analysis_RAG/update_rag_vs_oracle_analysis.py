#!/usr/bin/env python3
"""
更新 RAG vs Oracle CoT 分析，使用 recall_all@50 來判斷檢索狀態
"""

import json
from pathlib import Path
from collections import defaultdict
import matplotlib.pyplot as plt
import numpy as np
import matplotlib
matplotlib.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Arial Unicode MS', 'SimHei']
matplotlib.rcParams['axes.unicode_minus'] = False

base = Path('/home/yhchiang/LongMemEval')

# 路徑
oracle_data = base / 'data/longmemeval_oracle.json'
oracle_cot_eval = base / 'generation_logs/fullhistory_stella_userfact/llama3.1-8b-128k/cot/longmemeval_oracle.json_testlog_top1000context_jsonformat_useronlyfalse_20251215-0646.jsonl.eval-results-gpt-4o-mini'

rag_data = base / 'data/longmemeval_s_cleaned.json'
rag_turn_eval = base / 'generation_logs/rag_stella_userfact_turn/llama3.1-8b-128k/con/longmemeval_s_cleaned.json_retrievallog_turn_flat-stella_testlog_top50context_jsonformat_useronlyfalse_20251215-1518.jsonl.eval-results-gpt-4o-mini'
rag_session_eval = base / 'generation_logs/rag_stella_userfact_session/llama3.1-8b-128k/con/longmemeval_s_cleaned.json_retrievallog_session_flat-stella_testlog_top50context_jsonformat_useronlyfalse_conorigin_20251220-0801.jsonl.eval-results-gpt-4o-mini'

rag_turn_retrieval = base / 'retrieval_logs/flat-stella_expansion_w_turn-userfact/llama-3.1-8b-instruct/joinmodemerge/longmemeval_s_cleaned.json_retrievallog_turn_flat-stella'
rag_session_retrieval = base / 'retrieval_logs/flat-stella_expansion_w_session-userfact/llama-3.1-8b-instruct/joinmodemerge/longmemeval_s_cleaned.json_retrievallog_session_flat-stella'

def load_qtypes(path):
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return {d['question_id']: d.get('question_type', 'unknown') for d in data}

def load_eval(path):
    res = {}
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            entry = json.loads(line)
            qid = entry['question_id']
            if 'is_correct' in entry:
                ok = entry['is_correct']
            elif 'autoeval_label' in entry:
                label = entry['autoeval_label'].get('label', False)
                ok = label if isinstance(label, bool) else (label == 'correct')
            else:
                ok = False
            res[qid] = ok
    return res

def load_retrieval_log(path):
    """載入檢索日誌，返回 {qid: {turn_metrics, session_metrics}}"""
    res = {}
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            entry = json.loads(line)
            qid = entry['question_id']
            retrieval_results = entry.get('retrieval_results', {})
            metrics = retrieval_results.get('metrics', {})
            res[qid] = {
                'turn_metrics': metrics.get('turn', {}),
                'session_metrics': metrics.get('session', {})
            }
    return res

def categorize_questions(oracle_cot_set, rag_turn, rag_session, retrieval_logs, session_retrieval_logs, qtypes_rag):
    """分類問題，使用 recall_all@50 判斷檢索狀態"""
    by_qtype = defaultdict(lambda: {
        'Both ✓': 0,
        'Turn Only': 0,
        'Session Only': 0,
        'Understanding Gap (Both retrieved)': 0,
        'Understanding Gap (Turn retrieved)': 0,
        'Understanding Gap (Session retrieved)': 0,
        'Retrieval Failure (Both)': 0,
        'Retrieval Failure (Turn)': 0,
        'Retrieval Failure (Session)': 0
    })
    
    question_ids = defaultdict(lambda: {
        'Both ✓': [],
        'Turn Only': [],
        'Session Only': [],
        'Understanding Gap (Both retrieved)': [],
        'Understanding Gap (Turn retrieved)': [],
        'Understanding Gap (Session retrieved)': [],
        'Retrieval Failure (Both)': [],
        'Retrieval Failure (Turn)': [],
        'Retrieval Failure (Session)': []
    })
    
    for qid in oracle_cot_set:
        if qid not in rag_turn or qid not in rag_session:
            continue
        if qid not in retrieval_logs or qid not in session_retrieval_logs:
            continue
        
        qtype = qtypes_rag.get(qid, 'unknown')
        turn_ok = rag_turn[qid]
        session_ok = rag_session[qid]
        
        # 使用 recall_all@50 來判斷是否檢索到所有 evidence
        # 對於 abstention 問題（_abs 結尾），因為沒有 ground truth answer location，
        # 我們將其視為已檢索（retrieved_all = True）
        is_abstention = qid.endswith('_abs')
        
        turn_metrics = retrieval_logs[qid].get('turn_metrics', {})
        session_metrics = session_retrieval_logs[qid].get('session_metrics', {})
        
        turn_recall_all_50 = turn_metrics.get('recall_all@50', 0.0)
        session_recall_all_50 = session_metrics.get('recall_all@50', 0.0)
        
        # 如果是 abstention 問題，視為已檢索（因為沒有 ground truth）
        if is_abstention:
            turn_retrieved_all = True
            session_retrieved_all = True
        else:
            turn_retrieved_all = (turn_recall_all_50 == 1.0)
            session_retrieved_all = (session_recall_all_50 == 1.0)
        
        # 分類邏輯
        if turn_ok and session_ok:
            by_qtype[qtype]['Both ✓'] += 1
            question_ids[qtype]['Both ✓'].append(qid)
        elif turn_ok and not session_ok:
            if session_retrieved_all:
                by_qtype[qtype]['Turn Only'] += 1
                question_ids[qtype]['Turn Only'].append(qid)
            else:
                by_qtype[qtype]['Retrieval Failure (Session)'] += 1
                question_ids[qtype]['Retrieval Failure (Session)'].append(qid)
        elif not turn_ok and session_ok:
            if turn_retrieved_all:
                by_qtype[qtype]['Session Only'] += 1
                question_ids[qtype]['Session Only'].append(qid)
            else:
                by_qtype[qtype]['Retrieval Failure (Turn)'] += 1
                question_ids[qtype]['Retrieval Failure (Turn)'].append(qid)
        else:  # both wrong
            if turn_retrieved_all and session_retrieved_all:
                by_qtype[qtype]['Understanding Gap (Both retrieved)'] += 1
                question_ids[qtype]['Understanding Gap (Both retrieved)'].append(qid)
            elif turn_retrieved_all:
                by_qtype[qtype]['Understanding Gap (Turn retrieved)'] += 1
                question_ids[qtype]['Understanding Gap (Turn retrieved)'].append(qid)
            elif session_retrieved_all:
                by_qtype[qtype]['Understanding Gap (Session retrieved)'] += 1
                question_ids[qtype]['Understanding Gap (Session retrieved)'].append(qid)
            else:
                by_qtype[qtype]['Retrieval Failure (Both)'] += 1
                question_ids[qtype]['Retrieval Failure (Both)'].append(qid)
    
    return by_qtype, question_ids

def generate_plot(by_qtype, title, output_file):
    """生成堆疊長條圖"""
    question_types = sorted(by_qtype.keys())
    
    # 先檢查哪些類別有數據
    all_categories = [
        'Both ✓',
        'Turn Only',
        'Session Only',
        'Understanding Gap (Both retrieved)',
        'Understanding Gap (Turn retrieved)',
        'Understanding Gap (Session retrieved)',
        'Retrieval Failure (Both)',
        'Retrieval Failure (Turn)',
        'Retrieval Failure (Session)'
    ]
    
    # 只保留有數據的類別
    categories = []
    for cat in all_categories:
        total = sum(by_qtype[qt][cat] for qt in question_types)
        if total > 0:
            categories.append(cat)
    
    # 顏色定義
    colors = {
        'Both ✓': '#2ecc71',           # 綠色
        'Turn Only': '#e74c3c',         # 紅色
        'Session Only': '#3498db',      # 藍色
        'Understanding Gap (Both retrieved)': '#f39c12',  # 橙色
        'Understanding Gap (Turn retrieved)': '#e67e22',  # 深橙色
        'Understanding Gap (Session retrieved)': '#d35400',  # 更深橙色
        'Retrieval Failure (Both)': '#95a5a6',  # 灰色
        'Retrieval Failure (Turn)': '#7f8c8d',  # 深灰色
        'Retrieval Failure (Session)': '#34495e'  # 更深灰色
    }
    
    # 圖例標籤
    labels = {
        'Both ✓': 'Turn: Success\nSession: Success',
        'Turn Only': 'Turn: Success\nSession: Fail\n(Retrieved)',
        'Session Only': 'Turn: Fail\nSession: Success\n(Retrieved)',
        'Understanding Gap (Both retrieved)': 'Both: Fail\n(Both Retrieved)',
        'Understanding Gap (Turn retrieved)': 'Both: Fail\n(Turn Retrieved)',
        'Understanding Gap (Session retrieved)': 'Both: Fail\n(Session Retrieved)',
        'Retrieval Failure (Both)': 'Both: Fail\n(Both Not Retrieved)',
        'Retrieval Failure (Turn)': 'Turn: Fail\n(Not Retrieved)',
        'Retrieval Failure (Session)': 'Session: Fail\n(Not Retrieved)'
    }
    
    fig, ax = plt.subplots(figsize=(16, 10))
    
    x = np.arange(len(question_types))
    width = 0.6
    
    # 準備堆疊數據
    bottom = np.zeros(len(question_types))
    bars_list = []
    
    for cat in categories:
        values = [by_qtype[qt][cat] for qt in question_types]
        bars = ax.bar(x, values, width, label=labels[cat], 
                     color=colors[cat], alpha=0.8, edgecolor='black', linewidth=1,
                     bottom=bottom)
        bars_list.append(bars)
        
        # 標註數字
        for i, (bar, val) in enumerate(zip(bars, values)):
            if val > 0:
                height = bar.get_height()
                y_pos = bottom[i] + height / 2
                total = sum(by_qtype[question_types[i]].values())
                percentage = val / total * 100 if total > 0 else 0
                fontsize = 8 if height > 3 else 7
                text_color = 'white' if height > 3 else 'black'
                ax.text(bar.get_x() + bar.get_width()/2., y_pos,
                       f'{int(val)}\n({percentage:.0f}%)',
                       ha='center', va='center', fontsize=fontsize, fontweight='bold',
                       color=text_color)
        
        bottom += values
    
    # 標註總數
    for i, qt in enumerate(question_types):
        total = sum(by_qtype[qt].values())
        ax.text(i, -2, f'Total: {total}', ha='center', fontsize=9, 
               style='italic', color='gray', fontweight='bold')
    
    ax.set_ylabel('Number of Questions', fontsize=13, fontweight='bold')
    ax.set_title(title, fontsize=15, fontweight='bold', pad=20)
    ax.set_xticks(x)
    ax.set_xticklabels(question_types, rotation=30, ha='right', fontsize=11)
    ax.legend(loc='upper right', fontsize=8, framealpha=0.9, ncol=2)
    ax.set_ylim(-5, max([sum(by_qtype[qt].values()) for qt in question_types]) * 1.1)
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"✓ 圖表已儲存: {output_file}")
    plt.close()

def main():
    # 載入數據
    print("載入數據...")
    qtypes_oracle = load_qtypes(oracle_data)
    qtypes_rag = load_qtypes(rag_data)
    oracle_cot = load_eval(oracle_cot_eval)
    rag_turn = load_eval(rag_turn_eval)
    rag_session = load_eval(rag_session_eval)
    retrieval_logs = load_retrieval_log(rag_turn_retrieval)
    session_retrieval_logs = load_retrieval_log(rag_session_retrieval)
    
    # 找出 Oracle CoT 答對和答錯的題目
    oracle_cot_correct = set()
    oracle_cot_incorrect = set()
    for qid in qtypes_oracle:
        if qid in oracle_cot:
            if oracle_cot[qid] and qid in qtypes_rag:
                oracle_cot_correct.add(qid)
            elif not oracle_cot[qid] and qid in qtypes_rag:
                oracle_cot_incorrect.add(qid)
    
    print(f"Oracle CoT 答對的題目數: {len(oracle_cot_correct)}")
    print(f"Oracle CoT 答錯的題目數: {len(oracle_cot_incorrect)}")
    
    # 分析 Oracle CoT 答對的題目
    print("\n分析 Oracle CoT 答對的題目...")
    by_qtype_correct, question_ids_correct = categorize_questions(
        oracle_cot_correct, rag_turn, rag_session, retrieval_logs, session_retrieval_logs, qtypes_rag
    )
    
    generate_plot(
        by_qtype_correct,
        'RAG Performance on Oracle CoT Correct Questions\n(Stacked by Question Type, with Retrieval Status)',
        base / 'analysis_RAG/rag_vs_oracle_cot_correct_stacked_detailed.png'
    )
    
    # 分析 Oracle CoT 答錯的題目
    print("\n分析 Oracle CoT 答錯的題目...")
    by_qtype_incorrect, question_ids_incorrect = categorize_questions(
        oracle_cot_incorrect, rag_turn, rag_session, retrieval_logs, session_retrieval_logs, qtypes_rag
    )
    
    generate_plot(
        by_qtype_incorrect,
        'RAG Performance on Oracle CoT Incorrect Questions\n(Stacked by Question Type, with Retrieval Status)',
        base / 'analysis_RAG/rag_vs_oracle_cot_incorrect_stacked_detailed.png'
    )
    
    # 打印統計結果
    print("\n=== Oracle CoT 答對的題目統計 ===")
    for qtype in sorted(by_qtype_correct.keys()):
        stats = by_qtype_correct[qtype]
        total = sum(stats.values())
        print(f"\n{qtype} (Total: {total}):")
        print(f"  Both ✓: {stats['Both ✓']}")
        print(f"  Turn Only: {stats['Turn Only']}")
        print(f"  Session Only: {stats['Session Only']}")
        print(f"  Understanding Gap (Both retrieved): {stats['Understanding Gap (Both retrieved)']}")
        print(f"  Understanding Gap (Turn retrieved): {stats['Understanding Gap (Turn retrieved)']}")
        print(f"  Understanding Gap (Session retrieved): {stats['Understanding Gap (Session retrieved)']}")
        print(f"  Retrieval Failure (Both): {stats['Retrieval Failure (Both)']}")
        print(f"  Retrieval Failure (Turn): {stats['Retrieval Failure (Turn)']}")
        print(f"  Retrieval Failure (Session): {stats['Retrieval Failure (Session)']}")
    
    print("\n=== Oracle CoT 答錯的題目統計 ===")
    for qtype in sorted(by_qtype_incorrect.keys()):
        stats = by_qtype_incorrect[qtype]
        total = sum(stats.values())
        print(f"\n{qtype} (Total: {total}):")
        print(f"  Both ✓: {stats['Both ✓']}")
        print(f"  Turn Only: {stats['Turn Only']}")
        print(f"  Session Only: {stats['Session Only']}")
        print(f"  Understanding Gap (Both retrieved): {stats['Understanding Gap (Both retrieved)']}")
        print(f"  Understanding Gap (Turn retrieved): {stats['Understanding Gap (Turn retrieved)']}")
        print(f"  Understanding Gap (Session retrieved): {stats['Understanding Gap (Session retrieved)']}")
        print(f"  Retrieval Failure (Both): {stats['Retrieval Failure (Both)']}")
        print(f"  Retrieval Failure (Turn): {stats['Retrieval Failure (Turn)']}")
        print(f"  Retrieval Failure (Session): {stats['Retrieval Failure (Session)']}")

if __name__ == '__main__':
    main()

