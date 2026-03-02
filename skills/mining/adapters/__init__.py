"""
Base adapter interface for LLM provider integrations.
All mining adapters must implement this interface.
"""
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
import time
import random


class BaseAdapter(ABC):
    """Base class for all LLM provider adapters."""
    
    def __init__(self, api_key: str, timeout: int = 60, max_retries: int = 3):
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries
        self.base_delay = 1.0
    
    @abstractmethod
    def execute(self, prompt: str, model: str, **kwargs) -> Dict[str, Any]:
        """
        Execute a prompt against the LLM provider.
        
        Args:
            prompt: The prompt text to send
            model: The model identifier (e.g., 'gpt-4', 'claude-3-opus')
            **kwargs: Additional provider-specific parameters
            
        Returns:
            Dict containing:
                - success: bool
                - response: str (the generated text)
                - tokens_used: int
                - error: Optional[str]
                - latency_ms: float
        """
        pass
    
    def _retry_with_backoff(self, func, *args, **kwargs):
        """Execute function with exponential backoff retry logic."""
        for attempt in range(self.max_retries):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if attempt == self.max_retries - 1:
                    raise e
                delay = self.base_delay * (2 ** attempt) + random.uniform(0, 1)
                time.sleep(delay)
        return None
    
    def _handle_error(self, error: Exception) -> Dict[str, Any]:
        """Standardized error handling."""
        return {
            "success": False,
            "response": "",
            "tokens_used": 0,
            "error": str(error),
            "latency_ms": 0
        }
