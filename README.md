# 🎙️ NOVA — Generative AI Voice Assistant

A real-time AI voice assistant with **zero-shot voice cloning**. Speak naturally, and hear the AI respond in your own voice.

## ✨ Features

- **🗣️ Speech-to-Text** — OpenAI Whisper (local, private)
- **🧠 LLM Responses** — Groq API (Llama 3, ~300 tok/s)
- **🔊 Voice Cloning** — Coqui XTTS v2 (zero-shot, from a single .wav)
- **⚡ Real-Time** — WebSocket-based streaming pipeline
- **📁 Voice Upload** — Drag-and-drop .wav upload for voice profiles
- **💎 Premium UI** — Glassmorphism dark theme with animations

## 🚀 Quick Start

### 1. Clone & Install

```bash
cd GenAI
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r backend/requirements.txt
```

### 2. Configure Environment

```bash
copy .env.example .env
# Edit .env and set your GROQ_API_KEY
```

Get a free Groq API key at: https://console.groq.com

### 3. Run the Server

```bash
cd backend
python main.py
```

Open http://localhost:8000 in your browser.

## 📋 Architecture

```
🎤 Microphone → WebSocket → Whisper STT → Groq LLM → XTTS v2 TTS → 🔊 Speaker
```

## 🗂️ Project Structure

```
GenAI/
├── backend/           # FastAPI server
│   ├── main.py        # Entry point
│   ├── config.py      # Environment config
│   ├── routers/       # API endpoints
│   └── services/      # STT, LLM, TTS services
├── frontend/          # Vanilla HTML/CSS/JS
│   ├── index.html     # Main page
│   ├── css/           # Glassmorphism styles
│   └── js/            # Modular JS (WebSocket, Recorder, Upload)
└── .env.example       # Configuration template
```

## ⚠️ Ethics Notice

All voice samples used are the user's own or synthetic voices with explicit consent. This project is for **educational purposes only**.
