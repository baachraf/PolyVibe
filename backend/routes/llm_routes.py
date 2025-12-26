# backend/routes/llm_routes.py
"""
LLM Routes
Handles model generation, token counting, and provider management
"""

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse  # ADD THIS IMPORT
from typing import List, Optional
from pydantic import BaseModel
import aiofiles
import os
import logging
import inspect
import json

from services.provider_service import provider_service
from services.file_service import FileService

router = APIRouter()
logger = logging.getLogger(__name__)
file_service = FileService()

# Request/Response models
class ChatMessage(BaseModel):
    role: str
    text: str

class PromptRequest(BaseModel):
    project_root: str
    provider: str
    model_name: str
    history: List[ChatMessage]
    generation_config: dict
    system_prompt: Optional[str] = None
    history_token_limit: Optional[int] = None
    context_file_paths: Optional[List[str]] = []

class TokenCountRequest(BaseModel):
    project_root: str
    provider: str
    model_name: str
    history: List[ChatMessage]
    system_prompt: Optional[str] = None
    context_file_paths: Optional[List[str]] = []

class TokenCountResponse(BaseModel):
    total_tokens: int

class ModelInfo(BaseModel):
    name: str
    input_token_limit: int = 0
    output_token_limit: int = 0

@router.get("/list_models", response_model=List[ModelInfo])
async def list_models(provider: str):
    """List available models for a provider"""
    models = await provider_service.list_models_for_provider(provider)
    if not models:
        raise HTTPException(status_code=404, 
                          detail=f"Provider '{provider}' is not available or failed to load models.")
    return models


