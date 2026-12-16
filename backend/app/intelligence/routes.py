"""Intelligence API routes for Pegasus Eye backend."""

from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from typing import Dict, List, Any, Optional

from ...intelligence.provider import AIManager, AIResponse
from ...core.config import get_settings

settings = get_settings()

# Create router
router = APIRouter(tags=["intelligence"])

# Global AI manager instance
ai_manager: Optional[AIManager] = None


def get_ai_manager() -> AIManager:
    """Get or create AI manager instance."""
    global ai_manager
    if ai_manager is None:
        ai_manager = AIManager()
    return ai_manager


@router.post("/analyze", response_model=Dict[str, Any])
async def analyze_scene(
    frame_data: bytes,
    prompt: str = "Describe this scene.",
    provider: Optional[str] = None,
):
    """Analyze a scene using AI providers.

    Args:
        frame_data: JPEG-encoded frame bytes.
        prompt: Text prompt for analysis.
        provider: Optional specific provider name ('gemini', 'groq', 'huggingface'.

    Returns:
        AI analysis result.
    """
    global ai_manager

    manager = get_ai_manager()

    # If specific provider requested
    if provider:
        if provider not in manager.get_available_providers():
            return {
                "success": False,
                "error": f"Provider '{provider}' not available or configured.",
            }
        manager.set_config({provider: manager._default_config.get(provider)})

    # Analyze with fallback
    result: AIResponse = manager.analyze_with_fallback(frame_data, prompt)

    if result.success:
        return {
            "success": True,
            "provider": result.provider,
            "model": result.model,
            "latency_ms": result.latency_ms,
            "text": result.text,
            "json_data": result.json_data,
        }
    else:
        return {
            "success": False,
            "error": result.error,
            "provider": result.provider,
        }


@router.post("/summarize-detections", response_model=Dict[str, Any])
async def summarize_detections(
    detections: List[Dict[str, Any]],
    prompt: str = "",
    provider: Optional[str] = None,
):
    """Summarize object detections using AI providers.

    Args:
        detections: List of detection dictionaries.
        prompt: Optional additional prompt.
        provider: Optional specific provider name.

    Returns:
        AI summary result.
    """
    global ai_manager

    manager = get_ai_manager()

    # If specific provider requested
    if provider:
        if provider not in manager.get_available_providers():
            return {
                "success": False,
                "error": f"Provider '{provider}' not available or configured.",
            }
        manager.set_config({provider: manager._default_config.get(provider)})

    # Summarize with fallback
    result: AIResponse = manager.summarize_detections_with_fallback(
        detections, prompt
    )

    if result.success:
        return {
            "success": True,
            "provider": result.provider,
            "text": result.text,
        }
    else:
        return {
            "success": False,
            "error": result.error,
        }


@router.get("/providers", response_model=Dict[str, Any])
async def get_ai_providers():
    """Get information about configured AI providers.

    Returns:
        Dictionary of provider configurations and status.
    """
    global ai_manager

    manager = get_ai_manager()
    info = manager.get_provider_info()
    available = manager.get_available_providers()

    # Check if can operate without key
    can_operate = manager.can_operate_without_key()

    return {
        "providers": info,
        "available": available,
        "can_operate_without_ai_key": can_operate,
        "default_prompt": "Describe this scene and detected objects.",
    }


@router.post("/providers/config", response_model=Dict[str, Any])
async def set_provider_config(
    providers: Dict[str, Any],
):
    """Configure AI provider settings.

    Args:
        providers: Dictionary of provider configurations.
            Each entry should have 'enabled', 'api_key', 'model_name'.

    Returns:
        Confirmation of configuration updates.
    """
    global ai_manager

    manager = get_ai_manager()
    manager.set_config(providers)

    return {
        "message": "AI provider configuration updated",
        "available_providers": manager.get_available_providers(),
    }