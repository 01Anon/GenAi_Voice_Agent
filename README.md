# 🎙️ NOVA — Generative AI Voice Assistant

A real-time, end-to-end **AI voice assistant with zero-shot voice cloning**. Speak naturally into your microphone and hear low-latency AI responses synthesized in a cloned voice from a single `.wav` sample—powered by **FastAPI**, **WebSockets**, local **OpenAI Whisper**, **Groq (Llama 3)**, and **Coqui XTTS v2**.

---

## ✨ Key Features

- **Local Speech-to-Text (STT):** Runs OpenAI Whisper locally for private, accurate audio transcription without sending raw voice recordings to third-party STT APIs.
- **Ultra-Fast LLM Inference:** Integrates with the Groq API running Llama 3 (~300 tokens/sec) for near-instant conversational responses.
- **Zero-Shot Voice Cloning (TTS):** Synthesizes responses using Coqui XTTS v2 from a single uploaded `.wav` reference clip.
- **Real-Time Streaming Pipeline:** Uses bidirectional WebSockets to stream audio and responses smoothly between browser and server.
- **Drag-and-Drop Voice Profiles:** Upload custom `.wav` voice samples directly through the frontend to swap voice profiles on the fly.
- **Custom Glassmorphism UI:** Zero-dependency Vanilla HTML/CSS/JS dark interface with smooth animations, modular JavaScript (`WebSocket`, `Recorder`, `Upload`), and no build step required.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    subgraph Client ["🌐 Frontend (Vanilla HTML/CSS/JS)"]
        direction TB
        UI["Glassmorphism UI"]
        Rec["Mic Recorder"]
        Upload["Voice Profile Upload (.wav)"]
    end

    subgraph Server ["⚙️ Backend (FastAPI)"]
        direction TB
        WS["WebSocket / REST Router"]
        
        subgraph Pipeline ["Real-Time AI Voice Pipeline"]
            direction LR
            STT["🗣️ Whisper STT<br/>(Local, Private)"] --> LLM["🧠 Groq LLM<br/>(Llama 3, ~300 tok/s)"] --> TTS["🔊 Coqui XTTS v2<br/>(Zero-Shot Cloning)"]
        end

        WS --> STT
        TTS --> WS
    end

    Rec -- "Audio Stream" --> WS
    Upload -. "Reference .wav" .-> TTS
    WS -- "Synthesized Audio" --> UI
```
---

## 🧰 Tech Stack

- **Backend:** Python + FastAPI — Async REST & WebSocket server orchestrating the voice pipeline
- **STT:** OpenAI Whisper (local) — Private, offline speech-to-text transcription
- **LLM:** Groq API (Llama 3) — High-speed conversational reasoning (~300 tok/s)
- **TTS / Cloning:** Coqui XTTS v2 — Zero-shot voice cloning from a single `.wav` sample
- **Frontend:** Vanilla HTML5 / CSS3 / JS — Modular audio recording, WebSocket handling, and glassmorphism UI

---

# 📦 Project Structure
```text
GenAI/
├── backend/                   # FastAPI server
│   ├── main.py                # Application entry point
│   ├── config.py              # Environment configuration loader
│   ├── routers/               # REST & WebSocket endpoints
│   └── services/              # Modular STT, LLM, and TTS services
├── frontend/                  # Static frontend (no build step)
│   ├── index.html             # Main interface
│   ├── css/                   # Glassmorphism dark theme & animations
│   └── js/                    # Modular JS (WebSocket, Recorder, Upload)
└── .env.example               # Environment variable template
```

---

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

---

## 🧠 Design Decisions

1. **Hybrid Local + Cloud Pipeline:** Keeping Whisper (STT) and XTTS v2 (TTS) local preserves voice privacy and enables zero-shot cloning without per-minute audio API costs, while offloading Llama 3 inference to Groq delivers ~300 tok/s responsiveness without requiring a high-end local GPU for the LLM.
2. **Modular Service Architecture:** Separating `routers/` from `services/` (`STT`, `LLM`, `TTS`) makes each model swappable independently without rewriting the WebSocket layer.
3. **Vanilla Frontend with Modular JS:** Splitting browser logic into dedicated modules (`WebSocket`, `Recorder`, `Upload`) keeps the UI lightweight and fast to load while avoiding unnecessary React/bundler overhead.
---

## ⚠️ Ethics Notice

All voice samples used are the user's own or synthetic voices with explicit consent. This project is for **educational purposes only**.

