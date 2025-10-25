"""Gemini provider implementation."""

import json
import logging
from typing import Dict, List, Any, Optional

import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold, FunctionDeclaration, Tool

from .base_provider import BaseAIProvider


class GeminiProvider(BaseAIProvider):
    """Gemini provider using the Google Generative AI library."""

    def __init__(self, api_key: str, model: str, **kwargs):
        """Initialize the Gemini provider.

        Args:
            api_key: Gemini API key
            model: Model name (e.g., 'gemini-1.5-pro', 'gemini-1.5-flash')
            **kwargs: Additional configuration options
        """
        super().__init__(api_key, model, **kwargs)

        # Configure the API key
        genai.configure(api_key=api_key)

        # Initialize the model
        self.client = genai.GenerativeModel(model_name=model)

        # Safety settings (set to minimal blocking for trading use case)
        self.safety_settings = {
            HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
        }

    def make_chat_request(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        response_format: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Make a chat completion request to Gemini.

        Args:
            messages: List of message objects with 'role' and 'content'
            tools: Optional list of tool definitions for function calling
            response_format: Optional structured output format specification
            **kwargs: Additional request parameters

        Returns:
            Dict containing the response from Gemini

        Raises:
            Exception: If the request fails
        """
        try:
            # Convert messages to Gemini format
            conversation_history = []
            for msg in messages[:-1]:  # All but the last message
                if msg["role"] == "system":
                    # Prepend system message to the first user message
                    continue
                elif msg["role"] == "user":
                    conversation_history.append({"role": "user", "parts": [msg["content"]]})
                elif msg["role"] == "assistant":
                    conversation_history.append({"role": "model", "parts": [msg["content"]]})
                elif msg["role"] == "tool":
                    # Handle tool responses - convert to function response format
                    conversation_history.append({
                        "role": "function",
                        "parts": [{"function_response": {"name": msg.get("name", ""), "response": json.loads(msg["content"])}}]
                    })

            # Get the latest user message and prepend system message if exists
            latest_message = ""
            system_message = ""
            for msg in messages:
                if msg["role"] == "system":
                    system_message = msg["content"] + "\n\n"
                elif msg["role"] == "user":
                    latest_message = msg["content"]

            prompt = system_message + latest_message

            # Convert tools to Gemini format if provided
            gemini_tools = None
            if tools and self.supports_tools():
                function_declarations = []
                for tool in tools:
                    if tool.get("type") == "function":
                        func_def = tool["function"]
                        function_declarations.append(
                            FunctionDeclaration(
                                name=func_def["name"],
                                description=func_def["description"],
                                parameters=func_def["parameters"]
                            )
                        )
                if function_declarations:
                    gemini_tools = [Tool(function_declarations=function_declarations)]

            # Add structured output instructions if specified
            if response_format and self.supports_structured_output():
                if response_format.get("type") == "json_schema":
                    schema_info = response_format.get("json_schema", {})
                    prompt += f"\n\nIMPORTANT: Respond with valid JSON that matches this exact schema: {json.dumps(schema_info.get('schema', {}))}"

            logging.info(f"Making Gemini request with model: {self.model}")

            # Start conversation or continue existing one
            if conversation_history:
                chat = self.client.start_chat(history=conversation_history)
                response = chat.send_message(
                    prompt,
                    tools=gemini_tools,
                    safety_settings=self.safety_settings
                )
            else:
                response = self.client.generate_content(
                    prompt,
                    tools=gemini_tools,
                    safety_settings=self.safety_settings
                )

            # Convert response to OpenAI-compatible format
            result = {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": response.text if response.text else "",
                        }
                    }
                ]
            }

            # Handle function calls if present
            if hasattr(response, 'candidates') and response.candidates:
                candidate = response.candidates[0]
                if hasattr(candidate, 'content') and candidate.content.parts:
                    for part in candidate.content.parts:
                        if hasattr(part, 'function_call'):
                            # Convert Gemini function call to OpenAI format
                            if "tool_calls" not in result["choices"][0]["message"]:
                                result["choices"][0]["message"]["tool_calls"] = []

                            result["choices"][0]["message"]["tool_calls"].append({
                                "id": f"call_{len(result['choices'][0]['message'].get('tool_calls', []))}",
                                "type": "function",
                                "function": {
                                    "name": part.function_call.name,
                                    "arguments": json.dumps(dict(part.function_call.args))
                                }
                            })

            # Handle structured output
            if response_format and response.text:
                try:
                    # Try to parse as JSON if structured output was requested
                    parsed_json = json.loads(response.text)
                    result["choices"][0]["message"]["parsed"] = parsed_json
                except json.JSONDecodeError:
                    # If parsing fails, leave as text
                    pass

            logging.info("Gemini request completed successfully")
            return result

        except Exception as e:
            logging.error(f"Gemini request failed: {str(e)}")
            raise

    def supports_tools(self) -> bool:
        """Check if this provider supports function calling/tools.

        Returns:
            True - Gemini supports function calling
        """
        return True

    def supports_structured_output(self) -> bool:
        """Check if this provider supports structured JSON output.

        Returns:
            True - Gemini can be prompted for JSON output (though not as strict as OpenAI)
        """
        return True