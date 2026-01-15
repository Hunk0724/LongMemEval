"""
LongMemEval Online Simulation - 主程式

模擬真實對話流，評估系統的「寫入成本 (Adaptation Cost)」與「即時可用性 (Freshness)」
"""

import os
import sys
import argparse
import json
from typing import Dict, Any
from tqdm import tqdm

# 將專案根目錄加入 Python Path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, project_root)

from src.simulation.online_session_loader import OnlineSessionLoader
from src.simulation.probing_trigger import ProbingTrigger
from src.simulation.memory_agent import MemoryAgent, NaiveRAG, LME_SOTA
from src.simulation.metrics_logger import MetricsLogger


def parse_args():
    """解析命令行參數"""
    parser = argparse.ArgumentParser(
        description="LongMemEval Online Simulation - 評估記憶系統的即時性能"
    )
    
    # 資料與輸出
    parser.add_argument('--data_path', type=str, required=True,
                       help='LME 資料檔案路徑（例如 data/longmemeval_s_cleaned.json）')
    parser.add_argument('--output_dir', type=str, default='./simulation_logs',
                       help='輸出目錄')
    parser.add_argument('--experiment_name', type=str, default='online_sim',
                       help='實驗名稱（用於檔案命名）')
    
    # 記憶方法
    parser.add_argument('--method', type=str, required=True,
                       choices=['naive_rag', 'lme_sota'],
                       help='記憶方法：naive_rag 或 lme_sota')
    
    # 模型配置
    parser.add_argument('--embedding_model', type=str, 
                       default='all-MiniLM-L6-v2',
                       help='Sentence Transformer 模型名稱')
    parser.add_argument('--llm_model', type=str, 
                       default='gpt-4o-mini',
                       help='LLM 模型名稱')
    parser.add_argument('--llm_api_key', type=str, default=None,
                       help='LLM API Key（若不指定則使用環境變數）')
    parser.add_argument('--llm_base_url', type=str, default=None,
                       help='LLM Base URL（若不指定則使用 localhost）')
    parser.add_argument('--judge_model', type=str, 
                       default='gpt-4o',
                       help='評估用的 Judge 模型（例如 gpt-4o）')
    
    # NaiveRAG 專用
    parser.add_argument('--chunk_by', type=str, default='session',
                       choices=['session', 'turn'],
                       help='NaiveRAG 的切塊粒度')
    
    # LME_SOTA 專用
    parser.add_argument('--use_icl', action='store_true',
                       help='LME_SOTA 是否使用 In-Context Learning')
    
    # 檢索配置
    parser.add_argument('--top_k', type=int, default=5,
                       help='檢索的 Top-K 數量')
    
    # 實驗配置
    parser.add_argument('--max_questions', type=int, default=None,
                       help='限制處理的問題數量（用於測試）')
    parser.add_argument('--question_type', type=str, default=None,
                       help='僅處理特定問題類型（例如 single_hop）')
    
    return parser.parse_args()


def create_memory_agent(args) -> MemoryAgent:
    """
    根據參數建立記憶代理
    
    Args:
        args: 命令行參數
        
    Returns:
        MemoryAgent: 記憶代理實例
    """
    llm_api_key = args.llm_api_key if args.llm_api_key else os.environ.get('OPENAI_API_KEY')
    
    if args.method == 'naive_rag':
        return NaiveRAG(
            embedding_model_name=args.embedding_model,
            llm_api_key=llm_api_key,
            llm_base_url=args.llm_base_url,
            llm_model_name=args.llm_model,
            chunk_by=args.chunk_by
        )
    
    elif args.method == 'lme_sota':
        return LME_SOTA(
            embedding_model_name=args.embedding_model,
            llm_api_key=llm_api_key,
            llm_base_url=args.llm_base_url,
            llm_model_name=args.llm_model,
            use_icl=args.use_icl
        )
    
    else:
        raise ValueError(f"Unknown method: {args.method}")


