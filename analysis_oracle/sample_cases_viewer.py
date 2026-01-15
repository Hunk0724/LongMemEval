#!/usr/bin/env python3
"""
隨機抽樣查看 B 類和 C 類的具體案例
幫助理解為什麼 CoT 和 CoN 會有不同的表現
"""

import json
import random
from pathlib import Path
import textwrap

def load_generation_results(gen_file):
    """載入生成結果（包含 prompt）"""
    results = {}
    with open(gen_file, 'r', encoding='utf-8') as f:
        for line in f:
            entry = json.loads(line)
            qid = entry['question_id']
            results[qid] = {
                'hypothesis': entry.get('hypothesis', ''),
                'prompt': entry.get('prompt', '')
            }
    return results

def extract_sessions_from_prompt(prompt):
    """從 prompt 中提取 session 內容"""
    import re
    
    # 提取所有 session
    sessions = []
    pattern = r'### Session \d+:\s*\nSession Date: ([^\n]+)\s*\nSession Content:\s*\n(.*?)(?=\n\n###|\nCurrent Date:)'
    matches = re.findall(pattern, prompt, re.DOTALL)
    
    for date, content in matches:
        sessions.append({
            'date': date,
            'content': content.strip()
        })
    
    return sessions

def print_case_comparison(case, cot_gen, con_gen, case_type):
    """打印單個案例的詳細對比"""
    
    qid = case['question_id']
    
    print("\n" + "="*100)
    print(f"案例 ID: {qid}")
    print(f"類型: {case_type}")
    print("="*100)
    
    # 基本資訊
    print(f"\n【問題類型】: {case['question_type']}")
    print(f"【證據數量】: {case['evidence_count']}")
    print(f"\n【問題】: {case['question']}")
    print(f"\n【正確答案】: {case['correct_answer']}")
    
    # CoT 結果
    print("\n" + "-"*100)
    print("【CoT 結果】")
    print("-"*100)
    print(f"✅ 正確" if case['cot']['is_correct'] else "❌ 錯誤")
    print(f"\n輸出:\n{textwrap.fill(case['cot']['llm_output'][:500], width=90)}")
    if len(case['cot']['llm_output']) > 500:
        print("...(已截斷)")
    
    # CoN 結果
    print("\n" + "-"*100)
    print("【CoN 結果】")
    print("-"*100)
    print(f"✅ 正確" if case['con']['is_correct'] else "❌ 錯誤")
    print(f"\n輸出:\n{textwrap.fill(case['con']['llm_output'][:500], width=90)}")
    if len(case['con']['llm_output']) > 500:
        print("...(已截斷)")
    
    # 提取 CoT 和 CoN 的 prompt
    cot_prompt = cot_gen.get(qid, {}).get('prompt', '')
    con_prompt = con_gen.get(qid, {}).get('prompt', '')
    
    # CoT 的 sessions
    cot_sessions = extract_sessions_from_prompt(cot_prompt)
    
    print("\n" + "-"*100)
    print(f"【CoT 的輸入】: {len(cot_sessions)} 個 sessions")
    print("-"*100)
    
    # 計算總長度
    total_length = sum(len(s['content']) for s in cot_sessions)
    print(f"總長度: {total_length:,} 字元")
    
    # 顯示前 3 個 sessions 的摘要
    for i, session in enumerate(cot_sessions[:3], 1):
        print(f"\nSession {i} ({session['date']}):")
        content_preview = session['content'][:200].replace('\n', ' ')
        print(f"  {content_preview}...")
        print(f"  長度: {len(session['content'])} 字元")
    
    if len(cot_sessions) > 3:
        print(f"\n... 還有 {len(cot_sessions) - 3} 個 sessions（已省略）")
    
    # CoN 的 notes
    import re
    pattern = r'"session_summary":\s*"([^"]*(?:\\.[^"]*)*)"'
    matches = re.findall(pattern, con_prompt)
    
    con_notes = []
    for match in matches:
        note = match.replace('\\n', '\n').replace('\\"', '"')
        if note.strip() and note.strip().lower() != 'empty':
            con_notes.append(note.strip())
    
    print("\n" + "-"*100)
    print(f"【CoN 的 Notes】: {len(matches)} 個 notes")
    print("-"*100)
    
    # 統計 empty notes
    empty_count = sum(1 for match in matches if 'empty' in match.lower())
    print(f"Empty notes: {empty_count}/{len(matches)} ({empty_count/len(matches)*100:.1f}%)")
    
    # 計算壓縮比
    notes_length = sum(len(note) for note in con_notes)
    compression_ratio = notes_length / total_length * 100 if total_length > 0 else 0
    print(f"壓縮比: {compression_ratio:.1f}% ({notes_length:,} / {total_length:,} 字元)")
    
    # 顯示所有 notes
    for i, note in enumerate(con_notes[:5], 1):
        print(f"\nNote {i}:")
        print(f"  {textwrap.fill(note[:200], width=90, initial_indent='  ', subsequent_indent='  ')}")
        if len(note) > 200:
            print("  ...")
    
    if len(con_notes) > 5:
        print(f"\n... 還有 {len(con_notes) - 5} 個 notes（已省略）")
    
    # 分析差異
    print("\n" + "-"*100)
    print("【分析】")
    print("-"*100)
    
    if case_type == "B_InfoLoss":
        print("⚠️ B 類（壓縮受災區）: CoT 對，CoN 錯")
        print("\n可能的原因:")
        
        # 檢查是否有數字
        import re
        answer_numbers = re.findall(r'\d+', str(case['correct_answer']))
        if answer_numbers:
            print(f"  1. 答案包含數字: {', '.join(answer_numbers)}")
            
            # 檢查 notes 中是否保留了這些數字
            notes_text = ' '.join(con_notes)
            preserved_numbers = [num for num in answer_numbers if num in notes_text]
            if len(preserved_numbers) < len(answer_numbers):
                print(f"     ❌ CoN 遺失了數字: {set(answer_numbers) - set(preserved_numbers)}")
        
        if case['question_type'] == 'temporal-reasoning':
            print(f"  2. 時間推理問題 - CoN 難以保留完整時間線")
        
        if case['evidence_count'] > 2:
            print(f"  3. 需要整合 {case['evidence_count']} 個證據 - CoN 可能遺失部分資訊")
        
        if empty_count > len(matches) * 0.3:
            print(f"  4. {empty_count} 個 empty notes - CoN 認為沒有相關資訊")
    
    elif case_type == "C_StructureGain":
        print("✅ C 類（結構獲益區）: CoT 錯，CoN 對")
        print("\n可能的原因:")
        
        if total_length > 20000:
            print(f"  1. CoT 文本過長 ({total_length:,} 字元) - 可能干擾 LLM")
            print(f"     CoN 壓縮到 {compression_ratio:.1f}% - 幫助 LLM 專注")
        
        if compression_ratio < 5:
            print(f"  2. 顯著的壓縮效果 ({compression_ratio:.1f}%) - 過濾了無關資訊")
        
        if case['evidence_count'] > 2:
            print(f"  3. CoN 幫忙整合了 {case['evidence_count']} 個證據")
        
        if empty_count < len(matches) * 0.2:
            print(f"  4. 大部分 notes 都有資訊 - CoN 成功提取")

