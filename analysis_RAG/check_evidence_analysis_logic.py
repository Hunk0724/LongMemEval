#!/usr/bin/env python3
"""
檢查多 Evidence vs 單 Evidence 的計算邏輯是否合理
"""

import json
import sys
from collections import defaultdict

def check_evidence_logic(retrieval_file, data_file, top_k=50):
    """檢查 evidence 分析邏輯"""
    
    # 載入數據
    qid2gold = {}
    with open(data_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
        for entry in data:
            qid = entry['question_id']
            qid2gold[qid] = {
                'answer_session_ids': entry.get('answer_session_ids', []),
                'evidence_count': len(entry.get('answer_session_ids', []))
            }
    
    # 統計
    stats = {
        'single_evidence': {'total': 0, 'all_in_topk': 0, 'partial_in_topk': 0, 'none_in_topk': 0},
        'multi_evidence': {'total': 0, 'all_in_topk': 0, 'partial_in_topk': 0, 'none_in_topk': 0}
    }
    
    multi_evidence_examples = []
    
    with open(retrieval_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            
            qid = entry['question_id']
            if qid not in qid2gold:
                continue
            
            answer_session_ids = set(qid2gold[qid]['answer_session_ids'])
            evidence_count = qid2gold[qid]['evidence_count']
            
            # 獲取 Top-K 檢索結果
            ranked_items = entry.get('retrieval_results', {}).get('ranked_items', [])[:top_k]
            
            # 找出所有 gold chunks
            gold_indices = []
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
                        gold_indices.append(i)
            
            # 分類統計
            if evidence_count == 1:
                stats['single_evidence']['total'] += 1
                if len(gold_indices) == 0:
                    stats['single_evidence']['none_in_topk'] += 1
                elif len(gold_indices) >= 1:
                    stats['single_evidence']['all_in_topk'] += 1
            else:
                stats['multi_evidence']['total'] += 1
                if len(gold_indices) == 0:
                    stats['multi_evidence']['none_in_topk'] += 1
                elif len(gold_indices) == evidence_count:
                    stats['multi_evidence']['all_in_topk'] += 1
                else:
                    stats['multi_evidence']['partial_in_topk'] += 1
                    # 記錄例子
                    if len(multi_evidence_examples) < 5:
                        multi_evidence_examples.append({
                            'qid': qid,
                            'evidence_count': evidence_count,
                            'found_count': len(gold_indices),
                            'gold_ranks': [idx + 1 for idx in gold_indices]
                        })
    
    return stats, multi_evidence_examples

def main():
    if len(sys.argv) < 3:
        print("用法: python3 check_evidence_analysis_logic.py <retrieval_file> <data_file> [top_k]")
        sys.exit(1)
    
    retrieval_file = sys.argv[1]
    data_file = sys.argv[2]
    top_k = int(sys.argv[3]) if len(sys.argv) > 3 else 50
    
    print("="*80)
    print("檢查多 Evidence vs 單 Evidence 的計算邏輯")
    print("="*80)
    
    stats, examples = check_evidence_logic(retrieval_file, data_file, top_k)
    
    print("\n📊 統計結果:")
    print("\n單 Evidence 問題:")
    s = stats['single_evidence']
    print(f"  總數: {s['total']}")
    print(f"  全部在 Top-K: {s['all_in_topk']} ({s['all_in_topk']/s['total']*100:.1f}%)" if s['total'] > 0 else "  全部在 Top-K: 0")
    print(f"  不在 Top-K: {s['none_in_topk']} ({s['none_in_topk']/s['total']*100:.1f}%)" if s['total'] > 0 else "  不在 Top-K: 0")
    
    print("\n多 Evidence 問題:")
    m = stats['multi_evidence']
    print(f"  總數: {m['total']}")
    if m['total'] > 0:
        print(f"  全部在 Top-K: {m['all_in_topk']} ({m['all_in_topk']/m['total']*100:.1f}%)")
        print(f"  部分在 Top-K: {m['partial_in_topk']} ({m['partial_in_topk']/m['total']*100:.1f}%)")
        print(f"  不在 Top-K: {m['none_in_topk']} ({m['none_in_topk']/m['total']*100:.1f}%)")
    
    print("\n💡 當前分析邏輯:")
    print("  - 對於單 evidence: 只分析排名最高的 gold chunk（合理）")
    print("  - 對於多 evidence: 只分析排名最高的 gold chunk（可能不完整）")
    print()
    print("⚠️  多 Evidence 問題的潛在問題:")
    print("  - 如果只分析排名最高的 evidence，可能忽略其他重要的 evidence")
    print("  - 例如：Rank 1 的 evidence 在 Top，但 Rank 5 的 evidence 在中間")
    print("  - 實際答錯可能是因為 Rank 5 的 evidence 位置不好")
    print()
    
    if examples:
        print("📋 多 Evidence 問題示例:")
        for ex in examples:
            print(f"  問題 {ex['qid']}: {ex['evidence_count']} 個 evidence，找到 {ex['found_count']} 個")
            print(f"    Gold Ranks: {ex['gold_ranks']}")
            print(f"    → 當前只分析 Rank {ex['gold_ranks'][0]}（排名最高的）")
    
    print("\n🔍 建議:")
    print("  1. 對於多 evidence 問題，可以考慮:")
    print("     - 分析所有 evidence 的平均 rank 和 position")
    print("     - 或者分析最差的 evidence（排名最低的）")
    print("     - 或者分別分析每個 evidence")
    print("  2. 在圖表中標註單 evidence vs 多 evidence")
    print("  3. 檢查多 evidence 問題是否更容易受位置效應影響")

if __name__ == '__main__':
    main()


