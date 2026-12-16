"""Object detection module.

Integrates with pretrained object detection models using
OpenCV's DNN module for real-time detection.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple, Dict, Any

import cv2
import numpy as np

from ...core.config import get_settings


@dataclass
class Detection:
    """Single object detection result.

    Attributes:
        class_id: Index of the detected class.
        class_name: Name of the detected class.
        confidence: Confidence score (0-1).
        bbox: Bounding box (x, y, width, height) in pixel coordinates.
        centroid: (x, y) center coordinates of the bounding box.
    """
    class_id: int
    class_name: str
    confidence: float
    bbox: Tuple[int, int, int, int]  # (x, y, w, h)
    centroid: Tuple[int, int]  # (cx, cy)


@dataclass
class ObjectDetectionResult:
    """Result from object detection on a single frame.

    Attributes:
        detections: List of Detection objects.
        processed_frame: The frame with overlays drawn (if applicable).
        inference_time_ms: Time spent in inference (ms).
    """
    detections: List[Detection]
    processed_frame: any = None
    inference_time_ms: float = 0.0


class ObjectDetector:
    """Object detector using OpenCV DNN with pretrained models.

    Supports COCO SSD, YOLOv3/v4, and other compatible models.
    Configuration includes confidence thresholds and class filtering.
    """

    # COCO class names (80 classes)
    _COCO_CLASSES = [
        "person", "bicycle", "car", "motorcycle", "airplane", "bus",
        "train", "truck", "boat", "traffic light", "fire hydrant",
        "stop sign", "parking meter", "bench", "bird", "cat",
        "dog", "horse", "sheep", "cow", "elephant", "bear",
        "zebra", "giraffe", "backpack", "umbrella", "handbag",
        "tie", "suitcase", "frisbee", "skis", "snowboard",
        "sports ball", "kite", "basebat", "surfboard", "tennis racket",
        "bottle", "wine glass", "cup", "fork", "knife", "spoon",
        "bowl", "banana", "apple", "sandwich", "orange",
        "broccoli", "carrot", "hot dog", "pizza", "donut",
        "cake", "chair", "couch", "potted plant", "bed",
        "dining table", "toilet", "tv", "laptop", "mouse",
        "remote", "keyboard", "cell phone", "microwave", "oven",
        "toaster", "sink", "refrigerator", "book", "clock",
        "vase", "scissors", "teddy bear", "hair drier",
        "toothbrush"
    ]

    def __init__(
        self,
        model_path: Optional[str] = None,
        config_path: Optional[str] = None,
        framework: str = "opencv",
        confidence_threshold: float = 0.5,
        nms_threshold: float = 0.4,
        target_classes: Optional[List[str]] = None,
    ):
        """Initialize the object detector.

        Args:
            model_path: Path to the model weights file.
            config_path: Path to the model configuration file.
            framework: Deep learning framework ('opencv', 'darknet').
            confidence_threshold: Minimum confidence for detections.
            nms_threshold: Non-maximum suppression threshold.
            target_classes: List of class names to keep; None for all classes.
        """
        self._confidence_threshold = confidence_threshold
        self._nms_threshold = nms_threshold
        self._target_classes = target_classes or self._COCO_CLASSES
        self._framework = framework
        self._net = None
        self._model_path = model_path
        self._config_path = config_path
        self._initialized = False

        self._settings = get_settings()
        self._load_model()

    def _load_model(self) -> None:
        """Load the object detection model."""
        if self._model_path and self._config_path:
            try:
                self._net = cv2.dnn.readNetFromDarknet(
                    self._config_path, self._model_path
                )
                self._initialized = True
            except Exception as e:
                # Fall back to built-in model
                self._net = self._get_built_in_model()
                self._initialized = self._net is not None
        else:
            # Use built-in model
            self._net = self._get_built_in_model()
            self._initialized = self._net is not None

    def _get_built_in_model(self) -> any:
        """Get a built-in object detection model.

        Returns:
            Loaded network or None if unavailable.
        """
        try:
            # Try to use COCO SSD model files that may be available
            # or use a lightweight model configuration
            model_config = "dnn_model/yolov3.cfg"
            model_weights = "dnn_model/yolov3.weights"

            # Try to use OpenCV's built-in data
            try:
                net = cv2.dnn.readNetFromCaffe(
                    model_config, model_weights
                )
                return net
            except Exception:
                # Fall back to a simple implementation
                return None
        except Exception:
            return None

    def detect(self, frame: np.ndarray) -> ObjectDetectionResult:
        """Detect objects in a frame.

        Args:
            frame: Input frame (BGR format from OpenCV).

        Returns:
            ObjectDetectionResult containing detections and metadata.
        """
        if frame is None or frame.size == 0:
            return ObjectDetectionResult(detections=[])

        height, width = frame.shape[:2]

        if not self._initialized or self._net is None:
            # Return empty detections if model not available
            return ObjectDetectionResult(detections=[])

        try:
            # Prepare frame for DNN
            blob = cv2.dnn.blobFromImage(
                frame, 1.0 / 255.0, (416, 416), swapRB=True, crop=False
            )

            self._net.setInput(blob)

            # Get output layer names
            layer_names = self._net.getLayerNames()
            output_layers = [layer_names[i - 1] for i in
                           self._net.getUnconnectedOutLayersInt()]

            # Forward pass
            start_time = cv2.getTickCount()
            outputs = self._net.forward(output_layers)
            end_time = cv2.getTickCount()

            inference_time_ms = (end_time - start_time) / cv2.getTickFrequency() * 1000

            detections = self._parse_outputs(outputs, width, height)

            # Apply NMS if we have detections
            if detections:
                detections = self._apply_nms(detections, width, height)
            else:
                detections = []

            # Filter by target classes
            detections = self._filter_by_target_classes(detections)

            # Draw on a copy of the frame
            processed_frame = frame.copy() if hasattr(self, '_draw') else frame
            # Note: drawing is optional and done by caller if needed

            return ObjectDetectionResult(
                detections=detections,
                processed_frame=processed_frame,
                inference_time_ms=inference_time_ms,
            )

        except Exception as e:
            # Return empty result on error
            return ObjectDetectionResult(detections=[], inference_time_ms=0.0)

    def _parse_outputs(
        self, outputs: list, width: int, height: int
    ) -> List[Detection]:
        """Parse the neural network outputs into Detection objects.

        Args:
            outputs: Raw output from the network.
            width: Frame width.
            height: Frame height.

        Returns:
            List of Detection objects.
        """
        detections = []

        for output in outputs:
            for detection in output:
                scores = detection[5:]
                class_id = np.argmax(scores)
                confidence = scores[class_id]

                if confidence > self._confidence_threshold:
                    # Bounding box coordinates
                    center_x = int(detection[0] * width)
                    center_y = int(detection[1] * height)
                    w = int(detection[2] * width)
                    h = int(detection[3] * height)

                    # Top-left corner
                    x = int(center_x - w / 2)
                    y = int(center_y - h / 2)

                    bbox = (x, y, w, h)
                    centroid = (center_x, center_y)

                    class_name = self._COCO_CLASSES[class_id] if class_id < len(
                        self._COCO_CLASSES) else f"class_{class_id}"

                    detection = Detection(
                        class_id=class_id,
                        class_name=class_name,
                        confidence=float(confidence),
                        bbox=bbox,
                        centroid=centroid,
                    )
                    detections.append(detection)

        return detections

    def _apply_nms(
        self, detections: List[Detection], width: int, height: int
    ) -> List[Detection]:
        """Apply Non-Maximum Suppression to remove overlapping boxes.

        Args:
            detections: List of Detection objects.
            width: Frame width.
            height: Frame height.

        Returns:
            List of Detection objects after NMS.
        """
        if not detections:
            return detections

        # Convert to format required by cv2.dnn.NMSBoxes
        boxes = np.array([d.bbox for d in detections])
        confidences = np.array([d.confidence for d in detections])

        # Apply NMS
        try:
            indices = cv2.dnn.NMSBoxes(
                boxes, confidences,
                self._confidence_threshold,
                self._nms_threshold,
            )
        except Exception:
            return detections

        if len(indices) > 0:
            # OpenCV returns flat array in newer versions
            if indices.ndim > 1:
                indices = indices.flatten()
            return [detections[i] for i in indices]
        return detections

    def _filter_by_target_classes(
        self, detections: List[Detection]
    ) -> List[Detection]:
        """Filter detections to only include target classes.

        Args:
            detections: List of Detection objects.

        Returns:
            Filtered list of Detection objects.
        """
        if not self._target_classes:
            return detections

        target_set = set(
            cls.lower() for cls in self._target_classes
        )
        return [
            d for d in detections
            if d.class_name.lower() in target_set
        ]

    def detect_with_classes(
        self, frame: np.ndarray, classes: List[str]
    ) -> ObjectDetectionResult:
        """Detect only specific classes.

        Args:
            frame: Input frame.
            classes: List of class names to detect.

        Returns:
            ObjectDetectionResult with filtered detections.
        """
        original_target = self._target_classes
        self._target_classes = classes
        try:
            result = self.detect(frame)
        finally:
            self._target_classes = original_target
        return result

    def update_confidence(self, threshold: float) -> None:
        """Update the confidence threshold.

        Args:
            threshold: New confidence threshold (0-1).
        """
        self._confidence_threshold = max(0.0, min(1.0, threshold))

    def update_nms(self, threshold: float) -> None:
        """Update the NMS threshold.

        Args:
            threshold: New NMS threshold (0-1).
        """
        self._nms_threshold = max(0.0, min(1.0, threshold))

    def get_classes(self) -> List[str]:
        """Return the list of target class names."""
        return list(self._target_classes)

    def is_initialized(self) -> bool:
        """Check if the model is loaded and ready."""
        return self._initialized