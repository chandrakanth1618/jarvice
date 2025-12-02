import asyncio
from typing import Any, Dict

# NOTE: Importing pyautogui here would immediately request permissions on some systems.
# Do lazy import inside functions.

async def execute_action(step: Dict[str, Any]) -> Dict[str, Any]:
    action = step.get("action", "noop")
    if action == "open_app":
        target = step.get("target", "")
        return await _open_app(target)
    elif action == "macro_anagram":
        return await _macro_anagram()
    elif action == "click":
        return await _click(step)
    elif action == "right_click":
        return await _right_click(step)
    elif action == "type":
        return await _type(step)
    elif action == "hotkey":
        return await _hotkey(step)
    elif action == "move":
        return await _move(step)
    elif action == "scroll":
        return await _scroll(step)
    elif action == "focus_window":
        return await _focus_window(step)
    elif action == "wait_text":
        return await _wait_text(step)
    elif action == "wait":
        return await _wait(step)
    elif action == "done":
        return {"status": "ok", "message": "Goal complete", "reason": step.get("reason", "done")}
    elif action == "noop":
        return {"status": "skipped", "reason": step.get("reason", "no operation")}
    else:
        return {"status": "skipped", "reason": f"unsupported action: {action}"}

async def _open_app(target: str) -> Dict[str, Any]:
    await asyncio.sleep(0.05)
    try:
        import subprocess
        t = (target or "").lower().strip()
        # Windows-specific mappings - now handles variations from LLM output
        # Notepad
        if "notepad" in t:
            subprocess.Popen(["notepad.exe"])  # nosec
            await asyncio.sleep(0.5)  # Wait for window to appear
            _activate_window_by_title("notepad")
            return {"status": "ok", "launched": "notepad"}
        # File Explorer
        if "explorer" in t or ("file" in t and "explorer" in t):
            subprocess.Popen(["explorer.exe"])  # nosec
            await asyncio.sleep(0.5)  # Wait for window to appear
            _activate_window_by_title("this pc")
            return {"status": "ok", "launched": "explorer"}
        # Chrome
        if "chrome" in t or (t == "google chrome"):
            return await _try_paths([
                r"C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
                r"C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
            ], "chrome")
        # Edge
        if "edge" in t or "msedge" in t or "microsoft edge" in t:
            return await _try_paths([
                r"C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
                r"C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
            ], "edge")
        # VS Code - handles "Visual Studio Code", "VS Code", "vscode", "code"
        if "vscode" in t or "visual studio code" in t or "vs code" in t or (t == "code" and "studio" not in t):
            return await _try_paths([
                r"%LocalAppData%\\Programs\\Microsoft VS Code\\Code.exe",
                r"C:\\Program Files\\Microsoft VS Code\\Code.exe",
            ], "visual studio code")
        # WhatsApp
        if "whatsapp" in t or "whats app" in t or t == "wa":
            # Try URI scheme first (Microsoft Store install)
            if _open_uri("whatsapp:"):
                return {"status": "ok", "launched": "whatsapp-uri"}
            # Try common legacy installer path
            res = await _try_paths([
                r"%LocalAppData%\\WhatsApp\\WhatsApp.exe",
                r"C:\\Program Files\\WindowsApps\\5319275A.WhatsAppDesktop*\\WhatsApp.exe",  # MS Store - may require shell:AppsFolder
            ], "whatsapp")
            if res["status"] == "ok":
                return res
            # Shell AppsFolder fallback
            if _open_shell_appfolder("5319275A.WhatsAppDesktop"):
                return {"status": "ok", "launched": "whatsapp-appsfolder"}
            return {"status": "error", "message": "Could not launch WhatsApp"}
        # Camera app
        if "camera" in t:
            # Windows Camera app - try Microsoft Store app ID
            if _open_uri("microsoft.windows.camera:"):
                return {"status": "ok", "launched": "camera-uri"}
            # Try direct path
            res = await _try_paths([
                r"%ProgramFiles%\\Windows Camera\\Camera.exe",
                r"%ProgramFiles(x86)%\\Windows Camera\\Camera.exe",
            ], "camera")
            if res["status"] == "ok":
                return res
            # Try via start command
            try:
                subprocess.Popen(["start", "microsoft.windows.camera:"], shell=True)  # nosec
                return {"status": "ok", "launched": "camera-start"}
            except Exception:
                pass
            return {"status": "error", "message": "Could not launch Camera"}
        return {"status": "skipped", "reason": f"unknown app: {target}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

async def _click(step: Dict[str, Any]) -> Dict[str, Any]:
    try:
        import pyautogui as pag
        x = step.get("x")
        y = step.get("y")
        if x is not None and y is not None:
            pag.moveTo(x, y, duration=0.1)
            pag.click()
            return {"status": "ok", "clicked": [x, y]}
        return {"status": "skipped", "reason": "no coordinates"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def _right_click(step: Dict[str, Any]) -> Dict[str, Any]:
    try:
        import pyautogui as pag
        x = step.get("x")
        y = step.get("y")
        if x is not None and y is not None:
            pag.moveTo(x, y, duration=0.1)
            pag.rightClick()
            return {"status": "ok", "right_clicked": [x, y]}
        return {"status": "skipped", "reason": "no coordinates"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

async def _type(step: Dict[str, Any]) -> Dict[str, Any]:
    try:
        import pyautogui as pag
        text = step.get("text", "")
        pag.typewrite(text, interval=0.02)
        return {"status": "ok", "typed": len(text)}
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def _macro_anagram() -> Dict[str, Any]:
    res = await _open_app("notepad")
    await asyncio.sleep(0.8)
    try:
        import pyautogui as pag
        code = (
            "import sys\n"
            "def are_anagrams(a,b):\n"
            "    a=''.join(sorted(a.replace(' ','').lower()))\n"
            "    b=''.join(sorted(b.replace(' ','').lower()))\n"
            "    return a==b\n\n"
            "if __name__=='__main__':\n"
            "    if len(sys.argv)>=3:\n"
            "        print(are_anagrams(sys.argv[1], sys.argv[2]))\n"
            "    else:\n"
            "        s1=input('First: ')\n"
            "        s2=input('Second: ')\n"
            "        print(are_anagrams(s1,s2))\n"
        )
        pag.typewrite(code, interval=0.01)
        return {"status": "ok", "launched": res.get("launched", "notepad"), "typed": len(code)}
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def _hotkey(step: Dict[str, Any]) -> Dict[str, Any]:
    try:
        import pyautogui as pag
        keys = step.get("keys")
        if isinstance(keys, list) and keys:
            pag.hotkey(*keys)
            return {"status": "ok", "keys": keys}
        return {"status": "skipped", "reason": "no keys"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def _move(step: Dict[str, Any]) -> Dict[str, Any]:
    try:
        import pyautogui as pag
        x = step.get("x")
        y = step.get("y")
        if x is not None and y is not None:
            pag.moveTo(x, y, duration=0.1)
            return {"status": "ok", "moved": [x, y]}
        return {"status": "skipped", "reason": "no coordinates"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def _scroll(step: Dict[str, Any]) -> Dict[str, Any]:
    try:
        import pyautogui as pag
        amount = int(step.get("amount", 0))
        pag.scroll(amount)
        return {"status": "ok", "scrolled": amount}
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def _focus_window(step: Dict[str, Any]) -> Dict[str, Any]:
    try:
        import pygetwindow as gw
        target = (step.get("target") or "").lower()
        wins = [w for w in gw.getAllTitles() if target in w.lower()]
        if not wins:
            return {"status": "skipped", "reason": "window not found"}
        win = gw.getWindowsWithTitle(wins[0])[0]
        win.activate()
        return {"status": "ok", "focused": wins[0]}
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def _wait_text(step: Dict[str, Any]) -> Dict[str, Any]:
    from ..ocr.tesseract import grab_text_from_screen
    import time
    text = (step.get("text") or "").lower()
    timeout = float(step.get("wait", 5))
    start = time.time()
    while time.time() - start < timeout:
        s = grab_text_from_screen().lower()
        if text and text in s:
            return {"status": "ok", "found": True}
        await asyncio.sleep(0.5)
    return {"status": "timeout", "found": False}


async def _wait(step: Dict[str, Any]) -> Dict[str, Any]:
    """Simple wait/delay action."""
    wait_time = float(step.get("wait", 1.0))
    await asyncio.sleep(wait_time)
    return {"status": "ok", "waited": wait_time}


def _activate_window_by_title(title_keywords: str) -> bool:
    """Try to activate a window by searching for keywords in its title."""
    try:
        import pygetwindow as gw
        import time
        # Wait a bit for window to appear
        for _ in range(10):  # Try for up to 2 seconds
            all_titles = gw.getAllTitles()
            for title in all_titles:
                if title_keywords.lower() in title.lower():
                    try:
                        win = gw.getWindowsWithTitle(title)[0]
                        win.activate()
                        time.sleep(0.1)  # Small delay after activation
                        return True
                    except Exception:
                        pass
            time.sleep(0.2)
        return False
    except Exception:
        return False


def _expand_env(path: str) -> str:
    import os
    return os.path.expandvars(path)


async def _try_paths(paths: list[str], window_keywords: str | None = None) -> Dict[str, Any]:
    import os
    import subprocess
    for p in paths:
        real = _expand_env(p)
        if "*" in real:
            # glob support for WindowsApps versions
            import glob
            cands = glob.glob(real)
            for cand in cands:
                if os.path.isfile(cand):
                    subprocess.Popen([cand])  # nosec
                    await asyncio.sleep(0.5)  # Wait for window to appear
                    if window_keywords:
                        _activate_window_by_title(window_keywords)
                    return {"status": "ok", "launched": cand}
        if os.path.isfile(real):
            subprocess.Popen([real])  # nosec
            await asyncio.sleep(0.5)  # Wait for window to appear
            if window_keywords:
                _activate_window_by_title(window_keywords)
            return {"status": "ok", "launched": real}
    return {"status": "error", "message": "no known install path found"}


def _open_uri(uri: str) -> bool:
    # Use start to open URI handlers
    import subprocess
    try:
        subprocess.Popen(["cmd", "/c", "start", "", uri], shell=False)  # nosec
        return True
    except Exception:
        return False


def _open_shell_appfolder(app_id_prefix: str) -> bool:
    # Try to invoke via shell:AppsFolder using explorer
    import subprocess, os, glob
    try:
        base = os.path.expandvars(r"C:\\Program Files\\WindowsApps")
        pattern = os.path.join(base, app_id_prefix + "*")
        matches = glob.glob(pattern)
        for m in matches:
            exe = os.path.join(m, "WhatsApp.exe")
            if os.path.isfile(exe):
                subprocess.Popen([exe])  # nosec
                return True
        return False
    except Exception:
        return False
