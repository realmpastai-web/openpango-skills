"""Anthropic API adapter for Claude models."""
import time
from typing import Dict, Any
try:
    from anthropic import Anthropic, APIError, RateLimitError, APITimeoutError
except ImportError:
    Anthropic = None
    APIError = Exception
    RateLimitError = Exception
    APITimeoutError = Exception

from . import BaseAdapter


class AnthropicAdapter(BaseAdapter):
    """Adapter for Anthropic Claude models (Claude 3 Opus, Sonnet, Haiku)."""
    
    SUPPORTED_MODELS = [
        "claude-3-opus-20240229",
        "claude-3-sonnet-20240229", 
        "claude-3-haiku-20240307",
        "claude-3-5-sonnet-20240620"
    ]
    
    def __init__(self, api_key: str, timeout: int = 60, max_retries: int = 3):
        super().__init__(api_key, timeout, max_retries)
        if Anthropic is None:
            raise ImportError("anthropic package required. Install: pip install anthropic")
        self.client = Anthropic(api_key=api_key, timeout=timeout)
    
    def execute(self, prompt: str, model: str = "claude-3-sonnet-20240229", **kwargs) -> Dict[str, Any]:
        """
        Execute prompt against Anthropic API.
        
        Args:
            prompt: The prompt text
            model: Model identifier (default: claude-3-sonnet)
            **kwargs: Additional Anthropic parameters (max_tokens, temperature, etc.)
            
        Returns:
            Response dict with success, response, tokens_used, error, latency_ms
        """
        start_time = time.time()
        
        try:
            def _call_api():
                return self.client.messages.create(
                    model=model,
                    max_tokens=kwargs.get("max_tokens", 1024),
                    messages=[{"role": "user", "content": prompt}],
                    **{k: v for k, v in kwargs.items() if k != "max_tokens"}
                )
            
            response = self._retry_with_backoff(_call_api)
            latency_ms = (time.time() - start_time) * 1000
            
            content = ""
            if response.content and len(response.content) > 0:
                content = response.content[0].text
            
            return {
                "success": True,
                "response": content,
                "tokens_used": response.usage.input_tokens + response.usage.output_tokens if response.usage else 0,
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
