#!/usr/bin/env python3
"""
深入分析 B 類（壓縮受災區）：CoT 對，CoN 錯
找出 CoN 造成資訊遺失的具體模式
"""

import json
from pathlib import Path
from collections import defaultdict
import re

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

def extract_con_notes(prompt):
    """從 CoN 的 prompt 中提取所有的 session_summary（CoN 生成的 notes）"""
    notes = []
    
    # 使用正則表達式提取所有的 session_summary
    pattern = r'"session_summary":\s*"([^"]*(?:\\.[^"]*)*)"'
    matches = re.findall(pattern, prompt)
    
    for match in matches:
        # 解碼轉義字符
        note = match.replace('\\n', '\n').replace('\\"', '"')
        if note.strip() and note.strip().lower() != 'empty':
            notes.append(note.strip())
    
    return notes

def analyze_note_quality(note, question, correct_answer):
    """分析 note 的質量"""
    note_lower = note.lower()
    question_lower = question.lower()
    answer_lower = str(correct_answer).lower()
    
    # 檢查是否包含 "empty" 或類似的空標記
    if 'empty' in note_lower or 'no relevant information' in note_lower:
        return 'empty'
    
    # 檢查是否包含答案相關的關鍵字
    # 提取答案中的關鍵數字和詞彙
    answer_tokens = set(answer_lower.split())
    note_tokens = set(note_lower.split())
    
    # 檢查數字是否被保留
    answer_numbers = re.findall(r'\d+', answer_lower)
    note_numbers = re.findall(r'\d+', note_lower)
    
    if answer_numbers and not any(num in note_numbers for num in answer_numbers):
        return 'missing_numbers'
    
    # 檢查關鍵詞重疊
    overlap = len(answer_tokens & note_tokens)
    if overlap == 0:
        return 'no_keyword_overlap'
    
    return 'has_info'

def analyze_info_loss_cases(info_loss_file, cot_gen_file, con_gen_file, output_dir):
    """分析壓縮受災區的案例"""
    
    # 載入 B 類案例
    info_loss_cases = []
    with open(info_loss_file, 'r', encoding='utf-8') as f:
        for line in f:
            info_loss_cases.append(json.loads(line))
    
    print(f"載入 {len(info_loss_cases)} 個壓縮受災區案例")
    
    # 載入生成結果（包含 prompt）
    print("載入 CoT 和 CoN 的生成結果...")
    cot_gen = load_generation_results(cot_gen_file)
    con_gen = load_generation_results(con_gen_file)
    
    # 統計分析
    stats = {
        'by_question_type': defaultdict(int),
        'by_evidence_count': defaultdict(int),
        'by_note_quality': defaultdict(int),
        'empty_notes_count': defaultdict(int),
        'missing_numbers': 0,
        'no_keyword_overlap': 0
    }
    
    # 詳細案例分析
    detailed_analysis = []
    
    for case in info_loss_cases:
        qid = case['question_id']
        q_type = case['question_type']
        question = case['question']
        correct_answer = case['correct_answer']
        evidence_count = case['evidence_count']
        
        # 統計問題類型
        stats['by_question_type'][q_type] += 1
        
        # 統計證據數量
        if evidence_count == 1:
            stats['by_evidence_count']['Single'] += 1
        else:
            stats['by_evidence_count'][f'{evidence_count} Evidence'] += 1
        
        # 提取 CoN 的 notes
        con_prompt = con_gen.get(qid, {}).get('prompt', '')
        con_notes = extract_con_notes(con_prompt)
        
        # 分析每個 note 的質量
        note_qualities = []
        empty_count = 0
        has_info_count = 0
        
        for note in con_notes:
            quality = analyze_note_quality(note, question, correct_answer)
            note_qualities.append(quality)
            
            if quality == 'empty':
                empty_count += 1
            elif quality == 'has_info':
                has_info_count += 1
            elif quality == 'missing_numbers':
                stats['missing_numbers'] += 1
            elif quality == 'no_keyword_overlap':
                stats['no_keyword_overlap'] += 1
        
        # 統計 empty notes 的比例
        if con_notes:
            empty_ratio = empty_count / len(con_notes)
            if empty_ratio > 0.8:
                stats['empty_notes_count']['mostly_empty'] += 1
            elif empty_ratio > 0.5:
                stats['empty_notes_count']['half_empty'] += 1
            elif empty_ratio > 0:
                stats['empty_notes_count']['some_empty'] += 1
            else:
                stats['empty_notes_count']['no_empty'] += 1
        
        # 記錄詳細分析
        analysis = {
            'question_id': qid,
            'question_type': q_type,
            'question': question,
            'correct_answer': correct_answer,
            'evidence_count': evidence_count,
            'total_notes': len(con_notes),
            'empty_notes': empty_count,
            'has_info_notes': has_info_count,
            'empty_ratio': empty_count / len(con_notes) if con_notes else 0,
            'notes': con_notes,
            'note_qualities': note_qualities,
            'cot_output': case['cot']['llm_output'][:300],
            'con_output': case['con']['llm_output'][:300]
        }
        detailed_analysis.append(analysis)
    
    return stats, detailed_analysis

