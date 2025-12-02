# AI Desktop Operator (Jarvis-style Assistant)

Local, modular desktop assistant that can reason about goals and automate your computer via a Python backend, with an Electron + React floating UI.

## Structure

- backend/ FastAPI + modules (AI, executor, OCR, safety)
- frontend/ Vite + React + Tailwind floating assistant UI
- electron/ Electron main process and packaging

## Quickstart (Windows)

1) Python backend
- Install Python 3.10+
- In PowerShell:
```
python -m venv .venv

pip install -r backend\requirements.txt
```
- Set env var for the LLM key (Hyperbolic):
```
$env:HYPERBOLIC_API_KEY = "YOUR_KEY_HERE"
```
- Start backend:
```
python backend\app.py
```
Backend runs at http://127.0.0.1:8000 (WebSocket at ws://127.0.0.1:8000/ws)

2) Frontend (Vite + React + Tailwind)
- Requires Node 18+
```
cd frontend
npm install
npm run dev
```
Frontend dev server runs at http://localhost:5173

3) Electron shell
In a new terminal:
```
cd electron
npm install
npm run dev
```
Electron opens a window pointing to http://localhost:5173

## Notes
- Safety layer asks for confirmation on risky actions (file ops/network). The executor currently stubs most actions.
- Logs and step screenshots will be stored under backend/logs.
- OCR uses Tesseract via pytesseract; you need to install Tesseract on Windows and set TESSERACT_PATH in env if not auto-detected.

## Packaging (Windows)
- After building frontend, run electron-builder from electron folder (TODO: finalize config).
