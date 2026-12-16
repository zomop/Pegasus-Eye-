"""Camera types and enumerations."""

from __future__ import annotations

from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List


class CameraSource(Enum):
    """Supported camera source types."""
    USB = auto()
    BUILTIN = auto()
    IP_CAMERA = auto()
    RTSP = auto()
    LOCAL_FILE = auto()


@dataclass
class CameraConfig:
    """Configuration for a camera source.

    Attributes:
        source: The camera source type.
        index: Device index for USB/built-in cameras.
        url: URL for IP cameras or RTSP streams.
        filepath: Path to local video file.
        width: Desired frame width.
        height: Desired frame height.
        fps: Desired frame rate.
    """
    source: CameraSource
    index: int = 0
    url: str = ""
    filepath: str = ""
    width: int = 640
    height: int = 480
    fps: int = 30


@dataclass
class CameraStatus:
    """Current status of a camera connection.

    Attributes:
        is_connected: Whether the camera is currently connected.
        is_streaming: Whether the video stream is active.
        current_frame: The most recent captured frame (numpy array).
        fps: Current measured FPS.
        error: Last error message if any.
        connection_time: Timestamp when connection was established.
    """
    is_connected: bool = False
    is_streaming: bool = False
    current_frame: any = None
    fps: float = 0.0
    error: Optional[str] = None
    connection_time: Optional[float] = None


@dataclass
class CameraInfo:
    """Information about a discovered camera.

    Attributes:
        id: Unique identifier for the camera.
        name: Human-readable name.
        source: The camera source type.
        index: Device index or URL.
        resolution: Current resolution (width, height).
        fps: Current FPS.
        status: Current connection status.
    """
    id: str
    name: str
    source: CameraSource
    index: int
    resolution: tuple = (640, 480)
    fps: float = 30.0
    status: str = "disconnected"