# backend/services/provider_service.py
"""
Provider Service
Manages LLM provider instances and API key configuration
"""

import os
import json
import asyncio
from typing import Dict
import inspect
import logging
from pathlib import Path

from providers.gemini_provider import GeminiProvider
from providers.deepseek_provider import DeepSeekProvider
from providers.qwen_provider import QwenProvider
from providers.glm_provider import GLMProvider  # Import the new GLMProvider
from .user_storage_service import UserStorageService

logger = logging.getLogger(__name__)


class ProviderService:
    def __init__(self):
        self.providers: Dict[str, any] = {}
        self.api_keys_file = "api_keys.json"  # Keep for migration
        self.user_storage = UserStorageService()
        self._initialized = False
        self._init_lock = asyncio.Lock()
        # Don't initialize here - will initialize lazily

    async def _ensure_initialized(self):
        """Ensure providers are initialized (migration and loading)"""
        # Fast path: already initialized
        if self._initialized:
            return
        
        async with self._init_lock:
            # Check again inside lock
            if self._initialized:
                return
            
            try:
                await self._migrate_old_keys_if_needed()
                await self._initialize_providers()
            except Exception as e:
                logger.error(f"Failed to initialize providers: {e}")
                # Mark as initialized anyway to avoid repeated attempts
                # Providers dict may be empty, but that's okay
            self._initialized = True

    async def _migrate_old_keys_if_needed(self):
        """Migrate API keys from old backend/api_keys.json to .polyvibe storage"""
        old_path = Path(self.api_keys_file)
        if old_path.exists():
            try:
                with open(old_path, 'r') as f:
                    old_keys = json.load(f)
                if old_keys:
                    # Save to new storage
                    await self.user_storage.save_api_keys(old_keys)
                    logger.info(f"Migrated API keys from {old_path} to .polyvibe storage")
                    # Optionally rename old file to backup
                    backup_path = old_path.with_suffix('.json.backup')
                    old_path.rename(backup_path)
                    logger.info(f"Renamed old file to {backup_path}")
            except Exception as e:
                logger.warning(f"Failed to migrate API keys from {old_path}: {e}")

    async def _initialize_providers(self):
        """Initialize providers from API keys file"""
        api_keys = await self._load_api_keys()
        print("DEBUG: Loaded API keys:", api_keys)  # <-- ADD THIS LINE

        if api_keys.get("gemini"):
            self.providers["gemini"] = GeminiProvider(api_key=api_keys["gemini"])

        if api_keys.get("deepseek"):
            self.providers["deepseek"] = DeepSeekProvider(api_key=api_keys["deepseek"])

        if api_keys.get("qwen"):
            self.providers["qwen"] = QwenProvider(api_key=api_keys["qwen"])

        # Add GLM provider initialization
        if api_keys.get("glm"):
            print("DEBUG: Found GLM API key. Initializing GLMProvider.")  # <-- ADD THIS LINE
            self.providers["glm"] = GLMProvider(api_key=api_keys["glm"])
        else:
            print("DEBUG: GLM API key not found in api_keys.json.")  # <-- ADD THIS LINE
    async def _load_api_keys(self) -> Dict[str, str]:
        """Load API keys from user storage (.polyvibe)"""
        try:
            return await self.user_storage.get_api_keys()
        except Exception as e:
            logger.warning(f"Failed to load API keys from user storage: {e}")
            return {}

    async def save_api_keys(self, keys: Dict[str, str]):
        """Save API keys to user storage (.polyvibe)"""
        try:
            await self.user_storage.save_api_keys(keys)
        except Exception as e:
            logger.warning(f"Failed to save API keys to user storage: {e}")

    async def update_provider_key(self, provider: str, api_key: str):
        """Update API key for a provider and reinitialize"""
        await self._ensure_initialized()
        keys = await self._load_api_keys()
        keys[provider] = api_key
        await self.save_api_keys(keys)

        # Reinitialize the provider
        if provider == "gemini":
            self.providers["gemini"] = GeminiProvider(api_key=api_key)
        elif provider == "deepseek":
            self.providers["deepseek"] = DeepSeekProvider(api_key=api_key)
        elif provider == "qwen":
            self.providers["qwen"] = QwenProvider(api_key=api_key)
        # Add GLM provider update logic
        elif provider == "glm":
            self.providers["glm"] = GLMProvider(api_key=api_key)

    async def get_provider(self, provider_name: str):
        """Get provider instance by name"""
        await self._ensure_initialized()
        return self.providers.get(provider_name)

    async def get_available_providers(self):
        """Get list of available provider names"""
        await self._ensure_initialized()
        return list(self.providers.keys())

    async def get_api_key_status(self):
        """Get status of which providers have API keys configured"""
        await self._ensure_initialized()
        keys = await self._load_api_keys()
        return {
            "configured_providers": [p for p, k in keys.items() if k]
        }

    async def list_models_for_provider(self, provider_name: str):
        """Safely list models for a provider, handling async/sync methods"""
        provider = await self.get_provider(provider_name)
        if not provider:
            return []

        try:
            list_models_func = provider.list_models

            # Handle different return types
            result = list_models_func()

            # If it's an async generator, collect all items
            if inspect.isasyncgen(result):
                models = []
                async for model in result:
                    models.append(model)
                return models
            # If it's a coroutine, await it
            elif inspect.iscoroutine(result):
                return await result
            # If it's a regular sync function, just return the result
            else:
                return result

        except Exception as e:
            logger.error(f"Error listing models for {provider_name}: {e}")
            return []


# Global instance
provider_service = ProviderService()