@router.post("/generate_reply")
async def generate_reply_stream(request: PromptRequest, http_request: Request):
    """Generate streamed LLM response with token limiting"""
    provider_instance = await provider_service.get_provider(request.provider)
    if not provider_instance:
        raise HTTPException(status_code=404, detail=f"Provider '{request.provider}' is not available.")
    if not request.model_name:
        raise HTTPException(status_code=400, detail="A model name must be selected.")

    try:
        provider_instance = await provider_service.get_provider(request.provider)
        history_dict = [msg.model_dump() for msg in request.history]

        logger.info(f"Received context_file_paths: {request.context_file_paths}")

        file_context_str = ""
        if request.context_file_paths:
            file_context_str = "### Context Files ###\n"
            for path in request.context_file_paths:
                try:
                    validated_path = file_service.validate_path(path, request.project_root)
                    async with aiofiles.open(validated_path, "r", encoding="utf-8", errors='ignore') as f:
                        content = await f.read()
                    file_context_str += f"--- {os.path.basename(path)} ---\n{content}\n---\n\n"
                except Exception as e:
                    logger.warning(f"Could not read context file '{path}': {e}")

        full_system_prompt = f"{file_context_str}{request.system_prompt or ''}".strip()
        logger.info(f"Full system prompt after context: {full_system_prompt[:500]}...") # Log first 500 chars

        # Token limit logic
        if request.history_token_limit and request.history_token_limit > 0:
            truncated_history, current_token_count = [], 0
            for message in reversed(history_dict):
                try:
                    message_token_count = await provider_instance.count_tokens([message], request.model_name)
                    if (current_token_count + message_token_count) <= request.history_token_limit:
                        truncated_history.insert(0, message)
                        current_token_count += message_token_count
                    else:
                        break
                except Exception:
                    break
            history_dict = truncated_history

        # FIX: Wrap the async generator in a StreamingResponse
        return StreamingResponse(
            provider_instance.generate_streamed_reply(
                http_request, history_dict, request.model_name,
                request.generation_config, full_system_prompt
            ),
            media_type="text/event-stream"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
@router.post("/count_tokens", response_model=TokenCountResponse)
async def count_tokens_endpoint(request: TokenCountRequest):
    """Count tokens for a given prompt and context"""
    provider_instance = await provider_service.get_provider(request.provider)
    if not provider_instance:
        raise HTTPException(status_code=404, detail=f"Provider '{request.provider}' is not available.")
    if not request.model_name:
        raise HTTPException(status_code=400, detail="A model name must be selected to count tokens.")
    
    try:
        history_dict = [msg.model_dump() for msg in request.history]
        file_context_str = ""
        
        if request.context_file_paths:
            file_context_str = "### Context Files ###\n"
            for path in request.context_file_paths:
                try:
                    validated_path = file_service.validate_path(path, request.project_root)
                    async with aiofiles.open(validated_path, "r", encoding="utf-8", errors='ignore') as f:
                        content = await f.read()
                    file_context_str += f"--- {os.path.basename(path)} ---\n{content}\n---\n\n"
                except Exception as e:
                    logger.warning(f"Could not read context file '{path}': {e}")
                    
        full_system_prompt = f"{file_context_str}{request.system_prompt or ''}".strip()
        count_kwargs = {"history": history_dict, "model_name": request.model_name}
        if full_system_prompt: 
            count_kwargs["system_prompt"] = full_system_prompt
            
        return {"total_tokens": await provider_instance.count_tokens(**count_kwargs)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/deepseek/balance")
async def get_deepseek_balance():
    """Get DeepSeek account balance"""
    try:
        provider_instance = await provider_service.get_provider("deepseek")
        if not provider_instance:
            raise HTTPException(status_code=404, detail="DeepSeek provider not available")

        balance = await provider_instance.get_balance()
        return balance
    except Exception as e:
        logger.error(f"Error fetching DeepSeek balance: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch DeepSeek balance: {str(e)}")


# ADD TO EXISTING llm_routes.py

class EnhancePromptRequest(BaseModel):
    provider: str
    model_name: str
    prompt: str
    enhancement_level: str  # "basic", "extend", or "plan"
    project_root: str


class EnhancePromptResponse(BaseModel):
    enhanced_prompt: str
    reasoning: Optional[str] = None


@router.post("/enhance_prompt", response_model=EnhancePromptResponse)
async def enhance_prompt(request: EnhancePromptRequest):
    """Enhance a user prompt using AI with different enhancement levels"""
    provider_instance = await provider_service.get_provider(request.provider)
    if not provider_instance:
        raise HTTPException(status_code=404, detail=f"Provider '{request.provider}' is not available.")
    if not request.model_name:
        raise HTTPException(status_code=400, detail="A model name must be selected for prompt enhancement.")

    try:
        # Define enhancement instructions based on level
        enhancement_instructions = {
            "basic": """You are an expert prompt engineer focusing on clarity and grammar.

TASK: Fix grammar, spelling, and improve sentence structure while keeping the original intent exactly the same.

RULES:
- Only fix language issues, don't add content
- Keep the technical requirements identical
- Improve readability without changing meaning
- Return ONLY the cleaned-up prompt""",

            "extend": """You are an expert prompt engineer for technical requests.

TASK: Expand and clarify the prompt by adding relevant examples, technical context, and specific requirements.

RULES:
- Keep the core request exactly the same
- Add concrete examples where helpful
- Specify technical constraints if missing
- Suggest relevant file context if applicable
- Make assumptions about missing details explicit
- Return ONLY the enhanced prompt""",

            "plan": """You are an expert software architect and prompt engineer.

TASK: Transform the request into a step-by-step implementation plan with clear deliverables.

RULES:
- Break down complex requests into logical steps
- Define clear success criteria for each step
- Suggest implementation approach and technologies
- Include validation and testing considerations
- Estimate complexity and suggest priorities
- Return ONLY the structured plan prompt"""
        }

        system_prompt = enhancement_instructions.get(
            request.enhancement_level,
            enhancement_instructions["basic"]
        )

        # Create enhancement conversation
        enhancement_history = [{
            "role": "user",
            "text": f"Please enhance this prompt:\n\n{request.prompt}"
        }]

        # Use appropriate generation config for enhancement
        enhancement_config = {
            "temperature": 0.3,
            "max_tokens": 2000,
            "top_p": 0.9
        }

        # Collect the enhanced response
        enhanced_text = ""

        # Create a mock request for the streaming call
        class MockRequest:
            async def is_disconnected(self):
                return False

        logger.info(f"Starting enhancement for provider: {request.provider}, model: {request.model_name}")

        # THE FINAL, CORRECT PARSING LOGIC
        async for chunk in provider_instance.generate_streamed_reply(
                MockRequest(),
                enhancement_history,
                request.model_name,
                enhancement_config,
                system_prompt
        ):
            # The provider yields strings like 'data: {"type": "answer", "content": "..."}'
            if chunk.startswith('data: '):
                try:
                    # Strip the 'data: ' prefix and parse the JSON
                    json_string = chunk[6:]  # Removes "data: "
                    data = json.loads(json_string)

                    # We are looking for the "content" field in "answer" type messages
                    if data.get('type') == 'answer' and 'content' in data:
                        enhanced_text += data['content']
                    elif 'error' in data:
                        logger.error(f"Received error in stream: {data['error']}")
                        raise HTTPException(status_code=500, detail=data['error'])
                except json.JSONDecodeError:
                    # Ignore malformed chunks
                    logger.warning(f"Could not decode JSON chunk: {chunk}")
                    continue

        enhanced_prompt = enhanced_text.strip()

        # Validate the enhanced prompt
        if not enhanced_prompt:
            logger.warning("Enhanced prompt is empty, returning original.")
            enhanced_prompt = request.prompt

        return EnhancePromptResponse(enhanced_prompt=enhanced_prompt)

    except Exception as e:
        logger.error(f"Error in prompt enhancement: {e}")
        raise HTTPException(status_code=500, detail=f"Prompt enhancement failed: {str(e)}")



def _apply_basic_enhancements(prompt: str) -> str:
    """Apply basic enhancements when AI enhancement fails"""
    enhanced = prompt.strip()

    # Add basic improvements
    if not any(keyword in enhanced.lower() for keyword in ['please', 'can you', 'could you']):
        if enhanced.endswith('?'):
            enhanced = f"Please {enhanced[:-1].lower()}."
        else:
            enhanced = f"Please {enhanced.lower()}"

    # Ensure it ends with proper punctuation
    if not enhanced.endswith(('.', '?', '!')):
        enhanced += '.'

    return enhanced