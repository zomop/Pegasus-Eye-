"""Camera API routes for Pegasus Eye backend."""

from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from typing import Dict, Optional, Any

from ...camera.types import CameraSource, CameraConfig, CameraStatus, CameraInfo
from ...camera.camera_base import CameraFactory, USBCamera, IPCamera, RTSPCamera, LocalFileCamera
from ...core.config import get_settings

settings = get_settings()

# Create router
router = APIRouter(tags=["camera"])

# Global camera state
cameras: Dict[str, Any] = {}
active_connections: Dict[str, WebSocket] = {}


@router.get("/sources", response_model=Dict[str, Any])
async def list_camera_sources():
    """List available camera sources.

    Returns:
        Dictionary of available camera sources and their status.
    """
    import cv2

    sources = {}

    # Check USB cameras
    for i in range(5):
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            sources[f"usb_{i}"] = {
                "source": "usb",
                "index": i,
                "resolution": (width, height),
                "fps": fps,
                "status": "available",
            }
        cap.release()

    # Check RTSP/IP cameras (basic check - just mark as configurable)
    # Users would configure these manually

    return {
        "available_sources": sources,
        "default_preferences": {
            "usb_index": 0,
            "supported_resolutions": [(640, 480), (1280, 720), (1920, 1080)],
        },
    }


@router.post("/start", response_model=Dict[str, Any])
async def start_camera(
    source: CameraSource,
    index: int = 0,
    url: str = "",
    filepath: str = "",
    width: int = 640,
    height: int = 480,
    fps: int = 30,
):
    """Start a camera source.

    Args:
        source: Camera source type (USB, IP, RTSP, FILE).
        index: Device index for USB/built-in cameras.
        url: URL for IP/RTSP cameras.
        filepath: Path to local video file.
        width: Desired frame width.
        height: Desired frame height.
        fps: Desired frame rate.

    Returns:
        Camera information and status.
    """
    # Create configuration
    config = CameraConfig(
        source=source,
        index=index,
        url=url,
        filepath=filepath,
        width=width,
        height=height,
        fps=fps,
    )

    # Create camera instance using factory
    try:
        camera = CameraFactory.create_camera(
            source,
            index=index if source in (CameraSource.USB, CameraSource.BUILTIN) else 0,
            url=url if source in (CameraSource.IP_CAMERA, CameraSource.RTSP) else "",
            filepath=filepath if source == CameraSource.LOCAL_FILE else "",
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Initialize the camera
    success = camera.initialize()

    if not success:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to initialize camera: {camera.status.error}",
        )

    # Store the camera with a unique ID
    camera_id = f"{source.value}_{index}_{url}_{filepath}"
    cameras[camera_id] = camera

    return {
        "camera_id": camera_id,
        "info": camera.info,
        "status": camera.status,
        "message": f"Camera {camera_id} started successfully",
    }


@router.post("/stop/{camera_id}", response_model=Dict[str, Any])
async def stop_camera(camera_id: str):
    """Stop a camera source.

    Args:
        camera_id: Unique camera identifier.

    Returns:
        Confirmation of camera stop.
    """
    if camera_id in cameras:
        cameras[camera_id].release()
        del cameras[camera_id]
        return {
            "camera_id": camera_id,
            "message": f"Camera {camera_id} stopped and resources released",
        }

    raise HTTPException(status_code=404, detail=f"Camera {camera_id} not found")


@router.get("/status/{camera_id}", response_model=Dict[str, Any])
async def get_camera_status(camera_id: str):
    """Get the status of a camera.

    Args:
        camera_id: Unique camera identifier.

    Returns:
        Current camera status.
    """
    if camera_id in cameras:
        camera = cameras[camera_id]
        return {
            "camera_id": camera_id,
            "status": camera.status,
            "info": camera.info,
        }

    raise HTTPException(status_code=404, detail=f"Camera {camera_id} not found")


@router.post("/configure/{camera_id}", response_model=Dict[str, Any])
async def configure_camera(
    camera_id: str,
    source: Optional[CameraSource] = None,
    index: Optional[int] = None,
    url: Optional[str] = None,
    filepath: Optional[str] = None,
    width: Optional[int] = None,
    height: Optional[int] = None,
    fps: Optional[int] = None,
):
    """Configure a camera source.

    Args:
        camera_id: Unique camera identifier.
        source: Camera source type.
        index: Device index for USB/built-in cameras.
        url: URL for IP/RTSP cameras.
        filepath: Path to local video file.
        width: Desired frame width.
        height: Desired frame height.
        fps: Desired frame rate.

    Returns:
        Updated camera information.
    """
    if camera_id not in cameras:
        raise HTTPException(
            status_code=404, detail=f"Camera {camera_id} not found"
        )

    camera = cameras[camera_id]

    # Build configuration from provided parameters
    config_kwargs = {}
    if source is not None:
        config_kwargs["source"] = source
    if index is not None:
        config_kwargs["index"] = index
    if url is not None:
        config_kwargs["url"] = url
    if filepath is not None:
        config_kwargs["filepath"] = filepath
    if width is not None:
        config_kwargs["width"] = width
    if height is not None:
        config_kwargs["height"] = height
    if fps is not None:
        config_kwargs["fps"] = fps

    # Apply configuration
    success = camera.configure(
        CameraConfig(**config_kwargs) if config_kwargs else camera.info
    )

    return {
        "camera_id": camera_id,
        "status": camera.status,
        "info": camera.info,
        "message": "Camera configured successfully" if success else "Configuration failed",
    }


@router.websocket("/stream/{camera_id}")
async def camera_stream(camera_id: str, websocket: WebSocket):
    """WebSocket endpoint for real-time camera video stream.

    Args:
        camera_id: Unique camera identifier.
        websocket: WebSocket connection.
    """
    await websocket.accept()

    if camera_id not in cameras:
        await websocket.close(code=1008, reason="Camera not found")
        return

    cameras[camera_id].status.is_streaming = True
    active_connections[camera_id] = websocket

    try:
        while True:
            frame = cameras[camera_id].capture()
            if frame is not None:
                # Encode frame as JPEG
                ret, buffer = cv2.imencode(".jpg", frame)
                if ret:
                    # Send frame bytes over WebSocket
                    await websocket.send_bytes(buffer.tobytes())
            else:
                # No frame available, send a small delay
                await websocket.send_text("")
            # Small delay to prevent overwhelming the client
            import asyncio
            await asyncio.sleep(0.033)  # ~30 FPS
    except WebSocketDisconnect:
        active_connections.pop(camera_id, None)
        cameras[camera_id].status.is_streaming = False
    except Exception as e:
        active_connections.pop(camera_id, None)
        cameras[camera_id].status.is_streaming = False
        await websocket.close(code=1000, reason=str(e))