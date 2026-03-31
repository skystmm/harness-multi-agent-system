#!/usr/bin/env python3
"""
Harness Backend - WebSocket 和通知集成测试
"""

import asyncio
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.agents.assistant import TaskStatus, AgentType
from src.coordinator import coordinator
from src.utils.websocket_manager import websocket_manager
from src.utils.feishu_notifier import feishu_notifier, NotificationConfig


async def test_websocket_manager():
    """测试 WebSocket 管理器"""
    print("\n" + "=" * 60)
    print("Testing WebSocket Manager")
    print("=" * 60)
    
    # 获取统计
    stats = websocket_manager.get_stats()
    print(f"\n[1/4] WebSocket stats:")
    print(f"  Active connections: {stats['active_connections']}")
    print(f"  Total clients: {stats['total_clients']}")
    print(f"  Subscribed tasks: {stats['subscribed_tasks']}")
    
    # 配置 WebSocket
    websocket_manager.set_config(
        heartbeat_interval=30,
        heartbeat_timeout=90,
    )
    print(f"\n[2/4] Configured: interval=30s, timeout=90s")
    
    # 模拟任务订阅（无实际连接）
    print(f"\n[3/4] Testing task subscription logic...")
    
    # 测试广播（无连接时应该返回 0）
    count = await websocket_manager.broadcast_to_task(
        "test_task_id",
        {"status": "test"}
    )
    print(f"  Broadcast to task: {count} clients")
    
    # 启动心跳检测
    websocket_manager.start_heartbeat_checker()
    print(f"\n[4/4] Heartbeat checker started")
    
    print(f"\n✓ WebSocket manager test completed")
    
    return True


async def test_feishu_notifier():
    """测试 Feishu 通知器"""
    print("\n" + "=" * 60)
    print("Testing Feishu Notifier")
    print("=" * 60)
    
    # 获取统计
    stats = feishu_notifier.get_stats()
    print(f"\n[1/4] Notifier stats:")
    print(f"  Enabled: {stats['enabled']}")
    print(f"  Chat ID: {stats['chat_id'] or '(not configured)'}")
    print(f"  Task events: {stats['task_events']}")
    print(f"  Reminder enabled: {stats['reminder_enabled']}")
    
    # 配置通知
    feishu_notifier.configure(
        enabled=True,
        chat_id="test_chat_id",
        task_events=["task_created", "task_completed", "task_failed"],
        reminder_enabled=True,
        reminder_interval_minutes=15,
    )
    print(f"\n[2/4] Configured notification")
    
    # 测试构建卡片（不实际发送）
    print(f"\n[3/4] Testing card building...")
    card = feishu_notifier._build_task_card(
        task_id="【测试任务_20260331】",
        description="测试任务描述",
        status="completed",
        current_agent="rd",
        result_path="/path/to/result",
    )
    print(f"  Card elements: {len(card['elements'])}")
    print(f"  Card title: {card['elements'][0]['title']['content']}")
    
    # 测试发送（会失败因为 chat_id 不存在，但会降级到日志）
    success = await feishu_notifier.send_task_notification(
        task_id="【测试任务_20260331】",
        description="测试任务描述",
        status="completed",
        current_agent="rd",
        result_path="/path/to/result",
    )
    print(f"\n[4/4] Send notification: {'Success' if success else 'Logged (expected)'}")
    
    print(f"\n✓ Feishu notifier test completed")
    
    return True


async def test_coordinator_integration():
    """测试 Coordinator 集成"""
    print("\n" + "=" * 60)
    print("Testing Coordinator Integration")
    print("=" * 60)
    
    # 创建任务
    task = coordinator.assistant.create_task("WebSocket 和通知集成测试")
    print(f"\n[1/5] Created task: {task.task_id}")
    
    # 配置通知
    feishu_notifier.configure(
        enabled=True,
        chat_id="test_chat",
    )
    print(f"[2/5] Configured Feishu notification")
    
    # 启动后台轮询（集成 WebSocket 和 Feishu）
    callback_count = [0]
    
    async def callback(task_info):
        callback_count[0] += 1
        print(f"  [Callback] Status: {task_info.status.value}")
    
    started = await coordinator.start_background_polling(
        task_id=task.task_id,
        callback=callback,
        interval_seconds=2,
        enable_websocket=True,
        enable_feishu=True,
    )
    print(f"[3/5] Started background polling with WebSocket + Feishu: {started}")
    
    # 获取 WebSocket 统计
    ws_stats = websocket_manager.get_stats()
    print(f"[4/5] WebSocket stats: {ws_stats['active_connections']} connections")
    
    # 等待一小段时间
    await asyncio.sleep(3)
    
    # 完成任务
    coordinator.complete_task(task.task_id, result_path="/test/result")
    await asyncio.sleep(3)
    
    # 停止轮询
    coordinator.stop_background_polling(task.task_id)
    
    # 获取通知统计
    notif_stats = feishu_notifier.get_stats()
    print(f"[5/5] Notification history: {notif_stats['message_history_count']} messages")
    
    print(f"\n✓ Coordinator integration test completed")
    print(f"  Callback called {callback_count[0]} times")
    
    return True


async def test_notification_cards():
    """测试通知卡片构建"""
    print("\n" + "=" * 60)
    print("Testing Notification Cards")
    print("=" * 60)
    
    # 测试不同状态的卡片
    statuses = ["init", "agent_collector", "agent_pd", "agent_rd", "completed", "failed"]
    
    print(f"\n[1/1] Building cards for different statuses:")
    
    for status in statuses:
        card = feishu_notifier._build_task_card(
            task_id=f"【测试_{status}】",
            description="测试任务",
            status=status,
            current_agent="collector" if "agent" in status else None,
        )
        title = card['elements'][0]['title']['content']
        template = card['elements'][0]['template']
        print(f"  {status}: {title} (template: {template})")
    
    print(f"\n✓ Notification cards test completed")
    
    return True


async def main():
    """主测试函数"""
    print("=" * 60)
    print("Harness Backend - WebSocket & Notification Tests")
    print("=" * 60)
    print(f"Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    results = {}
    
    try:
        print("\n" + "=" * 60)
        print("Starting WebSocket & Notification Test Suite")
        print("=" * 60)
        
        results["websocket"] = await test_websocket_manager()
        results["feishu"] = await test_feishu_notifier()
        results["cards"] = await test_notification_cards()
        results["integration"] = await test_coordinator_integration()
        
        # 打印总结
        print("\n" + "=" * 60)
        print("✅ All WebSocket & Notification Tests Passed!")
        print("=" * 60)
        
        print("\n📊 Test Summary:")
        print(f"  - WebSocket Manager: ✓")
        print(f"  - Feishu Notifier: ✓")
        print(f"  - Notification Cards: ✓")
        print(f"  - Coordinator Integration: ✓")
        
        print("\n🔧 New Features:")
        print(f"  - Real-time WebSocket push notifications")
        print(f"  - Feishu rich card messages")
        print(f"  - Task status broadcast to subscribers")
        print(f"  - Configurable notification events")
        print(f"  - Integrated with Coordinator polling")
        
        print("\n📡 API Endpoints:")
        print(f"  - WebSocket: ws://localhost:8000/ws")
        print(f"  - GET /websocket/stats")
        print(f"  - POST /websocket/config")
        print(f"  - GET /notifications/stats")
        print(f"  - POST /notifications/config")
        print(f"  - POST /notifications/test")
        print(f"  - POST /tasks/{{task_id}}/notify")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
