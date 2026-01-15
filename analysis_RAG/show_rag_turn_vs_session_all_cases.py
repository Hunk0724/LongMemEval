#!/usr/bin/env python3
"""
找出所有 RAG Turn vs Session 的對比案例：
1. RAG Turn 答對但 RAG Session 答錯（Info Loss）
2. RAG Turn 答錯但 RAG Session 答對（Structure Gain）

按問題類型分類，列出所有案例
"""

import json
import sys
import re
from collections import defaultdict

def load_question_types(data_file):
    """從原始數據集載入問題類型、問題內容和正確答案"""
    qtype_map = {}
    questions = {}
    with open(data_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
        for entry in data:
            qid = entry['question_id']
            qtype = entry.get('question_type', 'unknown')
            qtype_map[qid] = qtype
            questions[qid] = {
                'question': entry.get('question', ''),
                'question_type': qtype,
                'answer': entry.get('answer', ''),
                'answer_session_ids': entry.get('answer_session_ids', [])
            }
    return qtype_map, questions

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
                
                results[qid] = {
                    'is_correct': is_correct,
                    'llm_output': entry.get('hypothesis', entry.get('llm_output', '')),
                    'eval_reasoning': entry.get('eval_reasoning', entry.get('reasoning', ''))
                }
            except json.JSONDecodeError as e:
                print(f"Warning: Failed to parse line in {eval_file}: {e}", file=sys.stderr)
                continue
    return results

def load_generation_log(gen_file):
    """載入生成日誌"""
    results = {}
    with open(gen_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                qid = entry['question_id']
                results[qid] = {
                    'prompt': entry.get('prompt', ''),
                    'hypothesis': entry.get('hypothesis', ''),
                    'prompt_tokens': entry.get('tokens', {}).get('prompt_token_count', 
                                 entry.get('usage', {}).get('prompt_tokens', 0))
                }
            except json.JSONDecodeError:
                continue
    return results

def extract_con_sessions(prompt):
    """從 CoN prompt 中提取每個 session 的壓縮結果"""
    sessions = []
    
    # 匹配 Session 模式
    pattern = r'### Session (\d+):\s*\nSession Date: ([^\n]+)\s*\nSession Content:\s*\n\s*(\{.*?\})'
    matches = re.findall(pattern, prompt, re.DOTALL)
    
    for match in matches:
        session_num = match[0]
        session_date = match[1]
        session_content = match[2]
        
        # 解析 JSON
        try:
            content_json = json.loads(session_content)
            session_summary = content_json.get('session_summary', '')
            sessions.append({
                'num': session_num,
                'date': session_date,
                'summary': session_summary,
                'is_empty': session_summary.lower() in ['empty', '']
            })
        except json.JSONDecodeError:
            sessions.append({
                'num': session_num,
                'date': session_date,
                'summary': session_content,
                'is_empty': False
            })
    
    return sessions

def extract_retrieval_info(prompt):
    """從 prompt 中提取檢索信息（如果有）"""
    # 嘗試提取檢索到的文檔數量
    retrieval_pattern = r'Retrieved (\d+) documents?'
    match = re.search(retrieval_pattern, prompt, re.IGNORECASE)
    if match:
        return {'retrieved_count': int(match.group(1))}
    return {}

def main():
    if len(sys.argv) < 5:
        print("用法: python3 show_rag_turn_vs_session_all_cases.py <data_file> <turn_eval_file> <session_eval_file> <turn_gen_file> <session_gen_file> [output_file]")
        print("\n範例:")
        print("  python3 show_rag_turn_vs_session_all_cases.py \\")
        print("    data/longmemeval_s_cleaned.json \\")
        print("    generation_logs/.../turn/...eval-results-gpt-4o-mini \\")
        print("    generation_logs/.../session/...eval-results-gpt-4o-mini \\")
        print("    generation_logs/.../turn/...jsonl \\")
        print("    generation_logs/.../session/...jsonl \\")
        print("    rag_turn_vs_session_all_cases_analysis.md")
        sys.exit(1)
    
    data_file = sys.argv[1]
    turn_eval_file = sys.argv[2]
    session_eval_file = sys.argv[3]
    turn_gen_file = sys.argv[4]
    session_gen_file = sys.argv[5]
    output_file = sys.argv[6] if len(sys.argv) > 6 else 'analysis_RAG/rag_turn_vs_session_all_cases_analysis.md'
    
    # 載入數據
    print("載入數據...")
    qtype_map, questions = load_question_types(data_file)
    print("載入 RAG Turn 評估結果...")
    turn_results = load_eval_results(turn_eval_file)
    print("載入 RAG Session 評估結果...")
    session_results = load_eval_results(session_eval_file)
    print("載入 RAG Turn 生成日誌...")
    turn_logs = load_generation_log(turn_gen_file)
    print("載入 RAG Session 生成日誌...")
    session_logs = load_generation_log(session_gen_file)
    
    # 找出兩種類型的案例
    turn_success_session_fail = []  # B 類：Info Loss
    turn_fail_session_success = []  # C 類：Structure Gain
    
    for qid in turn_results:
        if qid not in session_results:
            continue
        
        turn_correct = turn_results[qid]['is_correct']
        session_correct = session_results[qid]['is_correct']
        
        if turn_correct and not session_correct:
            turn_success_session_fail.append(qid)
        elif not turn_correct and session_correct:
            turn_fail_session_success.append(qid)
    
    print(f"\n找到 {len(turn_success_session_fail)} 題 RAG Turn 答對但 RAG Session 答錯（Info Loss）")
    print(f"找到 {len(turn_fail_session_success)} 題 RAG Turn 答錯但 RAG Session 答對（Structure Gain）")
    
    # 按問題類型分類
    b_by_qtype = defaultdict(list)
    c_by_qtype = defaultdict(list)
    
    for qid in turn_success_session_fail:
        qtype = qtype_map.get(qid, 'unknown')
        b_by_qtype[qtype].append(qid)
    
    for qid in turn_fail_session_success:
        qtype = qtype_map.get(qid, 'unknown')
        c_by_qtype[qtype].append(qid)
    
    # 計算每個問題類型的總題數
    total_by_type = defaultdict(int)
    for qid in turn_results:
        if qid in session_results and qid in qtype_map:
            qtype = qtype_map[qid]
            total_by_type[qtype] += 1
    
    # 生成報告
    output_lines = []
    output_lines.append("# RAG Turn vs Session 對比案例分析")
    output_lines.append("")
    output_lines.append("## 目標問題類型統計")
    output_lines.append("")
    output_lines.append("### B. Info Loss (Turn✓ Session✗)")
    output_lines.append("")
    output_lines.append("| 問題類型 | Turn✓Session✗題數 | 該類型總題數 | 失敗比例 |")
    output_lines.append("|---------|-----------------|-------------|---------|")
    
    total_b = 0
    for qtype in sorted(b_by_qtype.keys()):
        qids = b_by_qtype[qtype]
        total = total_by_type.get(qtype, len(qids))
        percentage = (len(qids) / total * 100) if total > 0 else 0
        output_lines.append(f"| **{qtype}** | {len(qids)} | {total} | {percentage:.1f}% |")
        total_b += len(qids)
    
    total_all = sum(total_by_type.values())
    b_percentage = (total_b / total_all * 100) if total_all > 0 else 0
    output_lines.append("")
    output_lines.append(f"**總計**: {total_b} / {total_all} 題 ({b_percentage:.1f}%)")
    output_lines.append("")
    
    output_lines.append("### C. Structure Gain (Turn✗ Session✓)")
    output_lines.append("")
    output_lines.append("| 問題類型 | Turn✗Session✓題數 | 該類型總題數 | 成功比例 |")
    output_lines.append("|---------|-----------------|-------------|---------|")
    
    total_c = 0
    for qtype in sorted(c_by_qtype.keys()):
        qids = c_by_qtype[qtype]
        total = total_by_type.get(qtype, len(qids))
        percentage = (len(qids) / total * 100) if total > 0 else 0
        output_lines.append(f"| **{qtype}** | {len(qids)} | {total} | {percentage:.1f}% |")
        total_c += len(qids)
    
    c_percentage = (total_c / total_all * 100) if total_all > 0 else 0
    output_lines.append("")
    output_lines.append(f"**總計**: {total_c} / {total_all} 題 ({c_percentage:.1f}%)")
    output_lines.append("")
    output_lines.append("---")
    output_lines.append("")
    output_lines.append("## 分析說明")
    output_lines.append("")
    output_lines.append("本報告分析 RAG Turn 和 RAG Session 兩種粒度的對比，重點關注：")
    output_lines.append("")
    output_lines.append("1. **B. Info Loss (Turn✓ Session✗)**：Turn 粒度答對但 Session 粒度答錯")
    output_lines.append("   - 可能原因：Session 粒度檢索時丟失了關鍵的 turn-level 細節")
    output_lines.append("   - 或者：Session 粒度在生成時無法利用細粒度的上下文")
    output_lines.append("")
    output_lines.append("2. **C. Structure Gain (Turn✗ Session✓)**：Turn 粒度答錯但 Session 粒度答對")
    output_lines.append("   - 可能原因：Session 粒度提供了更好的結構化上下文")
    output_lines.append("   - 或者：Session 粒度避免了 turn-level 的噪音，提供了更清晰的整體視圖")
    output_lines.append("")
    output_lines.append("---")
    output_lines.append("")
    
    # B 類：Info Loss
    output_lines.append("## B. Info Loss (Turn✓ Session✗)")
    output_lines.append("")
    output_lines.append(f"**說明**: RAG+UF+CoN Turn 答對，但 RAG+UF+CoN Session 答錯")
    output_lines.append(f"**數量**: {total_b} 題")
    output_lines.append("")
    output_lines.append("---")
    output_lines.append("")
    
    for qtype in sorted(b_by_qtype.keys()):
        qids = b_by_qtype[qtype]
        output_lines.append(f"### {qtype} ({len(qids)} 題)")
        output_lines.append("")
        
        for idx, qid in enumerate(qids, 1):
            question_info = questions[qid]
            turn_result = turn_results[qid]
            session_result = session_results[qid]
            
            output_lines.append(f"#### 案例 {idx}: {qid}")
            output_lines.append("")
            
            # 問題內容
            output_lines.append("##### 問題內容")
            output_lines.append("")
            output_lines.append(question_info['question'])
            output_lines.append("")
            
            # 正確答案
            output_lines.append("##### 正確答案")
            output_lines.append("")
            answer = question_info.get('answer', '')
            if isinstance(answer, (list, dict)):
                output_lines.append("```json")
                output_lines.append(json.dumps(answer, indent=2, ensure_ascii=False))
                output_lines.append("```")
            else:
                output_lines.append(f"**{str(answer)}**")
            output_lines.append("")
            
            # 證據 Session IDs
            answer_session_ids = question_info.get('answer_session_ids', [])
            if answer_session_ids:
                output_lines.append("##### 證據 Session IDs")
                output_lines.append("")
                output_lines.append(", ".join(answer_session_ids))
                output_lines.append("")
            
            # Turn 結果
            output_lines.append("##### RAG+UF+CoN Turn 結果")
            output_lines.append("")
            output_lines.append("**狀態**: ✅ 正確")
            output_lines.append("")
            output_lines.append("**模型輸出**:")
            output_lines.append("```")
            turn_output = turn_result.get('llm_output', '')
            if len(turn_output) > 2000:
                turn_output = turn_output[:2000] + "\n...（已截斷）"
            output_lines.append(turn_output)
            output_lines.append("```")
            output_lines.append("")
            
            # Turn Prompt 信息
            if qid in turn_logs:
                turn_sessions = extract_con_sessions(turn_logs[qid]['prompt'])
                turn_tokens = turn_logs[qid].get('prompt_tokens', 0)
                output_lines.append("**Turn Prompt 信息**:")
                output_lines.append("")
                output_lines.append(f"- Sessions 數: {len(turn_sessions)}")
                output_lines.append(f"- Prompt Tokens: {turn_tokens:,}")
                output_lines.append("")
            
            # Session 結果
            output_lines.append("##### RAG+UF+CoN Session 結果")
            output_lines.append("")
            output_lines.append("**狀態**: ❌ 錯誤")
            output_lines.append("")
            output_lines.append("**模型輸出**:")
            output_lines.append("```")
            session_output = session_result.get('llm_output', '')
            if len(session_output) > 2000:
                session_output = session_output[:2000] + "\n...（已截斷）"
            output_lines.append(session_output)
            output_lines.append("```")
            output_lines.append("")
            
            # Session Prompt 信息
            if qid in session_logs:
                session_sessions = extract_con_sessions(session_logs[qid]['prompt'])
                session_tokens = session_logs[qid].get('prompt_tokens', 0)
                output_lines.append("**Session Prompt 信息**:")
                output_lines.append("")
                output_lines.append(f"- Sessions 數: {len(session_sessions)}")
                output_lines.append(f"- Prompt Tokens: {session_tokens:,}")
                output_lines.append("")
            
            # 分析
            output_lines.append("##### 分析：Info Loss")
            output_lines.append("")
            output_lines.append("**可能的失敗原因**（與 Session 粒度相關）:")
            output_lines.append("")
            output_lines.append("- [ ] 細粒度信息丟失：Session 粒度檢索時丟失了關鍵的 turn-level 細節")
            output_lines.append("- [ ] 上下文不完整：Session 粒度無法提供足夠的細粒度上下文")
            output_lines.append("- [ ] 檢索粒度不匹配：問題需要 turn-level 的特定信息，但 Session 粒度無法精確定位")
            output_lines.append("- [ ] 其他原因（請標註）")
            output_lines.append("")
            output_lines.append("---")
            output_lines.append("")
    
    # C 類：Structure Gain
    output_lines.append("## C. Structure Gain (Turn✗ Session✓)")
    output_lines.append("")
    output_lines.append(f"**說明**: RAG+UF+CoN Turn 答錯，但 RAG+UF+CoN Session 答對")
    output_lines.append(f"**數量**: {total_c} 題")
    output_lines.append("")
    output_lines.append("---")
    output_lines.append("")
    
    for qtype in sorted(c_by_qtype.keys()):
        qids = c_by_qtype[qtype]
        output_lines.append(f"### {qtype} ({len(qids)} 題)")
        output_lines.append("")
        
        for idx, qid in enumerate(qids, 1):
            question_info = questions[qid]
            turn_result = turn_results[qid]
            session_result = session_results[qid]
            
            output_lines.append(f"#### 案例 {idx}: {qid}")
            output_lines.append("")
            
            # 問題內容
            output_lines.append("##### 問題內容")
            output_lines.append("")
            output_lines.append(question_info['question'])
            output_lines.append("")
            
            # 正確答案
            output_lines.append("##### 正確答案")
            output_lines.append("")
            answer = question_info.get('answer', '')
            if isinstance(answer, (list, dict)):
                output_lines.append("```json")
                output_lines.append(json.dumps(answer, indent=2, ensure_ascii=False))
                output_lines.append("```")
            else:
                output_lines.append(f"**{str(answer)}**")
            output_lines.append("")
            
            # 證據 Session IDs
            answer_session_ids = question_info.get('answer_session_ids', [])
            if answer_session_ids:
                output_lines.append("##### 證據 Session IDs")
                output_lines.append("")
                output_lines.append(", ".join(answer_session_ids))
                output_lines.append("")
            
            # Turn 結果
            output_lines.append("##### RAG+UF+CoN Turn 結果")
            output_lines.append("")
            output_lines.append("**狀態**: ❌ 錯誤")
            output_lines.append("")
            output_lines.append("**模型輸出**:")
            output_lines.append("```")
            turn_output = turn_result.get('llm_output', '')
            if len(turn_output) > 2000:
                turn_output = turn_output[:2000] + "\n...（已截斷）"
            output_lines.append(turn_output)
            output_lines.append("```")
            output_lines.append("")
            
            # Turn Prompt 信息
            if qid in turn_logs:
                turn_sessions = extract_con_sessions(turn_logs[qid]['prompt'])
                turn_tokens = turn_logs[qid].get('prompt_tokens', 0)
                output_lines.append("**Turn Prompt 信息**:")
                output_lines.append("")
                output_lines.append(f"- Sessions 數: {len(turn_sessions)}")
                output_lines.append(f"- Prompt Tokens: {turn_tokens:,}")
                output_lines.append("")
            
            # Session 結果
            output_lines.append("##### RAG+UF+CoN Session 結果")
            output_lines.append("")
            output_lines.append("**狀態**: ✅ 正確")
            output_lines.append("")
            output_lines.append("**模型輸出**:")
            output_lines.append("```")
            session_output = session_result.get('llm_output', '')
            if len(session_output) > 2000:
                session_output = session_output[:2000] + "\n...（已截斷）"
            output_lines.append(session_output)
            output_lines.append("```")
            output_lines.append("")
            
            # Session Prompt 信息
            if qid in session_logs:
                session_sessions = extract_con_sessions(session_logs[qid]['prompt'])
                session_tokens = session_logs[qid].get('prompt_tokens', 0)
                output_lines.append("**Session Prompt 信息**:")
                output_lines.append("")
                output_lines.append(f"- Sessions 數: {len(session_sessions)}")
                output_lines.append(f"- Prompt Tokens: {session_tokens:,}")
                output_lines.append("")
            
            # 分析
            output_lines.append("##### 分析：Structure Gain")
            output_lines.append("")
            output_lines.append("**可能的成功原因**（與 Session 粒度相關）:")
            output_lines.append("")
            output_lines.append("- [ ] 結構化上下文：Session 粒度提供了更好的結構化上下文，有助於理解整體語境")
            output_lines.append("- [ ] 噪音過濾：Session 粒度避免了 turn-level 的噪音，提供了更清晰的整體視圖")
            output_lines.append("- [ ] 語義完整性：Session 粒度保持了對話的語義完整性，有助於正確理解")
            output_lines.append("- [ ] 其他原因（請標註）")
            output_lines.append("")
            output_lines.append("---")
            output_lines.append("")
    
    # 寫入文件
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(output_lines))
    
    print(f"\n詳細分析已保存至: {output_file}")
    print(f"\nB 類 (Info Loss): {total_b} 題")
    for qtype in sorted(b_by_qtype.keys()):
        qids = b_by_qtype[qtype]
        total = total_by_type.get(qtype, len(qids))
        percentage = (len(qids) / total * 100) if total > 0 else 0
        print(f"  {qtype}: {len(qids)} / {total} 題 ({percentage:.1f}%)")
    
    print(f"\nC 類 (Structure Gain): {total_c} 題")
    for qtype in sorted(c_by_qtype.keys()):
        qids = c_by_qtype[qtype]
        total = total_by_type.get(qtype, len(qids))
        percentage = (len(qids) / total * 100) if total > 0 else 0
        print(f"  {qtype}: {len(qids)} / {total} 題 ({percentage:.1f}%)")

if __name__ == '__main__':
    main()

