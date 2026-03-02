"""Ollama local inference adapter."""
import time
import requests
from typing import Dict, Any

from . import BaseAdapter


class OllamaAdapter(BaseAdapter):
    """Adapter for local Ollama inference."""
    
    DEFAULT_HOST = "http://localhost:11434"
    
    def __init__(self, api_key: str = "", timeout: int = 120, max_retries: int = 3, host: str = None):
        """
        Initialize Ollama adapter.
        
        Args:
            api_key: Not used for Ollama (local inference)
            timeout: Request timeout in seconds
            max_retries: Number of retry attempts
            host: Ollama server URL (default: http://localhost:11434)
        """
        super().__init__(api_key or "ollama", timeout, max_retries)
        self.host = host or self.DEFAULT_HOST
        self.api_url = f"{self.host}/api/generate"
    
    def execute(self, prompt: str, model: str = "llama3.2", **kwargs) -> Dict[str, Any]:
        """
        Execute prompt against local Ollama instance.
        
        Args:
            prompt: The prompt text
            model: Model name (default: llama3.2)
            **kwargs: Additional Ollama parameters (temperature, num_predict, etc.)
            
        Returns:
            Response dict with success, response, tokens_used, error, latency_ms
        """
        start_time = time.time()
        
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": kwargs.get("temperature", 0.7),
                "num_predict": kwargs.get("max_tokens", 1024),
            }
        }
        
        try:
            def _call_api():
                response = requests.post(
                    self.api_url,
                    json=payload,
                    timeout=self.timeout
                )
                response.raise_for_status()
                return response.json()
            
            result = self._retry_with_backoff(_call_api)
            latency_ms = (time.time() - start_time) * 1000
            
            if not result:
                return self._handle_error_with_latency(start_time, "Empty response from Ollama")
            
            response_text = result.get("response", "")
            # Ollama provides eval_count as tokens generated
            tokens_used = result.get("prompt_eval_count", 0) + result.get("eval_count", 0)
            
            return {
                "success": True,
                "response": response_text,
                "tokens_used": tokens_used,
                "error": None,
                "latency_ms": latency_ms,
                "model": model,
                "total_duration_ms": result.get("total_duration", 0) / 1_000_000  # nanoseconds to ms
            }
            
        except requests.exceptions.ConnectionError as e:
            return self._handle_error_with_latency(
                start_time, 
                f"Cannot connect to Ollama at {self.host}. Is Ollama running? Error: {e}"
            )
        except requests.exceptions.Timeout as e:
            return self._handle_error_with_latency(start_time, f"Request timeout: {e}")
        except requests.exceptions.RequestException as e:
            return self._handle_error_with_latency(start_time, f"Request failed: {e}")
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
    
    def list_models(self) -> Dict[str, Any]:
        """List available models on the Ollama server."""
        try:
            response = requests.get(f"{self.host}/api/tags", timeout=self.timeout)
            response.raise_for_status()
            return {
                "success": True,
                "models": response.json().get("models", [])
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
