import logging
import os
from typing import Any, Dict

import requests

from config import HYPERBOLIC_API_KEY

API_URL = "https://api.hyperbolic.xyz/v1/chat/completions"
MODEL = "meta-llama/Meta-Llama-3-70B-Instruct"

logger = logging.getLogger(__name__)


async def plan_next_step(goal: str, screen_context: str | None = None, previous_steps: list[Dict[str, Any]] | None = None) -> Dict[str, Any]:
    """
    previous_steps can be either:
    - List of step dicts: [{"action": "open_app", "target": "chrome"}, ...]
    - List of step+result dicts: [{"step": {...}, "result": {...}}, ...]
    """
    """
    Decide the next UI automation step.

    - If HYPERBOLIC_API_KEY is missing, we fall back to a simple heuristic planner.
    - If the key is present, we call the Hyperbolic LLM API and let it drive behaviour.
    """
    if not HYPERBOLIC_API_KEY:
        print("[FALLBACK] HYPERBOLIC_API_KEY not set - using simple rules, NOT LLM")
        logger.warning(
            "HYPERBOLIC_API_KEY is not set; using heuristic fallback planner instead of LLM."
        )
        return _infer_open_app(goal)

    print(f"[HYPERBOLIC LLM] Calling API for goal: '{goal}'")
    prompt = _build_prompt(goal, screen_context, previous_steps)
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {HYPERBOLIC_API_KEY}",
    }
    data = {
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are an intelligent desktop automation assistant. You can reason about complex goals "
                    "and break them down into sequential steps.\n\n"
                    "CRITICAL: Output ONLY a single JSON object. No markdown, no explanations, just JSON.\n\n"
                    "Available actions:\n"
                    "- open_app: Launch an application (use target field). ONLY open if not already open!\n"
                    "- click: Left click at screen coordinates (use x, y fields)\n"
                    "- right_click: Right click at screen coordinates (use x, y fields) - opens context menu\n"
                    "- type: Type text into the focused window (use text field)\n"
                    "- hotkey: Press keyboard shortcuts (use keys array, e.g. [\"ctrl\", \"c\"], [\"enter\"], [\"f2\"])\n"
                    "- move: Move mouse to coordinates (use x, y fields)\n"
                    "- scroll: Scroll the mouse wheel (use amount field, positive=up, negative=down)\n"
                    "- focus_window: Focus a window by title (use target field)\n"
                    "- wait_text: Wait for text to appear on screen (use text and wait fields)\n"
                    "- wait: Simple delay in seconds (use wait field, e.g. {\"action\":\"wait\",\"wait\":1.5})\n"
                    "- done: Goal is complete (use reason field to explain why)\n\n"
                    "File/Folder Operations:\n"
                    "- To create a folder: Right-click in empty space, then type folder name, press Enter\n"
                    "- To navigate: Use hotkey [\"ctrl\", \"l\"] to focus address bar, or click on folder icons\n"
                    "- To open Desktop: In File Explorer, type 'Desktop' in address bar or navigate there\n"
                    "- Context menu: Right-click to see options like 'New' > 'Folder'\n\n"
                    "App names for open_app (case-insensitive, prefer these):\n"
                    "- 'chrome' or 'google chrome' for Chrome\n"
                    "- 'edge' or 'microsoft edge' for Edge\n"
                    "- 'vscode' or 'vs code' for Visual Studio Code\n"
                    "- 'notepad' for Notepad\n"
                    "- 'explorer' or 'file explorer' for File Explorer\n"
                    "- 'whatsapp' for WhatsApp\n"
                    "- 'camera' for Windows Camera\n"
                    "You can also try other app names - the system will attempt to launch them.\n\n"
                    "STRATEGY:\n"
                    "1. Check previous steps - DO NOT repeat actions that already succeeded (e.g., don't open_app if already opened)\n"
                    "2. Break complex goals into steps (e.g., 'open notepad and type hello' = first open_app, then type)\n"
                    "3. After opening an app, wait for it to load (use wait or wait_text)\n"
                    "4. For file operations: Open explorer once, navigate to location, then perform actions\n"
                    "5. To create folder: Right-click in empty space, use hotkey [\"w\", \"f\"] for 'New Folder', type name, press Enter\n"
                    "6. Use 'done' action when the goal is complete - don't keep repeating the same steps!\n"
                    "7. If you see the same action repeating, try a different approach or mark as done\n"
                    "8. Think step-by-step: what needs to happen first, second, third?\n\n"
                    "Examples:\n"
                    "Goal: 'Open Notepad and type hello'\n"
                    "Step 1: {\"action\":\"open_app\",\"target\":\"notepad\"}\n"
                    "Step 2: {\"action\":\"wait\",\"wait\":1}\n"
                    "Step 3: {\"action\":\"type\",\"text\":\"hello\"}\n"
                    "Step 4: {\"action\":\"done\",\"reason\":\"Opened Notepad and typed hello\"}\n\n"
                    "Goal: 'Create folder chanduuu on desktop'\n"
                    "Step 1: {\"action\":\"open_app\",\"target\":\"explorer\"}\n"
                    "Step 2: {\"action\":\"wait\",\"wait\":1}\n"
                    "Step 3: {\"action\":\"hotkey\",\"keys\":[\"ctrl\",\"l\"]}  # Focus address bar\n"
                    "Step 4: {\"action\":\"type\",\"text\":\"Desktop\"}\n"
                    "Step 5: {\"action\":\"hotkey\",\"keys\":[\"enter\"]}\n"
                    "Step 6: {\"action\":\"wait\",\"wait\":1}\n"
                    "Step 7: {\"action\":\"right_click\",\"x\":500,\"y\":300}  # Right-click in empty space\n"
                    "Step 8: {\"action\":\"wait\",\"wait\":0.5}\n"
                    "Step 9: {\"action\":\"hotkey\",\"keys\":[\"w\",\"f\"]}  # New > Folder\n"
                    "Step 10: {\"action\":\"wait\",\"wait\":0.5}\n"
                    "Step 11: {\"action\":\"type\",\"text\":\"chanduuu\"}\n"
                    "Step 12: {\"action\":\"hotkey\",\"keys\":[\"enter\"]}\n"
                    "Step 13: {\"action\":\"done\",\"reason\":\"Created folder chanduuu on desktop\"}\n\n"
                    "CRITICAL: If you see previous steps already opened an app, DO NOT open it again! "
                    "Check the 'Steps completed so far' section and skip already-done actions.\n"
                    "Remember: Output ONLY the JSON for the NEXT step, not all steps at once."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "model": MODEL,
        "max_tokens": 1024
        ,
        "temperature": 0.3,
        "top_p": 0.95,
    }

    try:
        print(f"[HYPERBOLIC LLM] Sending request to {API_URL}...")
        resp = requests.post(API_URL, headers=headers, json=data, timeout=30)
        resp.raise_for_status()
        payload = resp.json()
        content = payload["choices"][0]["message"]["content"]
        print(f"[HYPERBOLIC LLM] Received response: {content[:200]}...")
    except Exception as e:  # network / auth / API errors
        print(f"[HYPERBOLIC LLM] ERROR: API request failed: {e}")
        logger.error("Hyperbolic API request failed: %s", e)
        # Fall back gracefully rather than crashing the whole loop
        return {
            "action": "noop",
            "reason": f"Hyperbolic API error: {e}",
        }

    try:
        import json

        step = json.loads(content)
        print(f"[HYPERBOLIC LLM] Parsed step: {step}")
        logger.info("Hyperbolic planner step: %s", step)
        return step
    except Exception as e:
        print(f"[HYPERBOLIC LLM] ERROR: Could not parse output: {e}")
        print(f"[HYPERBOLIC LLM] Raw content: {content}")
        logger.error("Could not parse Hyperbolic model output %r: %s", content, e)
        return {
            "action": "noop",
            "reason": "Could not parse model output",
            "raw": content,
        }


