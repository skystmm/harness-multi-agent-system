"""
Harness Backend - 代码格式化工具

集成 Prettier (TypeScript) 和 Black (Python) 进行代码格式化
"""

import subprocess
from pathlib import Path
from typing import Optional


class CodeFormatter:
    """
    代码格式化工具

    支持:
    - Prettier (TypeScript/JavaScript)
    - Black (Python)
    - 自定义格式化规则
    """

    def __init__(self):
        self.prettier_available = self._check_prettier()
        self.black_available = self._check_black()

    def _check_prettier(self) -> bool:
        """检查 Prettier 是否可用"""
        try:
            result = subprocess.run(
                ["npx", "prettier", "--version"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            return result.returncode == 0
        except Exception:
            return False

    def _check_black(self) -> bool:
        """检查 Black 是否可用"""
        try:
            result = subprocess.run(
                ["black", "--version"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            return result.returncode == 0
        except Exception:
            return False

    def format_typescript(self, content: str, file_path: Optional[str] = None) -> str:
        """
        格式化 TypeScript 代码

        Args:
            content: 代码内容
            file_path: 文件路径（用于错误提示）

        Returns:
            格式化后的代码
        """
        if not self.prettier_available:
            # 降级：基础格式化
            return self._basic_format_typescript(content)

        try:
            result = subprocess.run(
                ["npx", "prettier", "--parser", "typescript"],
                input=content,
                capture_output=True,
                text=True,
                timeout=30,
            )
            
            if result.returncode == 0:
                return result.stdout
            else:
                print(f"[CodeFormatter] Prettier error: {result.stderr}")
                return self._basic_format_typescript(content)
                
        except subprocess.TimeoutExpired:
            print(f"[CodeFormatter] Prettier timeout")
            return self._basic_format_typescript(content)
        except Exception as e:
            print(f"[CodeFormatter] Format error: {e}")
            return self._basic_format_typescript(content)

    def _basic_format_typescript(self, content: str) -> str:
        """基础 TypeScript 格式化（不依赖外部工具）"""
        lines = content.split("\n")
        formatted_lines = []
        
        for line in lines:
            # 移除行尾空格
            line = line.rstrip()
            # 确保行宽不超过 120
            if len(line) > 120:
                # 简单处理：不截断，但记录警告
                pass
            formatted_lines.append(line)
        
        # 移除连续的空行（保留最多 2 个空行）
        result_lines = []
        empty_count = 0
        for line in formatted_lines:
            if line.strip() == "":
                empty_count += 1
                if empty_count <= 2:
                    result_lines.append(line)
            else:
                empty_count = 0
                result_lines.append(line)
        
        # 确保文件末尾有换行
        result = "\n".join(result_lines)
        if not result.endswith("\n"):
            result += "\n"
        
        return result

    def format_python(self, content: str, file_path: Optional[str] = None) -> str:
        """
        格式化 Python 代码

        Args:
            content: 代码内容
            file_path: 文件路径（用于错误提示）

        Returns:
            格式化后的代码
        """
        if not self.black_available:
            # 降级：基础格式化
            return self._basic_format_python(content)

        try:
            result = subprocess.run(
                ["black", "-", "--quiet"],
                input=content,
                capture_output=True,
                text=True,
                timeout=30,
            )
            
            if result.returncode == 0:
                return result.stdout
            else:
                print(f"[CodeFormatter] Black error: {result.stderr}")
                return self._basic_format_python(content)
                
        except subprocess.TimeoutExpired:
            print(f"[CodeFormatter] Black timeout")
            return self._basic_format_python(content)
        except Exception as e:
            print(f"[CodeFormatter] Format error: {e}")
            return self._basic_format_python(content)

    def _basic_format_python(self, content: str) -> str:
        """基础 Python 格式化（不依赖外部工具）"""
        lines = content.split("\n")
        formatted_lines = []
        
        for line in lines:
            # 移除行尾空格
            line = line.rstrip()
            formatted_lines.append(line)
        
        # 移除连续的空行（保留最多 2 个空行）
        result_lines = []
        empty_count = 0
        for line in formatted_lines:
            if line.strip() == "":
                empty_count += 1
                if empty_count <= 2:
                    result_lines.append(line)
            else:
                empty_count = 0
                result_lines.append(line)
        
        # 确保文件末尾有换行
        result = "\n".join(result_lines)
        if not result.endswith("\n"):
            result += "\n"
        
        return result

    def format_file(self, file_path: Path) -> bool:
        """
        格式化文件

        Args:
            file_path: 文件路径

        Returns:
            是否格式化成功
        """
        if not file_path.exists():
            print(f"[CodeFormatter] File not found: {file_path}")
            return False

        content = file_path.read_text(encoding="utf-8")
        ext = file_path.suffix.lower()

        if ext in (".ts", ".tsx"):
            formatted = self.format_typescript(content, str(file_path))
        elif ext == ".py":
            formatted = self.format_python(content, str(file_path))
        else:
            print(f"[CodeFormatter] Unsupported file type: {ext}")
            return False

        if formatted != content:
            file_path.write_text(formatted, encoding="utf-8")
            print(f"[CodeFormatter] Formatted: {file_path}")
            return True
        
        return False

    def get_status(self) -> dict:
        """获取格式化器状态"""
        return {
            "prettier_available": self.prettier_available,
            "black_available": self.black_available,
        }


# 全局单例
code_formatter = CodeFormatter()
