"""
Harness Backend - 多 Agent 协作系统

首席协调官 (Assistant) - 负责任务分发、进度跟踪、结果汇总
"""

import json
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional


class AgentType(str, Enum):
    """Agent 类型枚举"""
    ASSISTANT = "assistant"
    COLLECTOR = "collector"
    PD = "pd"
    RD = "rd"


class TaskStatus(str, Enum):
    """任务状态枚举"""
    INIT = "init"
    AGENT_COLLECTOR = "agent_collector"
    AGENT_PD = "agent_pd"
    AGENT_RD = "agent_rd"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TaskInfo:
    """任务信息数据类"""
    task_id: str
    description: str
    status: TaskStatus
    current_agent: Optional[AgentType] = None
    start_time: Optional[datetime] = None
    modify_time: Optional[datetime] = None
    result_path: Optional[str] = None
    error_message: Optional[str] = None

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "task_id": self.task_id,
            "description": self.description,
            "status": self.status.value,
            "current_agent": self.current_agent.value if self.current_agent else None,
            "start_time": int(self.start_time.timestamp()) if self.start_time else None,
            "modify_time": int(self.modify_time.timestamp()) if self.modify_time else None,
            "result_path": self.result_path,
            "error_message": self.error_message,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "TaskInfo":
        """从字典创建"""
        # 兼容旧状态值
        status_value = data.get("status", "init")
        status_map = {
            "init": TaskStatus.INIT,
            "agent_collector": TaskStatus.AGENT_COLLECTOR,
            "agent_pd": TaskStatus.AGENT_PD,
            "agent_rd": TaskStatus.AGENT_RD,
            "completed": TaskStatus.COMPLETED,
            "failed": TaskStatus.FAILED,
            "cancelled": TaskStatus.CANCELLED,
            # 兼容中文状态
            "agent_collector 执行中": TaskStatus.AGENT_COLLECTOR,
            "agent_pd 执行中": TaskStatus.AGENT_PD,
            "agent_rd 执行中": TaskStatus.AGENT_RD,
            "完成": TaskStatus.COMPLETED,
            "失败": TaskStatus.FAILED,
        }
        status = status_map.get(status_value, TaskStatus.INIT)
        
        # 兼容 current_agent
        current_agent_value = data.get("current_agent")
        current_agent = None
        if current_agent_value:
            agent_map = {
                "assistant": AgentType.ASSISTANT,
                "collector": AgentType.COLLECTOR,
                "pd": AgentType.PD,
                "rd": AgentType.RD,
            }
            current_agent = agent_map.get(current_agent_value.lower() if isinstance(current_agent_value, str) else current_agent_value)
        
        return cls(
            task_id=data["task_id"],
            description=data.get("description", data["task_id"].split("_")[0].strip("【】")),
            status=status,
            current_agent=current_agent,
            start_time=datetime.fromtimestamp(data["start_time"]) if data.get("start_time") else None,
            modify_time=datetime.fromtimestamp(data["modify_time"]) if data.get("modify_time") else None,
            result_path=data.get("result_path"),
            error_message=data.get("error_message"),
        )


class AssistantAgent:
    """
    首席协调官 Agent

    核心职责:
    - 意图识别与任务拆解
    - 任务分发与调度
    - 进度跟踪与催办
    - 结果汇总与交付
    """

    def __init__(self, storage_path: Optional[str] = None):
        self.tasks: dict[str, TaskInfo] = {}
        self.agent_sessions: dict[str, str] = {}  # agent_type -> session_id
        self.storage_path = Path(storage_path) if storage_path else Path.home() / ".openclaw" / "workspace-assistent" / "task_info.json"
        self._load_tasks()

    def _load_tasks(self) -> None:
        """从文件加载任务"""
        if self.storage_path.exists():
            try:
                content = self.storage_path.read_text(encoding="utf-8")
                data = json.loads(content)
                for task_id, task_data in data.items():
                    # 兼容旧格式（只有 status/start_time/modify_time）
                    if "description" not in task_data:
                        task_data["description"] = task_id.split("_")[0].strip("【】")
                    if "task_id" not in task_data:
                        task_data["task_id"] = task_id
                    self.tasks[task_id] = TaskInfo.from_dict(task_data)
            except (json.JSONDecodeError, KeyError) as e:
                print(f"Failed to load tasks: {e}")

    def _save_tasks(self) -> None:
        """保存任务到文件"""
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        data = {task_id: task.to_dict() for task_id, task in self.tasks.items()}
        self.storage_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def generate_task_id(self, description: str) -> str:
        """
        生成任务 ID

        格式：【任务描述（中文）_yyyyMMddHHmmss】
        """
        now = datetime.now()
        timestamp = now.strftime("%Y%m%d%H%M%S")
        clean_desc = description.replace(" ", "_")[:50]
        return f"【{clean_desc}_{timestamp}】"

    def create_task(self, description: str) -> TaskInfo:
        """创建新任务"""
        task_id = self.generate_task_id(description)
        now = datetime.now()

        task = TaskInfo(
            task_id=task_id,
            description=description,
            status=TaskStatus.INIT,
            start_time=now,
            modify_time=now,
        )

        self.tasks[task_id] = task
        self._save_tasks()
        return task

    def update_task_status(
        self,
        task_id: str,
        status: TaskStatus,
        current_agent: Optional[AgentType] = None,
        result_path: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> Optional[TaskInfo]:
        """更新任务状态"""
        task = self.tasks.get(task_id)
        if not task:
            return None

        task.status = status
        task.current_agent = current_agent
        task.modify_time = datetime.now()

        if result_path:
            task.result_path = result_path
        if error_message:
            task.error_message = error_message

        self._save_tasks()
        return task

    def get_task(self, task_id: str) -> Optional[TaskInfo]:
        """获取任务信息"""
        return self.tasks.get(task_id)

    def list_tasks(self, status: Optional[TaskStatus] = None) -> list[TaskInfo]:
        """获取任务列表"""
        if status:
            return [t for t in self.tasks.values() if t.status == status]
        return list(self.tasks.values())

    def register_agent_session(self, agent_type: AgentType, session_id: str) -> None:
        """注册 Agent 会话"""
        self.agent_sessions[agent_type.value] = session_id

    def get_agent_session(self, agent_type: AgentType) -> Optional[str]:
        """获取 Agent 会话 ID"""
        return self.agent_sessions.get(agent_type.value)

    def get_task_stats(self) -> dict:
        """获取任务统计"""
        tasks = self.tasks.values()

        return {
            "total": len(tasks),
            "init": sum(1 for t in tasks if t.status == TaskStatus.INIT),
            "collector": sum(1 for t in tasks if t.status == TaskStatus.AGENT_COLLECTOR),
            "pd": sum(1 for t in tasks if t.status == TaskStatus.AGENT_PD),
            "rd": sum(1 for t in tasks if t.status == TaskStatus.AGENT_RD),
            "completed": sum(1 for t in tasks if t.status == TaskStatus.COMPLETED),
            "failed": sum(1 for t in tasks if t.status == TaskStatus.FAILED),
        }


# 全局单例
assistant_agent = AssistantAgent()
