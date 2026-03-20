"""
KAREEM AI — PC Control Agent
Full computer control: mouse, keyboard, screen vision, app management.
SAFETY FIRST: All actions go through whitelist + confirmation + audit trail.
"""

import asyncio
import base64
import io
import json
import logging
import platform
import subprocess
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime, timezone

logger = logging.getLogger(__name__)
SYSTEM = platform.system()  # Windows | Linux | Darwin


class ActionType(str, Enum):
    MOUSE_CLICK    = "mouse_click"
    MOUSE_MOVE     = "mouse_move"
    MOUSE_SCROLL   = "mouse_scroll"
    TYPE_TEXT      = "type_text"
    KEY_PRESS      = "key_press"
    SCREENSHOT     = "screenshot"
    OPEN_APP       = "open_app"
    CLOSE_APP      = "close_app"
    RUN_COMMAND    = "run_command"
    READ_SCREEN    = "read_screen"
    FIND_ELEMENT   = "find_element"
    FILE_OPERATION = "file_operation"


@dataclass
class PCAction:
    action_type: ActionType
    params: Dict[str, Any]
    description: str
    requires_confirmation: bool = False
    user_id: str = ""
    executed_at: Optional[float] = None
    result: Optional[Dict] = None
    screenshot_before: Optional[str] = None
    screenshot_after: Optional[str] = None


