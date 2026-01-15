"""
ProbingTrigger: 
根據問題類型與當前 Session ID 判斷是否觸發評估（QA Probing）
"""

from typing import Set, List
from dataclasses import dataclass


@dataclass
class TriggerDecision:
    """觸發決策"""
    should_trigger: bool
    trigger_reason: str  # 觸發原因（例如: "single-session-recall", "knowledge-update-old"）
    expected_answer: str  # 期望的答案


class ProbingTrigger:
    """
    動態觸發器：根據問題類型與當前進度決定是否觸發 QA 評估
    
    觸發規則：
    1. Single-Session / Multi-Session: 
       - 當 current_session_id 出現在 answer_session_ids 時，立即觸發
       
    2. Knowledge-Update: 
       - 當遇到舊證據 Session 時，觸發評估（檢查是否回答舊答案）
       - 當遇到新證據 Session 時，觸發評估（檢查是否回答新答案）
       
    3. Temporal-Reasoning: 
       - 僅在最後一個 Session 結束後觸發（避免時間計算基準錯誤）
    """
    
    def __init__(self):
        """初始化觸發器"""
        # 記錄每個問題已經觸發過的證據 sessions
        self.triggered_sessions: Set[str] = set()
        
    def reset(self):
        """重置觸發器狀態（處理新問題時呼叫）"""
        self.triggered_sessions.clear()
    
    def should_trigger(
        self,
        current_session_id: str,
        question_type: str,
        answer_session_ids: List[str],
        is_last_session: bool,
        question: str,
        answer: str,
        old_answer: str = None,  # 用於 knowledge-update
        new_answer: str = None   # 用於 knowledge-update
    ) -> TriggerDecision:
        """
        判斷是否應該觸發評估
        
        Args:
            current_session_id: 當前的 session ID
            question_type: 問題類型
            answer_session_ids: 證據 session ID 列表
            is_last_session: 是否為最後一個 session
            question: 問題內容
            answer: 標準答案
            old_answer: 舊答案（knowledge-update 用）
            new_answer: 新答案（knowledge-update 用）
            
        Returns:
            TriggerDecision: 觸發決策
        """
        
        # 規則 1: Single-Session / Multi-Session 類型
        if question_type in ['single_hop', 'two_hop', 'multi_session_synthesis', 
                            'implicit_preference', 'implicit_preference_v2']:
            # 當前 session 是證據 session 且尚未觸發過
            if current_session_id in answer_session_ids and current_session_id not in self.triggered_sessions:
                self.triggered_sessions.add(current_session_id)
                return TriggerDecision(
                    should_trigger=True,
                    trigger_reason=f"immediate-recall-{question_type}",
                    expected_answer=answer
                )
        
        # 規則 2: Knowledge-Update 類型
        elif question_type == 'knowledge_update':
            if len(answer_session_ids) >= 2:
                old_session_id = answer_session_ids[0]
                new_session_id = answer_session_ids[1]
                
                # 觸發舊證據評估
                if current_session_id == old_session_id and current_session_id not in self.triggered_sessions:
                    self.triggered_sessions.add(current_session_id)
                    return TriggerDecision(
                        should_trigger=True,
                        trigger_reason="knowledge-update-old",
                        expected_answer=old_answer if old_answer else answer
                    )
                
                # 觸發新證據評估
                if current_session_id == new_session_id and current_session_id not in self.triggered_sessions:
                    self.triggered_sessions.add(current_session_id)
                    return TriggerDecision(
                        should_trigger=True,
                        trigger_reason="knowledge-update-new",
                        expected_answer=new_answer if new_answer else answer
                    )
        
        # 規則 3: Temporal-Reasoning 類型
        elif question_type in ['temp_reasoning_explicit', 'temp_reasoning_implicit', 'temporal-reasoning']:
            # 僅在最後一個 session 結束後觸發
            if is_last_session:
                return TriggerDecision(
                    should_trigger=True,
                    trigger_reason="temporal-reasoning-final",
                    expected_answer=answer
                )
        
        # 規則 4: Assistant Previous Info 類型
        elif question_type == 'assistant_previnfo':
            # 當前 session 是證據 session 且尚未觸發過
            if current_session_id in answer_session_ids and current_session_id not in self.triggered_sessions:
                self.triggered_sessions.add(current_session_id)
                return TriggerDecision(
                    should_trigger=True,
                    trigger_reason=f"immediate-recall-{question_type}",
                    expected_answer=answer
                )
        
        # 預設：不觸發
        return TriggerDecision(
            should_trigger=False,
            trigger_reason="no-trigger",
            expected_answer=""
        )