def _build_prompt(goal: str, screen_context: str | None, previous_steps: list[Dict[str, Any]] | None = None) -> str:
    prompt = f"Goal: {goal}\n\n"
    
    if previous_steps:
        prompt += "IMPORTANT - Steps already completed (DO NOT repeat these!):\n"
        # Normalize: handle both formats (step dicts or step+result dicts)
        normalized_steps = []
        for s in previous_steps:
            if 'step' in s:
                normalized_steps.append(s['step'])
            else:
                normalized_steps.append(s)
        
        # Show all steps with results
        for i, step in enumerate(normalized_steps, 1):
            action = step.get('action', 'unknown')
            details = []
            if step.get('target'):
                details.append(f"target: {step['target']}")
            if step.get('text'):
                details.append(f"text: {step['text'][:30]}")
            if step.get('keys'):
                details.append(f"keys: {step['keys']}")
            if step.get('x') is not None and step.get('y') is not None:
                details.append(f"at ({step['x']}, {step['y']})")
            detail_str = f" ({', '.join(details)})" if details else ""
            
            # Show result if available
            result_info = ""
            if isinstance(previous_steps[i-1], dict) and 'result' in previous_steps[i-1]:
                result = previous_steps[i-1]['result']
                status = result.get('status', 'unknown')
                result_info = f" → {status}"
                if status == 'ok':
                    result_info += " ✓"
            
            prompt += f"  {i}. {action}{detail_str}{result_info}\n"
        
        # Detect repeated actions (loop detection)
        if len(normalized_steps) >= 3:
            last_three = [s.get('action') for s in normalized_steps[-3:]]
            if len(set(last_three)) == 1 and last_three[0] != 'done':
                prompt += f"\n🚨 LOOP DETECTED: You've repeated '{last_three[0]}' 3+ times!\n"
                prompt += "STOP repeating this action. Move to the NEXT step in the goal.\n"
                prompt += "If the action already succeeded, proceed to the next required action.\n"
        
        # Check if app was already opened
        opened_apps = [s.get('target') for s in normalized_steps if s.get('action') == 'open_app']
        if opened_apps:
            prompt += f"\n⚠️ Already opened: {', '.join(set(opened_apps))} - DO NOT open again!\n"
        
        # Check for repeated hotkeys
        recent_hotkeys = [s.get('keys') for s in normalized_steps[-3:] if s.get('action') == 'hotkey']
        if len(recent_hotkeys) >= 2 and recent_hotkeys[-1] == recent_hotkeys[-2]:
            prompt += f"\n⚠️ You just used hotkey {recent_hotkeys[-1]} - DO NOT repeat it!\n"
            prompt += "Move to the next step (e.g., type text, click something, or mark done).\n"
        
        prompt += "\n"
    
    prompt += "Current screen context (OCR text):\n"
    prompt += (screen_context or "(none - screen may be blank or OCR unavailable)") + "\n\n"
    prompt += "What is the NEXT single action to take? Output only the JSON object for that action.\n"
    prompt += "CRITICAL: After completing an action successfully, IMMEDIATELY move to the next step.\n"
    prompt += "If you just opened a tab, the next step is to TYPE the text, not open another tab!\n"
    prompt += "If the goal is complete, use {\"action\":\"done\",\"reason\":\"...\"}.\n"
    prompt += "If you're stuck repeating the same action, try a different approach or mark as done."
    
    return prompt


def _infer_open_app(goal: str) -> Dict[str, Any]:
    g = (goal or "").lower()
    def step(app: str, why: str):
        return {"action": "open_app", "target": app, "reason": why}
    if any(k in g for k in ["whatsapp", "whats app", "wa chat", "wa"]):
        return step("whatsapp", "User asked to open WhatsApp")
    if any(k in g for k in ["edge", "microsoft edge"]):
        return step("msedge", "User asked to open Edge")
    if any(k in g for k in ["chrome", "google chrome", "browser"]):
        return step("chrome", "User asked to open Chrome/browser")
    if any(k in g for k in ["visual studio code", "vs code", "vscode", "code editor"]):
        return step("vscode", "User asked to open VS Code")
    if any(k in g for k in ["explorer", "file explorer", "files", "open folder"]):
        return step("explorer", "User asked to open File Explorer")
    if "notepad" in g:
        return step("notepad", "User asked to open Notepad")
    return step("notepad", "Default fallback without API key")
