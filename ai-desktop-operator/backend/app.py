from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import asyncio
import json
from datetime import datetime
from pathlib import Path

from config import LOG_DIR, HYPERBOLIC_API_KEY
from modules.ai.hyperbolic import plan_next_step
from modules.safety.guard import needs_confirmation
from modules.executor.pyauto import execute_action
from modules.ocr.tesseract import grab_text_from_screen

app = FastAPI(title="AI Desktop Operator Backend")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class GoalRequest(BaseModel):
    goal: str
    confirm: bool | None = None
    max_steps: int | None = 10


@app.get("/ai_status")
def ai_status():
    """
    Lightweight debug endpoint so you can see whether the backend
    is configured to use the Hyperbolic LLM or the heuristic fallback.
    """
    return {
        "has_hyperbolic_key": bool(HYPERBOLIC_API_KEY),
        "mode": "llm" if HYPERBOLIC_API_KEY else "fallback_rules",
    }

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/command")
async def command(req: GoalRequest):
    log = {"ts": datetime.utcnow().isoformat(), "goal": req.goal, "steps": []}
    try:
        ctx = _screen_context()
        step = await plan_next_step(req.goal, screen_context=ctx, previous_steps=None)
        if needs_confirmation(step) and not req.confirm:
            return JSONResponse({"status": "needs_confirmation", "step": step}, status_code=202)
        result = await execute_action(step)
        log["steps"].append({"step": step, "result": result})
        _persist_log(log)
        return {"status": "ok", "step": step, "result": result}
    except Exception as e:
        log["error"] = str(e)
        _persist_log(log)
        return JSONResponse({"status": "error", "message": str(e)}, status_code=500)


@app.post("/goal_loop")
async def goal_loop(req: GoalRequest):
    log = {"ts": datetime.utcnow().isoformat(), "goal": req.goal, "steps": []}
    steps = 0
    max_steps = max(1, min(50, req.max_steps or 10))
    try:
        previous_steps = []
        while steps < max_steps:
            ctx = _screen_context()
            step = await plan_next_step(req.goal, screen_context=ctx, previous_steps=previous_steps)
            if step.get("action") == "done":
                break
            if needs_confirmation(step) and not req.confirm:
                return JSONResponse({"status": "needs_confirmation", "step": step}, status_code=202)
            result = await execute_action(step)
            log["steps"].append({"step": step, "result": result})
            previous_steps.append({"step": step, "result": result})  # Track with result
            steps += 1
            await asyncio.sleep(0.5)  # Slightly longer delay
        _persist_log(log)
        return {"status": "ok", "steps": log["steps"], "total": steps}
    except Exception as e:
        log["error"] = str(e)
        _persist_log(log)
        return JSONResponse({"status": "error", "message": str(e)}, status_code=500)

@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    try:
        while True:
            raw = await ws.receive_text()
            msg = json.loads(raw)
            if msg.get("type") == "goal":
                goal = msg.get("goal", "")
                ctx = _screen_context()
                step = await plan_next_step(goal, screen_context=ctx, previous_steps=None)
                await ws.send_json({"type": "step", "step": step})
                if needs_confirmation(step):
                    await ws.send_json({"type": "confirm_needed", "step": step})
                else:
                    result = await execute_action(step)
                    await ws.send_json({"type": "result", "result": result})
            elif msg.get("type") == "goal_loop":
                goal = msg.get("goal", "")
                max_steps = int(msg.get("max_steps", 10))
                previous_steps = []  # Track steps with results for context
                for i in range(max(1, min(50, max_steps))):
                    ctx = _screen_context()
                    step = await plan_next_step(goal, screen_context=ctx, previous_steps=previous_steps)
                    await ws.send_json({"type": "step", "step": step, "idx": i})
                    if step.get("action") == "done":
                        await ws.send_json({"type": "complete", "reason": step.get("reason", "done")})
                        break
                    if needs_confirmation(step):
                        await ws.send_json({"type": "confirm_needed", "step": step})
                        break
                    result = await execute_action(step)
                    await ws.send_json({"type": "result", "result": result, "idx": i})
                    # Store step with result for better context
                    previous_steps.append({"step": step, "result": result})
                    await asyncio.sleep(0.5)  # Slightly longer delay for app launches
            else:
                await ws.send_json({"type": "error", "message": "unknown message"})
    except WebSocketDisconnect:
        pass


def _persist_log(log: dict):
    p = Path(LOG_DIR) / f"log_{int(datetime.utcnow().timestamp())}.json"
    p.write_text(json.dumps(log, indent=2))


def _screen_context() -> str:
    try:
        text = grab_text_from_screen()
        return text or ""
    except Exception:
        return ""

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