if __name__ == '__main__':
    # 測試範例
    print("=== ProbingTrigger 測試 ===\n")
    
    trigger = ProbingTrigger()
    
    # 測試 1: Single-hop 問題
    print("測試 1: Single-hop 問題")
    answer_sessions = ['answer_session_1']
    
    # Session 1 (非證據)
    decision = trigger.should_trigger(
        current_session_id='filler_1',
        question_type='single_hop',
        answer_session_ids=answer_sessions,
        is_last_session=False,
        question="What is X?",
        answer="Answer X"
    )
    print(f"Session filler_1: Trigger={decision.should_trigger}, Reason={decision.trigger_reason}")
    
    # Session 2 (證據)
    decision = trigger.should_trigger(
        current_session_id='answer_session_1',
        question_type='single_hop',
        answer_session_ids=answer_sessions,
        is_last_session=False,
        question="What is X?",
        answer="Answer X"
    )
    print(f"Session answer_session_1: Trigger={decision.should_trigger}, Reason={decision.trigger_reason}")
    print()
    
    # 測試 2: Knowledge-Update 問題
    print("測試 2: Knowledge-Update 問題")
    trigger.reset()
    answer_sessions = ['answer_old', 'answer_new']
    
    # Session 1 (舊證據)
    decision = trigger.should_trigger(
        current_session_id='answer_old',
        question_type='knowledge_update',
        answer_session_ids=answer_sessions,
        is_last_session=False,
        question="What is Y?",
        answer="New Answer",
        old_answer="Old Answer",
        new_answer="New Answer"
    )
    print(f"Session answer_old: Trigger={decision.should_trigger}, Reason={decision.trigger_reason}, Expected={decision.expected_answer}")
    
    # Session 2 (新證據)
    decision = trigger.should_trigger(
        current_session_id='answer_new',
        question_type='knowledge_update',
        answer_session_ids=answer_sessions,
        is_last_session=True,
        question="What is Y?",
        answer="New Answer",
        old_answer="Old Answer",
        new_answer="New Answer"
    )
    print(f"Session answer_new: Trigger={decision.should_trigger}, Reason={decision.trigger_reason}, Expected={decision.expected_answer}")
    print()
    
    # 測試 3: Temporal-Reasoning 問題
    print("測試 3: Temporal-Reasoning 問題")
    trigger.reset()
    answer_sessions = ['answer_1', 'answer_2', 'answer_3']
    
    # Session 1 (證據但不觸發)
    decision = trigger.should_trigger(
        current_session_id='answer_1',
        question_type='temporal-reasoning',
        answer_session_ids=answer_sessions,
        is_last_session=False,
        question="What happened last?",
        answer="Event 3"
    )
    print(f"Session answer_1: Trigger={decision.should_trigger}, Reason={decision.trigger_reason}")
    
    # Session 3 (最後一個 session)
    decision = trigger.should_trigger(
        current_session_id='answer_3',
        question_type='temporal-reasoning',
        answer_session_ids=answer_sessions,
        is_last_session=True,
        question="What happened last?",
        answer="Event 3"
    )
    print(f"Session answer_3: Trigger={decision.should_trigger}, Reason={decision.trigger_reason}")


