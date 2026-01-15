#!/usr/bin/env python3
"""
分析 RAG 中 evidence 在日期排序後的 prompt 位置與準確率的關係

重點：
1. 檢索結果會按日期排序（早的在前面，晚的在後面）
2. 分析答案相關 chunks 在排序後的位置與 Accuracy 的關係
3. 不分析 retrieval rank（因為已經從 analyze_retrieval_metrics.py 知道檢索品質）
"""

import json
import sys
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
from collections import defaultdict

def parse_date(date_str):
    """解析日期字串"""
    # 格式可能是: "2023/05/30 (Tue) 17:27" 或 "2023/05/30"
    date_str = date_str.split('(')[0].strip()
    try:
        return datetime.strptime(date_str, '%Y/%m/%d')
    except:
        return datetime(1900, 1, 1)  # 預設值

def analyze_date_position_accuracy(retrieval_file, eval_file, data_file, top_k=50, output_dir='analysis_RAG'):
    """
    分析日期排序後的位置與 Accuracy 的關係
    """
    
    # 1. 讀取評估結果
    qid2correct = {}
    with open(eval_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                if 'autoeval_label' in entry:
                    is_correct = entry['autoeval_label']['label']
                    qid2correct[entry['question_id']] = is_correct
            except:
                continue
    
    # 2. 讀取原始數據（獲取答案 session IDs 和問題類型）
    # 同時判斷哪些問題的所有答案 session 都只有 1 個答案 turn
    qid2gold = {}
    qid_is_single_turn = {}  # 記錄哪些問題的所有答案 session 都只有 1 個答案 turn
    
    with open(data_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
        for entry in data:
            qid = entry['question_id']
            answer_session_ids = entry.get('answer_session_ids', [])
            haystack_sessions = entry.get('haystack_sessions', [])
            haystack_session_ids = entry.get('haystack_session_ids', [])
            
            qid2gold[qid] = {
                'answer_session_ids': answer_session_ids,
                'question_type': entry.get('question_type', 'unknown')
            }
            
            # 檢查所有答案 session 是否都只有 1 個答案 turn
            all_single_turn = True
            for ans_session_id in answer_session_ids:
                # 找到對應的 session
                found = False
                for session_id, session in zip(haystack_session_ids, haystack_sessions):
                    clean_session_id = session_id.replace('answer_', '') if session_id.startswith('answer_') else session_id
                    clean_ans_id = ans_session_id.replace('answer_', '') if ans_session_id.startswith('answer_') else ans_session_id
                    
                    if clean_session_id == clean_ans_id:
                        answer_turns = [t for t in session if t.get('has_answer', False)]
                        if len(answer_turns) != 1:
                            all_single_turn = False
                        found = True
                        break
                
                if not found:
                    all_single_turn = False
            
            qid_is_single_turn[qid] = all_single_turn
    
    # 3. 建立 session_id 到日期的映射
    corpusid2date = {}
    with open(data_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
        for entry in data:
            haystack_dates = entry.get('haystack_dates', [])
            haystack_session_ids = entry.get('haystack_session_ids', [])
            for session_date, session_id in zip(haystack_dates, haystack_session_ids):
                corpusid2date[session_id] = session_date
    
    # 4. 處理 Retrieval Log
    data = []
    stats = {
        'total': 0,
        'no_eval': 0,
        'no_data': 0,
        'no_gold': 0,
        'success': 0
    }
    
    with open(retrieval_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            
            stats['total'] += 1
            
            try:
                entry = json.loads(line)
            except:
                continue
            
            qid = entry['question_id']
            
            # 檢查是否有評估結果
            if qid not in qid2correct:
                stats['no_eval'] += 1
                continue
            
            # 檢查是否有數據文件
            if qid not in qid2gold:
                stats['no_data'] += 1
                continue
            
            # 只分析「所有答案 session 都只有 1 個答案 turn」的問題
            if not qid_is_single_turn.get(qid, False):
                stats['multi_turn'] = stats.get('multi_turn', 0) + 1
                continue
            
            # 只分析「只有 1 個答案 session」的問題（176 題）
            answer_session_ids = qid2gold[qid]['answer_session_ids']
            if len(answer_session_ids) != 1:
                stats['multi_session'] = stats.get('multi_session', 0) + 1
                continue
            
            is_correct = qid2correct[qid]
            answer_session_ids = set(qid2gold[qid]['answer_session_ids'])
            
            # 獲取 Top-K 檢索結果
            ranked_items = entry.get('retrieval_results', {}).get('ranked_items', [])[:top_k]
            
            # 找出所有答案相關的 chunks（按 session_id 匹配）
            answer_chunks = []  # [(rank, item, session_id)]
            
            for i, item in enumerate(ranked_items):
                corpus_id = item.get('corpus_id', '')
                converted_corpus_id = corpus_id.replace('noans_', 'answer_')
                parts = converted_corpus_id.split('_')
                
                if len(parts) >= 2:
                    if len(parts) > 2:
                        session_id = '_'.join(parts[1:-1])
                    else:
                        session_id = parts[1] if len(parts) > 1 else converted_corpus_id
                    
                    session_id_with_answer = f'answer_{session_id}'
                    answer_session_ids_clean = {sid.replace('answer_', '') if sid.startswith('answer_') else sid 
                                               for sid in answer_session_ids}
                    
                    if (session_id in answer_session_ids or 
                        session_id_with_answer in answer_session_ids or
                        session_id in answer_session_ids_clean):
                        answer_chunks.append((i + 1, item, session_id))  # rank 是 1-based
            
            if not answer_chunks:
                stats['no_gold'] += 1
                continue
            
            # 模擬 run_generation.py 的日期排序邏輯
            # 將 Top-K 按 Timestamp 排序
            items_with_dates = []
            for item in ranked_items:
                corpus_id = item.get('corpus_id', '')
                timestamp = item.get('timestamp', '')
                
                if timestamp:
                    date_str = timestamp
                else:
                    # 從 corpus_id 推斷日期
                    converted_corpus_id = corpus_id.replace('noans_', 'answer_')
                    parts = converted_corpus_id.split('_')
                    if len(parts) > 2:
                        session_id = '_'.join(parts[1:-1])
                    else:
                        session_id = parts[1] if len(parts) > 1 else converted_corpus_id
                    date_str = corpusid2date.get(session_id, '')
                
                if date_str:
                    items_with_dates.append((date_str, item))
            
            # 按日期排序（早的在前面，晚的在後面）
            sorted_items = sorted(items_with_dates, key=lambda x: parse_date(x[0]))
            
            # 對於「單答案 turn」的問題，每個答案 session 應該只有 1 個答案 chunk
            # 但由於檢索是 turn 級別的，可能還會檢索到同一個 session 的其他 turn（非答案 turn）
            # 所以我們只關注答案 turn 的位置
            
            # 計算答案 chunks 在排序後的位置
            answer_positions = []
            for rank, item, session_id in answer_chunks:
                # 找出這個 chunk 在排序後的位置
                for i, (date_str, sorted_item) in enumerate(sorted_items):
                    if sorted_item['corpus_id'] == item['corpus_id']:
                        # 正規化位置 (0.0 = 最早/最上面, 1.0 = 最晚/最下面)
                        if len(sorted_items) > 1:
                            date_position_norm = i / (len(sorted_items) - 1)
                        else:
                            date_position_norm = 0.0
                        answer_positions.append(date_position_norm)
                        break
            
            if not answer_positions:
                continue
            
            # 對於單答案 turn 問題，如果有多個答案 session，使用平均位置
            # 如果只有 1 個答案 session，就只有 1 個位置
            date_position = sum(answer_positions) / len(answer_positions)
            
            # 計算答案 session 數量
            answer_session_set = set()
            for rank, item, session_id in answer_chunks:
                answer_session_set.add(session_id)
            evidence_count = len(answer_session_set)  # 答案 session 數量
            
            data.append({
                'question_id': qid,
                'question_type': qid2gold[qid]['question_type'],
                'date_position': date_position,  # 位置（單 turn 問題，每個 session 只有 1 個 turn）
                'answer_chunk_count': len(answer_chunks),  # 答案 chunks 數量（應該等於 evidence_count）
                'evidence_count': evidence_count,  # 答案 session 數量
                'is_correct': 1 if is_correct else 0
            })
            stats['success'] += 1
    
    # 打印統計信息
    print(f"\n處理統計:")
    print(f"  總問題數: {stats['total']}")
    print(f"  無評估結果: {stats['no_eval']}")
    print(f"  無數據文件: {stats['no_data']}")
    print(f"  多答案 Turn（已過濾）: {stats.get('multi_turn', 0)}")
    print(f"  多答案 Session（已過濾）: {stats.get('multi_session', 0)}")
    print(f"  無答案 Chunk (Retrieval Failure): {stats['no_gold']}")
    print(f"  成功分析（單 Session + 單 Turn）: {stats['success']}")
    
    df = pd.DataFrame(data)
    return df

def plot_analysis(df, output_dir='analysis_RAG'):
    """生成位置與 Accuracy 關係的圖表"""
    
    if len(df) == 0:
        print("⚠️  沒有數據可分析")
        return
    
    # 準備分桶：將日期位置分為 5 等份
    df['date_pos_bin'] = pd.cut(df['date_position'], bins=5, 
                                labels=['Top (Oldest)', '20-40%', 'Middle', '60-80%', 'Bottom (Newest)'])
    
    # 對於單 session 問題，不需要區分 evidence_type
    # 設定繪圖風格
    sns.set_style("whitegrid")
    
    # --- 圖表 1: 平均位置 vs Accuracy ---
    plt.figure(figsize=(10, 6))
    pos_acc = df.groupby('date_pos_bin')['is_correct'].mean()
    pos_count = df.groupby('date_pos_bin')['is_correct'].count()
    
    bars = plt.bar(range(len(pos_acc)), pos_acc.values, color='#3498db', alpha=0.8)
    plt.xticks(range(len(pos_acc)), pos_acc.index, rotation=45, ha='right')
    plt.ylabel('Accuracy', fontsize=12)
    plt.xlabel('Position in Prompt (Oldest → Newest)', fontsize=12)
    plt.title('Impact of Evidence Position (Single Session, Single Turn)', fontsize=14, fontweight='bold')
    plt.ylim(0, 1.1)
    plt.grid(axis='y', alpha=0.3)
    
    # 添加數量標籤
    for i, (bar, count) in enumerate(zip(bars, pos_count.values)):
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2., height + 0.02,
                f'{height:.2f}\n(n={count})',
                ha='center', va='bottom', fontsize=9)
    
    plt.tight_layout()
    output_file = f'{output_dir}/date_position_vs_accuracy.png'
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"\n✅ 已生成: {output_file}")
    plt.close()
    
    print("\n解讀:")
    print("  - 如果呈現 U 型 (中間低兩邊高)，代表發生 Lost in the Middle")
    print("  - 如果右邊特別高，代表 Recency Bias（靠近 question 的位置表現更好）")
    print("  - 如果左邊特別高，代表 Primacy Bias（在 prompt 開頭表現更好）")
    
    # --- 圖表 2: 按問題類型分組 ---
    if 'question_type' in df.columns:
        question_types = df['question_type'].unique()
        if len(question_types) > 1:
            fig, axes = plt.subplots(1, len(question_types), figsize=(5*len(question_types), 6))
            if len(question_types) == 1:
                axes = [axes]
            
            for idx, qtype in enumerate(sorted(question_types)):
                ax = axes[idx]
                df_qtype = df[df['question_type'] == qtype]
                df_qtype['date_pos_bin'] = pd.cut(df_qtype['date_position'], bins=5, 
                                                  labels=['Top', '20-40%', 'Middle', '60-80%', 'Bottom'])
                
                pos_acc = df_qtype.groupby('date_pos_bin')['is_correct'].mean()
                pos_count = df_qtype.groupby('date_pos_bin')['is_correct'].count()
                
                bars = ax.bar(range(len(pos_acc)), pos_acc.values, color='#3498db', alpha=0.8)
                ax.set_xticks(range(len(pos_acc)))
                ax.set_xticklabels(pos_acc.index, rotation=45, ha='right')
                ax.set_ylabel('Accuracy', fontsize=12)
                ax.set_xlabel('Position in Prompt', fontsize=12)
                ax.set_title(f'{qtype}\n(n={len(df_qtype)})', fontsize=12, fontweight='bold')
                ax.set_ylim(0, 1.1)
                ax.grid(axis='y', alpha=0.3)
                
                # 添加數量標籤
                for i, (bar, count) in enumerate(zip(bars, pos_count.values)):
                    height = bar.get_height()
                    ax.text(bar.get_x() + bar.get_width()/2., height + 0.02,
                           f'{height:.2f}\n(n={count})',
                           ha='center', va='bottom', fontsize=8)
            
            plt.tight_layout()
            output_file2 = f'{output_dir}/date_position_vs_accuracy_by_qtype.png'
            plt.savefig(output_file2, dpi=300, bbox_inches='tight')
            print(f"✅ 已生成: {output_file2}")
            plt.close()
    
    # 打印統計摘要
    print("\n" + "="*80)
    print("統計摘要")
    print("="*80)
    print(f"\n總問題數: {len(df)}")
    print(f"平均 Accuracy: {df['is_correct'].mean():.3f}")
    print(f"\n按位置分組的 Accuracy:")
    for pos_bin in sorted(df['date_pos_bin'].cat.categories):
        df_pos = df[df['date_pos_bin'] == pos_bin]
        if len(df_pos) > 0:
            acc = df_pos['is_correct'].mean()
            count = len(df_pos)
            print(f"  {pos_bin}: {acc:.3f} (n={count})")

def main():
    if len(sys.argv) < 4:
        print("用法: python3 analyze_date_position_accuracy.py <retrieval_file> <eval_file> <data_file> [top_k] [output_dir]")
        print("\n範例:")
        print("  python3 analyze_date_position_accuracy.py \\")
        print("    retrieval_logs/.../retrievallog_turn_flat-stella \\")
        print("    generation_logs/.../eval-results-gpt-4o-mini \\")
        print("    data/longmemeval_s_cleaned.json \\")
        print("    50 \\")
        print("    analysis_RAG/")
        sys.exit(1)
    
    retrieval_file = sys.argv[1]
    eval_file = sys.argv[2]
    data_file = sys.argv[3]
    top_k = int(sys.argv[4]) if len(sys.argv) > 4 else 50
    output_dir = sys.argv[5] if len(sys.argv) > 5 else 'analysis_RAG'
    
    print("="*80)
    print("分析日期排序後的位置與 Accuracy 的關係")
    print("（只分析：所有答案 session 都只有 1 個答案 turn 的問題）")
    print("="*80)
    print(f"\n輸入:")
    print(f"  Retrieval Log: {retrieval_file}")
    print(f"  Evaluation Log: {eval_file}")
    print(f"  Data File: {data_file}")
    print(f"  Top-K: {top_k}")
    print(f"  輸出目錄: {output_dir}")
    
    df = analyze_date_position_accuracy(retrieval_file, eval_file, data_file, top_k, output_dir)
    plot_analysis(df, output_dir)

if __name__ == '__main__':
    main()

