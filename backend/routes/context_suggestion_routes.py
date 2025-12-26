"""
API routes for context suggestion and refinement.
"""

from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List
from pydantic import BaseModel

# Now, import the service
from services.context_suggestion_service import ContextSuggestionService

router = APIRouter()

class SuggestionsRequest(BaseModel):
    session_id: str
    query: str
    project_root: str

@router.post("/suggestions", response_model=Dict[str, List[Dict[str, Any]]])
def get_context_suggestions(request: SuggestionsRequest):
    """
    Get categorized context suggestions based on a user query.
    """
    try:
        service = ContextSuggestionService(request.session_id, request.project_root)
        suggestions = service.get_context_suggestions(request.query)
        return suggestions
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/file-paths", response_model=List[Dict[str, Any]])
def get_file_path_suggestions(partial_path: str, project_root: str):
    """
    Get file path completion suggestions.
    """
    try:
        service = ContextSuggestionService(project_root)
        suggestions = service.get_file_path_suggestions(partial_path)
        return suggestions
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
