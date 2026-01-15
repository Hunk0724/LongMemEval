#!/usr/bin/env python3
"""
將檢索日誌中一個問題的完整內容輸出到文件
"""

import json
import sys
from pathlib import Path

def export_retrieval_example(retrieval_file, output_file, question_id=None, index=0):
    """
    導出一個問題的完整檢索結果
    
    Args:
        retrieval_file: 檢索日誌文件路徑
        output_file: 輸出文件路徑
        question_id: 指定的問題 ID（如果為 None，則使用 index）
        index: 如果 question_id 為 None，使用第幾個問題（從 0 開始）
    """
    
    found = False
    target_data = None
    
    with open(retrieval_file, 'r', encoding='utf-8') as f:
        for idx, line in enumerate(f):
            data = json.loads(line)
            
            if question_id:
                if data.get('question_id') == question_id:
                    target_data = data
                    found = True
                    print(f"找到問題 ID: {question_id}")
                    break
            else:
                if idx == index:
                    target_data = data
                    found = True
                    print(f"使用第 {index + 1} 個問題 (ID: {data.get('question_id')})")
                    break
    
    if not found or not target_data:
        print(f"錯誤: 找不到指定的問題")
        if question_id:
            print(f"  問題 ID: {question_id}")
        else:
            print(f"  索引: {index}")
        sys.exit(1)
    
    # 將完整數據格式化輸出
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        # 寫入 Markdown 格式的報告
        f.write(f"# 檢索結果完整示例\n\n")
        f.write(f"**問題 ID**: `{target_data.get('question_id')}`\n\n")
        f.write(f"**問題類型**: `{target_data.get('question_type')}`\n\n")
        f.write(f"**問題**: {target_data.get('question')}\n\n")
        f.write(f"**正確答案**: {target_data.get('answer')}\n\n")
        f.write(f"**問題日期**: {target_data.get('question_date')}\n\n")
        
        f.write("---\n\n")
        
        # Haystack 信息
        f.write("## Haystack 信息\n\n")
        f.write(f"- **Haystack sessions 數量**: {len(target_data.get('haystack_sessions', []))}\n")
        f.write(f"- **Haystack session IDs 數量**: {len(target_data.get('haystack_session_ids', []))}\n")
        f.write(f"- **Answer session IDs**: {target_data.get('answer_session_ids', [])}\n\n")
        
        haystack_dates = target_data.get('haystack_dates', [])
        if haystack_dates:
            f.write(f"- **Haystack dates (前10個)**: {haystack_dates[:10]}\n\n")
        
        f.write("---\n\n")
        
        # 檢索結果
        rr = target_data.get('retrieval_results', {})
        if rr:
            f.write("## 檢索結果\n\n")
            
            # 查詢
            f.write(f"### 查詢\n\n")
            f.write(f"```\n{rr.get('query', 'N/A')}\n```\n\n")
            
            # Ranked items
            ranked_items = rr.get('ranked_items', [])
            f.write(f"### 檢索結果列表 (共 {len(ranked_items)} 個)\n\n")
            
            # 顯示前 20 個結果的詳細信息
            show_count = min(20, len(ranked_items))
            f.write(f"#### Top {show_count} 檢索結果\n\n")
            
            for i, item in enumerate(ranked_items[:show_count]):
                f.write(f"**[{i+1}] corpus_id**: `{item.get('corpus_id', 'N/A')}`\n\n")
                f.write(f"**timestamp**: `{item.get('timestamp', 'N/A')}`\n\n")
                f.write(f"**text**:\n\n")
                f.write(f"```\n{item.get('text', 'N/A')}\n```\n\n")
                f.write("---\n\n")
            
            if len(ranked_items) > show_count:
                f.write(f"*（還有 {len(ranked_items) - show_count} 個結果未顯示）*\n\n")
            
            # Metrics
            metrics = rr.get('metrics', {})
            
            if 'turn' in metrics:
                f.write("### Turn 級別指標\n\n")
                turn_metrics = metrics['turn']
                f.write("| k | Recall All | Recall Any | NDCG Any |\n")
                f.write("|---|------------|------------|----------|\n")
                for k in [1, 3, 5, 10, 30, 50]:
                    recall_all = turn_metrics.get(f'recall_all@{k}', 'N/A')
                    recall_any = turn_metrics.get(f'recall_any@{k}', 'N/A')
                    ndcg_any = turn_metrics.get(f'ndcg_any@{k}', 'N/A')
                    f.write(f"| {k} | {recall_all} | {recall_any} | {ndcg_any} |\n")
                f.write("\n")
            
            if 'session' in metrics:
                f.write("### Session 級別指標\n\n")
                session_metrics = metrics['session']
                f.write("| k | Recall All | Recall Any | NDCG Any |\n")
                f.write("|---|------------|------------|----------|\n")
                for k in [1, 3, 5, 10, 30, 50]:
                    recall_all = session_metrics.get(f'recall_all@{k}', 'N/A')
                    recall_any = session_metrics.get(f'recall_any@{k}', 'N/A')
                    ndcg_any = session_metrics.get(f'ndcg_any@{k}', 'N/A')
                    f.write(f"| {k} | {recall_all} | {recall_any} | {ndcg_any} |\n")
                f.write("\n")
        
        f.write("---\n\n")
        
        # 完整的 JSON 結構（用於參考）
        f.write("## 完整 JSON 結構\n\n")
        f.write("```json\n")
        json.dump(target_data, f, indent=2, ensure_ascii=False)
        f.write("\n```\n")
    
    print(f"\n✓ 已將完整檢索結果輸出到: {output_file}")
    print(f"  問題 ID: {target_data.get('question_id')}")
    print(f"  問題類型: {target_data.get('question_type')}")

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("用法:")
        print("  python3 export_retrieval_example.py <retrieval_file> <output_file> [question_id]")
        print("  python3 export_retrieval_example.py <retrieval_file> <output_file> --index <index>")
        print("\n範例:")
        print("  python3 export_retrieval_example.py retrieval_logs/.../file.jsonl output.md e47becba")
        print("  python3 export_retrieval_example.py retrieval_logs/.../file.jsonl output.md --index 0")
        sys.exit(1)
    
    retrieval_file = sys.argv[1]
    output_file = sys.argv[2]
    
    question_id = None
    index = 0
    
    if len(sys.argv) > 3:
        if sys.argv[3] == '--index':
            index = int(sys.argv[4]) if len(sys.argv) > 4 else 0
        else:
            question_id = sys.argv[3]
    
    export_retrieval_example(retrieval_file, output_file, question_id, index)


