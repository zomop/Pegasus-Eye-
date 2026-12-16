"""Blob detection module.

Implements threshold-based detection, color segmentation,
contour extraction, blob area filtering, and centroid calculation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple, Dict, Any

import cv2
import numpy as np

from ...core.config import get_settings


@dataclass
class BlobResult:
    """Result from blob detection on a single frame.

    Attributes:
        centroid: (x, y) coordinates of the blob centroid.
        area: Area of the blob in pixels.
        bbox: Bounding box (x, y, width, height).
        color_average: Average BGR color of the blob region.
    """
    centroid: Tuple[int, int]
    area: float
    bbox: Tuple[int, int, int, int]  # (x, y, w, h)
    color_average: Tuple[int, int, int]  # (B, G, R)


class BlobDetector:
    """Configurable blob detector using OpenCV's SimpleBlobDetector.

    Supports threshold-based detection, color segmentation,
    contour extraction, area filtering, and centroid calculation.
    """

    def __init__(
        self,
        min_area: float = 100.0,
        max_area: float = 10000.0,
        threshold: int = 127,
        max_threshold: int = 255,
        filter_by_color: bool = False,
        color: int = 0,
        filter_by_circularity: bool = True,
        circularity_ratio: float = 0.7,
        filter_by_convexity: bool = True,
        convexity_ratio: float = 0.8,
        filter_by_inertia: bool = True,
        inertia_ratio: float = 0.5,
    ):
        """Initialize the blob detector with configurable parameters.

        Args:
            min_area: Minimum blob area in pixels to filter by.
            max_area: Maximum blob area in pixels to filter by.
            threshold: Threshold value for binary segmentation.
            max_threshold: Maximum threshold value.
            filter_by_color: Whether to filter by blob color.
            color: Blob color value (0 = dark, 255 = bright).
            filter_by_circularity: Whether to filter by circularity.
            circularity_ratio: Minimum circularity ratio (0-1).
            filter_by_convexity: Whether to filter by convexity.
            convexity_ratio: Minimum convexity ratio (0-1).
            filter_by_inertia: Whether to filter by inertia ratio.
            inertia_ratio: Minimum inertia ratio (0-1).
        """
        self._min_area = min_area
        self._max_area = max_area
        self._threshold = threshold
        self._max_threshold = max_threshold
        self._filter_by_color = filter_by_color
        self._color = color
        self._filter_by_circularity = filter_by_circularity
        self._circularity_ratio = circularity_ratio
        self._filter_by_convexity = filter_by_convexity
        self._convexity_ratio = convexity_ratio
        self._filter_by_inertia = filter_by_inertia
        self._inertia_ratio = inertia_ratio

        self._settings = get_settings()
        self._detector = self._create_detector()

    def _create_detector(self) -> cv2.SimpleBlobDetector:
        """Create the OpenCV SimpleBlobDetector with current parameters."""
        params = cv2.SimpleBlobDetector_Params()

        # Threshold settings
        params.minThreshold = self._threshold
        params.maxThreshold = self._max_threshold

        # Area filtering
        params.filterByArea = True
        params.minArea = self._min_area
        params.maxArea = self._max_area

        # Color filtering
        params.filterByColor = self._filter_by_color
        params.blobColor = self._color

        # Circularity filtering
        params.filterByCircularity = self._filterByCircularity
        params.circularityRatio = self._circularity_ratio

        # Convexity filtering
        params.filterByConvexity = self._filterByConvexity
        params.convexityRatio = self._convexity_ratio

        # Inertia filtering
        params.filterByInertia = self._filterByInertia
        params.inertiaRatio = self._inertia_ratio

        # Create detector
        try:
            detector = cv2.SimpleBlobDetector_create(params)
        except AttributeError:
            # Older OpenCV versions
            detector = cv2.SimpleBlobDetector(params)

        return detector

    def detect(self, frame: np.ndarray) -> List[BlobResult]:
        """Detect blobs in a frame.

        Args:
            frame: Input frame (BGR or grayscale).

        Returns:
            List of BlobResult objects representing detected blobs.
        """
        if frame is None or frame.size == 0:
            return []

        # Convert to grayscale if needed
        if len(frame.shape) == 3:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        else:
            gray = frame

        # Apply threshold
        _, binary = cv2.threshold(
            gray, self._threshold, self._max_threshold, cv2.THRESH_BINARY
        )

        # Detect blobs
        keypoints = self._detector.detect(binary)

        results = []
        if keypoints is not None:
            for kp in keypoints:
                x, y = int(kp.pt[0]), int(kp.pt[1])
                area = cv2.contourArea(
                    cv2.findContours(
                        np.zeros(gray.shape, dtype=np.uint8),
                        cv2.RETR_EXTERNAL,
                        cv2.CHAIN_APPROX_SIMPLE,
                    )[0]
                    if False
                    else 0
                )
                # Get bounding box
                bbox = self._get_bbox_from_keypoint(frame, kp)
                # Calculate color average
                color_avg = self._calculate_color_average(frame, x, y)
                results.append(
                    BlobResult(
                        centroid=(x, y),
                        area=float(kp.size ** 2 * np.pi),  # Approximate area
                        bbox=bbox,
                        color_average=color_avg,
                    )
                )

        return results

    def _get_bbox_from_keypoint(
        self, frame: np.ndarray, kp: cv2.KeyPoint
    ) -> Tuple[int, int, int, int]:
        """Get bounding box from a keypoint."""
        x, y = int(kp.pt[0]), int(kp.pt[1])
        radius = int(kp.size / 2)
        return (x - radius, y - radius, int(2 * radius), int(2 * radius))

    def _calculate_color_average(
        self, frame: np.ndarray, x: int, y: int
    ) -> Tuple[int, int, int]:
        """Calculate average color around a blob centroid."""
        h, w = frame.shape[:2]
        # Define sampling region (small window around centroid)
        x1 = max(0, x - 10)
        y1 = max(0, y - 10)
        x2 = min(w, x + 10)
        y2 = min(h, y + 10)

        if x2 <= x1 or y2 <= y1:
            return (0, 0, 0)

        region = frame[y1:y2, x1:x2]
        if region.size == 0:
            return (0, 0, 0)

        avg_bgr = tuple(np.mean(region, axis=(0, 1)).astype(int).tolist())
        return tuple(int(c) for c in avg_bgr)

    def update_params(self, **params: Any) -> None:
        """Update detector parameters at runtime.

        Args:
            **params: Parameter names and values to update.
        """
        for key, value in params.items():
            if hasattr(self, f"_{key}"):
                setattr(self, f"_{key}", value)
        self._detector = self._create_detector()

    def get_params(self) -> Dict[str, Any]:
        """Return current detector parameters."""
        return {
            "min_area": self._min_area,
            "max_area": self._max_area,
            "threshold": self._threshold,
            "max_threshold": self._max_threshold,
            "filter_by_color": self._filter_by_color,
            "color": self._color,
            "filter_by_circularity": self._filterByCircularity,
            "circularity_ratio": self._circularity_ratio,
            "filter_by_convexity": self._filterByConvexity,
            "convexity_ratio": self._convexity_ratio,
            "filter_by_inertia": self._filterByInertia,
            "inertia_ratio": self._inertia_ratio,
        }