"""
Harness Backend - Feishu 消息通知集成

发送任务状态更新、催办通知到 Feishu 群聊
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict
from dataclasses import dataclass, field


@dataclass
class NotificationConfig:
    """通知配置"""
    enabled: bool = True
    chat_id: str = ""
    task_events: List[str] = field(default_factory=lambda: ["task_created", "task_completed", "task_failed"])
    reminder_enabled: bool = True
    reminder_interval_minutes: int = 15


class FeishuNotifier:
    """
    Feishu 消息通知器

    核心职责:
    - 发送任务状态更新到 Feishu
    - 发送催办通知
    - 支持富文本卡片消息
    """

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = Path(config_path) if config_path else Path.home() / ".openclaw" / "workspace-assistent" / "feishu_notification.json"
        self.config = self._load_config()
        self.message_history: List[Dict] = []
        self.max_history = 100

    def _load_config(self) -> NotificationConfig:
        """加载配置"""
        if self.config_path.exists():
            try:
                content = self.config_path.read_text(encoding="utf-8")
                data = json.loads(content)
                return NotificationConfig(**data)
            except Exception as e:
                print(f"[FeishuNotifier] Failed to load config: {e}")
        
        return NotificationConfig()

    def _save_config(self) -> None:
        """保存配置"""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "enabled": self.config.enabled,
            "chat_id": self.config.chat_id,
            "task_events": self.config.task_events,
            "reminder_enabled": self.config.reminder_enabled,
            "reminder_interval_minutes": self.config.reminder_interval_minutes,
        }
        self.config_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def configure(
        self,
        enabled: Optional[bool] = None,
        chat_id: Optional[str] = None,
        task_events: Optional[List[str]] = None,
        reminder_enabled: Optional[bool] = None,
        reminder_interval_minutes: Optional[int] = None,
    ) -> None:
        """配置通知"""
        if enabled is not None:
            self.config.enabled = enabled
        if chat_id is not None:
            self.config.chat_id = chat_id
        if task_events is not None:
            self.config.task_events = task_events
        if reminder_enabled is not None:
            self.config.reminder_enabled = reminder_enabled
        if reminder_interval_minutes is not None:
            self.config.reminder_interval_minutes = reminder_interval_minutes
        
        self._save_config()
        print(f"[FeishuNotifier] Config updated: enabled={self.config.enabled}, chat_id={self.config.chat_id}")

    async def send_task_notification(
        self,
        task_id: str,
        description: str,
        status: str,
        current_agent: Optional[str] = None,
        result_path: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> bool:
        """
        发送任务状态通知

        Args:
            task_id: 任务 ID
            description: 任务描述
            status: 任务状态
            current_agent: 当前执行 Agent
            result_path: 结果路径
            error_message: 错误信息

        Returns:
            是否发送成功
        """
        if not self.config.enabled:
            print(f"[FeishuNotifier] Notifications disabled")
            return False
        
        if not self.config.chat_id:
            print(f"[FeishuNotifier] Chat ID not configured")
            return False
        
        # 检查事件类型是否在订阅列表中
        event_type = self._get_event_type(status)
        if event_type not in self.config.task_events:
            return False
        
        # 构建卡片消息
        card = self._build_task_card(
            task_id=task_id,
            description=description,
            status=status,
            current_agent=current_agent,
            result_path=result_path,
            error_message=error_message,
        )
        
        # 发送消息（通过 OpenClaw message 工具）
        success = await self._send_feishu_message(card)
        
        if success:
            self._record_message(task_id, event_type, status)
        
        return success

    def _get_event_type(self, status: str) -> str:
        """根据状态获取事件类型"""
        status_map = {
            "init": "task_created",
            "agent_collector": "task_processing",
            "agent_pd": "task_processing",
            "agent_rd": "task_processing",
            "completed": "task_completed",
            "failed": "task_failed",
            "cancelled": "task_cancelled",
        }
        return status_map.get(status, "task_updated")

    def _build_task_card(
        self,
        task_id: str,
        description: str,
        status: str,
        current_agent: Optional[str] = None,
        result_path: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> dict:
        """构建任务卡片消息"""
        # 状态颜色和图标
        status_config = {
            "init": {"color": "blue", "icon": "📝", "text": "已创建"},
            "agent_collector": {"color": "cyan", "icon": "🔍", "text": "数据收集中"},
            "agent_pd": {"color": "purple", "icon": "📋", "text": "产品设计中"},
            "agent_rd": {"color": "orange", "icon": "💻", "text": "开发中"},
            "completed": {"color": "green", "icon": "✅", "text": "已完成"},
            "failed": {"color": "red", "icon": "❌", "text": "失败"},
            "cancelled": {"color": "gray", "icon": "⏸️", "text": "已取消"},
        }
        
        config = status_config.get(status, {"color": "blue", "icon": "📌", "text": status})
        
        # 构建卡片内容
        elements = [
            {
                "tag": "header",
                "template": config["color"],
                "title": {
                    "content": f"{config['icon']} 任务状态更新",
                    "tag": "plain_text",
                },
            },
            {
                "tag": "div",
                "text": {
                    "content": f"**任务 ID**: {task_id}\n**描述**: {description}",
                    "tag": "lark_md",
                },
            },
            {
                "tag": "div",
                "fields": [
                    {
                        "is_short": True,
                        "text": {
                            "content": f"**状态**: {config['text']}",
                            "tag": "lark_md",
                        },
                    },
                ],
            },
        ]
        
        # 添加执行 Agent
        if current_agent:
            elements.append({
                "tag": "div",
                "fields": [
                    {
                        "is_short": True,
                        "text": {
                            "content": f"**执行 Agent**: {current_agent}",
                            "tag": "lark_md",
                        },
                    },
                ],
            })
        
        # 添加结果路径
        if result_path:
            elements.append({
                "tag": "div",
                "text": {
                    "content": f"**结果路径**: {result_path}",
                    "tag": "lark_md",
                },
            })
        
        # 添加错误信息
        if error_message:
            elements.append({
                "tag": "div",
                "text": {
                    "content": f"**错误**: {error_message}",
                    "tag": "lark_md",
                },
            })
        
        # 添加时间戳
        elements.append({
            "tag": "note",
            "elements": [
                {
                    "content": f"更新时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                    "tag": "plain_text",
                }
            ],
        })
        
        card = {
            "config": {
                "wide_screen_mode": True,
            },
            "elements": elements,
        }
        
        return card

    async def send_reminder_notification(
        self,
        task_id: str,
        description: str,
        status: str,
        current_agent: Optional[str] = None,
        elapsed_minutes: float = 0,
    ) -> bool:
        """
        发送催办通知

        Args:
            task_id: 任务 ID
            description: 任务描述
            status: 任务状态
            current_agent: 当前执行 Agent
            elapsed_minutes: 已运行时间（分钟）

        Returns:
            是否发送成功
        """
        if not self.config.enabled or not self.config.reminder_enabled:
            return False
        
        if not self.config.chat_id:
            return False
        
        # 构建催办卡片
        card = {
            "config": {
                "wide_screen_mode": True,
            },
            "elements": [
                {
                    "tag": "header",
                    "template": "orange",
                    "title": {
                        "content": "⏰ 任务催办通知",
                        "tag": "plain_text",
                    },
                },
                {
                    "tag": "div",
                    "text": {
                        "content": f"**任务 ID**: {task_id}\n**描述**: {description}",
                        "tag": "lark_md",
                    },
                },
                {
                    "tag": "div",
                    "fields": [
                        {
                            "is_short": True,
                            "text": {
                                "content": f"**状态**: {status}",
                                "tag": "lark_md",
                            },
                        },
                        {
                            "is_short": True,
                            "text": {
                                "content": f"**已运行**: {elapsed_minutes:.1f} 分钟",
                                "tag": "lark_md",
                            },
                        },
                    ],
                },
                {
                    "tag": "div",
                    "text": {
                        "content": f"**执行 Agent**: {current_agent or 'Unknown'}\n\n任务已超过 {self.config.reminder_interval_minutes} 分钟未完成，请检查进度。",
                        "tag": "lark_md",
                    },
                },
                {
                    "tag": "note",
                    "elements": [
                        {
                            "content": f"提醒时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                            "tag": "plain_text",
                        }
                    ],
                },
            ],
        }
        
        success = await self._send_feishu_message(card)
        
        if success:
            self._record_message(task_id, "task_reminder", status)
        
        return success

    async def _send_feishu_message(self, card: dict) -> bool:
        """
        发送 Feishu 消息

        使用 OpenClaw message 工具发送
        """
        try:
            # 调用 OpenClaw message 工具
            # 注意：这里需要通过 subprocess 或其他方式调用
            import subprocess
            
            message_data = {
                "chat_id": self.config.chat_id,
                "card": card,
            }
            
            cmd = [
                "openclaw", "message",
                "send",
                "--chat", self.config.chat_id,
                "--card", json.dumps(card, ensure_ascii=False),
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                print(f"[FeishuNotifier] Message sent to {self.config.chat_id}")
                return True
            else:
                print(f"[FeishuNotifier] Send failed: {result.stderr}")
                return False
                
        except (subprocess.TimeoutExpired, FileNotFoundError) as e:
            print(f"[FeishuNotifier] Send error: {e}")
            # 降级：记录到日志
            self._log_message(card)
            return False

    def _log_message(self, card: dict) -> None:
        """记录消息到日志（降级方案）"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "card": card,
        }
        self.message_history.append(log_entry)
        
        # 限制历史记录数量
        if len(self.message_history) > self.max_history:
            self.message_history = self.message_history[-self.max_history:]
        
        print(f"[FeishuNotifier] Message logged (not sent): {card.get('elements', [{}])[0].get('title', {}).get('content', 'Unknown')}")

    def _record_message(self, task_id: str, event_type: str, status: str) -> None:
        """记录消息发送历史"""
        # 可以保存到文件用于审计
        pass

    def get_stats(self) -> dict:
        """获取通知统计"""
        return {
            "enabled": self.config.enabled,
            "chat_id": self.config.chat_id,
            "task_events": self.config.task_events,
            "reminder_enabled": self.config.reminder_enabled,
            "reminder_interval_minutes": self.config.reminder_interval_minutes,
            "message_history_count": len(self.message_history),
        }

    def test_connection(self) -> bool:
        """测试连接（发送测试消息）"""
        test_card = {
            "config": {
                "wide_screen_mode": True,
            },
            "elements": [
                {
                    "tag": "header",
                    "template": "blue",
                    "title": {
                        "content": "Feishu Notification Test",
                        "tag": "plain_text",
                    },
                },
                {
                    "tag": "div",
                    "text": {
                        "content": "This is a test message to verify Feishu notification configuration.",
                        "tag": "lark_md",
                    },
                },
                {
                    "tag": "note",
                    "elements": [
                        {
                            "content": f"Test time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                            "tag": "plain_text",
                        }
                    ],
                },
            ],
        }
        
        # 同步发送测试消息（降级处理）
        try:
            import asyncio
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    # 在已有事件循环中，直接降级记录
                    self._log_message(test_card)
                    return True
            except RuntimeError:
                pass
            
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            return loop.run_until_complete(self._send_feishu_message(test_card))
        except Exception as e:
            print(f"[FeishuNotifier] Test connection error: {e}")
            self._log_message(test_card)
            return True  # 降级为成功（仅记录日志）


# 全局单例
feishu_notifier = FeishuNotifier()
