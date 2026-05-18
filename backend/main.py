"""
GenAI Voice Assistant — FastAPI Application Entry Point
========================================================
Initializes the FastAPI app, registers routers, configures CORS,
and serves the static frontend files.
"""

import uvicorn
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from config import APP_HOST, APP_PORT, DEBUG
from routers import chat, voice, websocket_router

# ── Application Factory ──────────────────────────────────────
app = FastAPI(
    title="GenAI Voice Assistant",
    description="Real-time AI voice assistant with zero-shot voice cloning",
    version="1.0.0",
    docs_url="/docs" if DEBUG else None,       # Swagger UI
    redoc_url="/redoc" if DEBUG else None,      # ReDoc
)

# ── CORS Configuration ───────────────────────────────────────
# Allow browser-based clients to connect from any origin (dev mode)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],         # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register API Routers ─────────────────────────────────────
app.include_router(chat.router,              prefix="/api", tags=["Chat"])
app.include_router(voice.router,             prefix="/api", tags=["Voice Profiles"])
app.include_router(websocket_router.router,  tags=["WebSocket"])

# ── Serve Frontend Static Files ──────────────────────────────
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND_DIR.exists():
    # Serve CSS, JS, and other static assets
    app.mount("/css",  StaticFiles(directory=FRONTEND_DIR / "css"),  name="css")
    app.mount("/js",   StaticFiles(directory=FRONTEND_DIR / "js"),   name="js")
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIR / "assets"), name="assets")

    @app.get("/", response_class=FileResponse)
    async def serve_frontend():
        """Serve the main HTML page."""
        return FileResponse(FRONTEND_DIR / "index.html")


# ── Startup Event ────────────────────────────────────────────
@app.on_event("startup")
async def startup_event():
    """Initialize services on application startup."""
    print("==============================================")
    print("   🎙️  GenAI Voice Assistant — Starting...    ")
    print("==============================================")
    print(f"   📡 Server: http://localhost:{APP_PORT}          ")
    print(f"   📚 Docs:   http://localhost:{APP_PORT}/docs     ")
    print("==============================================")


# ── Run with Uvicorn ─────────────────────────────────────────
if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=APP_HOST,
        port=APP_PORT,
        reload=DEBUG,
        log_level="info",
    )
