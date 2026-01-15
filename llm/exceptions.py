"""
Custom exceptions for Ollama LLM integration
Provides specific exception types for better error handling and debugging
"""


class OllamaException(Exception):
    """Base exception for all Ollama-related errors"""
    pass


class OllamaConnectionError(OllamaException):
    """Raised when unable to connect to Ollama server"""
    def __init__(self, host: str, message: str = None):
        if message is None:
            message = f"Failed to connect to Ollama at {host}. Make sure Ollama is running."
        super().__init__(message)
        self.host = host


class OllamaTimeoutError(OllamaException):
    """Raised when Ollama request times out"""
    def __init__(self, timeout_seconds: int, message: str = None):
        if message is None:
            message = f"Ollama request timed out after {timeout_seconds} seconds. Model may be processing slowly or server is unresponsive."
        super().__init__(message)
        self.timeout_seconds = timeout_seconds


class ModelNotFoundError(OllamaException):
    """Raised when requested model is not available in Ollama"""
    def __init__(self, model: str, available_models: list = None):
        if available_models:
            message = f"Model '{model}' not found. Available models: {', '.join(available_models)}"
        else:
            message = f"Model '{model}' not found. Run 'ollama pull {model}' to download it."
        super().__init__(message)
        self.model = model
        self.available_models = available_models


class InvalidResponseError(OllamaException):
    """Raised when Ollama returns unexpected response format"""
    def __init__(self, expected_key: str, response_data: dict = None):
        message = f"Invalid response from Ollama: expected '{expected_key}' key in response"
        if response_data:
            message += f". Got: {list(response_data.keys())}"
        super().__init__(message)
        self.expected_key = expected_key
        self.response_data = response_data


class OllamaServerError(OllamaException):
    """Raised when Ollama server returns HTTP error"""
    def __init__(self, status_code: int, message: str = None):
        if message is None:
            message = f"Ollama server error (HTTP {status_code})"
        super().__init__(message)
        self.status_code = status_code


class ModelContextError(OllamaException):
    """Raised when prompt exceeds model's context window"""
    def __init__(self, prompt_tokens: int, context_limit: int):
        message = f"Prompt ({prompt_tokens} tokens) exceeds model context window ({context_limit} tokens)"
        super().__init__(message)
        self.prompt_tokens = prompt_tokens
        self.context_limit = context_limit
