import json
import logging
from typing import List, Dict, AsyncGenerator, Optional
import asyncio

# Import the OpenAI SDK
from openai import AsyncOpenAI, OpenAIError

# Import the base class from your project structure
from .base import LLMProvider

logger = logging.getLogger(__name__)

# Zhipu AI API endpoint for OpenAI-compatible format
ZHIPU_API_BASE = "https://open.bigmodel.cn/api/paas/v4/"


class GLMProvider(LLMProvider):
    def __init__(self, api_key: str):
        """
        Initialize the GLMProvider using the OpenAI SDK with Zhipu AI's API.

        Args:
            api_key: The Zhipu AI API key.
        """
        if not api_key:
            raise ValueError("An API key for Zhipu AI (GLM) is required.")

        try:
            # Initialize the OpenAI client with Zhipu AI's endpoint
            self.client = AsyncOpenAI(
                api_key=api_key,
                base_url=ZHIPU_API_BASE
            )
            logger.info(f"OpenAI client initialized with Zhipu AI endpoint: {ZHIPU_API_BASE}")

            # Initialize empty model list
            self._models = []

            # Start background task to fetch available models
            self._initialization_task = asyncio.create_task(self._initialize_account_info())

        except Exception as e:
            self.client = None
            logger.error(f"Failed to initialize OpenAI client: {e}", exc_info=True)

    async def _initialize_account_info(self):
        """
        Initialize account information by fetching available models.
        This runs in the background after the class is instantiated.
        """
        try:
            # Fetch available models
            logger.info("Fetching available models...")
            models_info = await self.list_available_models()

            if models_info['status'] == 'success':
                self._models = models_info['models']
                print("\n" + "=" * 50)
                print("AVAILABLE MODELS")
                print("=" * 50)
                print(f"Found {len(self._models)} available models:")
                for i, model in enumerate(self._models, 1):
                    print(f"{i}. Model ID: {model['id']}")
                    print(f"   Owned by: {model['owned_by']}")
                    print(f"   Created: {model['created']}")
                    print()
            else:
                print(f"\nError fetching models: {models_info['error']}")

            print("=" * 50)
            print("GLM Provider initialization complete!")
            print("Note: Balance checking is currently not available through the API.")
            print("=" * 50 + "\n")

        except Exception as e:
            logger.error(f"Error during account initialization: {e}", exc_info=True)
            print(f"\nError during GLM Provider initialization: {e}\n")

    def list_models(self) -> List[Dict]:
        """
        Return the dynamically fetched list of available GLM models.
        If models haven't been fetched yet, returns an empty list.
        """
        if not self._models:
            logger.warning("Models not yet fetched. Returning empty list.")
            return []

        # Convert the dynamic model list to the expected format
        formatted_models = []
        for model in self._models:
            model_info = {
                'name': model['id'],
                'model_version': model['id'].upper(),
                'input_token_limit': 128000,  # Default value, could be enhanced
                'description': f"GLM model: {model['id']}",
                'category': 'general',
                'official': True,
                'default': model['id'] == 'glm-4.6'  # Mark glm-4.6 as default
            }
            formatted_models.append(model_info)

        logger.info(f"Returning {len(formatted_models)} GLM models from API.")
        return formatted_models

    def _build_sdk_messages(self, history: List[Dict], system_prompt: Optional[str]) -> List[Dict]:
        """Helper to format conversation history for the SDK."""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        for message in history:
            role = "assistant" if message["role"] == "model" else message["role"]
            messages.append({"role": role, "content": message["text"]})
        return messages

    async def generate_streamed_reply(self, http_request, history: List[Dict], model_name: str, config: Dict,
                                      system_prompt: Optional[str] = None) -> AsyncGenerator[str, None]:
        """Generate a streamed response using the OpenAI SDK with Zhipu AI's API."""
        if not self.client:
            error_data = {'error': 'GLM client is not initialized.'}
            yield f"data: {json.dumps(error_data)}\n\n"
            return

        logger.info(f"Generating streamed reply with GLM model: {model_name}")
        messages = self._build_sdk_messages(history, system_prompt)

        # Get the correct API model name from our dynamic list
        api_model_name = model_name

        payload = {
            "model": api_model_name,
            "messages": messages,
            "stream": True,
            "temperature": config.get("temperature", 0.2),  # Lower temperature for coding
            "top_p": config.get("top_p", 0.9),
            "max_tokens": config.get("max_tokens", 8192),
        }

        stop_sequences = config.get("stop")
        if stop_sequences and isinstance(stop_sequences, str):
            stop_list = [seq.strip() for seq in stop_sequences.split(',') if seq.strip()]
            if stop_list:
                payload["stop"] = stop_list

        logger.debug(f"Sending payload to Zhipu AI via OpenAI SDK: {json.dumps(payload, indent=2)}")

        try:
            # Use the OpenAI SDK to create a streaming chat completion
            stream = await self.client.chat.completions.create(**payload)

            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    yield f"data: {json.dumps({'type': 'answer', 'content': content})}\n\n"

                if chunk.choices[0].finish_reason:
                    finish_reason = chunk.choices[0].finish_reason
                    yield f"data: {json.dumps({'type': 'completion', 'finish_reason': finish_reason})}\n\n"

            yield f"data: {json.dumps({'complete': True})}\n\n"
            logger.info("Successfully finished streaming response from GLM.")

        except OpenAIError as e:
            error_message = str(e)
            logger.error(f"OpenAI API Error: {error_message}")
            error_data = {'error': f"GLM API Error: {error_message}"}
            yield f"data: {json.dumps(error_data)}\n\n"
        except Exception as e:
            error_message = str(e)
            logger.error(f"Unexpected error: {error_message}")
            error_data = {'error': f"An unexpected error occurred: {error_message}"}
            yield f"data: {json.dumps(error_data)}\n\n"

    async def count_tokens(self, history: List[Dict], model_name: str, system_prompt: Optional[str] = None) -> int:
        """Count tokens in the conversation history using a rough estimation."""
        if not self.client:
            logger.warning("GLM client not available, returning 0 tokens.")
            return 0

        messages = self._build_sdk_messages(history, system_prompt)
        if not messages:
            return 0

        try:
            # For GLM models, we'll use a rough estimation since we can't rely on the API for token counting
            # 1 token ≈ 4 characters for Chinese text, and ≈ 4 characters for English text
            total_chars = sum(len(str(msg.get('content', ''))) for msg in messages)
            estimated_tokens = total_chars // 4

            # Add some overhead for special tokens and formatting
            estimated_tokens += len(messages) * 4

            logger.info(f"Estimated token count: {estimated_tokens}")
            return estimated_tokens

        except Exception as e:
            logger.error(f"Error counting tokens: {e}", exc_info=True)
            # Fallback to a very rough estimation
            total_chars = sum(len(str(msg.get('content', ''))) for msg in messages)
            return total_chars // 4  # Rough estimation: 1 token ≈ 4 characters

    async def check_balance(self) -> Dict:
        """
        Check the account balance and usage information.

        Returns:
            Dict containing balance information with keys:
            - status: 'error'
            - error: Error message indicating balance checking is not available
        """
        return {
            'status': 'error',
            'error': 'Balance checking is not currently available through the Zhipu AI API.'
        }

    async def list_available_models(self) -> Dict:
        """
        Dynamically list available models from the API.

        Returns:
            Dict containing model information with keys:
            - status: 'success' or 'error'
            - models: List of available models (if successful)
            - error: Error message (if failed)
        """
        if not self.client:
            return {'status': 'error', 'error': 'GLM client is not initialized.'}

        try:
            # Use the OpenAI SDK's models.list method
            models = await self.client.models.list()

            model_list = []
            for model in models.data:
                model_info = {
                    'id': model.id,
                    'created': model.created,
                    'object': model.object,
                    'owned_by': model.owned_by
                }
                model_list.append(model_info)

            return {
                'status': 'success',
                'models': model_list
            }

        except Exception as e:
            logger.error(f"Error listing models: {e}", exc_info=True)
            return {'status': 'error', 'error': str(e)}

    async def wait_for_initialization(self):
        """
        Wait for the background initialization task to complete.
        This can be called to ensure the account info has been fetched.
        """
        if hasattr(self, '_initialization_task'):
            await self._initialization_task