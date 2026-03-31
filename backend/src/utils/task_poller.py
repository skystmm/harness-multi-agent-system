"""
Harness Backend - 后台任务管理

负责任务轮询、超时催办、进度监控
"""

import asyncio
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Callable, Awaitable

from src.agents.assistant import TaskInfo, TaskStatus, assistant_agent


class TaskPoller:
    """
    任务轮询器

    核心职责:
    - 后台轮询任务状态
    - 超时检测和催办
    - 进度回调通知
    """

    def __init__(self):
        self.polling_tasks: dict[str, asyncio.Task] = {}
        self.poll_intervals: dict[str, int] = {}  # task_id -> interval_seconds
        self.callbacks: dict[str, Callable] = {}  # task_id -> callback
        self.timeout_minutes: int = 30  # 默认超时时间
        self.reminder_interval_minutes: int = 10  # 催办间隔
        self.state_file = Path.home() / ".openclaw" / "workspace-assistent" / "poller_state.json"
        self._load_state()

    def _load_state(self) -> None:
        """加载轮询状态"""
        if self.state_file.exists():
            try:
                content = self.state_file.read_text(encoding="utf-8")
                data = json.loads(content)
                self.timeout_minutes = data.get("timeout_minutes", 30)
                self.reminder_interval_minutes = data.get("reminder_interval_minutes", 10)
            except Exception as e:
                print(f"[TaskPoller] Failed to load state: {e}")

    def _save_state(self) -> None:
        """保存轮询状态"""
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "timeout_minutes": self.timeout_minutes,
            "reminder_interval_minutes": self.reminder_interval_minutes,
        }
        self.state_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    async def start_polling(
        self,
        task_id: str,
        interval_seconds: int = 60,
        callback: Optional[Callable[[TaskInfo], Awaitable[None]]] = None,
        timeout_minutes: Optional[int] = None,
    ) -> bool:
        """
        启动任务轮询

        Args:
            task_id: 任务 ID
            interval_seconds: 轮询间隔（秒）
            callback: 状态变更回调
            timeout_minutes: 超时时间（分钟）

        Returns:
            是否启动成功
        """
        if task_id in self.polling_tasks:
            print(f"[TaskPoller] Already polling task: {task_id}")
            return False

        task = assistant_agent.get_task(task_id)
        if not task:
            print(f"[TaskPoller] Task not found: {task_id}")
            return False

        # 创建轮询任务
        polling_task = asyncio.create_task(
            self._poll_loop(task_id, interval_seconds, callback, timeout_minutes)
        )
        
        self.polling_tasks[task_id] = polling_task
        self.poll_intervals[task_id] = interval_seconds
        if callback:
            self.callbacks[task_id] = callback
        
        print(f"[TaskPoller] Started polling task: {task_id} (interval={interval_seconds}s)")
        return True

    async def _poll_loop(
        self,
        task_id: str,
        interval_seconds: int,
        callback: Optional[Callable],
        timeout_minutes: Optional[int],
    ) -> None:
        """
        轮询循环

        Args:
            task_id: 任务 ID
            interval_seconds: 轮询间隔
            callback: 状态变更回调
            timeout_minutes: 超时时间
        """
        timeout = timeout_minutes or self.timeout_minutes
        start_time = datetime.now()
        last_reminder_time = start_time
        consecutive_failures = 0
        max_failures = 5

        print(f"[TaskPoller] Starting poll loop for {task_id}, timeout={timeout}min")

        while True:
            try:
                # 检查超时
                elapsed = (datetime.now() - start_time).total_seconds() / 60
                if elapsed > timeout:
                    print(f"[TaskPoller] Task {task_id} timed out after {elapsed:.1f} minutes")
                    await self._handle_timeout(task_id)
                    break

                # 获取任务状态
                task = assistant_agent.get_task(task_id)
                if not task:
                    consecutive_failures += 1
                    if consecutive_failures >= max_failures:
                        print(f"[TaskPoller] Task {task_id} not found after {max_failures} attempts")
                        break
                    await asyncio.sleep(interval_seconds)
                    continue

                consecutive_failures = 0

                # 检查任务是否完成
                if task.status in (TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED):
                    print(f"[TaskPoller] Task {task_id} finished with status: {task.status.value}")
                    if callback:
                        try:
                            await callback(task)
                        except Exception as e:
                            print(f"[TaskPoller] Callback error: {e}")
                    break

                # 调用回调
                if callback:
                    try:
                        await callback(task)
                    except Exception as e:
                        print(f"[TaskPoller] Callback error: {e}")

                # 检查是否需要催办
                time_since_reminder = (datetime.now() - last_reminder_time).total_seconds() / 60
                if time_since_reminder >= self.reminder_interval_minutes:
                    await self._send_reminder(task)
                    last_reminder_time = datetime.now()

                # 等待下一次轮询
                await asyncio.sleep(interval_seconds)

            except asyncio.CancelledError:
                print(f"[TaskPoller] Polling cancelled for task: {task_id}")
                break
            except Exception as e:
                print(f"[TaskPoller] Poll error: {e}")
                await asyncio.sleep(interval_seconds)

        # 清理
        self._cleanup_task(task_id)

    async def _handle_timeout(self, task_id: str) -> None:
        """处理任务超时"""
        task = assistant_agent.get_task(task_id)
        if task and task.status not in (TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED):
            # 标记为失败
            assistant_agent.update_task_status(
                task_id=task_id,
                status=TaskStatus.FAILED,
                error_message=f"Task timed out after {self.timeout_minutes} minutes",
            )
            print(f"[TaskPoller] Task {task_id} marked as failed due to timeout")

    async def _send_reminder(self, task: TaskInfo) -> None:
        """发送催办通知"""
        elapsed = (datetime.now() - task.start_time).total_seconds() / 60 if task.start_time else 0
        
        reminder_msg = (
            f"⏰ 任务催办通知\n\n"
            f"**任务 ID**: {task.task_id}\n"
            f"**描述**: {task.description}\n"
            f"**当前状态**: {task.status.value}\n"
            f"**已运行**: {elapsed:.1f} 分钟\n"
            f"**执行 Agent**: {task.current_agent.value if task.current_agent else 'None'}\n\n"
            f"任务已超过 {self.reminder_interval_minutes} 分钟未完成，请检查进度。"
        )
        
        print(f"\n{'='*60}")
        print(reminder_msg)
        print(f"{'='*60}\n")
        
        # TODO: 集成消息通知（Feishu/Email 等）
        # await notification_service.send(reminder_msg)

    def _cleanup_task(self, task_id: str) -> None:
        """清理任务资源"""
        if task_id in self.polling_tasks:
            del self.polling_tasks[task_id]
        if task_id in self.poll_intervals:
            del self.poll_intervals[task_id]
        if task_id in self.callbacks:
            del self.callbacks[task_id]
        print(f"[TaskPoller] Cleaned up resources for task: {task_id}")

    def stop_polling(self, task_id: str) -> bool:
        """
        停止任务轮询

        Args:
            task_id: 任务 ID

        Returns:
            是否停止成功
        """
        if task_id not in self.polling_tasks:
            print(f"[TaskPoller] Task not being polled: {task_id}")
            return False

        task = self.polling_tasks[task_id]
        task.cancel()
        
        # 等待任务取消
        try:
            # 给一点时间让任务清理
            # 在实际异步环境中，这里可能需要 await
            pass
        except Exception as e:
            print(f"[TaskPoller] Error stopping poll: {e}")

        self._cleanup_task(task_id)
        print(f"[TaskPoller] Stopped polling task: {task_id}")
        return True

    def stop_all_polling(self) -> None:
        """停止所有轮询任务"""
        task_ids = list(self.polling_tasks.keys())
        for task_id in task_ids:
            self.stop_polling(task_id)
        print(f"[TaskPoller] Stopped all {len(task_ids)} polling tasks")

    def get_polling_status(self) -> dict:
        """获取轮询状态"""
        return {
            "active_polls": len(self.polling_tasks),
            "tasks": {
                task_id: {
                    "interval_seconds": interval,
                    "has_callback": task_id in self.callbacks,
                }
                for task_id, interval in self.poll_intervals.items()
            },
            "config": {
                "timeout_minutes": self.timeout_minutes,
                "reminder_interval_minutes": self.reminder_interval_minutes,
            },
        }

    def set_config(
        self,
        timeout_minutes: Optional[int] = None,
        reminder_interval_minutes: Optional[int] = None,
    ) -> None:
        """设置轮询配置"""
        if timeout_minutes is not None:
            self.timeout_minutes = timeout_minutes
        if reminder_interval_minutes is not None:
            self.reminder_interval_minutes = reminder_interval_minutes
        self._save_state()
        print(f"[TaskPoller] Config updated: timeout={self.timeout_minutes}min, reminder={self.reminder_interval_minutes}min")


