from fastapi import APIRouter, HTTPException, Body
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Dict, Any
import asyncio

from services import embedding_service
from services.core_classifier import CoreClassifier

router = APIRouter(prefix="/api/embeddings", tags=["embeddings"])

class IndexRequest(BaseModel):
    session_id: str  # Use session ID instead of project_root for storage
    project_root: str
    model: str = 'all-MiniLM-L6-v2'
    chunk_size: int = 512
    incremental: bool = True
    embedding_ignore_patterns: List[str] = []

class SuggestRequest(BaseModel):
    session_id: str
    project_root: str
    prompt: str
    top_k: int = 10

class Suggestion(BaseModel):
    path: str
    score: float

@router.get("/models")
async def get_embedding_models():
    """Returns a list of available sentence transformer models for embeddings."""
    return embedding_service.get_available_models()

@router.post("/index")
async def start_indexing(request: IndexRequest):
    """Starts the asynchronous process of indexing the codebase for a project."""
    # Use session_id as the identifier for centralized storage
    if embedding_service.is_indexing(request.session_id):
        raise HTTPException(status_code=409, detail="Indexing is already in progress for this session.")
    
    # Start the indexing task in a separate thread to avoid blocking the event loop
    asyncio.create_task(asyncio.to_thread(
        embedding_service.index_project,
        request.session_id,  # Use session_id for centralized storage
        request.project_root, 
        request.model, 
        request.chunk_size,
        50,  # chunk_overlap
        incremental=request.incremental,
        embedding_ignore_patterns=request.embedding_ignore_patterns
    ))
    
    return {"message": "Codebase indexing started in the background."}

@router.post("/stop_indexing")
async def stop_indexing_endpoint(session_id: str = Body(..., embed=True)):
    """Stops the current indexing process for a session."""
    if not embedding_service.is_indexing(session_id):
        raise HTTPException(status_code=404, detail="No active indexing process found for this session.")
    
    embedding_service.stop_indexing(session_id)
    return {"message": "Indexing stop request received."}

@router.get("/status")
async def get_indexing_status(session_id: str):
    """Gets the current status of the indexing process for a session."""
    # Use session_id as the identifier for centralized storage
    status = embedding_service.get_status(session_id)
    if not status:
        # Return default "Not Indexed" status instead of throwing error
        default_status = {
            "status": "Not Indexed",
            "progress": 0,
            "message": "Project has not been indexed yet",
            "last_indexed": None,
            "model": "all-MiniLM-L6-v2",
            "chunk_size": 512,
            "chunking_stats": None
        }
        headers = {
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0",
        }
        return JSONResponse(content=default_status, headers=headers)

    headers = {
        "Cache-Control": "no-cache, no-store, must-revalidate",
        "Pragma": "no-cache",
        "Expires": "0",
    }
    return JSONResponse(content=status, headers=headers)

@router.get("/stale")
async def get_is_index_stale(session_id: str, project_root: str):
    """Checks if the session's codebase index is stale."""
    return {"is_stale": embedding_service.is_index_stale(session_id, project_root)}

@router.post("/clean_index")
async def clean_index_endpoint(session_id: str = Body(..., embed=True), project_root: str = Body(..., embed=True)):
    """Deletes all indexing data for a session."""
    try:
        embedding_service.clean_index(session_id, project_root)
        return {"message": "Indexing data successfully deleted."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/suggest", response_model=List[Suggestion])
def get_suggestions(request: SuggestRequest):
    """Given a prompt, suggests relevant context files based on semantic search."""
    if not embedding_service.is_indexed(request.session_id):
        raise HTTPException(status_code=400, detail="Session has not been indexed. Please index the project before asking for suggestions.")

    try:
        suggestions = embedding_service.semantic_search(
            session_id=request.session_id,  # Use session_id for centralized storage
            project_root=request.project_root,
            query=request.prompt,
            top_k=request.top_k
        )
        
        # Classify and re-rank results
        classifier = CoreClassifier(request.project_root)
        classified_suggestions = classifier.classify_search_results(suggestions)
        
        # Adapt the output to the response model
        response_suggestions = [
            {'path': s['path'], 'score': s.get('adjusted_score', s.get('score', 0))}
            for s in classified_suggestions
        ]
        
        return response_suggestions
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred during semantic search: {str(e)}")
