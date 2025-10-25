"""Abstract base class for AI providers."""

from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, Tuple


class BaseAIProvider(ABC):
    """Abstract base class for AI providers.

    All AI providers (OpenAI, Gemini, OpenRouter) must implement this interface
    to ensure consistent behavior across different providers.
    """

    def __init__(self, api_key: str, model: str, **kwargs):
        """Initialize the provider with API key and model.

        Args:
            api_key: The API key for the provider
            model: The model name to use
            **kwargs: Provider-specific configuration options
        """
        self.api_key = api_key
        self.model = model
        self.config = kwargs

    @abstractmethod
    def make_chat_request(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        response_format: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Make a chat completion request to the AI provider.

        Args:
            messages: List of message objects with 'role' and 'content'
            tools: Optional list of tool definitions for function calling
            response_format: Optional structured output format specification
            **kwargs: Additional request parameters

        Returns:
            Dict containing the response from the AI provider

        Raises:
            Exception: If the request fails
        """
        pass

    @abstractmethod
    def supports_tools(self) -> bool:
        """Check if this provider supports function calling/tools.

        Returns:
            True if the provider supports tools, False otherwise
        """
        pass

    @abstractmethod
    def supports_structured_output(self) -> bool:
        """Check if this provider supports structured JSON output.

        Returns:
            True if the provider supports structured output, False otherwise
        """
        pass

    def validate_config(self) -> Tuple[bool, str]:
        """Validate the provider configuration.

        Returns:
            Tuple of (is_valid, error_message)
        """
        if not self.api_key:
            return False, f"API key is required for {self.__class__.__name__}"
        if not self.model:
            return False, f"Model name is required for {self.__class__.__name__}"
        return True, ""

    def get_provider_name(self) -> str:
        """Get the name of this provider.

        Returns:
            String name of the provider
        """
        return self.__class__.__name__.replace("Provider", "").lower()