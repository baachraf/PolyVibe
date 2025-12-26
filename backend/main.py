# backend/main.py
"""
PolyVibe Backend - Main Orchestrator
FastAPI application setup and route registration
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import logging
import json

# Import services
from services.user_storage_service import UserStorageService

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize user storage service
user_storage_service = UserStorageService()

# Import route modules (after initializing user_storage_service)
from routes import file_routes, llm_routes, git_routes, project_routes, api_key_routes, terminal_routes, embedding_routes, context_refinement_routes, context_suggestion_routes

# Set the global user_storage_service in project_routes after initialization
project_routes.user_storage_service = user_storage_service

# Create FastAPI app
app = FastAPI(title="PolyVibe Backend")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Register all routes
app.include_router(file_routes.router)
app.include_router(llm_routes.router)
app.include_router(git_routes.router)
app.include_router(project_routes.router)
app.include_router(api_key_routes.router)
app.include_router(terminal_routes.router)
app.include_router(embedding_routes.router)
app.include_router(context_refinement_routes.router)
app.include_router(context_suggestion_routes.router)


@app.get("/")
async def root():
    """Root endpoint"""
    return {"message": "PolyVibe Backend is running!"}
@app.get("/app_config")
async def get_app_config():
    """Get application configuration"""
    try:
        with open("providers/models_config.json", "r") as f:
            return json.load(f)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading app configuration: {e}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8001)