#!/usr/bin/env python3
"""
找出 RAG Turn vs Session 分類中的 B 類（Info Loss）和 C 類（Structure Gain）題目
生成詳細的分析報告，類似 both_fail_cases_analysis.md

分類：
B. Info Loss: RAG+UF+CoN Turn ✅ 對, RAG+UF+CoN Session ❌ 錯
C. Structure Gain: RAG+UF+CoN Turn ❌ 錯, RAG+UF+CoN Session ✅ 對
"""

import json
import sys
import os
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

def categorize_questions(turn_results, session_results):
    """將問題分成四類"""
    categories = {
        'A_Easy': [],           # 兩者都對
        'B_InfoLoss': [],       # Turn對 Session錯
        'C_StructureGain': [],  # Turn錯 Session對
        'D_Hard': []            # 兩者都錯
    }
    
    all_qids = set(turn_results.keys()) & set(session_results.keys())
    
    for qid in all_qids:
        turn_correct = turn_results[qid]['is_correct']
        session_correct = session_results[qid]['is_correct']
        
        if turn_correct and session_correct:
            categories['A_Easy'].append(qid)
        elif turn_correct and not session_correct:
            categories['B_InfoLoss'].append(qid)
        elif not turn_correct and session_correct:
            categories['C_StructureGain'].append(qid)
        else:
            categories['D_Hard'].append(qid)
    
    return categories

