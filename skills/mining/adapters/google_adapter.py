"""Google Gemini API adapter."""
import time
from typing import Dict, Any
try:
    import google.generativeai as genai
except ImportError:
    genai = None

from . import BaseAdapter


class GoogleAdapter(BaseAdapter):
    """Adapter for Google Gemini models."""
    
    SUPPORTED_MODELS = [
        "gemini-1.5-pro",
        "gemini-1.5-flash",
        "gemini-1.0-pro",
        "gemini-pro"
    ]
    
    def __init__(self, api_key: str, timeout: int = 60, max_retries: int = 3):
        super().__init__(api_key, timeout, max_retries)
        if genai is None:
            raise ImportError("google-generativeai package required. Install: pip install google-generativeai")
        genai.configure(api_key=api_key)
        self.generation_config = {
            "temperature": 0.7,
            "top_p": 0.95,
            "top_k": 40,
            "max_output_tokens": 2048,
        }
    
    def execute(self, prompt: str, model: str = "gemini-1.5-pro", **kwargs) -> Dict[str, Any]:
        """
        Execute prompt against Google Gemini API.
        
        Args:
            prompt: The prompt text
            model: Model identifier (default: gemini-1.5-pro)
            **kwargs: Additional Gemini parameters
            
        Returns:
            Response dict with success, response, tokens_used, error, latency_ms
        """
        start_time = time.time()
        
        try:
            def _call_api():
                model_instance = genai.GenerativeModel(
                    model_name=model,
                    generation_config=self.generation_config
                )
                return model_instance.generate_content(prompt)
            
            response = self._retry_with_backoff(_call_api)
            latency_ms = (time.time() - start_time) * 1000
            
            # Estimate tokens (Gemini doesn't provide token counts directly in same way)
            estimated_tokens = len(prompt.split()) + len(response.text.split()) if hasattr(response, 'text') else 0
            
            return {
                "success": True,
                "response": response.text if hasattr(response, 'text') else "",
                "tokens_used": estimated_tokens,
                "error": None,
                "latency_ms": latency_ms,
                "model": model
            }
            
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