def sample_and_compare(category, num_samples=3):
    """隨機抽樣並對比案例"""
    
    base_dir = Path(__file__).parent.parent
    
    # 載入案例
    cases_file = base_dir / f"analysis_oracle/{category}_questions.jsonl"
    cases = []
    with open(cases_file, 'r', encoding='utf-8') as f:
        for line in f:
            cases.append(json.loads(line))
    
    # 載入生成結果
    print("載入生成結果...")
    cot_gen_file = base_dir / "generation_logs/fullhistory_stella_userfact/llama3.1-8b-128k/cot/longmemeval_oracle.json_testlog_top1000context_jsonformat_useronlyfalse_20251215-0646.jsonl"
    con_gen_file = base_dir / "generation_logs/fullhistory_stella_userfact/llama3.1-8b-128k/con/longmemeval_oracle.json_testlog_top1000context_jsonformat_useronlyfalse_20251215-1521.jsonl"
    
    cot_gen = load_generation_results(cot_gen_file)
    con_gen = load_generation_results(con_gen_file)
    
    # 隨機抽樣
    sampled_cases = random.sample(cases, min(num_samples, len(cases)))
    
    print(f"\n從 {category} 中隨機抽取 {len(sampled_cases)} 個案例:")
    print(f"總共有 {len(cases)} 個案例")
    
    for case in sampled_cases:
        print_case_comparison(case, cot_gen, con_gen, category)
        
        # 詢問是否繼續
        print("\n" + "="*100)
        response = input("\n按 Enter 繼續下一個案例，輸入 'q' 退出，輸入 's' 跳過: ")
        if response.lower() == 'q':
            break
        elif response.lower() == 's':
            continue

def main():
    print("="*100)
    print("Oracle CoT vs CoN 案例查看器")
    print("="*100)
    
    while True:
        print("\n請選擇要查看的類別:")
        print("  1. B 類（壓縮受災區）- CoT 對，CoN 錯")
        print("  2. C 類（結構獲益區）- CoT 錯，CoN 對")
        print("  3. 對比查看（B 類和 C 類各抽一個）")
        print("  4. 退出")
        
        choice = input("\n請輸入選項 (1-4): ").strip()
        
        if choice == '1':
            num = input("要抽取幾個案例？(預設 3): ").strip()
            num = int(num) if num.isdigit() else 3
            sample_and_compare('B_InfoLoss', num)
        
        elif choice == '2':
            num = input("要抽取幾個案例？(預設 3): ").strip()
            num = int(num) if num.isdigit() else 3
            sample_and_compare('C_StructureGain', num)
        
        elif choice == '3':
            print("\n【B 類案例】")
            sample_and_compare('B_InfoLoss', 1)
            print("\n【C 類案例】")
            sample_and_compare('C_StructureGain', 1)
        
        elif choice == '4':
            print("\n再見！")
            break
        
        else:
            print("無效的選項，請重新輸入。")

if __name__ == "__main__":
    main()

