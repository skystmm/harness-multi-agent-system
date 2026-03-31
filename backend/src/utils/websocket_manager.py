"""
Harness Backend - WebSocket 实时推送服务

提供任务状态变更的实时推送功能
"""

import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, Set, Dict

# FastAPI WebSocket support (optional)
try:
    from fastapi import WebSocket, WebSocketDisconnect
    from starlette.websockets import WebSocketState
    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False
    WebSocket = type('WebSocket', (), {})
    WebSocketDisconnect = Exception
    WebSocketState = type('WebSocketState', (), {'CONNECTED': 'CONNECTED'})


class WebSocketManager:
    """
    WebSocket 连接管理器

    核心职责:
    - 管理 WebSocket 连接
    - 按任务 ID 广播消息
    - 按客户端 ID 发送消息
    - 心跳检测
    """

    def __init__(self):
        # 活跃连接
        self.active_connections: Set[WebSocket] = set()
        # 客户端 ID -> WebSocket 映射
        self.client_connections: Dict[str, WebSocket] = {}
        # 任务 ID -> 订阅者客户端 ID 集合
        self.task_subscribers: Dict[str, Set[str]] = {}
        # 心跳间隔（秒）
        self.heartbeat_interval = 30
        # 心跳超时（秒）
        self.heartbeat_timeout = 90
        # 最后心跳时间
        self.last_heartbeat: Dict[WebSocket, datetime] = {}
        # 心跳任务
        self.heartbeat_task: Optional[asyncio.Task] = None
        # 状态文件
        self.state_file = Path.home() / ".openclaw" / "workspace-assistent" / "websocket_state.json"
        self._load_state()

    def _load_state(self) -> None:
        """加载状态"""
        if self.state_file.exists():
            try:
                content = self.state_file.read_text(encoding="utf-8")
                data = json.loads(content)
                self.heartbeat_interval = data.get("heartbeat_interval", 30)
                self.heartbeat_timeout = data.get("heartbeat_timeout", 90)
            except Exception as e:
                print(f"[WebSocket] Failed to load state: {e}")

    def _save_state(self) -> None:
        """保存状态"""
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "heartbeat_interval": self.heartbeat_interval,
            "heartbeat_timeout": self.heartbeat_timeout,
        }
        self.state_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    async def connect(self, websocket: WebSocket, client_id: str) -> bool:
        """
        接受 WebSocket 连接

        Args:
            websocket: WebSocket 连接
            client_id: 客户端 ID

        Returns:
            是否连接成功
        """
        try:
            await websocket.accept()
            self.active_connections.add(websocket)
            self.client_connections[client_id] = websocket
            self.last_heartbeat[websocket] = datetime.now()
            
            # 发送欢迎消息
            await self.send_personal_message(
                websocket,
                {
                    "type": "connected",
                    "client_id": client_id,
                    "timestamp": datetime.now().isoformat(),
                }
            )
            
            print(f"[WebSocket] Client connected: {client_id}")
            return True
            
        except Exception as e:
            print(f"[WebSocket] Connection failed: {e}")
            return False

    def disconnect(self, websocket: WebSocket) -> None:
        """
        断开 WebSocket 连接

        Args:
            websocket: WebSocket 连接
        """
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        
        # 移除客户端映射
        client_id = None
        for cid, ws in self.client_connections.items():
            if ws == websocket:
                client_id = cid
                break
        
        if client_id:
            del self.client_connections[client_id]
            # 从所有任务订阅中移除
            for task_id, subscribers in self.task_subscribers.items():
                subscribers.discard(client_id)
        
        # 移除心跳记录
        if websocket in self.last_heartbeat:
            del self.last_heartbeat[websocket]
        
        print(f"[WebSocket] Client disconnected: {client_id}")

    async def subscribe(self, client_id: str, task_id: str) -> bool:
        """
        订阅任务更新

        Args:
            client_id: 客户端 ID
            task_id: 任务 ID

        Returns:
            是否订阅成功
        """
        if client_id not in self.client_connections:
            return False
        
        if task_id not in self.task_subscribers:
            self.task_subscribers[task_id] = set()
        
        self.task_subscribers[task_id].add(client_id)
        print(f"[WebSocket] Client {client_id} subscribed to task {task_id}")
        return True

    async def unsubscribe(self, client_id: str, task_id: str) -> bool:
        """
        取消订阅任务

        Args:
            client_id: 客户端 ID
            task_id: 任务 ID

        Returns:
            是否取消成功
        """
        if task_id in self.task_subscribers:
            self.task_subscribers[task_id].discard(client_id)
            print(f"[WebSocket] Client {client_id} unsubscribed from task {task_id}")
            return True
        return False

    async def send_personal_message(self, websocket: WebSocket, message: dict) -> bool:
        """
        发送个人消息

        Args:
            websocket: WebSocket 连接
            message: 消息字典

        Returns:
            是否发送成功
        """
        try:
            if websocket.application_state == WebSocketState.CONNECTED:
                await websocket.send_json(message)
                return True
        except Exception as e:
            print(f"[WebSocket] Send failed: {e}")
        return False

    async def broadcast_to_task(self, task_id: str, message: dict) -> int:
        """
        广播任务更新给所有订阅者

        Args:
            task_id: 任务 ID
            message: 消息字典

        Returns:
            成功发送的客户端数量
        """
        if task_id not in self.task_subscribers:
            return 0
        
        message["type"] = "task_update"
        message["task_id"] = task_id
        message["timestamp"] = datetime.now().isoformat()
        
        success_count = 0
        subscribers_to_remove = []
        
        for client_id in self.task_subscribers[task_id]:
            websocket = self.client_connections.get(client_id)
            if websocket:
                if await self.send_personal_message(websocket, message):
                    success_count += 1
                else:
                    subscribers_to_remove.append(client_id)
        
        # 清理失效的订阅
        for client_id in subscribers_to_remove:
            self.task_subscribers[task_id].discard(client_id)
        
        if success_count > 0:
            print(f"[WebSocket] Broadcast to {success_count} subscribers for task {task_id}")
        
        return success_count

    async def broadcast_to_all(self, message: dict) -> int:
        """
        广播消息给所有连接

        Args:
            message: 消息字典

        Returns:
            成功发送的客户端数量
        """
        message["timestamp"] = datetime.now().isoformat()
        
        success_count = 0
        connections_to_remove = []
        
        for websocket in self.active_connections:
            try:
                await websocket.send_json(message)
                success_count += 1
            except Exception:
                connections_to_remove.append(websocket)
        
        # 清理失效连接
        for websocket in connections_to_remove:
            self.disconnect(websocket)
        
        return success_count

    async def send_task_update(
        self,
        task_id: str,
        status: str,
        description: str,
        current_agent: Optional[str] = None,
        result_path: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> int:
        """
        发送任务状态更新

        Args:
            task_id: 任务 ID
            status: 任务状态
            description: 任务描述
            current_agent: 当前执行 Agent
            result_path: 结果路径
            error_message: 错误信息

        Returns:
            成功发送的客户端数量
        """
        message = {
            "status": status,
            "description": description,
            "current_agent": current_agent,
            "result_path": result_path,
            "error_message": error_message,
        }
        
        return await self.broadcast_to_task(task_id, message)

    def start_heartbeat_checker(self) -> asyncio.Task:
        """
        启动心跳检测

        Returns:
            心跳检测任务
        """
        async def check_heartbeats():
            while True:
                await asyncio.sleep(self.heartbeat_interval)
                
                now = datetime.now()
                disconnected = []
                
                for websocket, last_time in self.last_heartbeat.items():
                    elapsed = (now - last_time).total_seconds()
                    if elapsed > self.heartbeat_timeout:
                        print(f"[WebSocket] Heartbeat timeout for client")
                        disconnected.append(websocket)
                
                for websocket in disconnected:
                    self.disconnect(websocket)
                
                if disconnected:
                    print(f"[WebSocket] Removed {len(disconnected)} timed out connections")
        
        self.heartbeat_task = asyncio.create_task(check_heartbeats())
        print(f"[WebSocket] Heartbeat checker started (interval={self.heartbeat_interval}s, timeout={self.heartbeat_timeout}s)")
        return self.heartbeat_task

    def stop_heartbeat_checker(self) -> None:
        """停止心跳检测"""
        if self.heartbeat_task:
            self.heartbeat_task.cancel()
            self.heartbeat_task = None
            print(f"[WebSocket] Heartbeat checker stopped")

    def get_stats(self) -> dict:
        """获取连接统计"""
        return {
            "active_connections": len(self.active_connections),
            "total_clients": len(self.client_connections),
            "subscribed_tasks": len(self.task_subscribers),
            "task_subscribers": {
                task_id: len(subscribers)
                for task_id, subscribers in self.task_subscribers.items()
            },
            "config": {
                "heartbeat_interval": self.heartbeat_interval,
                "heartbeat_timeout": self.heartbeat_timeout,
            },
        }

    def set_config(
        self,
        heartbeat_interval: Optional[int] = None,
        heartbeat_timeout: Optional[int] = None,
    ) -> None:
        """设置配置"""
        if heartbeat_interval is not None:
            self.heartbeat_interval = heartbeat_interval
        if heartbeat_timeout is not None:
            self.heartbeat_timeout = heartbeat_timeout
        self._save_state()
        print(f"[WebSocket] Config updated: interval={self.heartbeat_interval}s, timeout={self.heartbeat_timeout}s")


# 全局单例
websocket_manager = WebSocketManager()
