#!/usr/bin/env python3
"""
展示檢索日誌文件的結構示例
"""

import json
import sys

def show_retrieval_structure(retrieval_file, num_examples=2):
    """展示檢索日誌文件的結構"""
    
    with open(retrieval_file, 'r', encoding='utf-8') as f:
        for idx, line in enumerate(f):
            if idx >= num_examples:
                break
            
            data = json.loads(line)
            
            print("="*100)
            print(f"示例 {idx + 1}: Question ID = {data['question_id']}")
            print("="*100)
            
            # 基本信息
            print("\n【基本信息】")
            print(f"  問題類型: {data.get('question_type', 'N/A')}")
            print(f"  問題: {data.get('question', 'N/A')[:100]}...")
            print(f"  正確答案: {data.get('answer', 'N/A')}")
            print(f"  問題日期: {data.get('question_date', 'N/A')}")
            
            # Haystack 信息
            print(f"\n【Haystack 信息】")
            print(f"  Haystack sessions 數量: {len(data.get('haystack_sessions', []))}")
            print(f"  Haystack session IDs (前5個): {data.get('haystack_session_ids', [])[:5]}")
            print(f"  Answer session IDs: {data.get('answer_session_ids', [])}")
            
            # 檢索結果
            rr = data.get('retrieval_results', {})
            if rr:
                print(f"\n【檢索結果】")
                print(f"  查詢: {rr.get('query', 'N/A')[:100]}...")
                
                ranked_items = rr.get('ranked_items', [])
                print(f"  檢索結果總數: {len(ranked_items)}")
                
                print(f"\n  Top 5 檢索結果:")
                for i, item in enumerate(ranked_items[:5]):
                    print(f"    [{i+1}] corpus_id: {item.get('corpus_id', 'N/A')}")
                    print(f"         text: {item.get('text', 'N/A')[:80]}...")
                    print(f"         timestamp: {item.get('timestamp', 'N/A')}")
                
                # Metrics
                metrics = rr.get('metrics', {})
                if 'turn' in metrics:
                    turn_metrics = metrics['turn']
                    print(f"\n  【Turn 級別指標】")
                    for k in [5, 10, 30, 50]:
                        print(f"    Recall All@{k}: {turn_metrics.get(f'recall_all@{k}', 'N/A')}")
                        print(f"    Recall Any@{k}: {turn_metrics.get(f'recall_any@{k}', 'N/A')}")
                        print(f"    NDCG Any@{k}: {turn_metrics.get(f'ndcg_any@{k}', 'N/A')}")
                
                if 'session' in metrics:
                    session_metrics = metrics['session']
                    print(f"\n  【Session 級別指標】")
                    for k in [5, 10, 30, 50]:
                        print(f"    Recall All@{k}: {session_metrics.get(f'recall_all@{k}', 'N/A')}")
                        print(f"    Recall Any@{k}: {session_metrics.get(f'recall_any@{k}', 'N/A')}")
                        print(f"    NDCG Any@{k}: {session_metrics.get(f'ndcg_any@{k}', 'N/A')}")
            
            print("\n")

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("用法: python3 show_retrieval_structure.py <retrieval_log_file> [num_examples]")
        sys.exit(1)
    
    retrieval_file = sys.argv[1]
    num_examples = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    
    show_retrieval_structure(retrieval_file, num_examples)