def main():
    if len(sys.argv) < 7:
        print("用法: python3 show_rag_turn_vs_session_categories.py <data_file> <turn_eval_file> <session_eval_file> <turn_gen_file> <session_gen_file> <output_file>")
        print("\n範例:")
        print("  python3 show_rag_turn_vs_session_categories.py \\")
        print("    data/longmemeval_s_cleaned.json \\")
        print("    generation_logs/.../rag_con_turn.eval-results \\")
        print("    generation_logs/.../rag_con_session.eval-results \\")
        print("    generation_logs/.../rag_con_turn.jsonl \\")
        print("    generation_logs/.../rag_con_session.jsonl \\")
        print("    analysis_RAG/rag_turn_vs_session_categories.md")
        sys.exit(1)
    
    data_file = sys.argv[1]
    turn_eval_file = sys.argv[2]
    session_eval_file = sys.argv[3]
    turn_gen_file = sys.argv[4]
    session_gen_file = sys.argv[5]
    output_file = sys.argv[6]
    
    # 載入數據
    print("載入數據...")
    qtype_map, questions = load_question_types(data_file)
    print("載入 Turn 評估結果...")
    turn_results = load_eval_results(turn_eval_file)
    print("載入 Session 評估結果...")
    session_results = load_eval_results(session_eval_file)
    print("載入 Turn 生成日誌...")
    turn_logs = load_generation_log(turn_gen_file)
    print("載入 Session 生成日誌...")
    session_logs = load_generation_log(session_gen_file)
    
    # 分類問題
    print("\n分類問題...")
    categories = categorize_questions(turn_results, session_results)
    
    print(f"\n分類統計:")
    print(f"  A. Easy (兩者都對): {len(categories['A_Easy'])}")
    print(f"  B. Info Loss (Turn對 Session錯): {len(categories['B_InfoLoss'])}")
    print(f"  C. Structure Gain (Turn錯 Session對): {len(categories['C_StructureGain'])}")
    print(f"  D. Hard (兩者都錯): {len(categories['D_Hard'])}")
    
    # 生成報告
    output_lines = []
    output_lines.append("# RAG Turn vs Session 分類分析")
    output_lines.append("")
    output_lines.append("## 分類統計")
    output_lines.append("")
    output_lines.append("| 分類 | Turn | Session | 數量 | 佔比 |")
    output_lines.append("|------|------|---------|------|------|")
    
    total = sum(len(qids) for qids in categories.values())
    for cat_key, cat_name, turn_status, session_status in [
        ('A_Easy', 'A. Easy', '✅ 對', '✅ 對'),
        ('B_InfoLoss', 'B. Info Loss', '✅ 對', '❌ 錯'),
        ('C_StructureGain', 'C. Structure Gain', '❌ 錯', '✅ 對'),
        ('D_Hard', 'D. Hard', '❌ 錯', '❌ 錯')
    ]:
        count = len(categories[cat_key])
        percentage = count / total * 100 if total > 0 else 0
        output_lines.append(f"| **{cat_name}** | {turn_status} | {session_status} | {count} | {percentage:.1f}% |")
    
    output_lines.append("")
    output_lines.append(f"**總計**: {total} 題")
    output_lines.append("")
    output_lines.append("---")
    output_lines.append("")
    
    # B 類：Info Loss (Turn對 Session錯)
    output_lines.append("## B. Info Loss (Turn對 Session錯)")
    output_lines.append("")
    output_lines.append(f"**說明**: RAG+UF+CoN Turn 答對，但 RAG+UF+CoN Session 答錯")
    output_lines.append(f"**數量**: {len(categories['B_InfoLoss'])} 題")
    output_lines.append("")
    output_lines.append("---")
    output_lines.append("")
    
    # 按問題類型分組
    b_by_type = defaultdict(list)
    for qid in categories['B_InfoLoss']:
        qtype = qtype_map.get(qid, 'unknown')
        b_by_type[qtype].append(qid)
    
    for qtype in sorted(b_by_type.keys()):
        qids = b_by_type[qtype]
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
            output_lines.append(f"{question_info['question']}")
            output_lines.append("")
            
            # 正確答案
            output_lines.append("##### 正確答案")
            output_lines.append("")
            answer = question_info.get('answer', 'N/A')
            if isinstance(answer, (list, dict)):
                output_lines.append("```json")
                output_lines.append(json.dumps(answer, indent=2, ensure_ascii=False))
                output_lines.append("```")
            else:
                output_lines.append(f"**{str(answer)}**")
            output_lines.append("")
            
            # Turn 結果
            output_lines.append("##### RAG+UF+CoN Turn 結果")
            output_lines.append("")
            output_lines.append("**狀態**: ✅ 正確")
            output_lines.append("")
            output_lines.append("**模型輸出**:")
            output_lines.append("```")
            turn_output = turn_result.get('llm_output', '')
            if len(turn_output) > 1000:
                output_lines.append(turn_output[:1000] + "\n...（已截斷）")
            else:
                output_lines.append(turn_output)
            output_lines.append("```")
            output_lines.append("")
            
            if turn_result.get('eval_reasoning'):
                output_lines.append("**評估理由**:")
                output_lines.append("")
                output_lines.append(turn_result['eval_reasoning'])
                output_lines.append("")
            
            # Turn Prompt 信息
            if qid in turn_logs:
                turn_tokens = turn_logs[qid].get('prompt_tokens', 0)
                turn_sessions = extract_con_sessions(turn_logs[qid]['prompt'])
                output_lines.append("**Turn Prompt 信息**:")
                output_lines.append("")
                output_lines.append(f"- Sessions 數: {len(turn_sessions)}")
                output_lines.append(f"- Prompt Tokens: {turn_tokens:,} (包含 system prompt + 完整文本)")
                output_lines.append("")
            
            # Session 結果
            output_lines.append("##### RAG+UF+CoN Session 結果")
            output_lines.append("")
            output_lines.append("**狀態**: ❌ 錯誤")
            output_lines.append("")
            output_lines.append("**模型輸出**:")
            output_lines.append("```")
            session_output = session_result.get('llm_output', '')
            if len(session_output) > 1000:
                output_lines.append(session_output[:1000] + "\n...（已截斷）")
            else:
                output_lines.append(session_output)
            output_lines.append("```")
            output_lines.append("")
            
            if session_result.get('eval_reasoning'):
                output_lines.append("**評估理由**:")
                output_lines.append("")
                output_lines.append(session_result['eval_reasoning'])
                output_lines.append("")
            
            # Session Prompt 信息
            if qid in session_logs:
                session_tokens = session_logs[qid].get('prompt_tokens', 0)
                session_sessions = extract_con_sessions(session_logs[qid]['prompt'])
                output_lines.append("**Session Prompt 信息**:")
                output_lines.append("")
                output_lines.append(f"- Sessions 數: {len(session_sessions)}")
                output_lines.append(f"- Prompt Tokens: {session_tokens:,} (包含 system prompt + 完整文本)")
                output_lines.append("")
                
                # 顯示 Session 壓縮結果
                if session_sessions:
                    output_lines.append("**Session 壓縮後的 Sessions**:")
                    output_lines.append("")
                    for sess in session_sessions:
                        if sess['is_empty']:
                            output_lines.append(f"**Session {sess['num']}** ({sess['date']}): *empty*")
                        else:
                            output_lines.append(f"**Session {sess['num']}** ({sess['date']}):")
                            output_lines.append("")
                            output_lines.append(f"{sess['summary']}")
                        output_lines.append("")
            
            output_lines.append("---")
            output_lines.append("")
    
    # C 類：Structure Gain (Turn錯 Session對)
    output_lines.append("## C. Structure Gain (Turn錯 Session對)")
    output_lines.append("")
    output_lines.append(f"**說明**: RAG+UF+CoN Turn 答錯，但 RAG+UF+CoN Session 答對")
    output_lines.append(f"**數量**: {len(categories['C_StructureGain'])} 題")
    output_lines.append("")
    output_lines.append("---")
    output_lines.append("")
    
    # 按問題類型分組
    c_by_type = defaultdict(list)
    for qid in categories['C_StructureGain']:
        qtype = qtype_map.get(qid, 'unknown')
        c_by_type[qtype].append(qid)
    
    for qtype in sorted(c_by_type.keys()):
        qids = c_by_type[qtype]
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
            output_lines.append(f"{question_info['question']}")
            output_lines.append("")
            
            # 正確答案
            output_lines.append("##### 正確答案")
            output_lines.append("")
            answer = question_info.get('answer', 'N/A')
            if isinstance(answer, (list, dict)):
                output_lines.append("```json")
                output_lines.append(json.dumps(answer, indent=2, ensure_ascii=False))
                output_lines.append("```")
            else:
                output_lines.append(f"**{str(answer)}**")
            output_lines.append("")
            
            # Turn 結果
            output_lines.append("##### RAG+UF+CoN Turn 結果")
            output_lines.append("")
            output_lines.append("**狀態**: ❌ 錯誤")
            output_lines.append("")
            output_lines.append("**模型輸出**:")
            output_lines.append("```")
            turn_output = turn_result.get('llm_output', '')
            if len(turn_output) > 1000:
                output_lines.append(turn_output[:1000] + "\n...（已截斷）")
            else:
                output_lines.append(turn_output)
            output_lines.append("```")
            output_lines.append("")
            
            if turn_result.get('eval_reasoning'):
                output_lines.append("**評估理由**:")
                output_lines.append("")
                output_lines.append(turn_result['eval_reasoning'])
                output_lines.append("")
            
            # Turn Prompt 信息
            if qid in turn_logs:
                turn_tokens = turn_logs[qid].get('prompt_tokens', 0)
                turn_sessions = extract_con_sessions(turn_logs[qid]['prompt'])
                output_lines.append("**Turn Prompt 信息**:")
                output_lines.append("")
                output_lines.append(f"- Sessions 數: {len(turn_sessions)}")
                output_lines.append(f"- Prompt Tokens: {turn_tokens:,} (包含 system prompt + 完整文本)")
                output_lines.append("")
            
            # Session 結果
            output_lines.append("##### RAG+UF+CoN Session 結果")
            output_lines.append("")
            output_lines.append("**狀態**: ✅ 正確")
            output_lines.append("")
            output_lines.append("**模型輸出**:")
            output_lines.append("```")
            session_output = session_result.get('llm_output', '')
            if len(session_output) > 1000:
                output_lines.append(session_output[:1000] + "\n...（已截斷）")
            else:
                output_lines.append(session_output)
            output_lines.append("```")
            output_lines.append("")
            
            if session_result.get('eval_reasoning'):
                output_lines.append("**評估理由**:")
                output_lines.append("")
                output_lines.append(session_result['eval_reasoning'])
                output_lines.append("")
            
            # Session Prompt 信息
            if qid in session_logs:
                session_tokens = session_logs[qid].get('prompt_tokens', 0)
                session_sessions = extract_con_sessions(session_logs[qid]['prompt'])
                output_lines.append("**Session Prompt 信息**:")
                output_lines.append("")
                output_lines.append(f"- Sessions 數: {len(session_sessions)}")
                output_lines.append(f"- Prompt Tokens: {session_tokens:,} (包含 system prompt + 完整文本)")
                output_lines.append("")
                
                # 顯示 Session 壓縮結果
                if session_sessions:
                    output_lines.append("**Session 壓縮後的 Sessions**:")
                    output_lines.append("")
                    for sess in session_sessions:
                        if sess['is_empty']:
                            output_lines.append(f"**Session {sess['num']}** ({sess['date']}): *empty*")
                        else:
                            output_lines.append(f"**Session {sess['num']}** ({sess['date']}):")
                            output_lines.append("")
                            output_lines.append(f"{sess['summary']}")
                        output_lines.append("")
            
            output_lines.append("---")
            output_lines.append("")
    
    # 寫入文件
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(output_lines))
    
    print(f"\n✅ 分析報告已保存: {output_file}")

if __name__ == '__main__':
    main()

