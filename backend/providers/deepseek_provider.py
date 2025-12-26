import os
import json
import logging
from typing import List, Dict, AsyncGenerator, Optional
import aiohttp
import tiktoken
import asyncio

from .base import LLMProvider

logger = logging.getLogger(__name__)


class DeepSeekProvider(LLMProvider):
    def __init__(self, api_key: str, base_url: str = "https://api.deepseek.com"):
        """
        Initialize DeepSeek provider with API credentials.

        Args:
            api_key: DeepSeek API key
            base_url: DeepSeek API base URL (default: https://api.deepseek.com)
        """
        if not api_key:
            raise ValueError("DEEPSEEK_API_KEY is required")
        self.api_key = api_key
        self.base_url = base_url.rstrip('/')
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        # Model-specific default settings based on official specifications
        self.model_settings = {
            'deepseek-chat': {
                'temperature': 0.7,
                'top_p': 1.0,
                'max_tokens': 4096,  # DEFAULT: 4K
                'frequency_penalty': 0,
                'presence_penalty': 0,
                'description': 'General chat model - Non-thinking Mode'
            },
            'deepseek-reasoner': {
                'temperature': 0.5,
                'top_p': 0.95,
                'max_tokens': 8192,  # MAX: 8K for all models
                'frequency_penalty': 0.1,
                'presence_penalty': 0.1,
                'description': 'Reasoning model - Thinking Mode'
            },
            'deepseek-coder': {
                'temperature': 0.2,
                'top_p': 0.95,
                'max_tokens': 8192,  # MAX: 8K for all models
                'frequency_penalty': 0.1,
                'presence_penalty': 0.1,
                'description': 'Code generation and programming assistant'
            }
        }

        try:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")
        except Exception as e:
            logger.error(f"Failed to initialize tiktoken tokenizer: {e}", exc_info=True)
            self.tokenizer = None
        logger.info("DeepSeekProvider initialized successfully")

    def list_models(self) -> List[Dict]:
        """
        Return available DeepSeek models with exact official specifications.

        Returns:
            List of model dictionaries with name, limits, and settings
        """
        logger.info("Listing DeepSeek models...")

        return [
            {
                'name': 'deepseek-chat',
                'model_version': 'DeepSeek-V3.1-Terminus (Non-thinking Mode)',
                'input_token_limit': 131072,  # 128K context
                'output_token_limit': 8192,  # MAXIMUM: 8K
                'default_output_tokens': 4096,  # DEFAULT: 4K
                'description': 'DeepSeek general chat model - V3.1-Terminus Non-thinking Mode',
                'mode': 'non-thinking',
                'default_settings': self.model_settings['deepseek-chat'],
                'supports_reasoning': False,
                'reasoning_format': 'none',
                'official': True,
                'category': 'general',
                'context_length': '128K',
                'max_output': 'MAXIMUM: 8K'
            },
            {
                'name': 'deepseek-reasoner',
                'model_version': 'DeepSeek-V3.1-Terminus (Thinking Mode)',
                'input_token_limit': 131072,  # 128K context
                'output_token_limit': 8192,  # MAXIMUM: 8K
                'default_output_tokens': 4096,  # DEFAULT: 4K
                'description': 'DeepSeek reasoning model - V3.1-Terminus Thinking Mode',
                'mode': 'thinking',
                'default_settings': self.model_settings['deepseek-reasoner'],
                'supports_reasoning': True,
                'reasoning_format': 'sequential',
                'official': True,
                'category': 'reasoning',
                'context_length': '128K',
                'max_output': 'MAXIMUM: 8K'
            },
            {
                'name': 'deepseek-coder',
                'model_version': 'DeepSeek-Coder',
                'input_token_limit': 65536,  # 64K context
                'output_token_limit': 8192,  # MAXIMUM: 8K
                'default_output_tokens': 4096,  # DEFAULT: 4K
                'description': 'DeepSeek specialized coding model for programming tasks',
                'mode': 'coding',
                'default_settings': self.model_settings['deepseek-coder'],
                'supports_reasoning': False,
                'reasoning_format': 'none',
                'official': True,
                'category': 'coding',
                'context_length': '64K',
                'max_output': 'MAXIMUM: 8K',
                'coding_specialties': ['code generation', 'code completion', 'bug fixing', 'code explanation']
            }
        ]

    def _build_openai_messages(self, history: List[Dict], system_prompt: Optional[str]) -> List[Dict]:
        """
        Build messages in OpenAI format from history and system prompt.

        Args:
            history: Conversation history
            system_prompt: Optional system prompt

        Returns:
            List of messages in OpenAI format
        """
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        for message in history:
            role = "assistant" if message["role"] == "model" else message["role"]
            messages.append({"role": role, "content": message["text"]})

        return messages

    def _get_model_defaults(self, model_name: str) -> Dict:
        """
        Get default settings for a specific model.

        Args:
            model_name: Name of the model

        Returns:
            Dictionary of default settings
        """
        return self.model_settings.get(model_name, {
            'temperature': 0.7,
            'top_p': 1.0,
            'max_tokens': 4096,
            'frequency_penalty': 0,
            'presence_penalty': 0,
            'description': 'Default model settings'
        })

    async def generate_streamed_reply(self, http_request, history: List[Dict], model_name: str, config: Dict,
                                      system_prompt: Optional[str] = None) -> AsyncGenerator[str, None]:
        """
        Generate streamed response from DeepSeek API with proper reasoning/answer separation.
        """
        logger.info(f"Generating streamed reply with DeepSeek model: {model_name}")

        if not model_name:
            raise ValueError("model_name cannot be None or empty")

        model_info = self.get_model_info(model_name)
        if not model_info:
            yield f"data: {json.dumps({'error': f'Model {model_name} not found'})}\n\n"
            return

        model_defaults = self._get_model_defaults(model_name)
        supports_reasoning = model_info.get('supports_reasoning', False)
        is_coding_model = model_info.get('category') == 'coding'

        messages = self._build_openai_messages(history, system_prompt)

        # Validate and adjust max_tokens based on model capabilities
        max_tokens = config.get("max_tokens") or config.get("max_output_tokens")
        if max_tokens:
            if max_tokens > 8192:
                logger.warning(
                    f"Requested max_tokens ({max_tokens}) exceeds DeepSeek API limit (8192). Using API limit.")
                max_tokens = 8192
        else:
            max_tokens = model_info.get('default_output_tokens', 4096)

        # Build payload with model-specific defaults and user config
        payload = {
            "model": model_name,
            "messages": messages,
            "stream": True,
            "temperature": config.get("temperature", model_defaults['temperature']),
            "max_tokens": max_tokens,
            "top_p": config.get("top_p", model_defaults['top_p']),
            "frequency_penalty": config.get("frequency_penalty", model_defaults['frequency_penalty']),
            "presence_penalty": config.get("presence_penalty", model_defaults['presence_penalty']),
        }

        # Add coding-specific parameters for coding models
        if is_coding_model:
            payload["stop"] = config.get("stop", ["\n\n", "```"])

        # Add stop sequences if provided
        if config.get("stop"):
            payload["stop"] = config["stop"]

        # Remove None values
        payload = {k: v for k, v in payload.items() if v is not None}

        logger.debug(f"Request payload for {model_name}: {json.dumps(payload, indent=2)}")
        logger.info("Sending request to DeepSeek API...")

        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=1800)) as session:
                async with session.post(
                        f"{self.base_url}/chat/completions",
                        headers=self.headers,
                        json=payload
                ) as response:

                    if response.status != 200:
                        error_text = await response.text()
                        logger.error(f"DeepSeek API error: {response.status} - {error_text}")
                        yield f"data: {json.dumps({'error': f'DeepSeek API Error ({response.status}): {error_text}'})}\n\n"
                        return

                    logger.info("Starting to stream response from DeepSeek API")

                    # Track reasoning and answer separately
                    reasoning_content = ""
                    final_answer_content = ""
                    in_reasoning_phase = supports_reasoning

                    async for line in response.content:
                        if await http_request.is_disconnected():
                            logger.warning("Client disconnected, stopping stream")
                            break

                        line = line.decode('utf-8').strip()

                        if not line:
                            continue

                        if line.startswith("data:"):
                            data_str = line[len("data:"):].strip()

                            if data_str == "[DONE]":
                                logger.debug("Received [DONE] signal")
                                # Send final completion data
                                completion_data = {
                                    'complete': True,
                                    'total_reasoning_tokens': len(
                                        self.tokenizer.encode(reasoning_content)) if self.tokenizer else 0,
                                    'total_answer_tokens': len(
                                        self.tokenizer.encode(final_answer_content)) if self.tokenizer else 0
                                }
                                yield f"data: {json.dumps(completion_data)}\n\n"
                                break

                            try:
                                chunk = json.loads(data_str)
                                choice = chunk.get('choices', [{}])[0]
                                delta = choice.get('delta', {})

                                # Handle reasoning models with separate reasoning/answer streams
                                if supports_reasoning:
                                    # Check for reasoning content
                                    reasoning_chunk = (
                                            delta.get('reasoning_content') or
                                            delta.get('reasoning') or
                                            delta.get('thinking') or
                                            delta.get('internal_monologue')
                                    )

                                    if reasoning_chunk:
                                        # We're in reasoning phase
                                        reasoning_content += reasoning_chunk
                                        reasoning_data = {
                                            'type': 'reasoning',
                                            'content': reasoning_chunk,
                                            'reasoning_so_far': reasoning_content
                                        }
                                        yield f"data: {json.dumps(reasoning_data)}\n\n"
                                        continue

                                    # Check for final answer content
                                    if delta.get('content'):
                                        # If we were in reasoning phase and now get content,
                                        # we've transitioned to answer phase
                                        if in_reasoning_phase and reasoning_content:
                                            in_reasoning_phase = False
                                            transition_data = {
                                                'type': 'phase_transition',
                                                'total_reasoning_tokens': len(
                                                    self.tokenizer.encode(reasoning_content)) if self.tokenizer else 0
                                            }
                                            yield f"data: {json.dumps(transition_data)}\n\n"

                                        final_answer_content += delta['content']
                                        answer_data = {
                                            'type': 'answer',
                                            'content': delta['content'],
                                            'answer_so_far': final_answer_content
                                        }
                                        yield f"data: {json.dumps(answer_data)}\n\n"

                                    # Handle finish reason
                                    if choice.get('finish_reason'):
                                        finish_data = {
                                            'type': 'completion',
                                            'finish_reason': choice['finish_reason'],
                                            'total_reasoning': reasoning_content,
                                            'total_answer': final_answer_content
                                        }
                                        yield f"data: {json.dumps(finish_data)}\n\n"

                                else:
                                    # Standard non-reasoning model handling
                                    if delta.get('content'):
                                        response_data = {
                                            'type': 'answer',
                                            'content': delta['content'],
                                            'is_coding_model': is_coding_model
                                        }
                                        yield f"data: {json.dumps(response_data)}\n\n"

                                    # Handle finish reason for non-reasoning models
                                    if choice.get('finish_reason'):
                                        finish_data = {
                                            'type': 'completion',
                                            'finish_reason': choice['finish_reason'],
                                            'is_coding_model': is_coding_model
                                        }
                                        yield f"data: {json.dumps(finish_data)}\n\n"

                            except json.JSONDecodeError as e:
                                logger.warning(f"Could not decode JSON from stream line: {line}, error: {e}")
                                continue
                            except Exception as e:
                                logger.warning(f"Error processing stream chunk: {e}")
                                continue

                logger.info("Finished streaming response from DeepSeek")

        except aiohttp.ClientError as e:
            error_message = f"Connection error to DeepSeek API: {e}"
            logger.error(f"Client error: {error_message}", exc_info=True)
            if not await http_request.is_disconnected():
                yield f"data: {json.dumps({'error': error_message})}\n\n"
        except asyncio.TimeoutError:
            error_message = "Request timeout to DeepSeek API"
            logger.error(error_message)
            if not await http_request.is_disconnected():
                yield f"data: {json.dumps({'error': error_message})}\n\n"
        except Exception as e:
            error_message = f"Unexpected error with DeepSeek provider: {e}"
            logger.error(f"Unexpected error: {error_message}", exc_info=True)
            if not await http_request.is_disconnected():
                yield f"data: {json.dumps({'error': error_message})}\n\n"

    async def count_tokens(self, history: List[Dict], model_name: str, system_prompt: Optional[str] = None) -> int:
        """
        Count tokens using tiktoken tokenizer.

        Args:
            history: Conversation history
            model_name: Name of the model
            system_prompt: Optional system prompt

        Returns:
            Number of tokens in the message
        """
        logger.info(f"Counting tokens for DeepSeek model: {model_name}")

        if not self.tokenizer:
            raise RuntimeError("Tiktoken tokenizer is not available")

        messages = self._build_openai_messages(history, system_prompt)
        if not messages:
            return 0

        # Token counting based on OpenAI's guidelines
        tokens_per_message = 3
        tokens_per_name = 1

        num_tokens = 0
        for message in messages:
            num_tokens += tokens_per_message
            for key, value in message.items():
                if isinstance(value, str):
                    num_tokens += len(self.tokenizer.encode(value))
                if key == "name":
                    num_tokens += tokens_per_name

        num_tokens += 3  # Every reply is primed with <|start|>assistant<|message|>

        logger.info(f"Calculated token count: {num_tokens}")
        return num_tokens

    def get_model_info(self, model_name: str) -> Optional[Dict]:
        """
        Get specific model information by name.

        Args:
            model_name: Name of the model

        Returns:
            Model information dictionary or None if not found
        """
        models = self.list_models()
        for model in models:
            if model['name'] == model_name:
                return model
        return None

    def get_model_settings(self, model_name: str) -> Dict:
        """
        Get the default settings for a specific model.

        Args:
            model_name: Name of the model

        Returns:
            Dictionary of model settings
        """
        return self._get_model_defaults(model_name)

    def get_reasoning_models(self) -> List[Dict]:
        """
        Get models that support thinking/reasoning mode.

        Returns:
            List of reasoning model dictionaries
        """
        return [model for model in self.list_models() if model.get('supports_reasoning', False)]

    def get_reasoning_behavior(self, model_name: str) -> Dict:
        """
        Get information about how reasoning is handled for a model.

        Args:
            model_name: Name of the model

        Returns:
            Dictionary with reasoning behavior information
        """
        model_info = self.get_model_info(model_name)
        if not model_info:
            return {}

        return {
            'supports_reasoning': model_info.get('supports_reasoning', False),
            'reasoning_format': model_info.get('reasoning_format', 'unknown'),
            'description': 'Streams reasoning content before final answer' if model_info.get(
                'supports_reasoning') else 'No reasoning support',
            'model_mode': model_info.get('mode', 'unknown')
        }


    async def get_balance(self) -> Dict[str, float]:
        """
        Get the current balance and usage information from DeepSeek API.
        """
        logger.info("Fetching DeepSeek account balance...")

        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
                async with session.get(
                        f"{self.base_url}/user/balance",
                        headers=self.headers
                ) as response:

                    if response.status == 200:
                        balance_data = await response.json()
                        logger.info(f"DEBUG: Raw DeepSeek balance response: {balance_data}")

                        # Extract balance from the actual DeepSeek response format
                        if isinstance(balance_data, dict) and balance_data.get('balance_infos'):
                            balance_info = balance_data['balance_infos'][0]  # First currency entry
                            return {
                                'total_balance': float(balance_info.get('total_balance', 0)),
                                'granted_balance': float(balance_info.get('granted_balance', 0)),
                                'topped_up_balance': float(balance_info.get('topped_up_balance', 0)),
                                'currency': balance_info.get('currency', 'USD'),
                                'is_available': balance_data.get('is_available', True)
                            }
                        else:
                            logger.warning(f"Unexpected DeepSeek balance format: {balance_data}")
                            return {
                                'total_balance': 0.0,
                                'granted_balance': 0.0,
                                'topped_up_balance': 0.0,
                                'currency': 'USD',
                                'is_available': False
                            }
                    else:
                        error_text = await response.text()
                        logger.error(f"DeepSeek balance API error: {response.status} - {error_text}")
                        raise Exception(f"DeepSeek API Error ({response.status}): {error_text}")

        except Exception as e:
            logger.error(f"Unexpected error fetching balance: {e}", exc_info=True)
            raise Exception(f"Balance fetch failed: {e}")

