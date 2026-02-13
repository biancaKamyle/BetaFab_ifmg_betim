from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from .database import engine, Base
from .routers import auth as auth_router
from .routers import websocket as ws_router

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI()

# CORS configuration
origins = [
    "http://localhost",
    "http://localhost:8000",
    "*" # For development convenience
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(ws_router.router)

# Serve frontend static files
# app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
# We will mount it but we need to be careful with routes vs static files.
# For this project, let's serve static files from the root if no other route matches, 
# or specific path.
# Actually, the user asked for backend codes. 
# Usually we serve backend APIs on /api and frontend on /.
# But for simplicity, let's mount /static or just let the user run the frontend separately?
# The request says "backend must be python... I will need backend, frontend and ESP32 code".
# It's better to serve the frontend from FastAPI for a single-server solution.

# Let's adjust directory references since we are in app/main.py
import os
frontend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))

if os.path.exists(frontend_path):
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")
