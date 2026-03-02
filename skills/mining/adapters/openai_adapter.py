"""OpenAI API adapter for GPT models."""
import time
from typing import Dict, Any, Optional
try:
    from openai import OpenAI, APIError, RateLimitError, APITimeoutError
except ImportError:
    OpenAI = None
    APIError = Exception
    RateLimitError = Exception
    APITimeoutError = Exception

from . import BaseAdapter


class OpenAIAdapter(BaseAdapter):
    """Adapter for OpenAI GPT models (GPT-4, GPT-4o, GPT-3.5-turbo)."""
    
    SUPPORTED_MODELS = [
        "gpt-4",
        "gpt-4o", 
        "gpt-4o-mini",
        "gpt-4-turbo",
        "gpt-3.5-turbo"
    ]
    
    def __init__(self, api_key: str, timeout: int = 60, max_retries: int = 3):
        super().__init__(api_key, timeout, max_retries)
        if OpenAI is None:
            raise ImportError("openai package required. Install: pip install openai")
        self.client = OpenAI(api_key=api_key, timeout=timeout)
    
    def execute(self, prompt: str, model: str = "gpt-4o", **kwargs) -> Dict[str, Any]:
        """
        Execute prompt against OpenAI API.
        
        Args:
            prompt: The prompt text
            model: Model identifier (default: gpt-4o)
            **kwargs: Additional OpenAI parameters (temperature, max_tokens, etc.)
            
        Returns:
            Response dict with success, response, tokens_used, error, latency_ms
        """
        start_time = time.time()
        
        try:
            def _call_api():
                return self.client.chat.completions.create(
                    model=model,
                    messages=[{"role": "user", "content": prompt}],
                    timeout=self.timeout,
                    **kwargs
                )
            
            response = self._retry_with_backoff(_call_api)
            latency_ms = (time.time() - start_time) * 1000
            
            return {
                "success": True,
                "response": response.choices[0].message.content,
                "tokens_used": response.usage.total_tokens if response.usage else 0,
                "error": None,
                "latency_ms": latency_ms,
                "model": response.model
            }
            
        except RateLimitError as e:
            return self._handle_error_with_latency(start_time, f"Rate limit exceeded: {e}")
        except APITimeoutError as e:
            return self._handle_error_with_latency(start_time, f"Request timeout: {e}")
        except APIError as e:
            return self._handle_error_with_latency(start_time, f"API error: {e}")
        except Exception as e:
            return self._handle_error_with_latency(start_time, str(e))
    
    def _handle_error_with_latency(self, start_time: float, error_msg: str) -> Dict[str, Any]:
        """Handle error with latency calculation."""
        latency_ms = (time.time() - start_time) * 1000
        return {
            "success": False,
            "response": "",
            "tokens_used": 0,
            "error": error_msg,
            "latency_ms": latency_ms
        }
    
    def validate_model(self, model: str) -> bool:
        """Check if model is supported."""
        return model in self.SUPPORTED_MODELS
