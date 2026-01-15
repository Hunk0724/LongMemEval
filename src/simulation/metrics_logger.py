"""
MetricsLogger: 
記錄 Online Simulation 的所有指標（成本、延遲、準確率）
"""

import json
import csv
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
import os


@dataclass
class AdaptationLog:
    """Adaptation (寫入) 的記錄"""
    step_id: int
    question_id: str
    session_id: str
    session_date: str
    adaptation_latency: float  # 秒
    adaptation_tokens: int  # Token 數量
    method: str  # 方法名稱（例如 "NaiveRAG", "LME_SOTA"）
    timestamp: str  # 記錄時間


@dataclass
class InferenceLog:
    """Inference (QA) 的記錄"""
    step_id: int
    question_id: str
    trigger_reason: str  # 觸發原因
    question: str
    predicted_answer: str
    expected_answer: str
    accuracy: float  # GPT-4o Judge 評分 (0-1)
    inference_latency: float  # 秒
    inference_tokens: int  # Token 數量
    method: str
    timestamp: str


class MetricsLogger:
    """
    記錄並輸出 Online Simulation 的所有指標
    
    功能：
    - 記錄每個 step 的 adaptation 成本
    - 記錄每次 QA 評估的結果
    - 支援輸出為 CSV 或 JSON
    """
    
    def __init__(self, output_dir: str, experiment_name: str):
        """
        初始化 Logger
        
        Args:
            output_dir: 輸出目錄
            experiment_name: 實驗名稱（用於檔案命名）
        """
        self.output_dir = output_dir
        self.experiment_name = experiment_name
        
        # 建立輸出目錄
        os.makedirs(output_dir, exist_ok=True)
        
        # 記錄列表
        self.adaptation_logs: List[AdaptationLog] = []
        self.inference_logs: List[InferenceLog] = []
        
        # 統計資訊
        self.total_adaptation_time = 0.0
        self.total_adaptation_tokens = 0
        self.total_inference_time = 0.0
        self.total_inference_tokens = 0
        self.total_steps = 0
        self.total_inferences = 0
        
        print(f"MetricsLogger 初始化完成")
        print(f"輸出目錄: {output_dir}")
        print(f"實驗名稱: {experiment_name}")
    
    def log_adaptation(
        self,
        step_id: int,
        question_id: str,
        session_id: str,
        session_date: str,
        latency: float,
        tokens: int,
        method: str
    ):
        """
        記錄一次 Adaptation (寫入)
        
        Args:
            step_id: 步驟 ID
            question_id: 問題 ID
            session_id: Session ID
            session_date: Session 日期
            latency: 延遲（秒）
            tokens: 使用的 Token 數
            method: 方法名稱
        """
        log = AdaptationLog(
            step_id=step_id,
            question_id=question_id,
            session_id=session_id,
            session_date=session_date,
            adaptation_latency=latency,
            adaptation_tokens=tokens,
            method=method,
            timestamp=datetime.now().isoformat()
        )
        
        self.adaptation_logs.append(log)
        self.total_adaptation_time += latency
        self.total_adaptation_tokens += tokens
        self.total_steps += 1
        
        print(f"[Adaptation] Step {step_id} | Session {session_id} | "
              f"Latency: {latency:.2f}s | Tokens: {tokens}")
    
    def log_inference(
        self,
        step_id: int,
        question_id: str,
        trigger_reason: str,
        question: str,
        predicted_answer: str,
        expected_answer: str,
        accuracy: float,
        latency: float,
        tokens: int,
        method: str
    ):
        """
        記錄一次 Inference (QA 評估)
        
        Args:
            step_id: 步驟 ID
            question_id: 問題 ID
            trigger_reason: 觸發原因
            question: 問題內容
            predicted_answer: 預測答案
            expected_answer: 期望答案
            accuracy: 準確率（0-1）
            latency: 延遲（秒）
            tokens: 使用的 Token 數
            method: 方法名稱
        """
        log = InferenceLog(
            step_id=step_id,
            question_id=question_id,
            trigger_reason=trigger_reason,
            question=question,
            predicted_answer=predicted_answer,
            expected_answer=expected_answer,
            accuracy=accuracy,
            inference_latency=latency,
            inference_tokens=tokens,
            method=method,
            timestamp=datetime.now().isoformat()
        )
        
        self.inference_logs.append(log)
        self.total_inference_time += latency
        self.total_inference_tokens += tokens
        self.total_inferences += 1
        
        print(f"[Inference] Step {step_id} | Question {question_id} | "
              f"Trigger: {trigger_reason} | Accuracy: {accuracy:.2f} | "
              f"Latency: {latency:.2f}s | Tokens: {tokens}")
    
    def save_logs(self, format: str = "both"):
        """
        儲存 logs 到檔案
        
        Args:
            format: 輸出格式 ("csv", "json", "both")
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if format in ["csv", "both"]:
            self._save_csv(timestamp)
        
        if format in ["json", "both"]:
            self._save_json(timestamp)
        
        self._save_summary(timestamp)
    
    def _save_csv(self, timestamp: str):
        """儲存為 CSV 格式"""
        # Adaptation logs
        adaptation_file = os.path.join(
            self.output_dir, 
            f"{self.experiment_name}_adaptation_{timestamp}.csv"
        )
        
        if self.adaptation_logs:
            with open(adaptation_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=asdict(self.adaptation_logs[0]).keys())
                writer.writeheader()
                for log in self.adaptation_logs:
                    writer.writerow(asdict(log))
            print(f"✓ Adaptation logs 已儲存: {adaptation_file}")
        
        # Inference logs
        inference_file = os.path.join(
            self.output_dir,
            f"{self.experiment_name}_inference_{timestamp}.csv"
        )
        
        if self.inference_logs:
            with open(inference_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=asdict(self.inference_logs[0]).keys())
                writer.writeheader()
                for log in self.inference_logs:
                    writer.writerow(asdict(log))
            print(f"✓ Inference logs 已儲存: {inference_file}")
    
    def _save_json(self, timestamp: str):
        """儲存為 JSON 格式"""
        # Adaptation logs
        adaptation_file = os.path.join(
            self.output_dir,
            f"{self.experiment_name}_adaptation_{timestamp}.json"
        )
        
        if self.adaptation_logs:
            with open(adaptation_file, 'w', encoding='utf-8') as f:
                json.dump([asdict(log) for log in self.adaptation_logs], f, indent=2, ensure_ascii=False)
            print(f"✓ Adaptation logs 已儲存: {adaptation_file}")
        
        # Inference logs
        inference_file = os.path.join(
            self.output_dir,
            f"{self.experiment_name}_inference_{timestamp}.json"
        )
        
        if self.inference_logs:
            with open(inference_file, 'w', encoding='utf-8') as f:
                json.dump([asdict(log) for log in self.inference_logs], f, indent=2, ensure_ascii=False)
            print(f"✓ Inference logs 已儲存: {inference_file}")
    
    def _save_summary(self, timestamp: str):
        """儲存統計摘要"""
        summary_file = os.path.join(
            self.output_dir,
            f"{self.experiment_name}_summary_{timestamp}.json"
        )
        
        avg_accuracy = (
            sum(log.accuracy for log in self.inference_logs) / len(self.inference_logs)
            if self.inference_logs else 0.0
        )
        
        summary = {
            "experiment_name": self.experiment_name,
            "timestamp": timestamp,
            "total_steps": self.total_steps,
            "total_inferences": self.total_inferences,
            "adaptation": {
                "total_time_seconds": round(self.total_adaptation_time, 2),
                "total_tokens": self.total_adaptation_tokens,
                "avg_time_per_step": round(self.total_adaptation_time / max(self.total_steps, 1), 2),
                "avg_tokens_per_step": round(self.total_adaptation_tokens / max(self.total_steps, 1), 2)
            },
            "inference": {
                "total_time_seconds": round(self.total_inference_time, 2),
                "total_tokens": self.total_inference_tokens,
                "avg_time_per_inference": round(self.total_inference_time / max(self.total_inferences, 1), 2),
                "avg_tokens_per_inference": round(self.total_inference_tokens / max(self.total_inferences, 1), 2),
                "avg_accuracy": round(avg_accuracy, 4)
            }
        }
        
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)
        
        print(f"✓ Summary 已儲存: {summary_file}")
        print("\n=== 實驗統計 ===")
        print(f"總步驟數: {self.total_steps}")
        print(f"總推論次數: {self.total_inferences}")
        print(f"Adaptation 總時間: {self.total_adaptation_time:.2f}s")
        print(f"Inference 總時間: {self.total_inference_time:.2f}s")
        print(f"平均準確率: {avg_accuracy:.4f}")
    
    def get_summary_stats(self) -> Dict[str, Any]:
        """獲取統計摘要"""
        avg_accuracy = (
            sum(log.accuracy for log in self.inference_logs) / len(self.inference_logs)
            if self.inference_logs else 0.0
        )
        
        return {
            "total_steps": self.total_steps,
            "total_inferences": self.total_inferences,
            "total_adaptation_time": self.total_adaptation_time,
            "total_inference_time": self.total_inference_time,
            "avg_adaptation_time": self.total_adaptation_time / max(self.total_steps, 1),
            "avg_inference_time": self.total_inference_time / max(self.total_inferences, 1),
            "avg_accuracy": avg_accuracy
        }


if __name__ == '__main__':
    # 測試範例
    import tempfile
    
    print("=== MetricsLogger 測試 ===\n")
    
    with tempfile.TemporaryDirectory() as tmpdir:
        logger = MetricsLogger(output_dir=tmpdir, experiment_name="test_experiment")
        
        # 模擬記錄
        logger.log_adaptation(1, "q1", "s1", "2023/01/01", 0.5, 100, "NaiveRAG")
        logger.log_adaptation(2, "q1", "s2", "2023/01/02", 0.6, 120, "NaiveRAG")
        
        logger.log_inference(2, "q1", "immediate-recall", "What is X?", "Answer X", "Answer X", 1.0, 1.2, 500, "NaiveRAG")
        
        # 儲存
        logger.save_logs(format="both")
        
        # 顯示統計
        stats = logger.get_summary_stats()
        print(f"\n統計資訊: {stats}")


