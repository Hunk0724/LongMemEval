"""
OnlineSessionLoader: 
負責載入 LongMemEval 資料並以 streaming 方式逐步產生 sessions
"""

import json
from typing import Generator, Dict, List, Any, Tuple
from dataclasses import dataclass


@dataclass
class SessionMetadata:
    """Session 的 metadata"""
    session_id: str
    session_date: str
    session_content: List[Dict[str, str]]
    question_id: str
    question_type: str
    answer_session_ids: List[str]
    question: str
    answer: str
    question_date: str
    step_id: int  # 第幾個 session
    total_sessions: int  # 總共有多少個 session


class OnlineSessionLoader:
    """
    載入 LME JSON 檔案，並以 Generator 的方式逐步產生 Sessions
    
    功能：
    - 讀取 LME 資料檔案（例如 longmemeval_s_cleaned.json）
    - 按照時間順序 (haystack_dates) 逐個 yield Session
    - 提供 Session 的完整 metadata，包括 answer_session_ids 供 Trigger 判斷
    """
    
    def __init__(self, data_path: str):
        """
        初始化 Loader
        
        Args:
            data_path: LME JSON 檔案路徑（例如 data/longmemeval_s_cleaned.json）
        """
        self.data_path = data_path
        self.data = self._load_data()
        
    def _load_data(self) -> List[Dict[str, Any]]:
        """載入 JSON 資料"""
        print(f"正在載入資料: {self.data_path}")
        with open(self.data_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        print(f"成功載入 {len(data)} 個問題")
        return data
    
    def stream_all_questions(self) -> Generator[Tuple[SessionMetadata, bool], None, None]:
        """
        Stream 所有問題的所有 sessions
        
        Yields:
            Tuple[SessionMetadata, bool]: (session_metadata, is_last_session_of_question)
        """
        for question_entry in self.data:
            yield from self.stream_single_question(question_entry)
    
    def stream_single_question(self, question_entry: Dict[str, Any]) -> Generator[Tuple[SessionMetadata, bool], None, None]:
        """
        Stream 單一問題的所有 sessions（按照時間順序）
        
        Args:
            question_entry: LME 資料中的一個問題條目
            
        Yields:
            Tuple[SessionMetadata, bool]: (session_metadata, is_last_session_of_question)
        """
        question_id = question_entry['question_id']
        question_type = question_entry['question_type']
        question = question_entry['question']
        answer = question_entry['answer']
        question_date = question_entry['question_date']
        
        haystack_dates = question_entry['haystack_dates']
        haystack_session_ids = question_entry['haystack_session_ids']
        haystack_sessions = question_entry['haystack_sessions']
        answer_session_ids = question_entry.get('answer_session_ids', [])
        
        total_sessions = len(haystack_sessions)
        
        # 按照時間順序 yield 每個 session
        for step_id, (session_date, session_id, session_content) in enumerate(
            zip(haystack_dates, haystack_session_ids, haystack_sessions), start=1
        ):
            metadata = SessionMetadata(
                session_id=session_id,
                session_date=session_date,
                session_content=session_content,
                question_id=question_id,
                question_type=question_type,
                answer_session_ids=answer_session_ids,
                question=question,
                answer=answer,
                question_date=question_date,
                step_id=step_id,
                total_sessions=total_sessions
            )
            
            is_last_session = (step_id == total_sessions)
            
            yield metadata, is_last_session
    
    def get_questions_by_type(self, question_type: str) -> List[Dict[str, Any]]:
        """
        按照問題類型篩選問題
        
        Args:
            question_type: 問題類型（例如 'single_hop', 'temporal-reasoning'）
            
        Returns:
            符合條件的問題列表
        """
        return [q for q in self.data if q['question_type'] == question_type]
    
    def get_total_questions(self) -> int:
        """獲取總問題數"""
        return len(self.data)


if __name__ == '__main__':
    # 測試範例
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python online_session_loader.py <data_path>")
        print("Example: python online_session_loader.py ../../data/longmemeval_oracle.json")
        sys.exit(1)
    
    data_path = sys.argv[1]
    loader = OnlineSessionLoader(data_path)
    
    print(f"\n總問題數: {loader.get_total_questions()}")
    
    # 測試：stream 第一個問題的所有 sessions
    print("\n=== 測試 Stream 第一個問題 ===")
    first_question = loader.data[0]
    print(f"問題 ID: {first_question['question_id']}")
    print(f"問題類型: {first_question['question_type']}")
    print(f"問題: {first_question['question']}")
    print(f"證據 Session IDs: {first_question.get('answer_session_ids', [])}")
    print()
    
    for session_meta, is_last in loader.stream_single_question(first_question):
        print(f"Step {session_meta.step_id}/{session_meta.total_sessions}: "
              f"Session ID = {session_meta.session_id}, "
              f"Date = {session_meta.session_date}, "
              f"Turns = {len(session_meta.session_content)}, "
              f"Is Last = {is_last}")