def evaluate_answer_with_judge(
    question: str,
    predicted_answer: str,
    expected_answer: str,
    judge_model: str,
    llm_api_key: str,
    llm_base_url: str = None
) -> float:
    """
    使用 GPT-4o Judge 評估答案的準確性
    
    Args:
        question: 問題
        predicted_answer: 預測答案
        expected_answer: 期望答案
        judge_model: Judge 模型名稱
        llm_api_key: API Key
        llm_base_url: Base URL
        
    Returns:
        float: 準確率分數（0-1）
    """
    from openai import OpenAI
    import backoff
    import openai
    
    client = OpenAI(
        api_key=llm_api_key if llm_api_key else "empty",
        base_url=llm_base_url if llm_base_url else "http://localhost:8001/v1"
    )
    
    # Judge Prompt
    judge_prompt = f"""You are an expert judge evaluating the quality of answers. 

Question: {question}

Expected Answer: {expected_answer}

Predicted Answer: {predicted_answer}

Please evaluate if the predicted answer correctly answers the question and matches the expected answer. Consider:
1. Factual correctness
2. Completeness of information
3. Semantic equivalence (answers don't need to be word-for-word identical)

Respond with ONLY a score between 0 and 1:
- 1.0: Perfect match, completely correct
- 0.7-0.9: Mostly correct with minor issues
- 0.4-0.6: Partially correct
- 0.1-0.3: Mostly incorrect
- 0.0: Completely wrong or irrelevant

Score (0-1):"""
    
    try:
        @backoff.on_exception(backoff.constant, (openai.RateLimitError,), interval=5, max_tries=3)
        def chat_with_backoff(**kwargs):
            return client.chat.completions.create(**kwargs)
        
        completion = chat_with_backoff(
            model=judge_model,
            messages=[{"role": "user", "content": judge_prompt}],
            temperature=0,
            max_tokens=10
        )
        
        score_str = completion.choices[0].message.content.strip()
        
        # 解析分數
        try:
            score = float(score_str)
            score = max(0.0, min(1.0, score))  # 確保在 [0, 1] 範圍內
        except ValueError:
            print(f"無法解析 Judge 分數: {score_str}，使用預設值 0.5")
            score = 0.5
        
        return score
    
    except Exception as e:
        print(f"Judge 評估失敗: {e}，使用預設值 0.5")
        return 0.5


