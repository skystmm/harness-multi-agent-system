#!/usr/bin/env python3
"""
GitHub 推送脚本（无需 sudo 权限）

使用 PyGithub 库创建仓库并推送
"""

import subprocess
import sys
import os

def check_git_config():
    """检查 Git 配置"""
    print("📋 检查 Git 配置...")
    
    result = subprocess.run(['git', 'config', 'user.name'], capture_output=True, text=True)
    if not result.stdout.strip():
        print("❌ 未配置 Git 用户名")
        name = input("请输入 Git 用户名：")
        subprocess.run(['git', 'config', 'user.name', name])
    
    result = subprocess.run(['git', 'config', 'user.email'], capture_output=True, text=True)
    if not result.stdout.strip():
        print("❌ 未配置 Git 邮箱")
        email = input("请输入 Git 邮箱：")
        subprocess.run(['git', 'config', 'user.email', email])
    
    print("✅ Git 配置完成\n")

def create_github_repo(token, repo_name, description=""):
    """使用 GitHub API 创建仓库"""
    import urllib.request
    import json
    
    print(f"📦 创建 GitHub 仓库：{repo_name}...")
    
    url = "https://api.github.com/user/repos"
    headers = {
        "Authorization": f"token {token}",
        "Content-Type": "application/json",
        "User-Agent": "Harness-Deploy-Script"
    }
    
    data = json.dumps({
        "name": repo_name,
        "description": description,
        "public": True,
        "auto_init": False
    }).encode('utf-8')
    
    try:
        req = urllib.request.Request(url, data=data, headers=headers, method='POST')
        with urllib.request.urlopen(req, timeout=30) as response:
            result = json.loads(response.read().decode())
            print(f"✅ 仓库创建成功：{result['html_url']}\n")
            return result['clone_url'], result['ssh_url']
    except urllib.error.HTTPError as e:
        error_body = e.read().decode()
        print(f"❌ 创建失败：{e.code} {error_body}\n")
        return None, None

def push_to_github(remote_url, branch="main"):
    """推送到 GitHub"""
    print(f"🚀 推送到 GitHub...")
    
    # 添加远程仓库
    subprocess.run(['git', 'remote', 'remove', 'origin'], capture_output=True)
    result = subprocess.run(['git', 'remote', 'add', 'origin', remote_url], capture_output=True, text=True)
    
    if result.returncode != 0 and "already exists" not in result.stderr:
        print(f"❌ 添加远程仓库失败：{result.stderr}")
        return False
    
    # 推送
    result = subprocess.run(['git', 'push', '-u', 'origin', branch], capture_output=True, text=True)
    
    if result.returncode == 0:
        print(f"✅ 推送成功！\n")
        print(f"📊 推送统计:")
        print(f"   - 分支：{branch}")
        print(f"   - 远程：{remote_url}")
        return True
    else:
        print(f"❌ 推送失败：{result.stderr}")
        return False

def main():
    """主函数"""
    print("=" * 60)
    print("🚀 Harness GitHub 推送脚本")
    print("=" * 60)
    print()
    
    # 检查 Git 配置
    check_git_config()
    
    # 获取 GitHub Token
    print("🔑 请输入 GitHub Personal Access Token")
    print("   获取地址：https://github.com/settings/tokens")
    print("   需要的权限：repo (完整控制)")
    print()
    token = input("Token: ").strip()
    
    if not token:
        print("❌ Token 不能为空")
        sys.exit(1)
    
    # 仓库信息
    repo_name = "harness-multi-agent-system"
    description = "多 Agent 协作系统 - FastAPI + WebSocket + Feishu | 性能评级 A (479 req/s)"
    
    # 创建仓库
    https_url, ssh_url = create_github_repo(token, repo_name, description)
    
    if not https_url:
        print("❌ 仓库创建失败")
        sys.exit(1)
    
    # 选择推送方式
    print("📤 选择推送方式:")
    print("   1. HTTPS (需要每次输入 Token)")
    print("   2. SSH (推荐，需要配置 SSH 密钥)")
    print()
    choice = input("请选择 (1/2): ").strip()
    
    remote_url = ssh_url if choice == "2" else https_url
    
    # 推送
    if push_to_github(remote_url):
        print("=" * 60)
        print("✅ 推送完成！")
        print("=" * 60)
        print()
        print(f"📦 仓库地址：{https_url.replace('.git', '')}")
        print()
        print("📋 后续步骤:")
        print("   1. 访问仓库地址查看代码")
        print("   2. 添加 README 截图")
        print("   3. 配置 GitHub Actions")
        print("   4. 添加 License")
        print()
    else:
        print("❌ 推送失败")
        sys.exit(1)

if __name__ == "__main__":
    main()
