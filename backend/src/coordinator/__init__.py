"""
Harness Backend - 协调逻辑

负责任务分发、Agent 调度、进度跟踪
"""

import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.agents.assistant import (
    AgentType,
    AssistantAgent,
    TaskInfo,
    TaskStatus,
    assistant_agent,
)
from src.agents.collector import collector_agent
from src.agents.pd import pd_agent
from src.agents.rd import rd_agent
from src.utils.openclaw_tools import openclaw_tools
from src.utils.task_poller import task_poller, retry_manager
from src.utils.websocket_manager import websocket_manager
from src.utils.feishu_notifier import feishu_notifier


class Coordinator:
    """
    协调器

    核心职责:
    - 任务分发到对应 Agent
    - Agent 会话管理
    - 进度跟踪与催办
    - 结果汇总
    """

    def __init__(self):
        self.assistant = assistant_agent
        self.collector = collector_agent
        self.pd = pd_agent
        self.rd = rd_agent
        self.tools = openclaw_tools
        self.session_registry = Path.home() / ".openclaw" / "workspace-assistent" / "session_registry.json"
        self._load_sessions()

    def _load_sessions(self) -> None:
        """加载已注册的会话"""
        if self.session_registry.exists():
            try:
                content = self.session_registry.read_text(encoding="utf-8")
                data = json.loads(content)
                self.assistant.agent_sessions.update(data)
                print(f"[Coordinator] Loaded {len(data)} sessions from registry")
            except (json.JSONDecodeError, Exception) as e:
                print(f"[Coordinator] Failed to load sessions: {e}")

    def _save_sessions(self) -> None:
        """保存会话注册"""
        self.session_registry.parent.mkdir(parents=True, exist_ok=True)
        self.session_registry.write_text(
            json.dumps(self.assistant.agent_sessions, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"[Coordinator] Saved {len(self.assistant.agent_sessions)} sessions to registry")

    async def dispatch_task(
        self,
        task_id: str,
        agent_type: AgentType,
        message: str,
        timeout_seconds: int = 1800,  # 30 分钟
        enable_retry: bool = True,
    ) -> Optional[str]:
        """
        分发任务到指定 Agent

        Args:
            task_id: 任务 ID
            agent_type: Agent 类型
            message: 任务消息
            timeout_seconds: 超时时间（秒）
            enable_retry: 是否启用重试

        Returns:
            会话 ID
        """
        print(f"[Coordinator] Dispatching task {task_id} to {agent_type.value}")
        
        task = self.assistant.get_task(task_id)
        if not task:
            print(f"[Coordinator] Task not found: {task_id}")
            return None

        # 更新任务状态
        self.assistant.update_task_status(
            task_id=task_id,
            status=self._get_status_for_agent(agent_type),
            current_agent=agent_type,
        )

        # 获取或创建 Agent 会话（带重试）
        if enable_retry:
            session_id = await retry_manager.execute_with_retry(
                lambda: self._get_or_create_session(agent_type, message, timeout_seconds),
                operation_name=f"dispatch_{agent_type.value}",
                max_retries=2,
            )
        else:
            session_id = await self._get_or_create_session(agent_type, message, timeout_seconds)

        if session_id:
            self.assistant.register_agent_session(agent_type, session_id)
            self._save_sessions()
            print(f"[Coordinator] Session created: {session_id}")
        else:
            print(f"[Coordinator] Failed to create session for {agent_type.value}")

        return session_id

    def _get_status_for_agent(self, agent_type: AgentType) -> TaskStatus:
        """根据 Agent 类型获取对应状态"""
        status_map = {
            AgentType.COLLECTOR: TaskStatus.AGENT_COLLECTOR,
            AgentType.PD: TaskStatus.AGENT_PD,
            AgentType.RD: TaskStatus.AGENT_RD,
        }
        return status_map.get(agent_type, TaskStatus.INIT)

    async def _get_or_create_session(
        self,
        agent_type: AgentType,
        message: str,
        timeout_seconds: int,
    ) -> Optional[str]:
        """
        获取或创建 Agent 会话

        使用 OpenClaw sessions_spawn 创建子 Agent 会话
        """
        # 构建任务指令
        task_instruction = self._build_task_instruction(agent_type, message)
        
        print(f"[Coordinator] Spawning session for {agent_type.value}")
        print(f"[Coordinator] Task instruction: {task_instruction[:200]}...")
        
        # 调用 OpenClaw sessions_spawn
        result = await self.tools.sessions_spawn(
            task=task_instruction,
            label=f"{agent_type.value}_task",
            mode="run",
            runtime="subagent",
            timeout_seconds=timeout_seconds,
            stream_to="parent",
        )
        
        if "error" in result:
            print(f"[Coordinator] Session spawn error: {result['error']}")
            # 降级：直接执行 Agent 逻辑
            return await self._execute_agent_directly(agent_type, message)
        
        session_id = result.get("session_id") or result.get("sessionKey")
        return session_id

    def _build_task_instruction(self, agent_type: AgentType, message: str) -> str:
        """构建任务指令"""
        if agent_type == AgentType.COLLECTOR:
            return f"""数据收集任务：
{message}

要求：
1. 使用 web_search 和 web_fetch 工具收集相关信息
2. 整理数据并保存到 collector_output 目录
3. 返回输出文件路径

请开始执行任务。"""

        elif agent_type == AgentType.PD:
            return f"""产品分析任务：
{message}

要求：
1. 分析需求并拆解为功能
2. 创建 PRD 文档（包含功能列表、验收标准）
3. 保存 PRD 到 prd_output 目录
4. 返回 PRD 文件路径

请开始执行任务。"""

        elif agent_type == AgentType.RD:
            return f"""开发任务：
{message}

要求：
1. 根据 PRD 进行技术设计
2. 实现代码（遵循项目规范）
3. 代码提交到 GitHub
4. 返回项目路径和提交信息

请开始执行任务。"""

        else:
            return message

    async def _execute_agent_directly(self, agent_type: AgentType, message: str) -> str:
        """
        直接执行 Agent 逻辑（降级方案）

        当 sessions_spawn 不可用时使用
        """
        print(f"[Coordinator] Executing {agent_type.value} directly")
        
        session_id = f"{agent_type.value}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        try:
            if agent_type == AgentType.COLLECTOR:
                # 提取查询关键词
                query = message.replace("收集", "").replace("数据", "").strip()
                result = await self.collector.collect_data(query)
                print(f"[Coordinator] Collector result: {result.output_path}")
                
            elif agent_type == AgentType.PD:
                # 提取需求
                requirement = message
                prd = self.pd.create_prd(
                    title=f"PRD_{datetime.now().strftime('%Y%m%d')}",
                    requirement=requirement,
                )
                prd_path = self.pd.save_prd(prd)
                print(f"[Coordinator] PRD result: {prd_path}")
                
            elif agent_type == AgentType.RD:
                # 创建项目结构
                project_name = f"project_{datetime.now().strftime('%Y%m%d')}"
                project_info = self.rd.create_project_structure(project_name)
                print(f"[Coordinator] RD result: {project_info['project_root']}")
                
        except Exception as e:
            print(f"[Coordinator] Direct execution error: {e}")
        
        return session_id

    async def poll_task_status(self, task_id: str, interval_seconds: int = 300) -> TaskInfo:
        """
        轮询任务状态

        Args:
            task_id: 任务 ID
            interval_seconds: 轮询间隔（秒）

        Returns:
            任务信息
        """
        while True:
            task = self.assistant.get_task(task_id)
            if not task:
                raise ValueError(f"Task not found: {task_id}")

            if task.status in (TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED):
                return task

            print(f"[Coordinator] Polling task {task_id}, status: {task.status.value}")
            await asyncio.sleep(interval_seconds)

    def complete_task(
        self,
        task_id: str,
        result_path: Optional[str] = None,
    ) -> Optional[TaskInfo]:
        """完成任务"""
        print(f"[Coordinator] Completing task {task_id}")
        return self.assistant.update_task_status(
            task_id=task_id,
            status=TaskStatus.COMPLETED,
            result_path=result_path,
        )

    def fail_task(
        self,
        task_id: str,
        error_message: str,
    ) -> Optional[TaskInfo]:
        """失败任务"""
        print(f"[Coordinator] Failing task {task_id}: {error_message}")
        return self.assistant.update_task_status(
            task_id=task_id,
            status=TaskStatus.FAILED,
            error_message=error_message,
        )

    async def execute_workflow(
        self,
        description: str,
        workflow: list[AgentType],
        context: Optional[dict] = None,
    ) -> TaskInfo:
        """
        执行完整工作流

        Args:
            description: 任务描述
            workflow: Agent 执行顺序
            context: 上下文信息（如收集的 PRD 路径）

        Returns:
            最终任务信息
        """
        print(f"[Coordinator] Starting workflow for: {description}")
        print(f"[Coordinator] Workflow: {[a.value for a in workflow]}")
        
        # 创建任务
        task = self.assistant.create_task(description)
        task_id = task.task_id

        current_context = context or {}

        for agent_type in workflow:
            print(f"[Coordinator] Executing {agent_type.value}...")
            
            # 构建任务消息
            message = self._build_workflow_message(description, agent_type, current_context)
            
            # 分发任务
            session_id = await self.dispatch_task(task_id, agent_type, message)
            
            if not session_id:
                return self.fail_task(task_id, f"Failed to dispatch to {agent_type.value}")
            
            # 等待任务完成（简化：实际应该轮询）
            print(f"[Coordinator] Waiting for {agent_type.value} to complete...")
            await asyncio.sleep(5)  # 模拟等待
            
            # 更新上下文
            if agent_type == AgentType.COLLECTOR:
                output_path = self.collector.get_output_path(description)
                if output_path:
                    current_context["collected_data_path"] = str(output_path)
                    print(f"[Coordinator] Collector output: {output_path}")
            
            elif agent_type == AgentType.PD:
                prd_path = self.pd.get_latest_prd_path()
                if prd_path:
                    current_context["prd_path"] = str(prd_path)
                    print(f"[Coordinator] PRD output: {prd_path}")
            
            elif agent_type == AgentType.RD:
                if self.rd.project_root:
                    current_context["project_path"] = str(self.rd.project_root)
                    print(f"[Coordinator] Project output: {self.rd.project_root}")

        # 完成工作流
        result_path = (
            current_context.get("project_path") or 
            current_context.get("prd_path") or 
            current_context.get("collected_data_path")
        )
        
        print(f"[Coordinator] Workflow completed. Result: {result_path}")
        return self.complete_task(task_id, result_path=result_path)

    def _build_workflow_message(
        self,
        description: str,
        agent_type: AgentType,
        context: dict,
    ) -> str:
        """构建工作流任务消息"""
        message = f"任务：{description}\n\n"
        
        if context.get("collected_data_path"):
            message += f"参考数据：{context['collected_data_path']}\n"
        
        if context.get("prd_path"):
            message += f"PRD 文档：{context['prd_path']}\n"
        
        return message

    async def start_background_polling(
        self,
        task_id: str,
        callback=None,
        interval_seconds: int = 60,
        timeout_minutes: Optional[int] = None,
        enable_websocket: bool = True,
        enable_feishu: bool = True,
    ) -> bool:
        """
        启动后台轮询任务（集成 WebSocket 和 Feishu 通知）

        Args:
            task_id: 任务 ID
            callback: 完成回调函数
            interval_seconds: 轮询间隔
            timeout_minutes: 超时时间
            enable_websocket: 启用 WebSocket 推送
            enable_feishu: 启用 Feishu 通知

        Returns:
            是否启动成功
        """
        # 构建集成回调
        async def integrated_callback(task_info):
            # WebSocket 推送
            if enable_websocket:
                await websocket_manager.send_task_update(
                    task_id=task_info.task_id,
                    status=task_info.status.value,
                    description=task_info.description,
                    current_agent=task_info.current_agent.value if task_info.current_agent else None,
                    result_path=task_info.result_path,
                    error_message=task_info.error_message,
                )
            
            # Feishu 通知
            if enable_feishu:
                await feishu_notifier.send_task_notification(
                    task_id=task_info.task_id,
                    description=task_info.description,
                    status=task_info.status.value,
                    current_agent=task_info.current_agent.value if task_info.current_agent else None,
                    result_path=task_info.result_path,
                    error_message=task_info.error_message,
                )
            
            # 用户自定义回调
            if callback:
                await callback(task_info)
        
        return await task_poller.start_polling(
            task_id=task_id,
            interval_seconds=interval_seconds,
            callback=integrated_callback,
            timeout_minutes=timeout_minutes,
        )

    def stop_background_polling(self, task_id: str) -> bool:
        """
        停止后台轮询

        Args:
            task_id: 任务 ID

        Returns:
            是否停止成功
        """
        return task_poller.stop_polling(task_id)

    def get_polling_status(self) -> dict:
        """获取轮询状态"""
        return task_poller.get_polling_status()

    def set_polling_config(
        self,
        timeout_minutes: Optional[int] = None,
        reminder_interval_minutes: Optional[int] = None,
    ) -> None:
        """设置轮询配置"""
        task_poller.set_config(
            timeout_minutes=timeout_minutes,
            reminder_interval_minutes=reminder_interval_minutes,
        )


# 全局单例
coordinator = Coordinator()
