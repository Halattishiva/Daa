from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from models.database import engine, Base
from routers import emergency, hospitals, ambulance, auth
import json
import os

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="🚑 Emergency Healthcare Optimization System",
    description="DAA Project: Dijkstra + Greedy + Priority Queue | Python FastAPI",
    version="1.0.0"
)

# Allow all origins in development so the HTML file can call the API from any host
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router,      prefix="/api/auth",      tags=["🔐 Auth"])
app.include_router(emergency.router, prefix="/api/emergency", tags=["🚨 Emergency"])
app.include_router(hospitals.router, prefix="/api/hospitals", tags=["🏥 Hospitals"])
app.include_router(ambulance.router, prefix="/api/ambulance", tags=["🚑 Ambulance"])

# ── WebSocket: Real-Time Ambulance Tracking ───────────
class ConnectionManager:
    def __init__(self): self.connections: dict[str, WebSocket] = {}
    async def connect(self, ws: WebSocket, cid: str):
        await ws.accept(); self.connections[cid] = ws
    def disconnect(self, cid: str): self.connections.pop(cid, None)
    async def broadcast(self, data: dict):
        for ws in self.connections.values():
            await ws.send_text(json.dumps(data))
    async def send_to(self, cid: str, data: dict):
        if cid in self.connections:
            await self.connections[cid].send_text(json.dumps(data))

manager = ConnectionManager()

@app.websocket("/ws/track/{request_id}")
async def ws_track(websocket: WebSocket, request_id: str):
    await manager.connect(websocket, request_id)
    try:
        while True:
            raw  = await websocket.receive_text()
            data = json.loads(raw)
            await manager.broadcast({"type": "ambulance_location", "request_id": request_id, **data})
    except WebSocketDisconnect:
        manager.disconnect(request_id)

# ── Health check ──────────────────────────────────────
@app.get("/health", tags=["Root"])
def health():
    return {"status": "ok", "message": "Emergency Healthcare API is running 🚑"}

# ── PWA files ─────────────────────────────────────────
@app.get("/manifest.json", tags=["Root"])
def serve_manifest():
    path = os.path.join(os.path.dirname(__file__), "manifest.json")
    return FileResponse(path, media_type="application/manifest+json")

@app.get("/sw.js", tags=["Root"])
def serve_sw():
    path = os.path.join(os.path.dirname(__file__), "sw.js")
    return FileResponse(path, media_type="application/javascript",
                        headers={"Service-Worker-Allowed": "/"})

@app.get("/icon-192x192.png", tags=["Root"])
def serve_icon_192():
    path = os.path.join(os.path.dirname(__file__), "icon-192x192.png")
    return FileResponse(path, media_type="image/png")

@app.get("/icon-512x512.png", tags=["Root"])
def serve_icon_512():
    path = os.path.join(os.path.dirname(__file__), "icon-512x512.png")
    return FileResponse(path, media_type="image/png")

# ── Serve the frontend SPA ────────────────────────────
@app.get("/", tags=["Root"])
def serve_frontend():
    html_path = os.path.join(os.path.dirname(__file__), "index.html")
    if os.path.exists(html_path):
        return FileResponse(html_path, media_type="text/html")
    return {"message": "Emergency Healthcare API is running 🚑", "docs": "/docs", "status": "ok"}
