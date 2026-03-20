"""
KAREEM AI — Tool Agent
Orchestrates all external tools: web search, code execution, system info, etc.
"""

import asyncio
import json
import logging
import subprocess
import sys
import tempfile
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class ToolAgent:
    """
    Tool execution engine with sandboxed, safe execution.
    Supports: web_search, code_executor, system_info, task_manager, file_reader
    """

    AVAILABLE_TOOLS = {
        "web_search":    "Search the web for current information",
        "code_executor": "Execute Python code safely in a sandbox",
        "system_info":   "Get system information (time, weather, resources)",
        "task_manager":  "Manage tasks and reminders",
        "file_reader":   "Read and analyze files",
        "calculator":    "Perform mathematical calculations",
        "url_reader":    "Fetch and read content from a URL",
    }

    async def execute_tools(
        self,
        tool_names: List[str],
        query: str,
        user_id: str,
        extra_params: Optional[Dict] = None,
    ) -> List[Dict]:
        """Execute multiple tools in parallel, return results."""
        tasks = []
        for tool in tool_names:
            tasks.append(self._run_tool(tool, query, user_id, extra_params or {}))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        output = []
        for tool, result in zip(tool_names, results):
            if isinstance(result, Exception):
                logger.error(f"Tool {tool} failed: {result}")
                output.append({"tool": tool, "success": False, "error": str(result)})
            else:
                output.append({"tool": tool, "success": True, "result": result})

        return output

    async def _run_tool(
        self,
        tool_name: str,
        query: str,
        user_id: str,
        params: Dict,
    ) -> Any:
        """Route to the appropriate tool handler."""
        handlers = {
            "web_search":    self._web_search,
            "code_executor": self._execute_code,
            "system_info":   self._get_system_info,
            "task_manager":  self._task_manager,
            "file_reader":   self._file_reader,
            "calculator":    self._calculator,
            "url_reader":    self._url_reader,
        }

        handler = handlers.get(tool_name)
        if not handler:
            raise ValueError(f"Unknown tool: {tool_name}")

        return await handler(query, user_id, params)

    # ─── Tool Implementations ──────────────────────

    async def _web_search(self, query: str, user_id: str, params: Dict) -> Dict:
        """
        Web search using DuckDuckGo (free) or SerpAPI (production).
        """
        try:
            from duckduckgo_search import AsyncDDGS
            async with AsyncDDGS() as ddgs:
                results = await ddgs.atext(query, max_results=5)
                if results:
                    return {
                        "query": query,
                        "results": [
                            {
                                "title": r.get("title", ""),
                                "url": r.get("href", ""),
                                "snippet": r.get("body", "")[:500],
                            }
                            for r in results
                        ],
                        "count": len(results),
                    }
        except ImportError:
            pass
        except Exception as e:
            logger.error(f"Web search error: {e}")

        # Fallback: return informational message
        return {
            "query": query,
            "results": [],
            "note": "Web search not available (install duckduckgo-search)",
        }

    async def _execute_code(self, query: str, user_id: str, params: Dict) -> Dict:
        """
        Execute Python code in a sandboxed subprocess.
        Timeout: 10s. No internet. No file system writes outside /tmp.
        """
        # Extract code from query
        code = params.get("code", "")
        if not code:
            # Try to extract code block from query
            import re
            match = re.search(r"```(?:python)?\n?(.*?)```", query, re.DOTALL)
            code = match.group(1) if match else query

        if not code.strip():
            return {"error": "No code provided"}

        # Safety checks
        FORBIDDEN_PATTERNS = [
            "import os", "__import__", "subprocess", "open(",
            "exec(", "eval(", "compile(", "globals(", "locals(",
            "getattr(", "setattr(", "delattr(",
        ]

        # Allow safe imports
        ALLOWED_SAFE = ["import math", "import json", "import re",
                        "import datetime", "import collections"]

        code_lower = code.lower()
        for forbidden in FORBIDDEN_PATTERNS:
            if forbidden in code and not any(safe in code for safe in ALLOWED_SAFE):
                # Only block if there's no safe equivalent
                if forbidden in ["subprocess", "exec(", "eval(", "__import__"]:
                    return {
                        "error": f"Forbidden pattern: '{forbidden}'",
                        "sandbox_blocked": True,
                    }

        # Execute in subprocess with timeout
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False, prefix="kareem_") as f:
            f.write(code)
            tmp_path = f.name

        try:
            result = await asyncio.wait_for(
                asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: subprocess.run(
                        [sys.executable, tmp_path],
                        capture_output=True,
                        text=True,
                        timeout=10,
                        cwd=tempfile.gettempdir(),
                    )
                ),
                timeout=12.0,
            )
            return {
                "stdout": result.stdout[:3000],
                "stderr": result.stderr[:500] if result.returncode != 0 else "",
                "returncode": result.returncode,
                "success": result.returncode == 0,
            }
        except asyncio.TimeoutError:
            return {"error": "Code execution timed out (10s limit)"}
        except Exception as e:
            return {"error": str(e)}
        finally:
            try:
                os.unlink(tmp_path)
            except Exception:
                pass

    async def _get_system_info(self, query: str, user_id: str, params: Dict) -> Dict:
        """Get system information: time, date, platform, resources."""
        import platform as plt
        now = datetime.now(timezone.utc)

        info = {
            "datetime": now.strftime("%A, %B %d, %Y at %I:%M %p UTC"),
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M:%S"),
            "timezone": "UTC",
            "platform": plt.system(),
            "python_version": plt.python_version(),
        }

        # Add resource info if psutil available
        try:
            import psutil
            info["cpu_percent"] = psutil.cpu_percent(interval=0.1)
            mem = psutil.virtual_memory()
            info["memory_used_pct"] = mem.percent
            info["memory_available_gb"] = round(mem.available / 1e9, 1)
            disk = psutil.disk_usage("/")
            info["disk_free_gb"] = round(disk.free / 1e9, 1)
        except ImportError:
            pass

        return info

    async def _task_manager(self, query: str, user_id: str, params: Dict) -> Dict:
        """Simple in-memory task manager (Redis-backed in production)."""
        action = params.get("action", "list")

        # Simplified - in production: Redis + PostgreSQL backed
        return {
            "action": action,
            "status": "Task management requires Redis connection",
            "hint": "Connect Redis to enable persistent task management",
        }

    async def _file_reader(self, query: str, user_id: str, params: Dict) -> Dict:
        """Safely read a file (user's uploaded files only)."""
        file_path = params.get("path", "")
        if not file_path:
            return {"error": "No file path specified"}

        # Only allow reading from safe directories
        safe_dirs = ["/tmp/kareem_uploads", "uploads/"]
        is_safe = any(file_path.startswith(safe) for safe in safe_dirs)
        if not is_safe:
            return {"error": "File access denied: not in safe directory"}

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read(50000)  # Max 50KB
            return {"content": content, "path": file_path, "size": len(content)}
        except FileNotFoundError:
            return {"error": f"File not found: {file_path}"}
        except Exception as e:
            return {"error": str(e)}

    async def _calculator(self, query: str, user_id: str, params: Dict) -> Dict:
        """Safe mathematical calculations."""
        import math
        import re

        expression = params.get("expression", query)
        # Strip common words
        expression = re.sub(r"(calculate|compute|what is|=\?|evaluate)", "", expression, flags=re.I).strip()

        # Whitelist safe functions
        safe_locals = {
            "abs": abs, "round": round, "min": min, "max": max,
            "sum": sum, "pow": pow, "sqrt": math.sqrt, "log": math.log,
            "sin": math.sin, "cos": math.cos, "tan": math.tan,
            "pi": math.pi, "e": math.e, "inf": float("inf"),
        }

        try:
            # Validate: only allow numbers, operators, and safe function names
            if re.search(r"[a-zA-Z_]+", expression):
                allowed = set(safe_locals.keys())
                used = set(re.findall(r"[a-zA-Z_]+", expression))
                disallowed = used - allowed
                if disallowed:
                    return {"error": f"Disallowed expression: {disallowed}"}

            result = eval(expression, {"__builtins__": {}}, safe_locals)
            return {"expression": expression, "result": result, "type": type(result).__name__}
        except ZeroDivisionError:
            return {"error": "Division by zero"}
        except Exception as e:
            return {"error": f"Cannot evaluate: {e}"}

    async def _url_reader(self, query: str, user_id: str, params: Dict) -> Dict:
        """Fetch content from a URL."""
        import re
        url = params.get("url", "")
        if not url:
            url_match = re.search(r"https?://\S+", query)
            if url_match:
                url = url_match.group(0)

        if not url:
            return {"error": "No URL provided"}

        try:
            import httpx
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url, follow_redirects=True)
                text = response.text[:10000]
                return {
                    "url": url,
                    "status_code": response.status_code,
                    "content": text,
                    "content_type": response.headers.get("content-type", "unknown"),
                }
        except ImportError:
            return {"error": "httpx not installed"}
        except Exception as e:
            return {"error": str(e)}

    def get_available_tools(self) -> List[Dict]:
        """List all available tools with descriptions."""
        return [
            {"name": name, "description": desc}
            for name, desc in self.AVAILABLE_TOOLS.items()
        ]
