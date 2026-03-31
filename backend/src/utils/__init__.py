"""
Harness Backend - 工具函数
"""

import re
from datetime import datetime
from pathlib import Path
from typing import Any


def generate_task_id(description: str) -> str:
    """
    生成任务 ID

    格式：【任务描述（中文）_yyyyMMddHHmmss】

    Args:
        description: 任务描述

    Returns:
        任务 ID
    """
    now = datetime.now()
    timestamp = now.strftime("%Y%m%d%H%M%S")

    # 清理描述，只保留字母、数字、中文、下划线
    clean_desc = re.sub(r"[^\w\u4e00-\u9fa5]", "_", description)
    clean_desc = clean_desc[:50]  # 限制长度

    return f"【{clean_desc}_{timestamp}】"


def format_timestamp(dt: datetime) -> str:
    """格式化时间戳"""
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def relative_time(dt: datetime) -> str:
    """
    相对时间描述

    Args:
        dt:  datetime 对象

    Returns:
        相对时间字符串
    """
    now = datetime.now()
    diff = (now - dt).total_seconds()

    if diff < 60:
        return "刚刚"
    elif diff < 3600:
        return f"{int(diff / 60)}分钟前"
    elif diff < 86400:
        return f"{int(diff / 3600)}小时前"
    elif diff < 604800:
        return f"{int(diff / 86400)}天前"
    else:
        return dt.strftime("%m/%d")


def ensure_dir(path: str) -> Path:
    """
    确保目录存在

    Args:
        path: 目录路径

    Returns:
        Path 对象
    """
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def safe_json_loads(data: str) -> Any:
    """
    安全解析 JSON

    Args:
        data: JSON 字符串

    Returns:
        解析后的对象
    """
    import json

    try:
        return json.loads(data)
    except json.JSONDecodeError:
        return None


def safe_json_dumps(data: Any, **kwargs) -> str:
    """
    安全序列化 JSON

    Args:
        data: 数据对象

    Returns:
        JSON 字符串
    """
    import json

    def default_serializer(obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, Path):
            return str(obj)
        return str(obj)

    return json.dumps(data, default=default_serializer, **kwargs)
