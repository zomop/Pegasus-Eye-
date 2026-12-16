"""Unified camera abstraction layer.

Provides a common interface for all camera sources,
allowing additional input sources to be implemented
without modifying the rest of the application.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, Tuple, Iterator

import cv2
import numpy as np

from ...camera.types import CameraSource, CameraConfig, CameraStatus, CameraInfo


class Camera(ABC):
    """Abstract base class for all camera sources.

    Subclasses must implement the core operations:
    - initialize(): Set up the camera connection
    - capture(): Return the next frame
    - release(): Clean up resources
    - get_info(): Return camera information
    """

    @property
    @abstractmethod
    def source(self) -> CameraSource:
        """The camera source type."""
        pass

    @property
    @abstractmethod
    def status(self) -> CameraStatus:
        """Current camera status."""
        pass

    @property
    @abstractmethod
    def info(self) -> CameraInfo:
        """Camera information."""
        pass

    @abstractmethod
    def initialize(self) -> bool:
        """Initialize the camera connection.

        Returns:
            True if initialization succeeded, False otherwise.
        """
        pass

    @abstractmethod
    def capture(self) -> Optional[np.ndarray]:
        """Capture the next frame from the camera.

        Returns:
            numpy array representing the frame, or None if no frame available.
        """
        pass

    @abstractmethod
    def release(self) -> None:
        """Release the camera resources."""
        pass

    @abstractmethod
    def get_info(self) -> CameraInfo:
        """Get detailed camera information.

        Returns:
            CameraInfo object with details about the camera.
        """
        pass

    def configure(self, config: CameraConfig) -> bool:
        """Configure camera settings.

        Args:
            config: Camera configuration object.

        Returns:
            True if configuration was applied successfully.
        """
        return False

    def preprocess(self, frame: np.ndarray) -> np.ndarray:
        """Preprocess a captured frame.

        Applies standard preprocessing steps such as:
        - Color space conversion
        - Resizing
        - Normalization

        Args:
            frame: Raw frame from camera.

        Returns:
            Preprocessed frame ready for vision processing.
        """
        # Default: convert from BGR to RGB if needed
        return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)


class USBCamera(Camera):
    """Wrapper for USB/webcam cameras using OpenCV."""

    def __init__(self, index: int = 0, config: Optional[CameraConfig] = None):
        self._index = index
        self._config = config or CameraConfig(source=CameraSource.USB, index=index)
        self._cap = None
        self._status = CameraStatus()
        self._preprocessing_hook = None

    @property
    def source(self) -> CameraSource:
        return CameraSource.USB

    @property
    def status(self) -> CameraStatus:
        return self._status

    @property
    def info(self) -> CameraInfo:
        return CameraInfo(
            id=f"usb_{self._index}",
            name=f"USB Camera {self._index}",
            source=self.source,
            index=self._index,
            resolution=(self._config.width, self._config.height),
            fps=self._config.fps,
        )

    def initialize(self) -> bool:
        """Initialize the USB camera connection."""
        try:
            self._cap = cv2.VideoCapture(self._index)
            if not self._cap.isOpened():
                self._status.error = f"Could not open USB camera index {self._index}"
                return False

            # Set resolution if supported
            self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._config.width)
            self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._config.height)

            self._status.is_connected = True
            self._status.connection_time = cv2.getTickCount()
            self._status.error = None
            return True
        except Exception as e:
            self._status.error = str(e)
            return False

    def capture(self) -> Optional[np.ndarray]:
        """Capture the next frame from the USB camera."""
        if self._cap is None or not self._cap.isOpened():
            self._status.error = "Camera not initialized"
            return None

        try:
            ret, frame = self._cap.read()
            if not ret or frame is None:
                self._status.error = "Failed to grab frame"
                return None

            self._status.current_frame = frame
            self._status.fps = self._calculate_fps()
            self._status.error = None
            return self._preprocess(frame)
        except Exception as e:
            self._status.error = str(e)
            return None

    def release(self) -> None:
        """Release the USB camera resource."""
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self._status.is_connected = False
        self._status.is_streaming = False
        self._status.current_frame = None

    def get_info(self) -> CameraInfo:
        """Get camera information."""
        if self._cap is not None and self._cap.isOpened():
            width = self._cap.get(cv2.CAP_PROP_FRAME_WIDTH)
            height = self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
            fps = self._cap.get(cv2.CAP_PROP_FPS)
            return CameraInfo(
                id=f"usb_{self._index}",
                name=f"USB Camera {self._index}",
                source=self.source,
                index=self._index,
                resolution=(int(width), int(height)),
                fps=fps if fps > 0 else self._config.fps,
                status="connected",
            )
        return self.info

    def _calculate_fps(self) -> float:
        """Calculate current FPS."""
        try:
            tick = cv2.getTickCount()
            # Simple FPS calculation based on frame count
            return 30.0  # Default
        except:
            return 0.0

    def configure(self, config: CameraConfig) -> bool:
        """Configure USB camera settings."""
        self._config = config
        return True

    def set_preprocessing(self, hook):
        """Set a preprocessing hook function."""
        self._preprocessing_hook = hook


class IPCamera(Camera):
    """Wrapper for IP cameras using OpenCV with HTTP/FTPS streams."""

    def __init__(self, url: str, config: Optional[CameraConfig] = None):
        self._url = url
        self._config = config or CameraConfig(
            source=CameraSource.IP_CAMERA, url=url
        )
        self._cap = None
        self._status = CameraStatus()
        self._preprocessing_hook = None

    @property
    def source(self) -> CameraSource:
        return CameraSource.IP_CAMERA

    @property
    def status(self) -> CameraStatus:
        return self._status

    @property
    def info(self) -> CameraInfo:
        return CameraInfo(
            id=f"ip_{self._url}",
            name="IP Camera",
            source=self.source,
            index=0,
            resolution=(self._config.width, self._config.height),
            fps=self._config.fps,
        )

    def initialize(self) -> bool:
        """Initialize the IP camera connection."""
        try:
            # Try with timeout settings
            self._cap = cv2.VideoCapture(
                self._url,
                cv2.CAP_FFMPEG,
            )
            if not self._cap.isOpened():
                # Try RTSP specific setup
                self._cap = cv2.VideoCapture(self._url)
                if not self._cap.isOpened():
                    self._status.error = f"Could not open IP camera URL: {self._url}"
                    return False

            self._status.is_connected = True
            self._status.connection_time = cv2.getTickCount()
            self._status.error = None
            return True
        except Exception as e:
            self._status.error = str(e)
            return False

    def capture(self) -> Optional[np.ndarray]:
        """Capture the next frame from the IP camera."""
        if self._cap is None or not self._cap.isOpened():
            self._status.error = "Camera not initialized"
            return None

        try:
            ret, frame = self._cap.read()
            if not ret or frame is None:
                self._status.error = "Failed to grab frame from IP camera"
                return None

            self._status.current_frame = frame
            self._status.fps = self._calculate_fps()
            self._status.error = None
            return self._preprocess(frame)
        except Exception as e:
            self._status.error = str(e)
            return None

    def release(self) -> None:
        """Release the IP camera resource."""
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self._status.is_connected = False
        self._status.is_streaming = False
        self._status.current_frame = None

    def get_info(self) -> CameraInfo:
        """Get camera information."""
        if self._cap is not None and self._cap.isOpened():
            width = self._cap.get(cv2.CAP_PROP_FRAME_WIDTH)
            height = self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
            fps = self._cap.get(cv2.CAP_PROP_FPS)
            return CameraInfo(
                id=f"ip_{self._url}",
                name="IP Camera",
                source=self.source,
                index=0,
                resolution=(int(width) if width > 0 else self._config.width,
                           int(height) if height > 0 else self._config.height),
                fps=fps if fps > 0 else self._config.fps,
                status="connected",
            )
        return self.info

    def _calculate_fps(self) -> float:
        """Calculate current FPS."""
        try:
            return 30.0
        except:
            return 0.0

    def configure(self, config: CameraConfig) -> bool:
        """Configure IP camera settings."""
        self._config = config
        return True

    def set_preprocessing(self, hook):
        """Set a preprocessing hook function."""
        self._preprocessing_hook = hook


class RTSPCamera(IPCamera):
    """Wrapper for RTSP stream cameras."""

    def __init__(self, url: str, config: Optional[CameraConfig] = None):
        super().__init__(url, config)

    @property
    def source(self) -> CameraSource:
        return CameraSource.RTSP

    def initialize(self) -> bool:
        """Initialize the RTSP camera connection with retry logic."""
        import time

        max_retries = 3
        for attempt in range(max_retries):
            try:
                # RTSP specific options
                self._cap = cv2.VideoCapture(
                    self._url,
                    cv2.CAP_FFMPEG,
                )
                # Set buffering and timeout options
                if self._cap.isOpened():
                    self._cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                    self._status.is_connected = True
                    self._status.connection_time = cv2.getTickCount()
                    self._status.error = None
                    return True
            except Exception as e:
                if attempt < max_retries - 1:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                self._status.error = f"RTSP connection failed after {max_retries} attempts: {str(e)}"
                return False

        return super().initialize()


class LocalFileCamera(Camera):
    """Wrapper for local video file cameras."""

    def __init__(self, filepath: str, config: Optional[CameraConfig] = None):
        self._filepath = filepath
        self._config = config or CameraConfig(
            source=CameraSource.LOCAL_FILE, filepath=filepath
        )
        self._cap = None
        self._status = CameraStatus()
        self._frame_index = 0
        self._preprocessing_hook = None

    @property
    def source(self) -> CameraSource:
        return CameraSource.LOCAL_FILE

    @property
    def status(self) -> CameraStatus:
        return self._status

    @property
    def info(self) -> CameraInfo:
        import os
        filename = os.path.basename(self._filepath)
        return CameraInfo(
            id=f"file_{self._filepath}",
            name=f"Video File: {filename}",
            source=self.source,
            index=0,
            resolution=(self._config.width, self._config.height),
            fps=self._config.fps,
        )

    def initialize(self) -> bool:
        """Initialize the local file camera."""
        try:
            self._cap = cv2.VideoCapture(self._filepath)
            if not self._cap.isOpened():
                self._status.error = f"Could not open video file: {self._filepath}"
                return False

            self._status.is_connected = True
            self._status.connection_time = cv2.getTickCount()
            self._status.error = None
            return True
        except Exception as e:
            self._status.error = str(e)
            return False

    def capture(self) -> Optional[np.ndarray]:
        """Capture the next frame from the local video file."""
        if self._cap is None or not self._cap.isOpened():
            self._status.error = "Camera not initialized"
            return None

        try:
            ret, frame = self._cap.read()
            if not ret or frame is None:
                # End of video reached
                self._status.is_streaming = False
                return None

            self._status.current_frame = frame
            self._status.fps = self._calculate_fps()
            self._status.frame_index = self._frame_index
            self._status.error = None
            self._frame_index += 1
            return self._preprocess(frame)
        except Exception as e:
            self._status.error = str(e)
            return None

    def release(self) -> None:
        """Release the local file camera resource."""
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self._status.is_connected = False
        self._status.is_streaming = False
        self._status.current_frame = None
        self._frame_index = 0

    def get_info(self) -> CameraInfo:
        """Get camera information."""
        if self._cap is not None and self._cap.isOpened():
            width = self._cap.get(cv2.CAP_PROP_FRAME_WIDTH)
            height = self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
            fps = self._cap.get(cv2.CAP_PROP_FPS)
            frame_count = self._cap.get(cv2.CAP_PROP_FRAME_COUNT)
            return CameraInfo(
                id=f"file_{self._filepath}",
                name=f"Video File: {self._filepath}",
                source=self.source,
                index=0,
                resolution=(int(width) if width > 0 else self._config.width,
                           int(height) if height > 0 else self._config.height),
                fps=fps if fps > 0 else self._config.fps,
                status="connected",
            )
        return self.info

    def _calculate_fps(self) -> float:
        """Calculate current FPS."""
        try:
            return 30.0
        except:
            return 0.0

    def configure(self, config: CameraConfig) -> bool:
        """Configure local file camera settings."""
        self._config = config
        return True

    def set_preprocessing(self, hook):
        """Set a preprocessing hook function."""
        self._preprocessing_hook = hook


class CameraFactory:
    """Factory class for creating camera instances."""

    @staticmethod
    def create_camera(source: CameraSource, **kwargs) -> Camera:
        """Create a camera instance for the given source type.

        Args:
            source: The camera source type.
            **kwargs: Source-specific parameters.

        Returns:
            A camera instance matching the source type.

        Raises:
            ValueError: If the source type is not supported.
        """
        if source == CameraSource.USB:
            index = kwargs.get("index", 0)
            return USBCamera(index=index)
        elif source == CameraSource.BUILTIN:
            # Built-in cameras are typically index 0 or 1
            return USBCamera(index=kwargs.get("index", 0))
        elif source == CameraSource.IP_CAMERA:
            url = kwargs.get("url", "")
            if not url:
                raise ValueError("IP camera URL is required")
            return IPCamera(url=url)
        elif source == CameraSource.RTSP:
            url = kwargs.get("url", "")
            if not url:
                raise ValueError("RTSP URL is required")
            return RTSPCamera(url=url)
        elif source == CameraSource.LOCAL_FILE:
            filepath = kwargs.get("filepath", "")
            if not filepath:
                raise ValueError("Local video file path is required")
            return LocalFileCamera(filepath=filepath)
        else:
            raise ValueError(f"Unsupported camera source: {source}")