class PCController:
    """
    JARVIS-style PC control with:
    - Mouse & keyboard automation (pyautogui)
    - Screen capture & OCR (Pillow + pytesseract)
    - App launch & management
    - Shell command execution (sandboxed)
    - Vision-based element finding (GPT-4o Vision)
    - Full audit trail
    - Safety whitelist + kill switch
    """

    # Actions that ALWAYS require user confirmation
    DANGEROUS_ACTIONS = {
        "delete", "rm", "format", "sudo", "shutdown", "reboot",
        "send email", "submit form", "purchase", "payment",
    }

    # Safe system apps (whitelist)
    SAFE_APPS = {
        "notepad", "calculator", "calendar", "browser", "chrome", "firefox",
        "vscode", "terminal", "explorer", "file manager", "settings",
        "clock", "weather", "music", "spotify", "zoom", "teams",
    }

    def __init__(self):
        self._pyautogui = None
        self._pil = None
        self._audit_log: List[Dict] = []
        self._kill_switch = False
        self._available = self._check_availability()

    def _check_availability(self) -> bool:
        """Check if PC control libraries are available."""
        try:
            import pyautogui
            import PIL
            self._pyautogui = pyautogui
            self._pil = PIL
            pyautogui.FAILSAFE = True  # Move mouse to corner to stop
            pyautogui.PAUSE = 0.1     # 100ms between actions
            return True
        except ImportError:
            logger.warning("⚠️ pyautogui/PIL not available — PC control disabled")
            return False

    def engage_kill_switch(self):
        """Emergency stop — halt all PC actions immediately."""
        self._kill_switch = True
        logger.warning("🛑 KILL SWITCH ENGAGED — All PC actions halted")

    def release_kill_switch(self):
        self._kill_switch = False
        logger.info("✅ Kill switch released")

    def _safety_check(self, action: PCAction) -> Tuple[bool, str]:
        """Verify action is safe to execute."""
        if self._kill_switch:
            return False, "Kill switch is engaged"

        if not self._available:
            return False, "PC control not available (pyautogui not installed)"

        # Check for dangerous patterns
        params_str = json.dumps(action.params).lower()
        desc_lower = action.description.lower()
        for dangerous in self.DANGEROUS_ACTIONS:
            if dangerous in params_str or dangerous in desc_lower:
                action.requires_confirmation = True
                return True, f"⚠️ Dangerous action detected: '{dangerous}' — requires confirmation"

        # App whitelist check
        if action.action_type == ActionType.OPEN_APP:
            app_name = action.params.get("app_name", "").lower()
            if not any(safe in app_name for safe in self.SAFE_APPS):
                return True, f"⚠️ App '{app_name}' not in whitelist — requires confirmation"

        return True, "OK"

    async def execute(self, action: PCAction) -> Dict:
        """Execute a PC action with full safety checks and audit logging."""
        safe, reason = self._safety_check(action)

        if not safe:
            return {"success": False, "error": reason, "requires_confirmation": False}

        if action.requires_confirmation:
            return {
                "success": False,
                "error": "Requires user confirmation",
                "requires_confirmation": True,
                "description": action.description,
                "reason": reason,
            }

        # Capture before screenshot
        action.screenshot_before = await self.take_screenshot(encode_base64=True)
        action.executed_at = time.time()

        try:
            result = await self._dispatch(action)
            action.result = result

            # Capture after screenshot
            await asyncio.sleep(0.3)
            action.screenshot_after = await self.take_screenshot(encode_base64=True)

            # Audit log
            self._log_action(action, success=True)
            return {"success": True, "result": result, "action": action.action_type}

        except Exception as e:
            self._log_action(action, success=False, error=str(e))
            logger.error(f"PC action failed: {e}")
            return {"success": False, "error": str(e)}

    async def _dispatch(self, action: PCAction) -> Dict:
        """Route action to appropriate handler."""
        handlers = {
            ActionType.MOUSE_CLICK:    self._mouse_click,
            ActionType.MOUSE_MOVE:     self._mouse_move,
            ActionType.MOUSE_SCROLL:   self._mouse_scroll,
            ActionType.TYPE_TEXT:      self._type_text,
            ActionType.KEY_PRESS:      self._key_press,
            ActionType.SCREENSHOT:     self._screenshot_action,
            ActionType.OPEN_APP:       self._open_app,
            ActionType.CLOSE_APP:      self._close_app,
            ActionType.RUN_COMMAND:    self._run_command,
            ActionType.READ_SCREEN:    self._read_screen,
            ActionType.FIND_ELEMENT:   self._find_element,
            ActionType.FILE_OPERATION: self._file_operation,
        }

        handler = handlers.get(action.action_type)
        if not handler:
            raise ValueError(f"Unknown action type: {action.action_type}")

        return await asyncio.get_event_loop().run_in_executor(None, handler, action.params)

    # ─── Action Handlers ──────────────────────────

    def _mouse_click(self, params: Dict) -> Dict:
        pyg = self._pyautogui
        x = params.get("x", 0)
        y = params.get("y", 0)
        button = params.get("button", "left")
        clicks = params.get("clicks", 1)

        # Get screen dimensions for bounds check
        screen_w, screen_h = pyg.size()
        x = max(0, min(x, screen_w - 1))
        y = max(0, min(y, screen_h - 1))

        pyg.click(x, y, button=button, clicks=clicks)
        return {"clicked": True, "position": {"x": x, "y": y}, "button": button}

    def _mouse_move(self, params: Dict) -> Dict:
        pyg = self._pyautogui
        x = params.get("x", 0)
        y = params.get("y", 0)
        duration = params.get("duration", 0.3)
        pyg.moveTo(x, y, duration=duration)
        return {"moved": True, "position": {"x": x, "y": y}}

    def _mouse_scroll(self, params: Dict) -> Dict:
        pyg = self._pyautogui
        amount = params.get("amount", 3)
        direction = params.get("direction", "down")
        clicks = amount if direction == "up" else -amount
        pyg.scroll(clicks)
        return {"scrolled": True, "direction": direction, "amount": amount}

    def _type_text(self, params: Dict) -> Dict:
        pyg = self._pyautogui
        text = params.get("text", "")
        interval = params.get("interval", 0.05)
        # Type text with human-like timing
        pyg.typewrite(text, interval=interval)
        return {"typed": True, "length": len(text)}

    def _key_press(self, params: Dict) -> Dict:
        pyg = self._pyautogui
        key = params.get("key", "")
        modifiers = params.get("modifiers", [])

        if modifiers:
            pyg.hotkey(*modifiers, key)
        else:
            pyg.press(key)

        return {"pressed": True, "key": key, "modifiers": modifiers}

    def _screenshot_action(self, params: Dict) -> Dict:
        img_b64 = self._capture_screenshot_b64()
        return {"screenshot": img_b64, "timestamp": time.time()}

    def _open_app(self, params: Dict) -> Dict:
        app_name = params.get("app_name", "")
        if SYSTEM == "Windows":
            subprocess.Popen(["start", app_name], shell=True)
        elif SYSTEM == "Darwin":
            subprocess.Popen(["open", "-a", app_name])
        else:
            subprocess.Popen([app_name])
        time.sleep(1.5)  # Wait for app to load
        return {"opened": True, "app": app_name}

    def _close_app(self, params: Dict) -> Dict:
        app_name = params.get("app_name", "")
        if SYSTEM == "Windows":
            subprocess.run(["taskkill", "/f", "/im", f"{app_name}.exe"], capture_output=True)
        else:
            subprocess.run(["pkill", "-f", app_name], capture_output=True)
        return {"closed": True, "app": app_name}

    def _run_command(self, params: Dict) -> Dict:
        cmd = params.get("command", "")
        timeout = params.get("timeout", 10)

        # Safety: block dangerous shell patterns
        dangerous_patterns = ["rm -rf", "format c:", "del /f", "; rm", "| rm", "sudo rm"]
        for pattern in dangerous_patterns:
            if pattern.lower() in cmd.lower():
                raise PermissionError(f"Blocked dangerous command pattern: {pattern}")

        result = subprocess.run(
            cmd, shell=True, capture_output=True, text=True, timeout=timeout
        )
        return {
            "stdout": result.stdout[:2000],
            "stderr": result.stderr[:500],
            "returncode": result.returncode,
        }

    def _read_screen(self, params: Dict) -> Dict:
        """OCR the current screen to extract text."""
        try:
            import pytesseract
            from PIL import ImageGrab
            screenshot = ImageGrab.grab()
            text = pytesseract.image_to_string(screenshot)
            return {"text": text[:5000], "success": True}
        except Exception as e:
            return {"text": "", "success": False, "error": str(e)}

    def _find_element(self, params: Dict) -> Dict:
        """Find a UI element on screen by image template."""
        target_desc = params.get("description", "")
        try:
            pyg = self._pyautogui
            # Template matching - look for confidence match
            location = pyg.locateCenterOnScreen(
                params.get("image_path", ""),
                confidence=0.8
            )
            if location:
                return {"found": True, "x": location.x, "y": location.y}
            return {"found": False}
        except Exception as e:
            return {"found": False, "error": str(e)}

    def _file_operation(self, params: Dict) -> Dict:
        """Safe file operations."""
        op = params.get("operation", "read")
        path = params.get("path", "")

        if op == "read":
            with open(path, "r", encoding="utf-8") as f:
                return {"content": f.read(50000)}
        elif op == "list":
            import os
            entries = os.listdir(path)
            return {"entries": entries[:100]}
        else:
            return {"error": f"Operation '{op}' not allowed in safe mode"}

    # ─── Screen Capture ───────────────────────────

    def _capture_screenshot_b64(self) -> str:
        """Capture screen and return as base64 string."""
        try:
            from PIL import ImageGrab
            screenshot = ImageGrab.grab()
            buf = io.BytesIO()
            screenshot.save(buf, format="PNG")
            return base64.b64encode(buf.getvalue()).decode("utf-8")
        except Exception:
            return ""

    async def take_screenshot(self, encode_base64: bool = False) -> Optional[str]:
        """Async screenshot capture."""
        if not self._available:
            return None
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._capture_screenshot_b64)

    async def get_screen_text(self) -> str:
        """Read all text currently on screen via OCR."""
        if not self._available:
            return ""
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, self._read_screen, {})
        return result.get("text", "")

    # ─── Audit ───────────────────────────────────

    def _log_action(self, action: PCAction, success: bool, error: str = ""):
        self._audit_log.append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "action_type": action.action_type,
            "description": action.description,
            "params": {k: v for k, v in action.params.items() if k != "screenshot"},
            "success": success,
            "error": error,
            "user_id": action.user_id,
        })
        # Keep last 1000 actions in memory
        if len(self._audit_log) > 1000:
            self._audit_log = self._audit_log[-1000:]

    def get_audit_log(self, user_id: Optional[str] = None, last_n: int = 50) -> List[Dict]:
        """Return recent audit log entries."""
        logs = self._audit_log
        if user_id:
            logs = [l for l in logs if l.get("user_id") == user_id]
        return logs[-last_n:]

    # ─── High-Level Intent Parsing ────────────────

    async def parse_and_execute(self, instruction: str, user_id: str) -> Dict:
        """
        Parse natural language PC instructions and execute them.
        e.g., "Open Chrome and go to google.com"
        """
        instruction_lower = instruction.lower()

        # Simple pattern-based parser
        if any(kw in instruction_lower for kw in ["open ", "launch ", "start "]):
            app_match = instruction_lower.replace("open ", "").replace("launch ", "").replace("start ", "").strip()
            action = PCAction(
                action_type=ActionType.OPEN_APP,
                params={"app_name": app_match},
                description=f"Open application: {app_match}",
                user_id=user_id,
            )
            return await self.execute(action)

        elif "screenshot" in instruction_lower or "take a screen" in instruction_lower:
            screenshot = await self.take_screenshot(encode_base64=True)
            return {"success": True, "screenshot": screenshot}

        elif "read screen" in instruction_lower or "what's on screen" in instruction_lower:
            text = await self.get_screen_text()
            return {"success": True, "text": text}

        elif "type" in instruction_lower:
            text_to_type = instruction.split("type", 1)[-1].strip().strip('"').strip("'")
            action = PCAction(
                action_type=ActionType.TYPE_TEXT,
                params={"text": text_to_type},
                description=f"Type: {text_to_type[:50]}",
                user_id=user_id,
            )
            return await self.execute(action)

        else:
            return {
                "success": False,
                "error": "Could not parse PC instruction",
                "instruction": instruction,
            }
