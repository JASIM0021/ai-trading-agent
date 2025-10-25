"""OpenAI provider implementation."""

import logging
from typing import Dict, List, Any, Optional
from openai import OpenAI

from .base_provider import BaseAIProvider


class OpenAIProvider(BaseAIProvider):
    """OpenAI provider using the official OpenAI Python library."""

    def __init__(self, api_key: str, model: str, base_url: Optional[str] = None, **kwargs):
        """Initialize the OpenAI provider.

        Args:
            api_key: OpenAI API key
            model: Model name (e.g., 'gpt-4o', 'gpt-4', 'gpt-3.5-turbo')
            base_url: Optional base URL for API calls
            **kwargs: Additional configuration options
        """
        super().__init__(api_key, model, **kwargs)
        self.base_url = base_url or "https://api.openai.com/v1"

        # Initialize OpenAI client
        self.client = OpenAI(
            api_key=api_key,
            base_url=self.base_url
        )

    def make_chat_request(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        response_format: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Make a chat completion request to OpenAI.

        Args:
            messages: List of message objects with 'role' and 'content'
            tools: Optional list of tool definitions for function calling
            response_format: Optional structured output format specification
            **kwargs: Additional request parameters

        Returns:
            Dict containing the response from OpenAI

        Raises:
            Exception: If the request fails
        """
        try:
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

            logging.info(f"Making OpenAI request with model: {self.model}")

            response = self.client.chat.completions.create(**request_data)

            # Convert response to dict format compatible with existing code
            result = {
                "choices": [
                    {
                        "message": {
                            "role": response.choices[0].message.role,
                            "content": response.choices[0].message.content,
                        }
                    }
                ]
            }

            # Add tool calls if present
            if hasattr(response.choices[0].message, 'tool_calls') and response.choices[0].message.tool_calls:
                result["choices"][0]["message"]["tool_calls"] = [
                    {
                        "id": tc.id,
                        "type": tc.type,
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments
                        }
                    }
                    for tc in response.choices[0].message.tool_calls
                ]

            # Add parsed content if using structured output
            if hasattr(response.choices[0].message, 'parsed') and response.choices[0].message.parsed:
                result["choices"][0]["message"]["parsed"] = response.choices[0].message.parsed

            logging.info("OpenAI request completed successfully")
            return result

        except Exception as e:
            logging.error(f"OpenAI request failed: {str(e)}")
            raise

    def supports_tools(self) -> bool:
        """Check if this provider supports function calling/tools.

        Returns:
            True - OpenAI supports function calling
        """
        return True

    def supports_structured_output(self) -> bool:
        """Check if this provider supports structured JSON output.

        Returns:
            True - OpenAI supports structured output with response_format
        """
        return True