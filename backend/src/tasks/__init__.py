"""
Harness Backend - 任务管理

任务创建、更新、查询、删除
"""

from datetime import datetime
from typing import Optional

from src.agents.assistant import (
    AssistantAgent,
    TaskInfo,
    TaskStatus,
    assistant_agent,
)


class TaskManager:
    """
    任务管理器

    负责任务的 CRUD 操作和状态管理
    """

    def __init__(self, assistant: Optional[AssistantAgent] = None):
        self.assistant = assistant or assistant_agent

    def create_task(self, description: str) -> TaskInfo:
        """创建新任务"""
        return self.assistant.create_task(description)

    def get_task(self, task_id: str) -> Optional[TaskInfo]:
        """获取任务详情"""
        return self.assistant.get_task(task_id)

    def list_tasks(
        self,
        status: Optional[TaskStatus] = None,
        limit: Optional[int] = None,
    ) -> list[TaskInfo]:
        """获取任务列表"""
        tasks = self.assistant.list_tasks(status)

        if limit:
            tasks = tasks[:limit]

        return tasks

    def update_task_status(
        self,
        task_id: str,
        status: TaskStatus,
        **kwargs,
    ) -> Optional[TaskInfo]:
        """更新任务状态"""
        return self.assistant.update_task_status(task_id, status, **kwargs)

    def delete_task(self, task_id: str) -> bool:
        """删除任务"""
        if task_id in self.assistant.tasks:
            del self.assistant.tasks[task_id]
            return True
        return False

    def get_task_stats(self) -> dict:
        """获取任务统计"""
        tasks = self.assistant.tasks.values()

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
task_manager = TaskManager()
