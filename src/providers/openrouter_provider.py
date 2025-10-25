"""OpenRouter provider implementation."""

import json
import logging
from typing import Dict, List, Any, Optional
import requests

from .base_provider import BaseAIProvider


class OpenRouterProvider(BaseAIProvider):
    """OpenRouter provider using HTTP requests (existing implementation)."""

    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str = "https://openrouter.ai/api/v1",
        referer: Optional[str] = None,
        app_title: Optional[str] = None,
        **kwargs
    ):
        """Initialize the OpenRouter provider.

        Args:
            api_key: OpenRouter API key
            model: Model name (e.g., 'x-ai/grok-4', 'anthropic/claude-3-sonnet')
            base_url: OpenRouter base URL
            referer: Optional referer header
            app_title: Optional app title header
            **kwargs: Additional configuration options
        """
        super().__init__(api_key, model, **kwargs)
        self.base_url = f"{base_url}/chat/completions"
        self.referer = referer
        self.app_title = app_title

    def make_chat_request(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        response_format: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Make a chat completion request to OpenRouter.

        Args:
            messages: List of message objects with 'role' and 'content'
            tools: Optional list of tool definitions for function calling
            response_format: Optional structured output format specification
            **kwargs: Additional request parameters

        Returns:
            Dict containing the response from OpenRouter

        Raises:
            Exception: If the request fails
        """
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
            if self.referer:
                headers["HTTP-Referer"] = self.referer
            if self.app_title:
                headers["X-Title"] = self.app_title

            request_data = {
                "model": self.model,
                "messages": messages,
                **kwargs
            }

            # Add tools if provided and supported
            if tools and self.supports_tools():
                request_data["tools"] = tools
                request_data["tool_choice"] = "auto"

            # Add response format if provided and supported
            if response_format and self.supports_structured_output():
                request_data["response_format"] = response_format

            logging.info(f"Making OpenRouter request with model: {self.model}")

            response = requests.post(
                self.base_url,
                headers=headers,
                json=request_data,
                timeout=60
            )

            logging.info(f"Received OpenRouter response (status: {response.status_code})")

            if response.status_code != 200:
                logging.error(f"OpenRouter error: {response.status_code} - {response.text}")
                response.raise_for_status()

            result = response.json()
            logging.info("OpenRouter request completed successfully")
            return result

        except requests.RequestException as e:
            logging.error(f"OpenRouter request failed: {str(e)}")
            raise
        except Exception as e:
            logging.error(f"OpenRouter request failed: {str(e)}")
            raise

    def supports_tools(self) -> bool:
        """Check if this provider supports function calling/tools.

        Returns:
            True - OpenRouter supports function calling for most models
        """
        return True

    def supports_structured_output(self) -> bool:
        """Check if this provider supports structured JSON output.

        Returns:
            True - OpenRouter supports structured output for compatible models
        """
        return True