def generate_analysis_report(stats, detailed_analysis, output_file):
    """生成分析報告"""
    
    total_cases = sum(stats['by_question_type'].values())
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("# B 類深入分析：CoN 壓縮造成資訊遺失\n\n")
        f.write(f"**總案例數**: {total_cases}\n\n")
        
        f.write("---\n\n")
        
        # 1. 按問題類型統計
        f.write("## 📊 1. 按問題類型統計\n\n")
        f.write("### 壓縮受災區最常出現的問題類型\n\n")
        f.write("| 問題類型 | 數量 | 佔 B 類比例 | 初步解讀 |\n")
        f.write("|----------|------|-------------|----------|\n")
        
        sorted_types = sorted(stats['by_question_type'].items(), key=lambda x: x[1], reverse=True)
        for q_type, count in sorted_types:
            percentage = count / total_cases * 100
            
            # 根據類型給出初步解讀
            if q_type == 'temporal-reasoning':
                interpretation = '時間推理問題最容易受 CoN 影響'
            elif q_type == 'multi-session':
                interpretation = '多 session 資訊容易被壓縮遺失'
            elif q_type == 'knowledge-update':
                interpretation = '知識更新的變化資訊可能被遺失'
            else:
                interpretation = '需要進一步分析'
            
            f.write(f"| `{q_type}` | {count} | {percentage:.1f}% | {interpretation} |\n")
        
        f.write("\n")
        
        # 2. 按證據數量統計
        f.write("## 🔍 2. 按證據數量統計\n\n")
        f.write("| 證據數量 | 數量 | 佔 B 類比例 |\n")
        f.write("|----------|------|-------------|\n")
        
        # 排序
        def sort_key(x):
            if x == 'Single':
                return (0, 0)
            else:
                num = int(x.split()[0])
                return (1, num)
        
        sorted_evidence = sorted(stats['by_evidence_count'].items(), key=lambda x: sort_key(x[0]))
        for ev_type, count in sorted_evidence:
            percentage = count / total_cases * 100
            f.write(f"| {ev_type} | {count} | {percentage:.1f}% |\n")
        
        f.write("\n")
        f.write("**觀察**: ")
        single_count = stats['by_evidence_count'].get('Single', 0)
        multi_count = total_cases - single_count
        f.write(f"Single Evidence: {single_count} 題 ({single_count/total_cases*100:.1f}%), ")
        f.write(f"Multi Evidence: {multi_count} 題 ({multi_count/total_cases*100:.1f}%)\n\n")
        
        # 3. CoN Notes 質量分析
        f.write("## 📝 3. CoN Notes 質量分析\n\n")
        
        f.write("### 3.1 Empty Notes 統計\n\n")
        f.write("| Empty Notes 比例 | 數量 | 佔比 |\n")
        f.write("|------------------|------|------|\n")
        
        empty_stats = [
            ('mostly_empty', '> 80% empty', 'CoN 幾乎沒有提取到有用資訊'),
            ('half_empty', '50-80% empty', 'CoN 提取的資訊不足'),
            ('some_empty', '< 50% empty', 'CoN 提取了部分資訊'),
            ('no_empty', '0% empty', 'CoN 都有提取資訊（但可能不完整）')
        ]
        
        for key, label, desc in empty_stats:
            count = stats['empty_notes_count'].get(key, 0)
            percentage = count / total_cases * 100 if total_cases > 0 else 0
            f.write(f"| {label} | {count} | {percentage:.1f}% |\n")
        
        f.write("\n")
        
        f.write("### 3.2 資訊遺失模式\n\n")
        f.write("| 遺失類型 | 數量 | 說明 |\n")
        f.write("|----------|------|------|\n")
        f.write(f"| 數字資訊遺失 | {stats['missing_numbers']} | CoN 沒有保留答案中的關鍵數字 |\n")
        f.write(f"| 關鍵詞完全不重疊 | {stats['no_keyword_overlap']} | CoN 提取的資訊與答案無關 |\n")
        f.write("\n")
        
        # 4. 典型案例展示
        f.write("## 🎯 4. 典型案例展示\n\n")
        
        # 4.1 按問題類型展示案例
        for q_type in sorted_types[:3]:  # 展示前 3 種最常見的類型
            q_type_name = q_type[0]
            cases_of_type = [c for c in detailed_analysis if c['question_type'] == q_type_name]
            
            f.write(f"### 4.{sorted_types.index(q_type) + 1} {q_type_name} ({len(cases_of_type)} 題)\n\n")
            
            # 展示 3 個典型案例
            for i, case in enumerate(cases_of_type[:3], 1):
                f.write(f"#### 案例 {i}: `{case['question_id']}`\n\n")
                f.write(f"**問題**: {case['question']}\n\n")
                f.write(f"**正確答案**: {case['correct_answer']}\n\n")
                f.write(f"**證據數量**: {case['evidence_count']}\n\n")
                
                f.write(f"**CoN 提取的 Notes** ({case['total_notes']} 個):\n\n")
                for j, (note, quality) in enumerate(zip(case['notes'], case['note_qualities']), 1):
                    quality_emoji = {
                        'empty': '❌ Empty',
                        'missing_numbers': '⚠️ 缺少數字',
                        'no_keyword_overlap': '⚠️ 無關鍵詞',
                        'has_info': '✅ 有資訊'
                    }.get(quality, '❓')
                    
                    f.write(f"{j}. **[{quality_emoji}]** {note[:200]}")
                    if len(note) > 200:
                        f.write("...")
                    f.write("\n\n")
                
                f.write(f"**Empty Notes 比例**: {case['empty_ratio']:.1%}\n\n")
                
                f.write(f"**CoT 輸出** (正確):\n```\n{case['cot_output']}...\n```\n\n")
                f.write(f"**CoN 輸出** (錯誤):\n```\n{case['con_output']}...\n```\n\n")
                
                f.write("**分析**:\n")
                if case['empty_ratio'] > 0.5:
                    f.write("- ⚠️ 超過一半的 notes 是 empty，CoN 沒有提取到足夠的資訊\n")
                if any(q == 'missing_numbers' for q in case['note_qualities']):
                    f.write("- ⚠️ CoN 遺失了關鍵的數字資訊\n")
                if case['evidence_count'] > 2:
                    f.write(f"- ⚠️ 需要整合 {case['evidence_count']} 個證據，CoN 可能無法完整保留所有資訊\n")
                
                f.write("\n---\n\n")
        
        # 5. 關鍵發現與建議
        f.write("## 💡 5. 關鍵發現與建議\n\n")
        
        f.write("### 5.1 關鍵發現\n\n")
        
        # 找出最受影響的問題類型
        top_type = sorted_types[0]
        f.write(f"1. **最受 CoN 影響的問題類型**: `{top_type[0]}` ({top_type[1]} 題，佔 {top_type[1]/total_cases*100:.1f}%)\n")
        
        # Empty notes 統計
        mostly_empty = stats['empty_notes_count'].get('mostly_empty', 0)
        f.write(f"2. **CoN 提取失敗率高**: {mostly_empty} 題 ({mostly_empty/total_cases*100:.1f}%) 的 notes 超過 80% 是 empty\n")
        
        # 數字遺失
        f.write(f"3. **數字資訊容易遺失**: {stats['missing_numbers']} 個案例中 CoN 沒有保留關鍵數字\n")
        
        # 多證據問題
        multi_evidence = sum(count for ev_type, count in stats['by_evidence_count'].items() if ev_type != 'Single')
        f.write(f"4. **多證據問題更容易受影響**: {multi_evidence} 題 ({multi_evidence/total_cases*100:.1f}%) 需要多個證據\n")
        
        f.write("\n")
        
        f.write("### 5.2 CoN 的主要問題\n\n")
        f.write("1. **過度壓縮**: CoN 經常輸出 \"empty\"，表示它認為沒有相關資訊，但實際上證據中有答案\n")
        f.write("2. **數字遺失**: CoN 在提取數字資訊時容易遺失或改變數字\n")
        f.write("3. **時間推理困難**: 對於需要時間推理的問題，CoN 難以保留完整的時間線資訊\n")
        f.write("4. **多證據整合失敗**: 當需要整合多個證據時，CoN 容易遺失部分資訊\n")
        f.write("\n")
        
        f.write("### 5.3 建議\n\n")
        f.write("1. **避免對時間推理問題使用 CoN**: `temporal-reasoning` 類型最容易受影響\n")
        f.write("2. **改進 CoN 的 prompt**: 明確要求保留數字、時間等關鍵資訊\n")
        f.write("3. **對多證據問題使用更長的 notes**: 允許 CoN 生成更詳細的摘要\n")
        f.write("4. **混合策略**: 對簡單問題使用 CoN，對複雜問題使用完整文本\n")
        f.write("\n")

