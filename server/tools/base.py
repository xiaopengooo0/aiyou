import os
import subprocess
from pathlib import Path

WORKDIR = Path(os.getcwd())


class BaseTool:

    def __init__(self):
        self.name = "BaseTool"
        self.description = "A base tool for all tools"
        self.args = []
        self.kwargs = {}


def safe_path(path: str) -> Path:
    """ 检查路径，防止路径沙箱防止逃逸工作区 """
    # 检查路径
    path = (WORKDIR / path).resolve()
    if not path.is_relative_to(WORKDIR):
        raise ValueError(f"Path escapes workspace: {path}")
    return path

def run_bash(command: str) -> str:
    """ Run a bash command in the current workspace. """
    dangerous = ["rm -rf /", "sudo", "shutdown", "reboot", "> /dev/"]
    if any(d in command for d in dangerous):
        return "Error: Dangerous command blocked"
    try:
        r = subprocess.run(command, shell=True, cwd=WORKDIR,
                           capture_output=True, text=True, timeout=120)
        out = (r.stdout + r.stderr).strip()
        return out[:50000] if out else "(no output)"
    except subprocess.TimeoutExpired:
        return "Error: Timeout (120s)"

def run_read(path: str, limit: int = None, encoding: str = "utf-8") -> str:
    """ Read a file in the current workspace. """
    try:
        text = safe_path(path).read_text(encoding=encoding)
        lines = text.splitlines()
        if limit and limit < len(lines):
            lines = lines[:limit] + [f"... ({len(lines) - limit} more lines)"]
        return "\n".join(lines)[:50000]
    except Exception as e:
        return f"Error: {e}"

def run_write(path: str, text: str, encoding: str = "utf-8") -> str:
    """ Write a file in the current workspace. """
    try:
        fp = safe_path(path)
        # 创建目录
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(text, encoding=encoding)
        return f"Wrote {len(text)} bytes to {path}"
    except Exception as e:
        return f"Error: {e}"

def run_edit(path: str, old_text: str, new_text: str) -> str:
    """ Edit a file in the current workspace. """
    try:
        fp = safe_path(path)
        content = fp.read_text()
        if old_text not in content:
            return f"Error: Text not found in {path}"
        fp.write_text(content.replace(old_text, new_text, 1))
        return f"Edited {path}"
    except Exception as e:
        return f"Error: {e}"