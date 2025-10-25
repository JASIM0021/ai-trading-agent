"""Provider factory for creating AI providers."""

import logging
from typing import Dict, Any

from .base_provider import BaseAIProvider
from .openai_provider import OpenAIProvider
from .gemini_provider import GeminiProvider
from .openrouter_provider import OpenRouterProvider


class ProviderFactory:
    """Factory class for creating AI providers based on configuration."""

    @staticmethod
    def create_provider(config: Dict[str, Any]) -> BaseAIProvider:
        """Create an AI provider based on configuration.

        Args:
            config: Configuration dictionary containing provider settings

        Returns:
            BaseAIProvider: An instance of the appropriate provider

        Raises:
            ValueError: If the provider is not supported or configuration is invalid
        """
        provider_name = config.get("ai_provider", "openrouter").lower()
        model = config.get("llm_model")

        if not model:
            raise ValueError("llm_model must be specified in configuration")

        if provider_name == "openai":
            api_key = config.get("openai_api_key")
            if not api_key:
                raise ValueError("openai_api_key must be provided when using OpenAI provider")

            return OpenAIProvider(
                api_key=api_key,
                model=model,
                base_url=config.get("openai_base_url")
            )

        elif provider_name == "gemini":
            api_key = config.get("gemini_api_key")
            if not api_key:
                raise ValueError("gemini_api_key must be provided when using Gemini provider")

            return GeminiProvider(
                api_key=api_key,
                model=model
            )

        elif provider_name == "openrouter":
            api_key = config.get("openrouter_api_key")
            if not api_key:
                raise ValueError("openrouter_api_key must be provided when using OpenRouter provider")

            return OpenRouterProvider(
                api_key=api_key,
                model=model,
                base_url=config.get("openrouter_base_url", "https://openrouter.ai/api/v1"),
                referer=config.get("openrouter_referer"),
                app_title=config.get("openrouter_app_title")
            )

        else:
            raise ValueError(f"Unsupported provider: {provider_name}. Supported providers: openai, gemini, openrouter")

    @staticmethod
    def validate_provider_config(config: Dict[str, Any]) -> tuple[bool, str]:
        """Validate provider configuration.

        Args:
            config: Configuration dictionary to validate

        Returns:
            tuple: (is_valid, error_message)
        """
        try:
            provider = ProviderFactory.create_provider(config)
            return provider.validate_config()
        except Exception as e:
            return False, str(e)