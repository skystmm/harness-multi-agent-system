#!/usr/bin/env python3
"""
Harness Backend - 优化功能测试

测试新增的后台轮询、重试机制、代码格式化功能
"""

import asyncio
import sys
from datetime import datetime
from pathlib import Path

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.agents.assistant import AssistantAgent, TaskStatus, AgentType
from src.agents.rd import rd_agent, CodeLanguage
from src.coordinator import coordinator
from src.utils.task_poller import task_poller, retry_manager
from src.utils.code_formatter import code_formatter


async def test_task_poller():
    """测试任务轮询器"""
    print("\n" + "=" * 60)
    print("Testing Task Poller")
    print("=" * 60)
    
    # 创建测试任务
    task = coordinator.assistant.create_task("轮询测试任务")
    print(f"\n[1/4] Created task: {task.task_id}")
    
    # 配置轮询
    task_poller.set_config(
        timeout_minutes=5,
        reminder_interval_minutes=1,
    )
    print(f"[2/4] Configured poller: timeout=5min, reminder=1min")
    
    # 回调函数
    callback_called = []
    
    async def status_callback(task_info):
        print(f"[Callback] Task status: {task_info.status.value}")
        callback_called.append(task_info.status.value)
    
    # 启动轮询（后台）
    started = await task_poller.start_polling(
        task_id=task.task_id,
        interval_seconds=2,
        callback=status_callback,
        timeout_minutes=1,
    )
    print(f"[3/4] Started polling: {started}")
    
    # 获取轮询状态
    status = task_poller.get_polling_status()
    print(f"[4/4] Polling status: {status}")
    
    # 等待一小段时间让轮询运行
    print("\n⏳ Waiting for polling to run...")
    await asyncio.sleep(5)
    
    # 完成任务（模拟）
    coordinator.complete_task(task.task_id)
    print(f"✓ Task completed manually")
    
    # 等待轮询检测到完成
    await asyncio.sleep(3)
    
    # 停止轮询
    task_poller.stop_polling(task.task_id)
    
    print(f"\n✓ Task poller test completed")
    print(f"  Callback called {len(callback_called)} times")
    
    return True


async def test_retry_manager():
    """测试重试管理器"""
    print("\n" + "=" * 60)
    print("Testing Retry Manager")
    print("=" * 60)
    
    # 配置重试
    retry_manager.set_config(
        max_retries=3,
        base_delay_seconds=1,
        max_delay_seconds=10,
    )
    print(f"\n[1/3] Configured retry: max_retries=3, base_delay=1s")
    
    # 测试成功执行
    async def success_func():
        return "Success!"
    
    result = await retry_manager.execute_with_retry(
        success_func,
        "success_operation",
    )
    print(f"[2/3] Success execution: {result}")
    
    # 测试失败后重试成功
    attempt_count = [0]
    
    async def fail_then_succeed():
        attempt_count[0] += 1
        if attempt_count[0] < 3:
            raise Exception(f"Simulated failure {attempt_count[0]}")
        return f"Succeeded on attempt {attempt_count[0]}"
    
    result = await retry_manager.execute_with_retry(
        fail_then_succeed,
        "retry_operation",
        max_retries=3,
    )
    print(f"[3/3] Retry execution: {result}")
    
    # 测试延迟计算
    delays = [retry_manager.calculate_delay(i) for i in range(5)]
    print(f"\n✓ Retry delays (exponential backoff):")
    for i, delay in enumerate(delays):
        print(f"  Attempt {i}: {delay:.2f}s")
    
    return True


