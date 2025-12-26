# backend/providers/qwen_provider.py
import os
import json
import logging
from typing import List, Dict, AsyncGenerator, Optional
import aiohttp
import tiktoken
import asyncio

from .base import LLMProvider

logger = logging.getLogger(__name__)


class QwenProvider(LLMProvider):
    def __init__(self, api_key: str, base_url: str = "https://dashscope-intl.aliyuncs.com/api/v1"):
        """
        Initialize Qwen provider for the NATIVE DashScope API.

        Args:
            api_key: Qwen API key (DashScope API key)
            base_url: The base URL for the NATIVE Qwen API (for generation).
        """
        if not api_key:
            raise ValueError("QWEN_API_KEY is required")
        self.api_key = api_key
        self.base_url = base_url.rstrip('/')
        self.headers = {"Authorization": f"Bearer {self.api_key}"}

        # Settings for the models supported by the NATIVE API, using the correct Model IDs
        self.model_settings = {
            'qwen-turbo': {'temperature': 0.1, 'top_p': 0.95, 'max_tokens': 8192, 'repetition_penalty': 1.05},
            'qwen-plus': {'temperature': 0.1, 'top_p': 0.95, 'max_tokens': 8192, 'repetition_penalty': 1.05},
            'qwen-max': {'temperature': 0.1, 'top_p': 0.95, 'max_tokens': 8192, 'repetition_penalty': 1.1},
            'qwen3-coder-plus': {'temperature': 0.1, 'top_p': 0.95, 'max_tokens': 8192, 'repetition_penalty': 1.05},
            'qwen3-max': {'temperature': 0.1, 'top_p': 0.95, 'max_tokens': 8192, 'repetition_penalty': 1.1}
        }

        try:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")
        except Exception as e:
            logger.error(f"Failed to initialize tiktoken tokenizer: {e}", exc_info=True)
            self.tokenizer = None
        logger.info("QwenProvider initialized for NATIVE DashScope generation.")

    def list_models(self) -> List[Dict]:
        """
        Returns a hardcoded list of verified models for the native DashScope API,
        based on the official documentation.
        """
        QWEN_OUTPUT_LIMIT = 8192
        return [
            {
                'name': 'qwen-turbo',
                'display_name': 'Qwen Turbo',
                'input_token_limit': 32768, 'output_token_limit': QWEN_OUTPUT_LIMIT,
                'default_settings': self.model_settings.get('qwen-turbo', {})
            },
            {
                'name': 'qwen-plus',
                'display_name': 'Qwen Plus',
                'input_token_limit': 32768, 'output_token_limit': QWEN_OUTPUT_LIMIT,
                'default_settings': self.model_settings.get('qwen-plus', {})
            },
            {
                'name': 'qwen-max',
                'display_name': 'Qwen Max',
                'input_token_limit': 32768, 'output_token_limit': QWEN_OUTPUT_LIMIT,
                'default_settings': self.model_settings.get('qwen-max', {})
            },
            {
                'name': 'qwen3-coder-plus',
                'display_name': 'Qwen3 Coder Plus',
                'input_token_limit': 131072, 'output_token_limit': QWEN_OUTPUT_LIMIT,
                'default_settings': self.model_settings.get('qwen3-coder-plus', {})
            },
            {
                'name': 'qwen3-max',
                'display_name': 'Qwen3 Max',
                'input_token_limit': 131072, 'output_token_limit': QWEN_OUTPUT_LIMIT,
                'default_settings': self.model_settings.get('qwen3-max', {})
            }
        ]

    def _build_messages(self, history: List[Dict], system_prompt: Optional[str]) -> List[Dict]:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        for message in history:
            role = "assistant" if message["role"] == "model" else message["role"]
            messages.append({"role": role, "content": message["text"]})
        return messages

    async def generate_streamed_reply(
            self,
            http_request,
            history: List[Dict],
            model_name: str,
            config: Dict,
            system_prompt: Optional[str] = None
    ) -> AsyncGenerator[str, None]:

        model_defaults = self.model_settings.get(model_name, {})
        messages = self._build_messages(history, system_prompt)

        payload = {
            "model": model_name,
            "input": {"messages": messages},
            "parameters": {
                "result_format": "message",
                "incremental_output": True,
                "temperature": config.get("temperature", model_defaults.get('temperature', 0.1)),
                "top_p": config.get("top_p", model_defaults.get('top_p', 0.95)),
                "max_tokens": config.get("max_tokens") or config.get("max_output_tokens") or model_defaults.get(
                    'max_tokens', 8192),
                "repetition_penalty": config.get("repetition_penalty", model_defaults.get('repetition_penalty', 1.05)),
            }
        }
        payload["parameters"] = {k: v for k, v in payload["parameters"].items() if v is not None}

        stream_headers = self.headers.copy()
        stream_headers["Content-Type"] = "application/json"
        stream_headers["Accept"] = "text/event-stream"
        stream_headers["X-DashScope-SSE"] = "enable"

        try:
            timeout = aiohttp.ClientTimeout(total=300)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                url = f"{self.base_url}/services/aigc/text-generation/generation"
                async with session.post(url, headers=stream_headers, json=payload) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        logger.error(f"Qwen API error {response.status}: {error_text}")
                        yield f"data: {json.dumps({'error': f'Qwen API Error ({response.status}): {error_text}'})}\n\n"
                        return

                    async for line in response.content:
                        if await http_request.is_disconnected(): break
                        line = line.decode('utf-8').strip()
                        if not line.startswith("data:"): continue
                        data_str = line[5:].strip()
                        try:
                            chunk = json.loads(data_str)
                            output = chunk.get("output")
                            if not output or "choices" not in output: continue
                            choice = output["choices"][0]
                            content = choice.get("message", {}).get("content")
                            finish_reason = choice.get("finish_reason")
                            if content: yield f"data: {json.dumps({'text': content})}\n\n"
                            if finish_reason and finish_reason != "null":
                                yield f"data: {json.dumps({'finish_reason': finish_reason, 'complete': True})}\n\n"
                                break
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            error_msg = f"Unexpected error in Qwen provider: {e}"
            logger.error(error_msg, exc_info=True)
            if not await http_request.is_disconnected():
                yield f"data: {json.dumps({'error': error_msg})}\n\n"

    async def count_tokens(self, history: List[Dict], model_name: str, system_prompt: Optional[str] = None) -> int:
        if not self.tokenizer: return 0
        messages = self._build_messages(history, system_prompt)
        if not messages: return 0
        num_tokens = sum(4 + len(self.tokenizer.encode(msg.get("content", ""))) for msg in messages)
        return num_tokens + 2