def run_simulation(args):
    """
    執行 Online Simulation
    
    Args:
        args: 命令行參數
    """
    print("=" * 80)
    print("LongMemEval Online Simulation")
    print("=" * 80)
    print(f"資料檔案: {args.data_path}")
    print(f"記憶方法: {args.method}")
    print(f"LLM 模型: {args.llm_model}")
    print(f"Judge 模型: {args.judge_model}")
    print(f"輸出目錄: {args.output_dir}")
    print("=" * 80)
    print()
    
    # 1. 初始化組件
    print("正在初始化組件...")
    loader = OnlineSessionLoader(args.data_path)
    trigger = ProbingTrigger()
    agent = create_memory_agent(args)
    logger = MetricsLogger(args.output_dir, args.experiment_name)
    print()
    
    # 2. 篩選問題
    if args.question_type:
        questions = loader.get_questions_by_type(args.question_type)
        print(f"篩選問題類型 '{args.question_type}': {len(questions)} 個問題")
    else:
        questions = loader.data
        print(f"處理所有問題: {len(questions)} 個問題")
    
    if args.max_questions:
        questions = questions[:args.max_questions]
        print(f"限制處理數量: {len(questions)} 個問題")
    
    print()
    
    # 3. 開始模擬
    print("開始 Online Simulation...")
    print("=" * 80)
    
    llm_api_key = args.llm_api_key if args.llm_api_key else os.environ.get('OPENAI_API_KEY')
    
    global_step = 0
    
    for question_idx, question_entry in enumerate(tqdm(questions, desc="處理問題"), start=1):
        question_id = question_entry['question_id']
        question_type = question_entry['question_type']
        
        print(f"\n{'='*80}")
        print(f"問題 {question_idx}/{len(questions)}: {question_id} ({question_type})")
        print(f"{'='*80}")
        
        # 重置狀態
        agent.reset()
        trigger.reset()
        
        # Stream sessions
        for session_meta, is_last in loader.stream_single_question(question_entry):
            global_step += 1
            
            print(f"\n--- Step {global_step} ---")
            print(f"Session ID: {session_meta.session_id}")
            print(f"Date: {session_meta.session_date}")
            print(f"Turns: {len(session_meta.session_content)}")
            
            # Phase 1: Adaptation (寫入)
            print("  [Adaptation] 正在處理 Session...")
            adaptation_latency, adaptation_tokens = agent.observe(
                session_meta.session_content,
                session_meta.session_id,
                session_meta.session_date
            )
            
            logger.log_adaptation(
                step_id=global_step,
                question_id=question_id,
                session_id=session_meta.session_id,
                session_date=session_meta.session_date,
                latency=adaptation_latency,
                tokens=adaptation_tokens,
                method=args.method
            )
            
            # Phase 2: Dynamic Probing (探針評估)
            decision = trigger.should_trigger(
                current_session_id=session_meta.session_id,
                question_type=question_type,
                answer_session_ids=session_meta.answer_session_ids,
                is_last_session=is_last,
                question=session_meta.question,
                answer=session_meta.answer
            )
            
            if decision.should_trigger:
                print(f"  [Probing] 觸發評估: {decision.trigger_reason}")
                
                # 執行 RAG 檢索與回答
                predicted_answer, inference_latency, inference_tokens = agent.answer(
                    question=session_meta.question,
                    question_date=session_meta.question_date,
                    top_k=args.top_k
                )
                
                print(f"  [Probing] 預測答案: {predicted_answer[:100]}...")
                print(f"  [Probing] 期望答案: {decision.expected_answer[:100]}...")
                
                # 使用 GPT-4o Judge 評分
                print(f"  [Probing] 正在使用 {args.judge_model} 評分...")
                accuracy = evaluate_answer_with_judge(
                    question=session_meta.question,
                    predicted_answer=predicted_answer,
                    expected_answer=decision.expected_answer,
                    judge_model=args.judge_model,
                    llm_api_key=llm_api_key,
                    llm_base_url=args.llm_base_url
                )
                
                logger.log_inference(
                    step_id=global_step,
                    question_id=question_id,
                    trigger_reason=decision.trigger_reason,
                    question=session_meta.question,
                    predicted_answer=predicted_answer,
                    expected_answer=decision.expected_answer,
                    accuracy=accuracy,
                    latency=inference_latency,
                    tokens=inference_tokens,
                    method=args.method
                )
    
    # 4. 儲存結果
    print("\n" + "=" * 80)
    print("模擬完成！正在儲存結果...")
    logger.save_logs(format="both")
    
    # 5. 顯示統計
    stats = logger.get_summary_stats()
    print("\n" + "=" * 80)
    print("實驗統計摘要")
    print("=" * 80)
    print(f"總步驟數: {stats['total_steps']}")
    print(f"總推論次數: {stats['total_inferences']}")
    print(f"Adaptation 平均延遲: {stats['avg_adaptation_time']:.2f}s")
    print(f"Inference 平均延遲: {stats['avg_inference_time']:.2f}s")
    print(f"平均準確率: {stats['avg_accuracy']:.4f}")
    print("=" * 80)


def main():
    """主函數"""
    args = parse_args()
    
    # 檢查資料檔案
    if not os.path.exists(args.data_path):
        print(f"錯誤：資料檔案不存在: {args.data_path}")
        sys.exit(1)
    
    # 執行模擬
    try:
        run_simulation(args)
    except KeyboardInterrupt:
        print("\n\n使用者中斷執行")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n錯誤: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()


