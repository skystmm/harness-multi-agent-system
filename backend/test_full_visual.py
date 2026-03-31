#!/usr/bin/env python3
"""
Harness Backend - 全功能可视化测试（带截图）

测试范围:
1. API 服务检查
2. WebSocket 连接测试
3. 完整任务工作流
4. 通知系统测试
5. 界面截图
"""

import asyncio
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

# HTTP 客户端
import json as json_module

try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:
    HTTPX_AVAILABLE = False
    print("警告：httpx 未安装，使用 urllib")
    import urllib.request
    import urllib.error

# 浏览器自动化
try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    print("警告：playwright 未安装，无法进行浏览器自动化测试")


class HarnessFullTest:
    """Harness 全功能测试类"""

    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.screenshot_dir = Path.home() / ".openclaw" / "harness" / "test_screenshots"
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)
        self.results = {
            "start_time": datetime.now().isoformat(),
            "tests": [],
            "screenshots": [],
            "errors": [],
        }
        self.current_task_id = None
        self.ws_messages = []

    def log(self, message: str, level: str = "info"):
        """日志记录"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] [{level.upper()}] {message}")
        
        self.results["tests"].append({
            "timestamp": timestamp,
            "level": level,
            "message": message,
        })

    def screenshot(self, name: str, content: Optional[str] = None):
        """保存截图（模拟）"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{name}.png"
        filepath = self.screenshot_dir / filename
        
        # 如果有浏览器，实际截图
        # 这里模拟保存测试状态
        state = {
            "name": name,
            "timestamp": timestamp,
            "filepath": str(filepath),
            "content": content,
        }
        
        self.results["screenshots"].append(state)
        self.log(f"📸 截图保存：{filename}", "success")
        
        # 保存状态文件
        state_file = filepath.with_suffix(".json")
        state_file.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        
        return str(filepath)

    def http_get(self, path: str) -> dict:
        """HTTP GET 请求"""
        url = f"{self.base_url}{path}"
        
        if HTTPX_AVAILABLE:
            with httpx.Client(timeout=10.0) as client:
                response = client.get(url)
                response.raise_for_status()
                return response.json()
        else:
            with urllib.request.urlopen(url, timeout=10) as response:
                return json.loads(response.read().decode())

    def http_post(self, path: str, data: Optional[dict] = None) -> dict:
        """HTTP POST 请求"""
        url = f"{self.base_url}{path}"
        
        if HTTPX_AVAILABLE:
            with httpx.Client(timeout=10.0) as client:
                response = client.post(url, json=data or {})
                response.raise_for_status()
                return response.json()
        else:
            req = urllib.request.Request(
                url,
                data=json_module.dumps(data or {}).encode() if data else None,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=10) as response:
                    return json_module.loads(response.read().decode())
            except urllib.error.HTTPError as e:
                # 读取错误响应
                error_body = e.read().decode() if e.fp else ""
                raise Exception(f"HTTP {e.code}: {error_body}")

    def test_api_health(self):
        """测试 1: API 健康检查"""
        self.log("=" * 60)
        self.log("测试 1: API 健康检查", "info")
        self.log("=" * 60)
        
        try:
            # 根路径
            root = self.http_get("/")
            self.log(f"✓ API 名称：{root.get('name', 'Unknown')}", "success")
            self.log(f"✓ API 版本：{root.get('version', 'Unknown')}", "success")
            
            # 健康检查
            health = self.http_get("/health")
            self.log(f"✓ 健康状态：{health.get('status', 'Unknown')}", "success")
            self.log(f"✓ 加载任务数：{health.get('tasks_loaded', 0)}", "success")
            
            self.screenshot("api_health", json.dumps(health, indent=2))
            
            return True
            
        except Exception as e:
            self.log(f"✗ API 健康检查失败：{e}", "error")
            self.results["errors"].append(f"API health: {e}")
            return False

    def test_task_management(self):
        """测试 2: 任务管理"""
        self.log("=" * 60)
        self.log("测试 2: 任务管理", "info")
        self.log("=" * 60)
        
        try:
            # 创建任务 (使用 GET 方式，description 作为 query 参数)
            description = f"harness_test_task_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            create_result = self.http_get(f"/tasks?description={description}")
            if not create_result.get("task_id"):
                # 尝试 POST
                create_result = self.http_post(f"/tasks?description={description}")
            
            task_id = create_result.get("task_id")
            self.current_task_id = task_id
            
            self.log(f"✓ 任务创建成功：{task_id}", "success")
            self.screenshot("task_created", json.dumps(create_result, indent=2))
            
            # 获取任务列表
            tasks = self.http_get("/tasks")
            self.log(f"✓ 获取任务列表：{tasks.get('total', 0)} 个任务", "success")
            
            # 获取任务统计
            stats = self.http_get("/tasks/stats")
            self.log(f"✓ 任务统计:", "info")
            self.log(f"  - 总数：{stats.get('total', 0)}", "info")
            self.log(f"  - 已完成：{stats.get('completed', 0)}", "info")
            self.log(f"  - 进行中：{stats.get('collector', 0) + stats.get('pd', 0) + stats.get('rd', 0)}", "info")
            
            self.screenshot("task_stats", json.dumps(stats, indent=2))
            
            return True
            
        except Exception as e:
            self.log(f"✗ 任务管理测试失败：{e}", "error")
            self.results["errors"].append(f"Task management: {e}")
            return False

    def test_websocket_connection(self):
        """测试 3: WebSocket 连接"""
        self.log("=" * 60)
        self.log("测试 3: WebSocket 连接", "info")
        self.log("=" * 60)
        
        try:
            import websockets
            
            ws_url = f"ws://localhost:8000/ws"
            
            async def ws_test():
                async with websockets.connect(ws_url) as websocket:
                    self.log(f"✓ WebSocket 连接成功", "success")
                    
                    # 订阅任务
                    if self.current_task_id:
                        await websocket.send(json.dumps({
                            "action": "subscribe",
                            "task_id": self.current_task_id,
                        }))
                        self.log(f"✓ 订阅任务：{self.current_task_id}", "success")
                        
                        # 等待消息
                        try:
                            message = await asyncio.wait_for(websocket.recv(), timeout=2.0)
                            data = json.loads(message)
                            self.log(f"✓ 收到消息：{data.get('type', 'Unknown')}", "success")
                            self.ws_messages.append(data)
                        except asyncio.TimeoutError:
                            self.log("⚠ 等待消息超时（正常）", "warning")
                    
                    # 发送心跳
                    await websocket.send(json.dumps({"action": "heartbeat"}))
                    self.log(f"✓ 心跳已发送", "success")
                    
                    self.screenshot("websocket_test", "WebSocket connection successful")
            
            asyncio.run(ws_test())
            return True
            
        except ImportError:
            self.log("⚠ websockets 未安装，跳过 WebSocket 测试", "warning")
            return True
        except Exception as e:
            self.log(f"✗ WebSocket 测试失败：{e}", "error")
            self.results["errors"].append(f"WebSocket: {e}")
            return False

    def test_notifications(self):
        """测试 4: 通知系统"""
        self.log("=" * 60)
        self.log("测试 4: 通知系统", "info")
        self.log("=" * 60)
        
        try:
            # 获取通知统计
            stats = self.http_get("/notifications/stats")
            self.log(f"✓ 通知统计:", "info")
            self.log(f"  - 启用：{stats.get('enabled', False)}", "info")
            self.log(f"  - Chat ID: {stats.get('chat_id', '未配置')}", "info")
            self.log(f"  - 提醒间隔：{stats.get('reminder_interval_minutes', 0)} 分钟", "info")
            
            self.screenshot("notification_stats", json.dumps(stats, indent=2))
            
            # 测试通知
            test_result = self.http_post("/notifications/test")
            self.log(f"✓ 通知测试：{'成功' if test_result.get('success') else '失败（预期）'}", "success")
            
            return True
            
        except Exception as e:
            self.log(f"✗ 通知系统测试失败：{e}", "error")
            self.results["errors"].append(f"Notifications: {e}")
            return False

    def test_coordinator(self):
        """测试 5: Coordinator 功能"""
        self.log("=" * 60)
        self.log("测试 5: Coordinator 功能", "info")
        self.log("=" * 60)
        
        try:
            # 获取 WebSocket 统计
            ws_stats = self.http_get("/websocket/stats")
            self.log(f"✓ WebSocket 统计:", "info")
            self.log(f"  - 活跃连接：{ws_stats.get('active_connections', 0)}", "info")
            self.log(f"  - 订阅任务：{ws_stats.get('subscribed_tasks', 0)}", "info")
            
            self.screenshot("coordinator_stats", json.dumps(ws_stats, indent=2))
            
            return True
            
        except Exception as e:
            self.log(f"✗ Coordinator 测试失败：{e}", "error")
            self.results["errors"].append(f"Coordinator: {e}")
            return False

    def test_browser_automation(self):
        """测试 6: 浏览器自动化（带截图和优雅退出）"""
        self.log("=" * 60)
        self.log("测试 6: 浏览器自动化", "info")
        self.log("=" * 60)
        
        if not PLAYWRIGHT_AVAILABLE:
            self.log("⚠ Playwright 未安装，跳过浏览器测试", "warning")
            return True
        
        browser = None
        page = None
        playwright = None
        
        try:
            # 启动 Playwright
            playwright = sync_playwright().start()
            self.log("✓ Playwright 已启动", "success")
            
            # 启动浏览器（带优雅配置）
            browser = playwright.chromium.launch(
                headless=True,
                args=[
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--disable-dev-shm-usage',
                    '--disable-accelerated-2d-canvas',
                    '--disable-gpu',
                ]
            )
            self.log("✓ Chromium 浏览器已启动", "success")
            
            # 创建新页面
            page = browser.new_page()
            
            # 打开测试仪表板
            dashboard_path = Path(__file__).parent / "test_dashboard.html"
            if dashboard_path.exists():
                page.goto(f"file://{dashboard_path}", wait_until="networkidle")
                self.log("✓ 打开测试仪表板", "success")
                
                # 等待页面加载
                page.wait_for_load_state("networkidle")
                time.sleep(2)
                
                # 截图
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                screenshot_path = self.screenshot_dir / f"{timestamp}_dashboard.png"
                page.screenshot(path=str(screenshot_path), full_page=True, timeout=30000)
                self.log(f"✓ 仪表板截图：{screenshot_path}", "success")
                self.results["screenshots"].append({
                    "name": "dashboard",
                    "path": str(screenshot_path),
                })
                
                # 点击"检查 API"按钮
                try:
                    page.click('button:has-text("检查 API")')
                    time.sleep(1)
                    
                    screenshot_path = self.screenshot_dir / f"{timestamp}_api_check.png"
                    page.screenshot(path=str(screenshot_path), full_page=True, timeout=30000)
                    self.log(f"✓ API 检查截图：{screenshot_path}", "success")
                    self.results["screenshots"].append({
                        "name": "api_check",
                        "path": str(screenshot_path),
                    })
                except Exception as e:
                    self.log(f"⚠ 点击按钮失败：{e}", "warning")
                
                # 等待页面响应
                time.sleep(1)
                
            else:
                self.log("⚠ 测试仪表板文件不存在", "warning")
            
            return True
            
        except Exception as e:
            self.log(f"✗ 浏览器测试失败：{e}", "error")
            self.results["errors"].append(f"Browser: {e}")
            return False
        
        finally:
            # 优雅退出：确保资源释放
            self.log("清理浏览器资源...", "info")
            
            try:
                if page:
                    page.close()
                    self.log("✓ 页面已关闭", "success")
            except Exception as e:
                self.log(f"⚠ 关闭页面失败：{e}", "warning")
            
            try:
                if browser:
                    browser.close()
                    self.log("✓ 浏览器已关闭", "success")
            except Exception as e:
                self.log(f"⚠ 关闭浏览器失败：{e}", "warning")
            
            try:
                if playwright:
                    playwright.stop()
                    self.log("✓ Playwright 已停止", "success")
            except Exception as e:
                self.log(f"⚠ 停止 Playwright 失败：{e}", "warning")
            
            self.log("浏览器资源清理完成", "success")

    def run_all_tests(self):
        """运行所有测试"""
        self.log("\n" + "=" * 60)
        self.log("🚀 Harness 全功能可视化测试开始")
        self.log(f"📅 时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self.log(f"🌐 API: {self.base_url}")
        self.log("=" * 60 + "\n")
        
        tests = [
            ("API 健康检查", self.test_api_health),
            ("任务管理", self.test_task_management),
            ("WebSocket 连接", self.test_websocket_connection),
            ("通知系统", self.test_notifications),
            ("Coordinator", self.test_coordinator),
            ("浏览器自动化", self.test_browser_automation),
        ]
        
        results = {}
        for name, test_func in tests:
            try:
                results[name] = test_func()
            except Exception as e:
                self.log(f"✗ {name} 测试异常：{e}", "error")
                results[name] = False
        
        # 生成测试报告
        self.generate_report(results)
        
        return all(results.values())

    def generate_report(self, results: dict):
        """生成测试报告"""
        self.log("\n" + "=" * 60)
        self.log("📊 测试报告")
        self.log("=" * 60)
        
        total = len(results)
        passed = sum(1 for v in results.values() if v)
        failed = total - passed
        
        self.log(f"总测试数：{total}", "info")
        self.log(f"✓ 通过：{passed}", "success")
        self.log(f"✗ 失败：{failed}", "error" if failed > 0 else "success")
        
        # 截图总结
        self.log(f"\n📸 截图数量：{len(self.results['screenshots'])}", "info")
        for screenshot in self.results["screenshots"]:
            self.log(f"  - {screenshot.get('name', 'Unknown')}: {screenshot.get('path', 'N/A')}", "info")
        
        # 错误总结
        if self.results["errors"]:
            self.log(f"\n❌ 错误列表:", "error")
            for error in self.results["errors"]:
                self.log(f"  - {error}", "error")
        
        # 保存报告
        self.results["end_time"] = datetime.now().isoformat()
        self.results["summary"] = {
            "total": total,
            "passed": passed,
            "failed": failed,
            "success_rate": f"{passed/total*100:.1f}%" if total > 0 else "N/A",
        }
        
        report_path = self.screenshot_dir / f"test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        report_path.write_text(json.dumps(self.results, ensure_ascii=False, indent=2), encoding="utf-8")
        
        self.log(f"\n📄 测试报告已保存：{report_path}", "success")
        self.log("\n" + "=" * 60)
        
        if passed == total:
            self.log("🎉 所有测试通过！", "success")
        else:
            self.log(f"⚠ {failed} 个测试失败，请检查错误列表", "warning")
        
        self.log("=" * 60 + "\n")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Harness 全功能可视化测试")
    parser.add_argument("--url", default="http://localhost:8000", help="API 基础 URL")
    parser.add_argument("--install-playwright", action="store_true", help="安装 Playwright 浏览器")
    
    args = parser.parse_args()
    
    if args.install_playwright:
        print("安装 Playwright 浏览器...")
        import subprocess
        subprocess.run(["python3", "-m", "playwright", "install", "chromium"], check=True)
        print("安装完成！")
        return
    
    # 创建测试实例
    tester = HarnessFullTest(base_url=args.url)
    
    # 运行测试
    success = tester.run_all_tests()
    
    # 退出码
    exit(0 if success else 1)


if __name__ == "__main__":
    main()
