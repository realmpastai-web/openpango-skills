"""
Mining Pool with real LLM provider adapters.
Dispatches tasks to appropriate provider based on model selection.
"""
from typing import Dict, Any, Optional
from .adapters.openai_adapter import OpenAIAdapter
from .adapters.anthropic_adapter import AnthropicAdapter
from .adapters.google_adapter import GoogleAdapter
from .adapters.ollama_adapter import OllamaAdapter


class MiningPool:
    """
    Mining pool that executes LLM tasks using real provider APIs.
    Automatically routes to the correct adapter based on model prefix.
    """
    
    # Model prefix to provider mapping
    MODEL_PREFIXES = {
        "gpt": "openai",
        "claude": "anthropic",
        "gemini": "google",
        "llama": "ollama",
        "mistral": "ollama",
        "qwen": "ollama",
        "phi": "ollama",
        "codellama": "ollama",
    }
    
    def __init__(self):
        self.adapters: Dict[str, Any] = {}
        self.api_keys: Dict[str, str] = {}
    
    def register_api_key(self, provider: str, api_key: str):
        """Register API key for a provider."""
        self.api_keys[provider] = api_key
    
    def get_adapter(self, model: str):
        """Get or create adapter for a model."""
        provider = self._detect_provider(model)
        
        if provider not in self.adapters:
            self.adapters[provider] = self._create_adapter(provider)
        
        return self.adapters[provider]
    
    def _detect_provider(self, model: str) -> str:
        """Detect provider from model name."""
        model_lower = model.lower()
        
        for prefix, provider in self.MODEL_PREFIXES.items():
            if model_lower.startswith(prefix):
                return provider
        
        # Default to openai if unknown
        return "openai"
    
    def _create_adapter(self, provider: str):
        """Create adapter instance for provider."""
        api_key = self.api_keys.get(provider, "")
        
        if provider == "openai":
            return OpenAIAdapter(api_key)
        elif provider == "anthropic":
            return AnthropicAdapter(api_key)
        elif provider == "google":
            return GoogleAdapter(api_key)
        elif provider == "ollama":
            return OllamaAdapter(api_key)  # No API key needed for local
        else:
            raise ValueError(f"Unknown provider: {provider}")
    
    def execute(self, prompt: str, model: str, **kwargs) -> Dict[str, Any]:
        """
        Execute a mining task against the specified model.
        
        Args:
            prompt: The prompt text to send
            model: The model identifier
            **kwargs: Additional parameters for the provider
            
        Returns:
            Response dict with success, response, tokens_used, error, latency_ms
        """
        try:
            adapter = self.get_adapter(model)
            return adapter.execute(prompt, model, **kwargs)
        except Exception as e:
            return {
                "success": False,
                "response": "",
                "tokens_used": 0,
                "error": f"MiningPool error: {str(e)}",
                "latency_ms": 0
            }
    
    def execute_batch(self, prompts: list, model: str, **kwargs) -> list:
        """
        Execute multiple prompts in batch.
        
        Args:
            prompts: List of prompt strings
            model: Model identifier
            **kwargs: Additional parameters
            
        Returns:
            List of response dicts
        """
        return [self.execute(p, model, **kwargs) for p in prompts]
    
    def get_supported_models(self) -> Dict[str, list]:
        """Get list of supported models by provider."""
        return {
            "openai": OpenAIAdapter.SUPPORTED_MODELS,
            "anthropic": AnthropicAdapter.SUPPORTED_MODELS,
            "google": GoogleAdapter.SUPPORTED_MODELS,
            "ollama": ["llama3.2", "llama3.1", "mistral", "qwen2.5", "phi3", "codellama"]
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Check health of all configured adapters."""
        results = {}
        
        for provider in self.api_keys.keys():
            try:
                adapter = self.get_adapter(self._get_default_model(provider))
                results[provider] = {"status": "configured", "adapter": type(adapter).__name__}
            except Exception as e:
                results[provider] = {"status": "error", "error": str(e)}
        
        return results
    
    def _get_default_model(self, provider: str) -> str:
        """Get default model for provider."""
        defaults = {
            "openai": "gpt-4o",
            "anthropic": "claude-3-sonnet-20240229",
            "google": "gemini-1.5-pro",
            "ollama": "llama3.2"
        }
        return defaults.get(provider, "gpt-4o")


# Global mining pool instance
_pool = None

def get_mining_pool() -> MiningPool:
    """Get or create global mining pool instance."""
    global _pool
    if _pool is None:
        _pool = MiningPool()
    return _pool
