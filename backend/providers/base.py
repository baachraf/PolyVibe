from abc import ABC, abstractmethod
from typing import List, Dict, AsyncGenerator, Optional

class LLMProvider(ABC):
    @abstractmethod
    def list_models(self) -> List[Dict]:
        """Lists available models for the provider."""
        pass

    @abstractmethod
    async def generate_streamed_reply(self, http_request, history: List[Dict], model_name: str, config: Dict, system_prompt: Optional[str] = None) -> AsyncGenerator[str, None]:
        """Generates a streamed reply, accepting an optional system prompt."""
        pass

    @abstractmethod
    async def count_tokens(self, history: List[Dict], model_name: str, system_prompt: Optional[str] = None) -> int:
        """Counts the total tokens for a given prompt, including an optional system prompt."""
        pass