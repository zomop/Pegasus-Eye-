"""Vision API routes for Pegasus Eye backend."""

from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from typing import Dict, List, Any, Optional

import numpy as np

from ...vision.blob_detector import BlobDetector, BlobResult
from ...vision.object_detector import ObjectDetector, Detection, ObjectDetectionResult
from ...vision.motion_detector import MotionDetector, MotionEvent
from ...core.config import get_settings

settings = get_settings()

# Create router
router = APIRouter(tags=["vision"])

# Global instances (in production, these would be properly managed)
blob_detector: Optional[BlobDetector] = None
object_detector: Optional[ObjectDetector] = None
motion_detector: Optional[MotionDetector] = None


def get_blob_detector() -> BlobDetector:
    """Get or create a blob detector instance."""
    global blob_detector
    if blob_detector is None:
        blob_detector = BlobDetector()
    return blob_detector


def get_object_detector() -> ObjectDetector:
    """Get or create an object detector instance."""
    global object_detector
    if object_detector is None:
        object_detector = ObjectDetector()
    return object_detector


def get_motion_detector() -> MotionDetector:
    """Get or create a motion detector instance."""
    global motion_detector
    if motion_detector is None:
        motion_detector = MotionDetector()
    return motion_detector


@router.post("/blob/detect", response_model=Dict[str, Any])
async def detect_blobs(
    frame_data: bytes,
    min_area: float = 100.0,
    max_area: float = 10000.0,
    threshold: int = 127,
):
    """Detect blobs in a frame.

    Args:
        frame_data: JPEG-encoded frame bytes.
        min_area: Minimum blob area in pixels.
        max_area: Maximum blob area in pixels.
        threshold: Threshold value for binary segmentation.

    Returns:
        Blob detection results.
    """
    import numpy as np

    # Decode frame
    nparr = np.frombuffer(frame_data, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if frame is None:
        return {"error": "Failed to decode frame"}

    # Get detector with updated params
    detector = get_blob_detector()
    detector.update_params(
        min_area=min_area,
        max_area=max_area,
        threshold=threshold,
    )

    # Detect blobs
    results = detector.detect(frame)

    # Convert to serializable format
    results_list = []
    for result in results:
        results_list.append({
            "centroid": list(result.centroid),
            "area": result.area,
            "bbox": list(result.bbox),
            "color_average": list(result.color_average),
        })

    return {
        "detections": results_list,
        "total_detected": len(results_list),
        "parameters": detector.get_params(),
    }


@router.post("/object/detect", response_model=Dict[str, Any])
async def detect_objects(
    frame_data: bytes,
    confidence_threshold: float = 0.5,
    nms_threshold: float = 0.4,
    classes: Optional[List[str]] = None,
):
    """Detect objects in a frame using pretrained model.

    Args:
        frame_data: JPEG-encoded frame bytes.
        confidence_threshold: Minimum confidence for detections.
        nms_threshold: Non-maximum suppression threshold.
        classes: Optional list of class names to detect.

    Returns:
        Object detection results.
    """
    import numpy as np

    # Decode frame
    nparr = np.frombuffer(frame_data, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if frame is None:
        return {"error": "Failed to decode frame"}

    # Get detector
    detector = get_object_detector()
    detector.update_confidence(confidence_threshold)
    detector.update_nms(nms_threshold)
    if classes:
        detector._target_classes = classes

    # Detect objects
    result: ObjectDetectionResult = detector.detect(frame)

    # Convert to serializable format
    detections_list = []
    for det in result.detections:
        detections_list.append({
            "class_id": det.class_id,
            "class_name": det.class_name,
            "confidence": det.confidence,
            "bbox": list(det.bbox),
            "centroid": list(det.centroid),
        })

    return {
        "detections": detections_list,
        "total_detected": len(detections_list),
        "inference_time_ms": result.inference_time_ms,
        "parameters": {
            "confidence_threshold": confidence_threshold,
            "nms_threshold": nms_threshold,
        },
    }


@router.post("/motion/detect", response_model=Dict[str, Any])
async def detect_motion(
    frame_data: bytes,
    method: str = "background_subtraction",
    sensitivity: float = 0.5,
):
    """Detect motion in a frame.

    Args:
        frame_data: JPEG-encoded frame bytes.
        method: Detection method ('frame_differencing' or
            'background_subtraction').
        sensitivity: Sensitivity threshold (0-1, lower = more sensitive).

    Returns:
        Motion detection results.
    """
    import numpy as np

    # Decode frame
    nparr = np.frombuffer(frame_data, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if frame is None:
        return {"error": "Failed to decode frame"}

    # Get detector
    detector = get_motion_detector()
    detector.update_sensitivity(sensitivity)
    detector._method = method

    # Detect motion
    result: Optional[MotionEvent] = detector.detect(frame)

    if result is None:
        return {
            "motion_detected": False,
            "message": "No significant motion detected.",
        }

    return {
        "motion_detected": True,
        "motion_area": result.motion_area,
        "bounding_box": list(result.bounding_box),
        "method": method,
        "frame_delta": result.frame_delta.tolist()
        if hasattr(result.frame_delta, 'tolist')
        else result.frame_delta,
    }


@router.get("/modules", response_model=Dict[str, Any])
async def get_vision_modules():
    """Get available vision modules and their status."""
    return {
        "modules": {
            "blob_detection": {
                "status": "available",
                "parameters": {
                    "min_area": 100.0,
                    "max_area": 10000.0,
                    "threshold": 127,
                },
            },
            "object_detection": {
                "status": "available",
                "model": "COCO SSD / YOLOv3",
                "classes": 80,
            },
            "motion_detection": {
                "status": "available",
                "methods": ["frame_differencing", "background_subtraction"],
            },
        }
    }