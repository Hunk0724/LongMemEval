#!/usr/bin/env python3
"""
找出所有 CoT 答對但 CoN 答錯的案例，按問題類型分類
分析 CoN 獨立處理每一段導致跨段落關聯遺失的問題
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

def extract_cot_sessions(prompt):
    """從 CoT prompt 中提取每個 session 的信息（僅用於統計）"""
    sessions = []
    
    # 匹配 Session 模式
    pattern = r'### Session (\d+):\s*\nSession Date: ([^\n]+)\s*\nSession Content:\s*\n(.*?)(?=\n\n###|\nCurrent Date:)'
    matches = re.findall(pattern, prompt, re.DOTALL)
    
    for match in matches:
        session_num = match[0]
        session_date = match[1]
        sessions.append({
            'num': session_num,
            'date': session_date
        })
    
    return sessions

def main():
    if len(sys.argv) < 5:
        print("用法: python3 show_cot_success_con_fail_all_cases.py <data_file> <cot_eval_file> <con_eval_file> <cot_gen_file> <con_gen_file> [output_file]")
        print("\n範例:")
        print("  python3 show_cot_success_con_fail_all_cases.py \\")
        print("    data/longmemeval_oracle.json \\")
        print("    generation_logs/.../cot/...eval-results-gpt-4o-mini \\")
        print("    generation_logs/.../con/...eval-results-gpt-4o-mini \\")
        print("    generation_logs/.../cot/...jsonl \\")
        print("    generation_logs/.../con/...jsonl \\")
        print("    cot_success_con_fail_all_cases_analysis.md")
        sys.exit(1)
    
    data_file = sys.argv[1]
    cot_eval_file = sys.argv[2]
    con_eval_file = sys.argv[3]
    cot_gen_file = sys.argv[4]
    con_gen_file = sys.argv[5]
    output_file = sys.argv[6] if len(sys.argv) > 6 else 'analysis_oracle/cot_success_con_fail_all_cases_analysis.md'
    
    # 載入數據
    print("載入數據...")
    qtype_map, questions = load_question_types(data_file)
    print("載入 CoT 評估結果...")
    cot_results = load_eval_results(cot_eval_file)
    print("載入 CoN 評估結果...")
    con_results = load_eval_results(con_eval_file)
    print("載入 CoT 生成日誌...")
    cot_logs = load_generation_log(cot_gen_file)
    print("載入 CoN 生成日誌...")
    con_logs = load_generation_log(con_gen_file)
    
    # 找出 CoT 答對但 CoN 答錯的題目
    cot_success_con_fail = []
    for qid in cot_results:
        if qid not in con_results:
            continue
        
        cot_correct = cot_results[qid]['is_correct']
        con_correct = con_results[qid]['is_correct']
        qtype = qtype_map.get(qid, 'unknown')
        
        # CoT 答對但 CoN 答錯
        if cot_correct and not con_correct:
            cot_success_con_fail.append(qid)
    
    print(f"\n找到 {len(cot_success_con_fail)} 題 CoT 答對但 CoN 答錯的案例")
    
    # 按問題類型分類
    by_qtype = defaultdict(list)
    for qid in cot_success_con_fail:
        qtype = qtype_map.get(qid, 'unknown')
        by_qtype[qtype].append(qid)
    
    # 計算每個問題類型的總題數
    total_by_type = defaultdict(int)
    for qid in cot_results:
        if qid in con_results and qid in qtype_map:
            qtype = qtype_map[qid]
            total_by_type[qtype] += 1
    
    # 生成報告
    output_lines = []
    output_lines.append("# CoT 答對但 CoN 答錯的案例分析")
    output_lines.append("")
    output_lines.append("## 目標問題類型統計")
    output_lines.append("")
    output_lines.append("| 問題類型 | CoT✓CoN✗題數 | 該類型總題數 | 失敗比例 |")
    output_lines.append("|---------|-------------|-------------|---------|")
    
    total_cases = 0
    for qtype in sorted(by_qtype.keys()):
        qids = by_qtype[qtype]
        total = total_by_type.get(qtype, len(qids))
        percentage = (len(qids) / total * 100) if total > 0 else 0
        output_lines.append(f"| **{qtype}** | {len(qids)} | {total} | {percentage:.1f}% |")
        total_cases += len(qids)
    
    total_all = sum(total_by_type.values())
    overall_percentage = (total_cases / total_all * 100) if total_all > 0 else 0
    output_lines.append("")
    output_lines.append(f"**總計**: {total_cases} / {total_all} 題 ({overall_percentage:.1f}%)")
    output_lines.append("")
    output_lines.append("---")
    output_lines.append("")
    output_lines.append("## 分析說明")
    output_lines.append("")
    output_lines.append("本報告分析 CoT 答對但 CoN 答錯的案例，重點關注 **CoN 獨立處理每一段，導致跨段落關聯遺失** 的問題。")
    output_lines.append("")
    output_lines.append("### 核心問題")
    output_lines.append("")
    output_lines.append("CoN 方法在處理每個 session 時，**獨立進行壓縮和摘要**，沒有考慮跨 session 的關聯性。")
    output_lines.append("這導致：")
    output_lines.append("")
    output_lines.append("1. **跨段落關聯遺失**：當答案需要整合多個 session 的信息時，CoN 可能無法正確關聯")
    output_lines.append("2. **上下文依賴缺失**：後續 session 的內容可能依賴前面 session 的上下文，但獨立處理會丟失這些依賴")
    output_lines.append("3. **時間序列關係模糊**：對於需要理解時間順序的問題，獨立處理可能無法保持正確的時間關係")
    output_lines.append("")
    output_lines.append("---")
    output_lines.append("")
    
    # 對每個問題類型，列出所有案例
    for qtype in sorted(by_qtype.keys()):
        qids = by_qtype[qtype]
        output_lines.append(f"## {qtype} ({len(qids)} 題)")
        output_lines.append("")
        
        for idx, qid in enumerate(qids, 1):
            question_info = questions[qid]
            
            output_lines.append(f"### 案例 {idx}: {qid}")
            output_lines.append("")
            
            # 問題內容
            output_lines.append("#### 問題內容")
            output_lines.append("")
            output_lines.append(question_info['question'])
            output_lines.append("")
            
            # 正確答案
            output_lines.append("#### 正確答案")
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
                output_lines.append("#### 證據 Session IDs")
                output_lines.append("")
                output_lines.append(", ".join(answer_session_ids))
                output_lines.append("")
            
            # CoT 結果
            output_lines.append("#### CoT 結果")
            output_lines.append("")
            output_lines.append("**狀態**: ✅ 正確")
            output_lines.append("")
            output_lines.append("**模型輸出**:")
            output_lines.append("```")
            if qid in cot_results:
                cot_output = cot_results[qid]['llm_output']
                # 截斷過長的輸出
                if len(cot_output) > 2000:
                    cot_output = cot_output[:2000] + "\n...（已截斷）"
                output_lines.append(cot_output)
            else:
                output_lines.append("（無輸出）")
            output_lines.append("```")
            output_lines.append("")
            
            # CoT Prompt 信息
            if qid in cot_logs:
                cot_sessions = extract_cot_sessions(cot_logs[qid]['prompt'])
                cot_tokens = cot_logs[qid].get('prompt_tokens', 0)
                output_lines.append("**CoT Prompt 信息**:")
                output_lines.append("")
                output_lines.append(f"- Sessions 數: {len(cot_sessions)}")
                output_lines.append(f"- Prompt Tokens: {cot_tokens:,} (包含 system prompt + 完整文本)")
                output_lines.append("")
            
            # CoN 結果
            output_lines.append("#### CoN 結果")
            output_lines.append("")
            output_lines.append("**狀態**: ❌ 錯誤")
            output_lines.append("")
            output_lines.append("**模型輸出**:")
            output_lines.append("```")
            if qid in con_results:
                con_output = con_results[qid]['llm_output']
                # 截斷過長的輸出
                if len(con_output) > 2000:
                    con_output = con_output[:2000] + "\n...（已截斷）"
                output_lines.append(con_output)
            else:
                output_lines.append("（無輸出）")
            output_lines.append("```")
            output_lines.append("")
            
            # CoN Prompt 信息
            if qid in con_logs:
                con_sessions = extract_con_sessions(con_logs[qid]['prompt'])
                con_tokens = con_logs[qid].get('prompt_tokens', 0)
                output_lines.append("**CoN Prompt 信息**:")
                output_lines.append("")
                output_lines.append(f"- Sessions 數: {len(con_sessions)}")
                output_lines.append(f"- Prompt Tokens: {con_tokens:,}")
                output_lines.append("")
                
                # CoN 壓縮後的 Sessions
                output_lines.append("**CoN 壓縮後的 Sessions**:")
                output_lines.append("")
                
                for session in con_sessions:
                    output_lines.append(f"**Session {session['num']}** ({session['date']}):")
                    output_lines.append("")
                    if session['is_empty']:
                        output_lines.append("*empty*")
                    else:
                        summary = session['summary']
                        # 截斷過長的摘要
                        if len(summary) > 1000:
                            summary = summary[:1000] + "\n...（已截斷）"
                        output_lines.append(summary)
                    output_lines.append("")
            
            # 分析：跨段落關聯遺失
            output_lines.append("#### 分析：跨段落關聯遺失")
            output_lines.append("")
            output_lines.append("**可能的失敗原因**（與 CoN 獨立處理相關）:")
            output_lines.append("")
            output_lines.append("- [ ] 跨 session 信息整合失敗：需要關聯多個 session 的信息，但 CoN 獨立處理導致關聯遺失")
            output_lines.append("- [ ] 上下文依賴缺失：後續 session 依賴前面 session 的上下文，但獨立壓縮丟失了依賴關係")
            output_lines.append("- [ ] 時間序列關係模糊：需要理解時間順序，但獨立處理無法保持正確的時間關係")
            output_lines.append("- [ ] 累積信息丟失：需要累積多個 session 的信息才能回答，但獨立處理無法累積")
            output_lines.append("- [ ] 其他原因（請標註）")
            output_lines.append("")
            output_lines.append("---")
            output_lines.append("")
    
    # 寫入文件
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(output_lines))
    
    print(f"\n詳細分析已保存至: {output_file}")
    print(f"\n共分析了 {len(by_qtype)} 個問題類型，{total_cases} 個案例")
    for qtype in sorted(by_qtype.keys()):
        qids = by_qtype[qtype]
        total = total_by_type.get(qtype, len(qids))
        percentage = (len(qids) / total * 100) if total > 0 else 0
        print(f"  {qtype}: {len(qids)} / {total} 題 ({percentage:.1f}%)")

if __name__ == '__main__':
    main()




