"""测试 Assistant Agent"""

import pytest
from datetime import datetime

from src.agents.assistant import (
    AssistantAgent,
    TaskStatus,
    AgentType,
    TaskInfo,
)


class TestAssistantAgent:
    """Assistant Agent 测试类"""

    @pytest.fixture
    def assistant(self):
        """创建测试用的 Assistant 实例"""
        return AssistantAgent()

    def test_generate_task_id(self, assistant):
        """测试任务 ID 生成"""
        task_id = assistant.generate_task_id("测试任务")

        assert task_id.startswith("【测试任务_")
        assert len(task_id) > 20
        assert "_" in task_id

    def test_create_task(self, assistant):
        """测试创建任务"""
        task = assistant.create_task("测试需求")

        assert isinstance(task, TaskInfo)
        assert task.description == "测试需求"
        assert task.status == TaskStatus.INIT
        assert task.start_time is not None
        assert task.task_id in assistant.tasks

    def test_update_task_status(self, assistant):
        """测试更新任务状态"""
        task = assistant.create_task("测试需求")

        updated = assistant.update_task_status(
            task_id=task.task_id,
            status=TaskStatus.AGENT_PD,
            current_agent=AgentType.PD,
        )

        assert updated is not None
        assert updated.status == TaskStatus.AGENT_PD
        assert updated.current_agent == AgentType.PD
        assert updated.modify_time is not None

    def test_get_task(self, assistant):
        """测试获取任务"""
        task = assistant.create_task("测试需求")

        retrieved = assistant.get_task(task.task_id)

        assert retrieved is not None
        assert retrieved.task_id == task.task_id

    def test_list_tasks(self, assistant):
        """测试获取任务列表"""
        assistant.create_task("任务 1")
        assistant.create_task("任务 2")

        tasks = assistant.list_tasks()

        assert len(tasks) == 2

    def test_list_tasks_by_status(self, assistant):
        """测试按状态获取任务列表"""
        task1 = assistant.create_task("任务 1")
        task2 = assistant.create_task("任务 2")

        assistant.update_task_status(task2.task_id, TaskStatus.COMPLETED)

        completed_tasks = assistant.list_tasks(TaskStatus.COMPLETED)

        assert len(completed_tasks) == 1
        assert completed_tasks[0].task_id == task2.task_id

    def test_register_agent_session(self, assistant):
        """测试注册 Agent 会话"""
        assistant.register_agent_session(AgentType.PD, "session_123")

        session_id = assistant.get_agent_session(AgentType.PD)

        assert session_id == "session_123"

    def test_task_to_dict(self, assistant):
        """测试任务转换为字典"""
        task = assistant.create_task("测试需求")

        task_dict = task.to_dict()

        assert isinstance(task_dict, dict)
        assert task_dict["task_id"] == task.task_id
        assert task_dict["description"] == task.description
        assert task_dict["status"] == task.status.value
