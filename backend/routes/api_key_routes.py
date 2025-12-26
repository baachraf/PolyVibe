# backend/routes/api_key_routes.py
"""
API Key Routes
Handles API key management for LLM providers
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from services.provider_service import provider_service

router = APIRouter()

class ApiKeyUpdateRequest(BaseModel):
    provider: str
    api_key: str

@router.get("/keys/status")
async def get_key_status():
    """Get status of configured API keys"""
    return await provider_service.get_api_key_status()

@router.post("/keys/update")
async def update_api_key(request: ApiKeyUpdateRequest):
    """Update API key for a provider"""
    try:
        await provider_service.update_provider_key(request.provider, request.api_key)
        return {"message": f"API key for {request.provider} updated."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save or re-initialize provider with new key.")