import os
import google.generativeai as genai
import re
import json
from typing import List, Dict, AsyncGenerator, Optional
from .base import LLMProvider
import logging

logger = logging.getLogger(__name__)


class GeminiModelInfo(dict):
    def __init__(self, name, input_token_limit=0, output_token_limit=0):
        super().__init__(name=name, input_token_limit=input_token_limit, output_token_limit=output_token_limit)


class GeminiProvider(LLMProvider):
    def __init__(self, api_key: str):
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in .env file")
        logger.info("DEBUG: Configuring Google Generative AI with API key.")
        genai.configure(api_key=api_key)
        logger.info("DEBUG: GeminiProvider initialized.")

    def _build_gemini_conversation(self, history: List[Dict]) -> List[Dict]:
        """
        Converts a generic history list to the format expected by the Gemini API.
        The role of 'model' is used for the assistant's responses.
        """
        logger.info("DEBUG: Building Gemini conversation from history...")
        conversation = [{'role': message['role'], 'parts': [message['text']]} for message in history]
        
        # Cleanup empty parts/turns
        for turn in conversation:
            turn['parts'] = [part for part in turn['parts'] if part]
        conversation = [turn for turn in conversation if turn['parts']]

        logger.info(f"DEBUG: Conversation built with {len(conversation)} turns.")
        return conversation

    def list_models(self) -> List[Dict]:
        logger.info("DEBUG: Listing Gemini models...")
        models_info = []
        try:
            for m in genai.list_models():
                if 'generateContent' not in m.supported_generation_methods: continue
                if any(x in m.name for x in ["vision", "embedding", "aqa", "imagen", "veo", "tts", "dialog"]): continue
                short_name = m.name.replace("models/", "", 1)
                models_info.append(GeminiModelInfo(name=short_name, input_token_limit=getattr(m, 'input_token_limit', 0),
                                                   output_token_limit=getattr(m, 'output_token_limit', 0)))
            logger.info(f"DEBUG: Found {len(models_info)} usable text generation models before sorting.")
        except Exception as e:
            logger.error(f"DEBUG: Error listing models from Gemini API: {e}", exc_info=True)
            return []

        def get_sort_key(model: GeminiModelInfo):
            name = model['name']
            version_match = re.search(r'gemini-(\d+\.\d+)', name)
            major_version = float(version_match.group(1)) if version_match else 0.0
            tier_rank = 0 if 'pro' in name else (1 if 'flash' in name else 2)
            is_preview = 'preview' in name
            token_limit = -model['input_token_limit']
            return (-major_version, tier_rank, is_preview, token_limit)

        models_info.sort(key=get_sort_key)
        logger.info(f"DEBUG: Returning {len(models_info)} sorted models.")
        return models_info

    def _convert_to_gemini_config(self, config: Dict) -> Dict:
        """
        Convert generic generation config to Gemini-specific config.
        Maps max_tokens -> max_output_tokens and handles other parameter differences.
        """
        gemini_config = {}
        
        # Map parameter names
        mapping = {
            'temperature': 'temperature',
            'top_p': 'top_p',
            'top_k': 'top_k',
            'max_tokens': 'max_output_tokens',  # This is the key fix
            'max_output_tokens': 'max_output_tokens',
            'stop_sequences': 'stop_sequences'
        }
        
        for key, value in config.items():
            gemini_key = mapping.get(key)
            if gemini_key and value is not None:
                gemini_config[gemini_key] = value
        
        return gemini_config

    async def generate_streamed_reply(self, http_request, history: List[Dict], model_name: str, config: Dict, system_prompt: Optional[str] = None) -> AsyncGenerator[str, None]:
        logger.info(f"DEBUG: Generating streamed reply with model: {model_name}")
        if not model_name:
            raise ValueError("model_name cannot be None or empty.")
        try:
            conversation = self._build_gemini_conversation(history)
            if not conversation:
                logger.warning("DEBUG: Cannot generate reply from empty history.")
                yield f"data: {json.dumps({'error': 'Cannot generate reply from empty history.'})}\n\n"
                return

            logger.info(f"DEBUG: Initializing GenerativeModel '{model_name}'. System prompt provided: {bool(system_prompt)}")
            llm_model = genai.GenerativeModel(
                model_name=model_name,
                system_instruction=system_prompt if system_prompt else None
            )
            
            # Convert config to Gemini format
            gemini_config = self._convert_to_gemini_config(config)
            logger.info(f"DEBUG: Using Gemini config: {gemini_config}")
            
            response_stream = llm_model.generate_content(
                conversation, stream=True, generation_config=gemini_config
            )
            logger.info("DEBUG: Starting to stream response from Gemini API.")
            for chunk in response_stream:
                if await http_request.is_disconnected():
                    logger.warning("DEBUG: Client disconnected, stopping stream gracefully.")
                    break

                try:
                    if chunk.text:
                        yield f"data: {json.dumps({'text': chunk.text})}\n\n"
                except ValueError:
                    finish_reason = "N/A"
                    if chunk.candidates:
                        finish_reason = chunk.candidates[0].finish_reason.name
                    logger.info(f"DEBUG: Received a stream chunk without text content (Finish Reason: {finish_reason}). Skipping.")
                    continue
            logger.info("DEBUG: Finished streaming response.")

        except Exception as e:
            error_message = str(e)
            if hasattr(e, 'message'):
                error_message = e.message
            if "reasons: SAFETY" in error_message:
                error_message = "Content generation stopped due to safety policies."
            logger.error(f"DEBUG: Error during Gemini streaming: {error_message}", exc_info=True)
            if not await http_request.is_disconnected():
                yield f"data: {json.dumps({'error': error_message})}\n\n"

    async def count_tokens(self, history: List[Dict], model_name: str, system_prompt: Optional[str] = None) -> int:
        logger.info(f"DEBUG: Counting tokens for model: {model_name}. System prompt provided: {bool(system_prompt)}")
        if not model_name:
            raise ValueError("model_name cannot be None or empty for token counting.")
        
        conversation = self._build_gemini_conversation(history)
        
        if not conversation and not system_prompt:
             logger.warning("DEBUG: Empty conversation and no system prompt, returning 0 tokens.")
             return 0

        # The API's count_tokens method requires a non-empty `contents` field.
        # If `conversation` is empty, we must handle it separately to avoid an API error.
        contents_to_count = conversation
        model_system_prompt = system_prompt
        
        if not conversation:
            # If there's no conversation, we are only interested in the system prompt's token count.
            # We pass the system_prompt text as the content to count and clear the model's
            # system_instruction to avoid potential issues or double counting.
            contents_to_count = system_prompt
            model_system_prompt = None

        # Use a fast model for token counting to be efficient
        count_model_name = 'gemini-1.5-flash-latest' if '1.5' in model_name else 'gemini-1.0-pro'
        try:
            logger.info(f"DEBUG: Attempting to count tokens with fast model: {count_model_name}")
            llm_model = genai.GenerativeModel(
                model_name=count_model_name,
                system_instruction=model_system_prompt
            )

            token_count = await llm_model.count_tokens_async(contents_to_count)
            logger.info(f"DEBUG: Token count from fast model: {token_count.total_tokens}")
            return token_count.total_tokens
        except Exception as e:
            logger.warning(f"DEBUG: Could not count tokens using {count_model_name}, trying model {model_name}. Error: {e}")
            llm_model = genai.GenerativeModel(
                model_name=model_name,
                system_instruction=model_system_prompt
            )
            token_count = await llm_model.count_tokens_async(contents_to_count)
            logger.info(f"DEBUG: Token count from fallback model '{model_name}': {token_count.total_tokens}")
            return token_count.total_tokens