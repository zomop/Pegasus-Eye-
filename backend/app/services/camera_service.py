"""Camera service module.

Provides higher-level camera operations
beyond the simple API routes.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Any

from ...camera.types import CameraSource, CameraConfig, CameraStatus, CameraInfo
from ...camera.camera_base import CameraFactory


class CameraService:
    """Service for managing camera operations.

    Provides multi-camera management, discovery,
    and lifecycle operations.
    """

    def __init__(self):
        """Initialize the camera service."""
        self._cameras: Dict[str, Any] = {}
        self._factory = CameraFactory()

    def discover_sources(self) -> Dict[str, List[Dict]]:
        """Discover available camera sources.

        Returns:
            Dictionary of available camera sources by type.
        """
        import cv2

        sources = {
            "usb": [],
            "built_in": [],
            "ip": [],
            "rtsp": [],
            "file": [],
        }

        # Discover USB/built-in cameras
        for i in range(10):
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                fps = cap.get(cv2.CAP_PROP_FPS)
                name = f"USB Camera {i}" if i > 0 else "Built-in Camera"

                sources["usb"].append({
                    "id": f"usb_{i}",
                    "name": name,
                    "source": "usb",
                    "index": i,
                    "resolution": (width, height),
                    "fps": fps,
                    "status": "available",
                })
            cap.release()

        return sources

    def start(self, source: CameraSource, **kwargs) -> Dict[str, Any]:
        """Start a camera with the given source type.

        Args:
            source: Camera source type.
            **kwargs: Source-specific parameters.

        Returns:
            Camera information and status.
        """
        try:
            camera = self._factory.create_camera(source, **kwargs)
            success = camera.initialize()

            if not success:
                return {
                    "success": False,
                    "error": camera.status.error,
                }

            camera_id = f"{source.value}_{kwargs.get('index', 0)}"
            self._cameras[camera_id] = camera

            return {
                "success": True,
                "camera_id": camera_id,
                "info": camera.info,
                "status": camera.status,
            }
        except ValueError as e:
            return {
                "success": False,
                "error": str(e),
            }

    def stop(self, camera_id: str) -> Dict[str, Any]:
        """Stop a camera by ID.

        Args:
            camera_id: Unique camera identifier.

        Returns:
            Confirmation of camera stop.
        """
        if camera_id in self._cameras:
            self._cameras[camera_id].release()
            del self._cameras[camera_id]
            return {
                "success": True,
                "message": f"Camera {camera_id} stopped",
            }

        return {
            "success": False,
            "error": f"Camera {camera_id} not found",
        }

    def get_status(self, camera_id: str) -> Dict[str, Any]:
        """Get camera status by ID.

        Args:
            camera_id: Unique camera identifier.

        Returns:
            Current camera status.
        """
        if camera_id in self._cameras:
            camera = self._cameras[camera_id]
            return {
                "camera_id": camera_id,
                "status": camera.status,
                "info": camera.info,
            }

        return {
            "success": False,
            "error": f"Camera {camera_id} not found",
        }

    def configure(self, camera_id: str, **kwargs) -> Dict[str, Any]:
        """Configure a camera by ID.

        Args:
            camera_id: Unique camera identifier.
            **kwargs: Configuration parameters.

        Returns:
            Updated camera information.
        """
        if camera_id not in self._cameras:
            return {
                "success": False,
                "error": f"Camera {camera_id} not found",
            }

        camera = self._cameras[camera_id]
        success = camera.configure(
            CameraConfig(**kwargs) if kwargs else camera.info
        )

        return {
            "camera_id": camera_id,
            "status": camera.status,
            "info": camera.info,
            "success": success,
        }

    def list_cameras(self) -> Dict[str, List[Dict]]:
        """List all active cameras.

        Returns:
            Dictionary of active cameras.
        """
        return {
            "cameras": [
                {
                    "camera_id": cid,
                    "info": cam.info,
                    "status": cam.status,
                }
                for cid, cam in self._cameras.items()
            ]
        }