class RetryManager:
    """
    重试管理器

    实现指数退避重试机制
    """

    def __init__(self):
        self.max_retries: int = 3
        self.base_delay_seconds: int = 5
        self.max_delay_seconds: int = 300
        self.state_file = Path.home() / ".openclaw" / "workspace-assistent" / "retry_state.json"
        self._load_state()

    def _load_state(self) -> None:
        """加载重试状态"""
        if self.state_file.exists():
            try:
                content = self.state_file.read_text(encoding="utf-8")
                data = json.loads(content)
                self.max_retries = data.get("max_retries", 3)
                self.base_delay_seconds = data.get("base_delay_seconds", 5)
                self.max_delay_seconds = data.get("max_delay_seconds", 300)
            except Exception as e:
                print(f"[RetryManager] Failed to load state: {e}")

    def _save_state(self) -> None:
        """保存重试状态"""
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "max_retries": self.max_retries,
            "base_delay_seconds": self.base_delay_seconds,
            "max_delay_seconds": self.max_delay_seconds,
        }
        self.state_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def calculate_delay(self, attempt: int) -> float:
        """
        计算重试延迟（指数退避）

        Args:
            attempt: 当前尝试次数（从 0 开始）

        Returns:
            延迟秒数
        """
        delay = self.base_delay_seconds * (2 ** attempt)
        # 添加随机抖动（避免多个任务同时重试）
        import random
        jitter = random.uniform(0, delay * 0.1)
        return min(delay + jitter, self.max_delay_seconds)

    async def execute_with_retry(
        self,
        func: Callable[[], Awaitable],
        operation_name: str,
        max_retries: Optional[int] = None,
        retryable_exceptions: Optional[tuple] = None,
    ):
        """
        带重试执行函数

        Args:
            func: 要执行的异步函数
            operation_name: 操作名称（用于日志）
            max_retries: 最大重试次数
            retryable_exceptions: 可重试的异常类型

        Returns:
            函数执行结果
        """
        max_retries = max_retries or self.max_retries
        retryable_exceptions = retryable_exceptions or (Exception,)
        
        last_exception = None
        
        for attempt in range(max_retries + 1):
            try:
                if attempt > 0:
                    delay = self.calculate_delay(attempt - 1)
                    print(f"[RetryManager] Retrying {operation_name} (attempt {attempt + 1}/{max_retries + 1}) after {delay:.1f}s")
                    await asyncio.sleep(delay)
                
                return await func()
                
            except retryable_exceptions as e:
                last_exception = e
                print(f"[RetryManager] {operation_name} failed (attempt {attempt + 1}/{max_retries + 1}): {e}")
                
                if attempt >= max_retries:
                    print(f"[RetryManager] {operation_name} failed after {max_retries + 1} attempts")
                    break
        
        raise last_exception

    def set_config(
        self,
        max_retries: Optional[int] = None,
        base_delay_seconds: Optional[int] = None,
        max_delay_seconds: Optional[int] = None,
    ) -> None:
        """设置重试配置"""
        if max_retries is not None:
            self.max_retries = max_retries
        if base_delay_seconds is not None:
            self.base_delay_seconds = base_delay_seconds
        if max_delay_seconds is not None:
            self.max_delay_seconds = max_delay_seconds
        self._save_state()
        print(f"[RetryManager] Config updated: max_retries={self.max_retries}, base_delay={self.base_delay_seconds}s")


# 全局单例
task_poller = TaskPoller()
retry_manager = RetryManager()