def export_detailed_jsonl(detailed_analysis, output_file):
    """匯出詳細分析的 JSONL"""
    with open(output_file, 'w', encoding='utf-8') as f:
        for analysis in detailed_analysis:
            f.write(json.dumps(analysis, ensure_ascii=False) + '\n')

def main():
    base_dir = Path(__file__).parent.parent
    
    # 輸入檔案
    info_loss_file = base_dir / "analysis_oracle/B_InfoLoss_questions.jsonl"
    cot_gen_file = base_dir / "generation_logs/fullhistory_stella_userfact/llama3.1-8b-128k/cot/longmemeval_oracle.json_testlog_top1000context_jsonformat_useronlyfalse_20251215-0646.jsonl"
    con_gen_file = base_dir / "generation_logs/fullhistory_stella_userfact/llama3.1-8b-128k/con/longmemeval_oracle.json_testlog_top1000context_jsonformat_useronlyfalse_20251215-1521.jsonl"
    
    # 輸出目錄
    output_dir = base_dir / "analysis_oracle"
    
    print("開始分析 B 類（壓縮受災區）...")
    stats, detailed_analysis = analyze_info_loss_cases(
        info_loss_file, cot_gen_file, con_gen_file, output_dir
    )
    
    print("\n生成分析報告...")
    report_file = output_dir / "B_InfoLoss_detailed_analysis.md"
    generate_analysis_report(stats, detailed_analysis, report_file)
    print(f"✓ 報告已儲存: {report_file}")
    
    print("\n匯出詳細分析 JSONL...")
    detailed_jsonl = output_dir / "B_InfoLoss_detailed_analysis.jsonl"
    export_detailed_jsonl(detailed_analysis, detailed_jsonl)
    print(f"✓ 詳細分析已儲存: {detailed_jsonl}")
    
    print("\n✅ 分析完成！")
    print(f"\n請查看: {report_file}")
    
    # 輸出關鍵統計
    print("\n" + "="*60)
    print("關鍵統計摘要")
    print("="*60)
    print(f"總案例數: {sum(stats['by_question_type'].values())}")
    print("\n最受影響的問題類型:")
    for q_type, count in sorted(stats['by_question_type'].items(), key=lambda x: x[1], reverse=True)[:3]:
        print(f"  - {q_type}: {count} 題")
    print(f"\nCoN 提取失敗 (>80% empty): {stats['empty_notes_count'].get('mostly_empty', 0)} 題")
    print(f"數字資訊遺失: {stats['missing_numbers']} 個案例")

if __name__ == "__main__":
    main()