async def test_code_formatter():
    """测试代码格式化"""
    print("\n" + "=" * 60)
    print("Testing Code Formatter")
    print("=" * 60)
    
    # 获取格式化器状态
    status = code_formatter.get_status()
    print(f"\n[1/4] Formatter status:")
    print(f"  Prettier: {status['prettier_available']}")
    print(f"  Black: {status['black_available']}")
    
    # 测试 TypeScript 格式化
    ts_code = """const x=1;const y    =   2;


export function test(  ) { return x+y; }"""
    
    formatted_ts = code_formatter.format_typescript(ts_code)
    print(f"\n[2/4] TypeScript formatting:")
    print(f"  Input lines: {len(ts_code.split(chr(10)))}")
    print(f"  Output lines: {len(formatted_ts.split(chr(10)))}")
    print(f"  Formatted: {len(formatted_ts) > len(ts_code)}")
    
    # 测试 Python 格式化
    py_code = """def test(  ):
    x=1+2
    return x


"""
    
    formatted_py = code_formatter.format_python(py_code)
    print(f"\n[3/4] Python formatting:")
    print(f"  Input lines: {len(py_code.split(chr(10)))}")
    print(f"  Output lines: {len(formatted_py.split(chr(10)))}")
    
    # 测试 RD Agent 集成
    print(f"\n[4/4] Testing RD Agent integration...")
    rd_agent.set_project_root("formatter_test")
    code_file = await rd_agent.generate_code(
        requirement="测试代码格式化",
        language=CodeLanguage.TYPESCRIPT,
        file_path="test/formatted.tsx",
        auto_format=True,
    )
    print(f"  Generated and formatted: {code_file.path}")
    
    print(f"\n✓ Code formatter test completed")
    
    return True


async def test_coordinator_integration():
    """测试 Coordinator 集成"""
    print("\n" + "=" * 60)
    print("Testing Coordinator Integration")
    print("=" * 60)
    
    # 创建任务
    task = coordinator.assistant.create_task("集成测试任务")
    print(f"\n[1/3] Created task: {task.task_id}")
    
    # 配置轮询
    coordinator.set_polling_config(
        timeout_minutes=10,
        reminder_interval_minutes=2,
    )
    print(f"[2/3] Configured polling via Coordinator")
    
    # 启动后台轮询
    callback_count = [0]
    
    async def callback(task_info):
        callback_count[0] += 1
        print(f"  [Callback] Status: {task_info.status.value}")
    
    started = await coordinator.start_background_polling(
        task_id=task.task_id,
        callback=callback,
        interval_seconds=2,
    )
    print(f"[3/3] Started background polling: {started}")
    
    # 获取轮询状态
    status = coordinator.get_polling_status()
    print(f"\n✓ Polling status: {status['active_polls']} active polls")
    
    # 等待一小段时间
    await asyncio.sleep(3)
    
    # 完成任务
    coordinator.complete_task(task.task_id)
    await asyncio.sleep(3)
    
    # 停止轮询
    coordinator.stop_background_polling(task.task_id)
    
    print(f"\n✓ Coordinator integration test completed")
    print(f"  Callback called {callback_count[0]} times")
    
    return True


async def main():
    """主测试函数"""
    print("=" * 60)
    print("Harness Backend - Optimization Tests")
    print("=" * 60)
    print(f"Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    results = {}
    
    try:
        # 运行测试
        print("\n" + "=" * 60)
        print("Starting Optimization Test Suite")
        print("=" * 60)
        
        results["poller"] = await test_task_poller()
        results["retry"] = await test_retry_manager()
        results["formatter"] = await test_code_formatter()
        results["integration"] = await test_coordinator_integration()
        
        # 打印总结
        print("\n" + "=" * 60)
        print("✅ All Optimization Tests Passed!")
        print("=" * 60)
        
        print("\n📊 Test Summary:")
        print(f"  - Task Poller: ✓")
        print(f"  - Retry Manager: ✓")
        print(f"  - Code Formatter: ✓")
        print(f"  - Coordinator Integration: ✓")
        
        print("\n🔧 New Features:")
        print(f"  - Background polling with configurable intervals")
        print(f"  - Timeout detection and reminder notifications")
        print(f"  - Exponential backoff retry mechanism")
        print(f"  - Code formatting (Prettier/Black)")
        print(f"  - Integrated into RD Agent and Coordinator")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
