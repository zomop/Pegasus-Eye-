"""Motion detection module.

Implements frame differencing and background subtraction
for motion event generation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple, Dict, Any

import cv2
import numpy as np

from ...core.config import get_settings


@dataclass
class MotionEvent:
    """Represents a detected motion event.

    Attributes:
        timestamp: Frame count or time when motion was detected.
        motion_area: Percentage of frame with motion.
        bounding_box: Bounding box of motion area (x, y, w, h).
        frame_delta: The thresholded difference image.
    """
    timestamp: float
    motion_area: float  # percentage 0-100
    bounding_box: Tuple[int, int, int, int]  # (x, y, w, h)
    frame_delta: any  # thresholded difference image


class MotionDetector:
    """Motion detection using frame differencing and background subtraction.

    Supports multiple methods:
    - Simple frame differencing
    - Background subtraction (MOG2, KNN)
    - Configurable sensitivity thresholds
    """

    def __init__(
        self,
        method: str = "background_subtraction",
        sensitivity: float = 0.5,
        history: int = 500,
        var_threshold: float = 16.0,
        detect_shadows: bool = False,
    ):
        """Initialize the motion detector.

        Args:
            method: Detection method ('frame_differencing' or
                'background_subtraction').
            sensitivity: Sensitivity threshold (0-1, lower = more sensitive).
            history: Number of frames for background model (MOG2).
            var_threshold: Variance threshold for MOG2.
            detect_shadows: Whether to detect shadows in MOG2.
        """
        self._method = method
        self._sensitivity = max(0.0, min(1.0, sensitivity))
        self._history = history
        self._var_threshold = var_threshold
        self._detect_shadows = detect_shadows
        self._bg_subtractor = None
        self._first_frame = None
        self._settings = get_settings()
        self._initialize_subtractor()

    def _initialize_subtractor(self) -> None:
        """Initialize the background subtractor based on method."""
        if self._method == "background_subtraction":
            self._bg_subtractor = cv2.createBackgroundSubtractorMOG2(
                history=self._history,
                varThreshold=self._var_threshold,
                detectShadows=self._detect_shadows,
            )
        elif self._method == "frame_differencing":
            # No subtractor needed for simple differencing
            self._bg_subtractor = None
            self._first_frame = None
        else:
            # Default to MOG2
            self._bg_subtractor = cv2.createBackgroundSubtractorMOG2(
                history=self._history,
                varThreshold=self._var_threshold,
                detectShadows=self._detect_shadows,
            )

    def detect(self, frame: np.ndarray) -> Optional[MotionEvent]:
        """Detect motion in a frame.

        Args:
            frame: Input frame (BGR format from OpenCV).

        Returns:
            MotionEvent if motion detected, None otherwise.
        """
        if frame is None or frame.size == 0:
            return None

        height, width = frame.shape[:2]

        if self._method == "background_subtraction":
            return self._detect_background_subtraction(frame, width, height)
        elif self._method == "frame_differencing":
            return self._detect_frame_differencing(frame, width, height)
        else:
            return self._detect_background_subtraction(frame, width, height)

    def _detect_background_subtraction(
        self, frame: np.ndarray, width: int, height: int
    ) -> Optional[MotionEvent]:
        """Detect motion using background subtraction (MOG2).

        Args:
            frame: Input frame.
            width: Frame width.
            height: Frame height.

        Returns:
            MotionEvent if motion detected, None otherwise.
        """
        # Apply background subtraction
        fg_mask = self._bg_subtractor.apply(frame)

        # Apply morphological operations to remove noise
        kernel = np.ones((5, 5), np.uint8)
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel)

        # Threshold to get binary image
        _, threshold = cv2.threshold(
            fg_mask, 254, 255, cv2.THRESH_BINARY
        )

        # Find contours
        contours, _ = cv2.findContours(
            threshold, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        if not contours:
            return None

        # Find the largest contour
        largest_contour = max(contours, key=cv2.contourArea)
        area = cv2.contourArea(largest_contour)

        # Calculate percentage of frame with motion
        total_area = width * height
        motion_percentage = (area / total_area) * 100

        # Filter by sensitivity
        if motion_percentage < (self._sensitivity * 100):
            return None

        # Get bounding box
        x, y, w, h = cv2.boundingRect(largest_contour)
        bounding_box = (x, y, w, h)

        return MotionEvent(
            timestamp=cv2.getTickCount(),
            motion_area=round(motion_percentage, 2),
            bounding_box=bounding_box,
            frame_delta=threshold,
        )

    def _detect_frame_differencing(
        self, frame: np.ndarray, width: int, height: int
    ) -> Optional[MotionEvent]:
        """Detect motion using simple frame differencing.

        Args:
            frame: Input frame.
            width: Frame width.
            height: Frame height.

        Returns:
            MotionEvent if motion detected, None otherwise.
        """
        # Convert to grayscale
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (21, 21), 0)

        # Initialize first frame if needed
        if self._first_frame is None:
            self._first_frame = gray.copy()
            return None

        # Compute frame difference
        frame_delta = cv2.absdiff(self._first_frame, gray)

        # Threshold the delta image
        thresh = cv2.threshold(
            frame_delta, 25, 255, cv2.THRESH_BINARY
        )[1]

        # Dilate the thresholded image to fill in holes
        thresh = cv2.dilate(thresh, None, iterations=2)

        # Find contours
        contours, _ = cv2.findContours(
            thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        if not contours:
            return None

        # Find the largest contour
        largest_contour = max(contours, key=cv2.contourArea)
        area = cv2.contourArea(largest_contour)

        # Calculate percentage of frame with motion
        total_area = width * height
        motion_percentage = (area / total_area) * 100

        # Filter by sensitivity
        if motion_percentage < (self._sensitivity * 100):
            return None

        # Get bounding box
        x, y, w, h = cv2.boundingRect(largest_contour)
        bounding_box = (x, y, w, h)

        return MotionEvent(
            timestamp=cv2.getTickCount(),
            motion_area=round(motion_percentage, 2),
            bounding_box=bounding_box,
            frame_delta=thresh,
        )

    def update_sensitivity(self, sensitivity: float) -> None:
        """Update detection sensitivity.

        Args:
            sensitivity: New sensitivity (0-1, lower = more sensitive).
        """
        self._sensitivity = max(0.0, min(1.0, sensitivity))

    def get_method(self) -> str:
        """Return the current detection method."""
        return self._method