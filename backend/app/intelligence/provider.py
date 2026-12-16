"""AI provider abstraction module.

Provider-independent architecture for integrating multiple AI services.
Supports Google Gemini, Groq, and Hugging Face.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import json
import time
import requests

from ...core.config import get_settings


@dataclass
class AIResponse:
    """Normalized response from any AI provider.

    Attributes:
        success: Whether the request was successful.
        text: The generated text response.
        json_data: Parsed JSON data if applicable.
        usage: Token usage information.
        provider: Name of the provider.
        model: Model name used.
        latency_ms: Request latency in milliseconds.
        error: Error message if failed.
    """
    success: bool
    text: str = ""
    json_data: Optional[Dict] = None
    usage: Optional[Dict] = None
    provider: str = ""
    model: str = ""
    latency_ms: float = 0.0
    error: Optional[str] = None


@dataclass
class AIProviderConfig:
    """Configuration for an AI provider.

    Attributes:
        name: Provider name ('gemini', 'groq', 'huggingface').
        api_key: API key for authentication.
        model_name: Name of the model to use.
        enabled: Whether this provider is enabled.
        rate_limit_rpm: Rate limit in requests per minute.
        retry_count: Number of retries on failure.
        retry_delay: Delay between retries (seconds).
    """
    name: str
    api_key: str
    model_name: str
    enabled: bool = True
    rate_limit_rpm: int = 60
    retry_count: int = 3
    retry_delay: float = 1.0


class AIProvider(ABC):
    """Abstract base class for AI providers.

    Subclasses implement specific provider integrations
    while sharing a common interface.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name identifier."""
        pass

    @property
    @abstractmethod
    def config(self) -> AIProviderConfig:
        """Provider configuration."""
        pass

    @abstractmethod
    def analyze_scene(
        self, frame_data: bytes, prompt: str,
    ) -> AIResponse:
        """Analyze a scene using the AI provider.

        Args:
            frame_data: Image data in bytes (encoded frame).
            prompt: Text prompt describing what to analyze.

        Returns:
            AIResponse with the analysis result.
        """
        pass

    @abstractmethod
    def summarize_detections(
        self, detections: List[Any], prompt: str = ""
    ) -> AIResponse:
        """Summarize object detections.

        Args:
            detections: List of detection results.
            prompt: Optional additional prompt.

        Returns:
            AIResponse with the summary.
        """
        pass

    def _make_request(
        self, url: str, payload: Dict, config: AIProviderConfig
    ) -> AIResponse:
        """Make an API request with retry and rate-limit handling.

        Args:
            url: API endpoint URL.
            payload: Request payload.
            config: Provider configuration.

        Returns:
            AIResponse with the result.
        """
        start_time = time.time()
        headers = {}
        if config.api_key:
            headers["Authorization"] = f"Bearer {config.api_key}"

        if config.model_name:
            payload["model"] = config.model_name

        for attempt in range(config.retry_count + 1):
            try:
                # Check rate limiting (simple sleep approach)
                time.sleep(max(0, 60.0 / config.rate_limit_rpm))

                response = requests.post(
                    url,
                    json=payload,
                    headers=headers,
                    timeout=30,
                )

                latency_ms = (time.time() - start_time) * 1000

                if response.status_code == 200:
                    return self._handle_success(
                        response, latency_ms, config
                    )
                elif response.status_code in (429, 500, 502, 503, 504):
                    # Rate limit or server error - retry
                    if attempt < config.retry_count:
                        time.sleep(config.retry_delay * (attempt + 1))
                        continue
                    return AIResponse(
                        success=False,
                        error=f"HTTP {response.status_code}: {response.text}",
                        latency_ms=latency_ms,
                        provider=config.name,
                    )
                else:
                    return AIResponse(
                        success=False,
                        error=f"HTTP {response.status_code}: {response.text}",
                        latency_ms=latency_ms,
                        provider=config.name,
                    )

            except requests.exceptions.Timeout:
                if attempt < config.retry_count:
                    time.sleep(config.retry_delay * (attempt + 1))
                    continue
                return AIResponse(
                    success=False,
                    error="Request timeout",
                    latency_ms=(time.time() - start_time) * 1000,
                    provider=config.name,
                )
            except requests.exceptions.RequestException as e:
                if attempt < config.retry_count:
                    time.sleep(config.retry_delay * (attempt + 1))
                    continue
                return AIResponse(
                    success=False,
                    error=str(e),
                    latency_ms=(time.time() - start_time) * 1000,
                    provider=config.name,
                )

        # Exhausted retries
        return AIResponse(
            success=False,
            error="Max retries exceeded",
            latency_ms=(time.time() - start_time) * 1000,
            provider=config.name,
        )

    def _handle_success(
        self, response: Any, latency_ms: float, config: AIProviderConfig
    ) -> AIResponse:
        """Handle a successful API response.

        Args:
            response: Response object.
            latency_ms: Request latency.
            config: Provider configuration.

        Returns:
            Normalized AIResponse.
        """
        try:
            data = response.json()
        except Exception:
            return AIResponse(
                success=False,
                error="Failed to parse response JSON",
                latency_ms=latency_ms,
                provider=config.name,
            )

        # Normalize based on provider
        return self._normalize_response(data, latency_ms, config)

    @abstractmethod
    def _normalize_response(
        self, data: Dict, latency_ms: float, config: AIProviderConfig
    ) -> AIResponse:
        """Normalize provider-specific response to AIResponse.

        Args:
            data: Raw API response data.
            latency_ms: Request latency.
            config: Provider configuration.

        Returns:
            Normalized AIResponse.
        """
        pass


class GeminiProvider(AIProvider):
    """Google Gemini AI provider integration.

    Supports visual scene descriptions, object detection summaries,
    and natural-language queries about processed scenes.
    """

    def __init__(self, config: AIProviderConfig):
        """Initialize the Gemini provider.

        Args:
            config: Provider configuration with API key and model name.
        """
        self._config = config
        self._url = f"https://generativelanguage.googleapis.com/v1beta/models/{config.model_name}:generateContent?key={config.api_key}"

    @property
    def name(self) -> str:
        return "gemini"

    @property
    def config(self) -> AIProviderConfig:
        return self._config

    def analyze_scene(
        self, frame_data: bytes, prompt: str,
    ) -> AIResponse:
        """Analyze a scene using Google Gemini.

        Args:
            frame_data: Image data in bytes (JPEG encoded frame).
            prompt: Text prompt for analysis.

        Returns:
            AIResponse with the analysis result.
        """
        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {"text": prompt},
                        {"inline_data": {"mime_type": "image/jpeg", "data": frame_data.decode('latin-1')}}
                    ]
                }
            ]
        }

        response = self._make_request(self._url, payload, self._config)
        return response

    def summarize_detections(
        self, detections: List[Any], prompt: str = ""
    ) -> AIResponse:
        """Summarize object detections using Gemini.

        Args:
            detections: List of detection results.
            prompt: Optional additional prompt.

        Returns:
            AIResponse with the summary.
        """
        # Format detections into a text description
        det_text = ""
        for i, det in enumerate(detections):
            if hasattr(det, 'class_name') and hasattr(det, 'confidence'):
                det_text += f"{i}. {det.class_name} with {det.confidence:.2f} confidence, "
            elif hasattr(det, 'name'):
                det_text += f"{i}. {det.name}, "

        if not det_text and detections:
            det_text = str(detections)

        full_prompt = f"{prompt}\n\nDetected objects: {det_text}" if det_text else f"{prompt}\n\nDescribe this scene."

        return self.analyze_scene(b"", full_prompt)

    def _normalize_response(
        self, data: Dict, latency_ms: float, config: AIProviderConfig
    ) -> AIResponse:
        """Normalize Gemini API response.

        Args:
            data: Raw API response data.
            latency_ms: Request latency.
            config: Provider configuration.

        Returns:
            Normalized AIResponse.
        """
        try:
            # Gemini response structure
            candidates = data.get("candidates", [])
            if candidates:
                content = candidates[0].get("content", {})
                parts = content.get("parts", [])
                if parts:
                    text = parts[0].get("text", "")
                    return AIResponse(
                        success=True,
                        text=text,
                        latency_ms=latency_ms,
                        provider=config.name,
                        model=config.model_name,
                    )

            # Fallback
            return AIResponse(
                success=True,
                text=str(data),
                latency_ms=latency_ms,
                provider=config.name,
                model=config.model_name,
            )
        except Exception as e:
            return AIResponse(
                success=False,
                error=str(e),
                latency_ms=latency_ms,
                provider=config.name,
            )


class GroqProvider(AIProvider):
    """Groq AI provider integration.

    Fast inference for text and vision tasks.
    """

    def __init__(self, config: AIProviderConfig):
        """Initialize the Groq provider.

        Args:
            config: Provider configuration with API key and model name.
        """
        self._config = config
        self._url = "https://api.groq.com/openai/v1/chat/completions"

    @property
    def name(self) -> str:
        return "groq"

    @property
    def config(self) -> AIProviderConfig:
        return self._config

    def analyze_scene(
        self, frame_data: bytes, prompt: str,
    ) -> AIResponse:
        """Analyze a scene using Groq.

        Args:
            frame_data: Image data in bytes (JPEG encoded frame).
            prompt: Text prompt for analysis.

        Returns:
            AIResponse with the analysis result.
        """
        # Groq currently supports text; for vision we'd need
        # a multimodal model. This is a text-only implementation.
        payload = {
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "model": self._config.model_name,
            "temperature": 0.7,
        }

        headers = {
            "Authorization": f"Bearer {self._config.api_key}",
            "Content-Type": "application/json",
        }

        response = self._make_request_groq(self._url, payload, headers)
        return response

    def _make_request_groq(
        self, url: str, payload: Dict, headers: Dict
    ) -> AIResponse:
        """Make a request to Groq API.

        Args:
            url: API endpoint URL.
            payload: Request payload.
            headers: Request headers.

        Returns:
            AIResponse with the result.
        """
        start_time = time.time()

        for attempt in range(self._config.retry_count + 1):
            try:
                time.sleep(max(0, 60.0 / self._config.rate_limit_rpm))

                response = requests.post(
                    url,
                    json=payload,
                    headers=headers,
                    timeout=30,
                )

                latency_ms = (time.time() - start_time) * 1000

                if response.status_code == 200:
                    return self._handle_success_groq(response, latency_ms)
                elif response.status_code == 429:
                    if attempt < self._config.retry_count:
                        time.sleep(self._config.retry_delay * (attempt + 1))
                        continue
                    return AIResponse(
                        success=False,
                        error="Rate limit exceeded",
                        latency_ms=latency_ms,
                        provider=self._config.name,
                    )
                else:
                    return AIResponse(
                        success=False,
                        error=f"HTTP {response.status_code}: {response.text}",
                        latency_ms=latency_ms,
                        provider=self._config.name,
                    )

            except requests.exceptions.Timeout:
                if attempt < self._config.retry_count:
                    time.sleep(self._config.retry_delay * (attempt + 1))
                    continue
                return AIResponse(
                    success=False,
                    error="Request timeout",
                    latency_ms=(time.time() - start_time) * 1000,
                    provider=self._config.name,
                    except Exception as e:
                        if attempt < self._config.retry_count:
                            time.sleep(self._config.retry_delay * (attempt + 1))
                            continue
                        return AIResponse(
                            success=False,
                            error=str(e),
                            latency_ms=(time.time() - start_time) * 1000,
                            provider=self._config.name,
                        )

        return AIResponse(
            success=False,
            error="Max retries exceeded",
            latency_ms=(time.time() - start_time) * 1000,
            provider=self._config.name,
        )

    def _handle_success_groq(
        self, response: Any, latency_ms: float
    ) -> AIResponse:
        """Handle a successful Groq API response.

        Args:
            response: Response object.
            latency_ms: Request latency.

        Returns:
            Normalized AIResponse.
        """
        try:
            data = response.json()
            choices = data.get("choices", [])
            if choices:
                message = choices[0].get("message", {})
                text = message.get("content", "")
                return AIResponse(
                    success=True,
                    text=text,
                    latency_ms=latency_ms,
                    provider=self._config.name,
                    model=self._config.model_name,
                )
            return AIResponse(
                success=True,
                text=data.get("text", ""),
                latency_ms=latency_ms,
                provider=self._config.name,
                model=self._config.model_name,
            )
        except Exception as e:
            return AIResponse(
                success=False,
                error=str(e),
                latency_ms=latency_ms,
                provider=self._config.name,
            )

    def _normalize_response(
        self, data: Dict, latency_ms: float, config: AIProviderConfig
    ) -> AIResponse:
        """Normalize Groq response (alias for _handle_success_groq)."""
        return self._handle_success_groq(data, latency_ms)


class HuggingFaceProvider(AIProvider):
    """Hugging Face provider integration.

    Uses Hugging Face Inference API for text and image classification.
    """

    def __init__(self, config: AIProviderConfig):
        """Initialize the Hugging Face provider.

        Args:
            config: Provider configuration with API key and model name.
        """
        self._config = config
        self._url = f"https://api-inference.huggingface.co/{config.model_name}"

    @property
    def name(self) -> str:
        return "huggingface"

    @property
    def config(self) -> AIProviderConfig:
        return self._config

    def analyze_scene(
        self, frame_data: bytes, prompt: str,
    ) -> AIResponse:
        """Analyze a scene using Hugging Face.

        Args:
            frame_data: Image data in bytes (JPEG encoded frame).
            prompt: Text prompt for analysis.

        Returns:
            AIResponse with the analysis result.
        """
        headers = {
            "Authorization": f"Bearer {self._config.api_key}",
            "Content-Type": "image/jpeg",
        }

        for attempt in range(self._config.retry_count + 1):
            try:
                time.sleep(max(0, 60.0 / self._config.rate_limit_rpm))

                response = requests.post(
                    self._url,
                    headers=headers,
                    data=frame_data,
                    timeout=30,
                )

                latency_ms = (time.time() - start_time) * 1000

                if response.status_code == 200:
                    return self._handle_success_hf(response, latency_ms)
                elif response.status_code == 429:
                    if attempt < self._config.retry_count:
                        time.sleep(self._config.retry_delay * (attempt + 1))
                        continue
                    return AIResponse(
                        success=False,
                        error="Rate limit exceeded",
                        latency_ms=latency_ms,
                        provider=self._config.name,
                    )
                else:
                    return AIResponse(
                        success=False,
                        error=f"HTTP {response.status_code}: {response.text}",
                        latency_ms=latency_ms,
                        provider=self._config.name,
                    )

            except requests.exceptions.Timeout:
                if attempt < self._config.retry_count:
                    time.sleep(self._config.retry_delay * (attempt + 1))
                    continue
                return AIResponse(
                    success=False,
                    error="Request timeout",
                    latency_ms=(time.time() - start_time) * 1000,
                    provider=self._config.name,
                )
            except requests.exceptions.RequestException as e:
                if attempt < self._config.retry_count:
                    time.sleep(self._config.retry_delay * (attempt + 1))
                    continue
                return AIResponse(
                    success=False,
                    error=str(e),
                    latency_ms=(time.time() - start_time) * 1000,
                    provider=self._config.name,
                )

        return AIResponse(
            success=False,
            error="Max retries exceeded",
            latency_ms=(time.time() - start_time) * 1000,
            provider=self._config.name,
        )

    def _handle_success_hf(
        self, response: Any, latency_ms: float
    ) -> AIResponse:
        """Handle a successful Hugging Face API response.

        Args:
            response: Response object.
            latency_ms: Request latency.

        Returns:
            Normalized AIResponse.
        """
        try:
            data = response.json()
            # Handle various HF response formats
            if isinstance(data, list) and len(data) > 0:
                # Classification format
                return AIResponse(
                    success=True,
                    text=str(data),
                    latency_ms=latency_ms,
                    provider=self._config.name,
                    model=self._config.model_name,
                )
            return AIResponse(
                success=True,
                text=str(data),
                latency_ms=latency_ms,
                provider=self._config.name,
                model=self._config.model_name,
            )
        except Exception as e:
            return AIResponse(
                success=False,
                error=str(e),
                latency_ms=latency_ms,
                provider=self._config.name,
            )

    def _normalize_response(
        self, data: Dict, latency_ms: float, config: AIProviderConfig
    ) -> AIResponse:
        """Normalize Hugging Face response."""
        return self._handle_success_hf(data, latency_ms)


class AIManager:
    """Manages multiple AI providers with fallback behavior.

    Handles provider selection, rate limiting, retries,
    and automatic fallback when providers fail.
    """

    def __init__(self, config: Optional[Dict] = None):
        """Initialize the AI manager.

        Args:
            config: Dictionary of provider configurations.
                Keys: 'gemini', 'groq', 'huggingface'.
                Values: AIProviderConfig objects.
        """
        self._providers: Dict[str, AIProvider] = {}
        self._current_provider: Optional[str] = None
        self._failed_providers: Dict[str, float] = {}  # provider -> timestamp

        # Default configurations
        self._default_config = config or {}

        # Initialize providers
        self._init_providers()

    def _init_providers(self) -> None:
        """Initialize AI providers from configuration."""
        # Google Gemini
        if "gemini" in self._default_config:
            gemini_cfg = self._default_config["gemini"]
            if gemini_cfg.enabled and gemini_cfg.api_key:
                self._providers["gemini"] = GeminiProvider(gemini_cfg)

        # Groq
        if "groq" in self._default_config:
            groq_cfg = self._default_config["groq"]
            if groq_cfg.enabled and groq_cfg.api_key:
                self._providers["groq"] = GroqProvider(groq_cfg)

        # Hugging Face
        if "huggingface" in self._default_config:
            hf_cfg = self._default_config["huggingface"]
            if hf_cfg.enabled and hf_cfg.api_key:
                self._providers["huggingface"] = HuggingFaceProvider(hf_cfg)

    def set_config(self, config: Dict) -> None:
        """Update provider configuration.

        Args:
            config: Dictionary of provider configurations.
        """
        self._default_config = config
        self._init_providers()

    def get_available_providers(self) -> List[str]:
        """Return list of available (enabled and configured) providers."""
        return [
            name for name, provider in self._providers.items()
            if provider.config.enabled
        ]

    def can_operate_without_key(self) -> bool:
        """Check if the system can operate without any AI API keys.

        Returns:
            True if no providers are configured (local-only mode).
        """
        return len(self._providers) == 0

    def analyze_with_fallback(
        self, frame_data: bytes, prompt: str,
    ) -> AIResponse:
        """Analyze a scene using the best available provider.

        Tries providers in order, with fallback on failure.

        Args:
            frame_data: Image data in bytes.
            prompt: Text prompt for analysis.

        Returns:
            AIResponse with the best available result.
        """
        # Check if we can operate without AI
        if not self._providers:
            return AIResponse(
                success=False,
                text="",
                error="No AI providers configured. Use local computer vision only.",
                provider="none",
            )

        # Try each available provider
        available = self.get_available_providers()

        for provider_name in available:
            provider = self._providers[provider_name]

            try:
                response = provider.analyze_scene(frame_data, prompt)
                if response.success:
                    response.provider = provider_name
                    self._current_provider = provider_name
                    return response
            except Exception as e:
                # Mark provider as failed temporarily
                self._failed_providers[provider_name] = time.time()
                continue

        # All providers failed
        return AIResponse(
            success=False,
            text="",
            error="All AI providers failed. Using local computer vision only.",
            provider="none",
        )

    def summarize_detections_with_fallback(
        self, detections: List[Any], prompt: str = ""
    ) -> AIResponse:
        """Summarize detections using the best available provider.

        Args:
            detections: List of detection results.
            prompt: Optional additional prompt.

        Returns:
            AIResponse with the summary.
        """
        available = self.get_available_providers()

        for provider_name in available:
            provider = self._providers[provider_name]

            try:
                response = provider.summarize_detections(detections, prompt)
                if response.success:
                    response.provider = provider_name
                    self._current_provider = provider_name
                    return response
            except Exception:
                self._failed_providers[provider_name] = time.time()
                continue

        # Fallback: local summary without AI
        local_summary = self._local_detection_summary(detections)
        return AIResponse(
            success=True,
            text=local_summary,
            provider="local",
            error=None,
        )

    def _local_detection_summary(
        self, detections: List[Any]
    ) -> str:
        """Generate a local summary of detections without AI.

        Args:
            detections: List of detection results.

        Returns:
            Text summary of detected objects.
        """
        if not detections:
            return "No objects detected."

        summary_parts = []
        class_counts: Dict[str, int] = {}

        for det in detections:
            if hasattr(det, 'class_name'):
                cls = det.class_name
            elif hasattr(det, 'name'):
                cls = det.name
            else:
                cls = "unknown"

            class_counts[cls] = class_counts.get(cls, 0) + 1

        for cls, count in sorted(class_counts.items()):
            summary_parts.append(f"{count} {cls}{'s' if count > 1 else ''}")

        return f"Detected {', '.join(summary_parts)}."

    def get_provider_info(self) -> Dict[str, Dict]:
        """Return information about configured providers.

        Returns:
            Dictionary mapping provider name to its info dict.
        """
        info = {}
        for name, provider in self._providers.items():
            cfg = provider.config
            info[name] = {
                "name": cfg.name,
                "model": cfg.model_name,
                "enabled": cfg.enabled,
                "has_api_key": bool(cfg.api_key),
            }
        return info