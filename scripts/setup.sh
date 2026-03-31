#!/bin/bash

# Harness 工程初始化脚本
# 用于设置开发环境、安装依赖、配置预提交钩子

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HARNESS_ROOT="$(dirname "$SCRIPT_DIR")"

echo "🔧 Harness 工程初始化"
echo "===================="
echo ""

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 检查 Python 版本
echo "📋 检查 Python 版本..."
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "   Python 版本：$PYTHON_VERSION"

if ! python3 -c "import sys; exit(0) if sys.version_info >= (3, 11) else exit(1)"; then
    echo -e "${RED}❌ Python 版本需要 >= 3.11${NC}"
    exit 1
fi
echo -e "${GREEN}✅ Python 版本检查通过${NC}"
echo ""

# 检查 Node.js 版本
echo "📋 检查 Node.js 版本..."
if command -v node &> /dev/null; then
    NODE_VERSION=$(node --version)
    echo "   Node.js 版本：$NODE_VERSION"
    echo -e "${GREEN}✅ Node.js 已安装${NC}"
else
    echo -e "${YELLOW}⚠️  Node.js 未安装，前端开发需要 Node.js >= 18${NC}"
fi
echo ""

# 安装后端依赖
echo "📦 安装后端依赖..."
cd "$HARNESS_ROOT/backend"

if [ -f "pyproject.toml" ]; then
    pip install -e ".[dev]"
    echo -e "${GREEN}✅ 后端依赖安装完成${NC}"
else
    echo -e "${RED}❌ pyproject.toml 不存在${NC}"
    exit 1
fi
echo ""

# 安装前端依赖
echo "📦 安装前端依赖..."
cd "$HARNESS_ROOT/frontend"

if [ -f "package.json" ]; then
    npm install
    echo -e "${GREEN}✅ 前端依赖安装完成${NC}"
else
    echo -e "${YELLOW}⚠️  package.json 不存在，跳过前端依赖安装${NC}"
fi
echo ""

# 配置预提交钩子
echo "🪝 配置预提交钩子..."
cd "$HARNESS_ROOT/backend"

if command -v pre-commit &> /dev/null; then
    pre-commit install
    echo -e "${GREEN}✅ 预提交钩子配置完成${NC}"
else
    echo -e "${YELLOW}⚠️  pre-commit 未安装，跳过钩子配置${NC}"
fi
echo ""

# 运行代码检查
echo "🔍 运行代码检查..."
cd "$HARNESS_ROOT/backend"

if command -v ruff &> /dev/null; then
    ruff check src/
    echo -e "${GREEN}✅ Ruff 检查完成${NC}"
fi

if command -v mypy &> /dev/null; then
    mypy src/ --ignore-missing-imports || true
    echo -e "${GREEN}✅ MyPy 类型检查完成${NC}"
fi
echo ""

# 创建必要目录
echo "📁 创建必要目录..."
mkdir -p "$HARNESS_ROOT/backend/src/__pycache__"
mkdir -p "$HARNESS_ROOT/frontend/.next"
echo -e "${GREEN}✅ 目录创建完成${NC}"
echo ""

# 创建环境变量文件
echo "⚙️  创建环境变量文件..."
if [ ! -f "$HARNESS_ROOT/backend/.env" ]; then
    cat > "$HARNESS_ROOT/backend/.env" << EOF
# Harness Backend 环境变量

# OpenClaw Gateway 配置
OPENCLAW_GATEWAY_URL=http://localhost:8080

# 服务器配置
HOST=0.0.0.0
PORT=8000
DEBUG=true

# 日志配置
LOG_LEVEL=INFO
EOF
    echo -e "${GREEN}✅ .env 文件创建完成${NC}"
else
    echo -e "${YELLOW}⚠️  .env 文件已存在，跳过创建${NC}"
fi
echo ""

# 完成
echo "===================="
echo -e "${GREEN}✅ Harness 工程初始化完成！${NC}"
echo ""
echo "下一步:"
echo "  1. 编辑 backend/.env 配置文件"
echo "  2. 运行 'cd backend && uvicorn src.main:app --reload' 启动后端"
echo "  3. 运行 'cd frontend && npm run dev' 启动前端"
echo ""
