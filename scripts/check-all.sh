#!/bin/bash

# Harness 全量代码检查脚本
# 检查前端和后端代码质量

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HARNESS_ROOT="$(dirname "$SCRIPT_DIR")"

echo "🔍 Harness 全量代码检查"
echo "======================"
echo ""

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

ERRORS=0

# ========== 后端检查 ==========
echo "🐍 后端代码检查"
echo "--------------------"
cd "$HARNESS_ROOT/backend"

# Ruff 检查
echo "   → Ruff Lint..."
if command -v ruff &> /dev/null; then
    if ruff check src/ tests/; then
        echo -e "   ${GREEN}✅ Ruff 检查通过${NC}"
    else
        echo -e "   ${RED}❌ Ruff 检查失败${NC}"
        ERRORS=$((ERRORS + 1))
    fi
else
    echo -e "   ${YELLOW}⚠️  Ruff 未安装，跳过${NC}"
fi

# Ruff 格式化检查
echo "   → Ruff Format..."
if command -v ruff &> /dev/null; then
    if ruff format src/ tests/ --check; then
        echo -e "   ${GREEN}✅ Ruff Format 检查通过${NC}"
    else
        echo -e "   ${YELLOW}⚠️  Ruff Format 需要格式化${NC}"
        echo "      运行 'ruff format src/ tests/' 修复"
    fi
fi

# Black 格式化检查
echo "   → Black Format..."
if command -v black &> /dev/null; then
    if black src/ tests/ --check --quiet; then
        echo -e "   ${GREEN}✅ Black 检查通过${NC}"
    else
        echo -e "   ${YELLOW}⚠️  Black 需要格式化${NC}"
        echo "      运行 'black src/ tests/' 修复"
    fi
else
    echo -e "   ${YELLOW}⚠️  Black 未安装，跳过${NC}"
fi

# MyPy 类型检查
echo "   → MyPy Type Check..."
if command -v mypy &> /dev/null; then
    if mypy src/ --ignore-missing-imports --quiet; then
        echo -e "   ${GREEN}✅ MyPy 检查通过${NC}"
    else
        echo -e "   ${YELLOW}⚠️  MyPy 发现类型问题${NC}"
        echo "      运行 'mypy src/' 查看详情"
    fi
else
    echo -e "   ${YELLOW}⚠️  MyPy 未安装，跳过${NC}"
fi

# Pytest 测试
echo "   → Pytest..."
if command -v pytest &> /dev/null; then
    if pytest tests/ -q; then
        echo -e "   ${GREEN}✅ 测试通过${NC}"
    else
        echo -e "   ${RED}❌ 测试失败${NC}"
        ERRORS=$((ERRORS + 1))
    fi
else
    echo -e "   ${YELLOW}⚠️  Pytest 未安装，跳过${NC}"
fi

echo ""

# ========== 前端检查 ==========
echo "📦 前端代码检查"
echo "--------------------"
cd "$HARNESS_ROOT/frontend"

# ESLint 检查
echo "   → ESLint..."
if [ -f "package.json" ] && [ -d "node_modules" ]; then
    if npm run lint --quiet; then
        echo -e "   ${GREEN}✅ ESLint 检查通过${NC}"
    else
        echo -e "   ${RED}❌ ESLint 检查失败${NC}"
        ERRORS=$((ERRORS + 1))
    fi
else
    echo -e "   ${YELLOW}⚠️  前端依赖未安装，跳过${NC}"
fi

# Prettier 格式化检查
echo "   → Prettier..."
if [ -f "package.json" ] && [ -d "node_modules" ]; then
    if npm run format:check --silent; then
        echo -e "   ${GREEN}✅ Prettier 检查通过${NC}"
    else
        echo -e "   ${YELLOW}⚠️  Prettier 需要格式化${NC}"
        echo "      运行 'npm run format' 修复"
    fi
else
    echo -e "   ${YELLOW}⚠️  前端依赖未安装，跳过${NC}"
fi

# TypeScript 类型检查
echo "   → TypeScript..."
if [ -f "package.json" ] && [ -d "node_modules" ]; then
    if npm run typecheck --silent; then
        echo -e "   ${GREEN}✅ TypeScript 检查通过${NC}"
    else
        echo -e "   ${YELLOW}⚠️  TypeScript 发现类型问题${NC}"
        echo "      运行 'npm run typecheck' 查看详情"
    fi
else
    echo -e "   ${YELLOW}⚠️  前端依赖未安装，跳过${NC}"
fi

echo ""

# ========== 总结 ==========
echo "======================"
if [ $ERRORS -eq 0 ]; then
    echo -e "${GREEN}✅ 所有检查通过！${NC}"
    exit 0
else
    echo -e "${RED}❌ 发现 $ERRORS 个错误${NC}"
    exit 1
fi
