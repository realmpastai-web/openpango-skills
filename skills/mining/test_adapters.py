"""Unit tests for mining adapters (mock mode)."""
import unittest
from unittest.mock import Mock, patch, MagicMock
import json
import time

# Import adapters
from skills.mining.adapters.openai_adapter import OpenAIAdapter
from skills.mining.adapters.anthropic_adapter import AnthropicAdapter
from skills.mining.adapters.google_adapter import GoogleAdapter
from skills.mining.adapters.ollama_adapter import OllamaAdapter
from skills.mining.mining_pool import MiningPool, get_mining_pool


class TestOpenAIAdapter(unittest.TestCase):
    """Test OpenAI adapter."""
    
    @patch('skills.mining.adapters.openai_adapter.OpenAI')
    def test_execute_success(self, mock_openai_class):
        """Test successful execution."""
        # Mock the client
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        
        # Mock response
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="Hello!"))]
        mock_response.usage = MagicMock(total_tokens=10)
        mock_response.model = "gpt-4o"
        mock_client.chat.completions.create.return_value = mock_response
        
        adapter = OpenAIAdapter("fake-api-key")
        result = adapter.execute("Say hello", "gpt-4o")
        
        self.assertTrue(result["success"])
        self.assertEqual(result["response"], "Hello!")
        self.assertEqual(result["tokens_used"], 10)
        self.assertIsNone(result["error"])
        self.assertIn("latency_ms", result)
    
    @patch('skills.mining.adapters.openai_adapter.OpenAI')
    def test_execute_error(self, mock_openai_class):
        """Test error handling."""
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        mock_client.chat.completions.create.side_effect = Exception("API Error")
        
        adapter = OpenAIAdapter("fake-api-key")
        result = adapter.execute("Say hello", "gpt-4o")
        
        self.assertFalse(result["success"])
        self.assertIn("API Error", result["error"])
    
    def test_validate_model(self):
        """Test model validation."""
        adapter = OpenAIAdapter.__new__(OpenAIAdapter)
        self.assertTrue(adapter.validate_model("gpt-4o"))
        self.assertTrue(adapter.validate_model("gpt-4"))
        self.assertFalse(adapter.validate_model("invalid-model"))


class TestAnthropicAdapter(unittest.TestCase):
    """Test Anthropic adapter."""
    
    @patch('skills.mining.adapters.anthropic_adapter.Anthropic')
    def test_execute_success(self, mock_anthropic_class):
        """Test successful execution."""
        mock_client = MagicMock()
        mock_anthropic_class.return_value = mock_client
        
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="Hello from Claude!")]
        mock_response.usage = MagicMock(input_tokens=5, output_tokens=5)
        mock_response.model = "claude-3-sonnet-20240229"
        mock_client.messages.create.return_value = mock_response
        
        adapter = AnthropicAdapter("fake-api-key")
        result = adapter.execute("Say hello", "claude-3-sonnet-20240229")
        
        self.assertTrue(result["success"])
        self.assertEqual(result["response"], "Hello from Claude!")
        self.assertEqual(result["tokens_used"], 10)


class TestOllamaAdapter(unittest.TestCase):
    """Test Ollama adapter."""
    
    @patch('skills.mining.adapters.ollama_adapter.requests.post')
    def test_execute_success(self, mock_post):
        """Test successful execution."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "response": "Hello from Llama!",
            "prompt_eval_count": 5,
            "eval_count": 10,
            "total_duration": 1000000000  # 1 second in nanoseconds
        }
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response
        
        adapter = OllamaAdapter()
        result = adapter.execute("Say hello", "llama3.2")
        
        self.assertTrue(result["success"])
        self.assertEqual(result["response"], "Hello from Llama!")
        self.assertEqual(result["tokens_used"], 15)
        self.assertIn("total_duration_ms", result)
    
    @patch('skills.mining.adapters.ollama_adapter.requests.post')
    def test_execute_connection_error(self, mock_post):
        """Test connection error handling."""
        import requests
        mock_post.side_effect = requests.exceptions.ConnectionError("Connection refused")
        
        adapter = OllamaAdapter()
        result = adapter.execute("Say hello", "llama3.2")
        
        self.assertFalse(result["success"])
        self.assertIn("Cannot connect to Ollama", result["error"])


class TestMiningPool(unittest.TestCase):
    """Test MiningPool dispatcher."""
    
    def test_detect_provider(self):
        """Test provider detection from model name."""
        pool = MiningPool()
        
        self.assertEqual(pool._detect_provider("gpt-4"), "openai")
        self.assertEqual(pool._detect_provider("claude-3-opus"), "anthropic")
        self.assertEqual(pool._detect_provider("gemini-pro"), "google")
        self.assertEqual(pool._detect_provider("llama3.2"), "ollama")
        self.assertEqual(pool._detect_provider("mistral-7b"), "ollama")
    
    def test_get_supported_models(self):
        """Test getting supported models list."""
        pool = MiningPool()
        models = pool.get_supported_models()
        
        self.assertIn("openai", models)
        self.assertIn("anthropic", models)
        self.assertIn("google", models)
        self.assertIn("ollama", models)
        
        self.assertIn("gpt-4o", models["openai"])
        self.assertIn("claude-3-opus-20240229", models["anthropic"])
    
    @patch.object(OpenAIAdapter, 'execute')
    def test_execute_routing(self, mock_execute):
        """Test that execution routes to correct adapter."""
        mock_execute.return_value = {
            "success": True,
            "response": "Test",
            "tokens_used": 10,
            "error": None,
            "latency_ms": 100
        }
        
        pool = MiningPool()
        pool.register_api_key("openai", "fake-key")
        result = pool.execute("Test prompt", "gpt-4o")
        
        self.assertTrue(result["success"])
        mock_execute.assert_called_once()


class TestIntegration(unittest.TestCase):
    """Integration tests for the full mining system."""
    
    def test_global_pool_instance(self):
        """Test global pool singleton."""
        pool1 = get_mining_pool()
        pool2 = get_mining_pool()
        self.assertIs(pool1, pool2)
    
    def test_health_check_empty(self):
        """Test health check with no adapters configured."""
        pool = MiningPool()
        health = pool.health_check()
        self.assertEqual(health, {})


if __name__ == "__main__":
    unittest.main()
