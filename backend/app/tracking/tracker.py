"""Multi-object tracking module.

Implements local tracking using a simple but effective algorithm
based on centroid tracking with temporary ID assignment.
Supports handling temporary detection loss and trajectory history.

Does NOT require an external AI API - tracking operates locally.
"""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any

import numpy as np

from ...core.config import get_settings
from ...vision.object_detector import Detection


@dataclass
class TrajectoryPoint:
    """A point in an object's trajectory history.

    Attributes:
        x: x-coordinate.
        y: y-coordinate.
        timestamp: Frame count or time when this point was recorded.
    """
    x: float
    y: float
    timestamp: float


@dataclass
class TrackedObject:
    """Represents a tracked object with ID and trajectory.

    Attributes:
        track_id: Unique tracking ID (session-scoped).
        last_position: Last known (centroid_x, centroid_y).
        trajectory: History of positions.
        time_since_seen: Frames since last detection.
        disappeared: Whether the object has been lost long enough.
    """
    track_id: int
    last_position: Tuple[int, int]
    trajectory: List[TrajectoryPoint] = field(default_factory=list)
    time_since_seen: int = 0
    disappeared: bool = False
    velocity: Tuple[float, float] = (0.0, 0.0)


class CentroidTracker:
    """Simple centroid-based multi-object tracker.

    Tracks objects across frames using centroid proximity.
    Assigns new IDs for unseen objects and handles temporary
    detection loss gracefully.

    Attributes:
        next_id: Next available tracking ID.
        objects: Dictionary of tracked objects by ID.
        max_disappeared: Maximum frames an object can be missing
            before being deregistered.
        max_distance: Maximum Euclidean distance for matching
            detections to existing tracks.
    """

    def __init__(
        self,
        max_disappeared: int = 50,
        max_distance: float = 50.0,
    ):
        """Initialize the centroid tracker.

        Args:
            max_disappeared: How many frames an object can be
                missing before being deregistered.
            max_distance: Maximum distance (pixels) for matching
                a detection to an existing track.
        """
        self.next_id = 1
        self.objects: Dict[int, TrackedObject] = {}
        self.max_disappeared = max_disappeared
        self.max_distance = max_distance
        self._frame_count = 0

    def register(self, track_id: int, centroid: Tuple[int, int]) -> None:
        """Register a new tracked object.

        Args:
            track_id: ID to assign to this object.
            centroid: (x, y) centroid coordinates.
        """
        self.objects[track_id] = TrackedObject(
            track_id=track_id,
            last_position=centroid,
            trajectory=[TrajectoryPoint(
                x=float(centroid[0]),
                y=float(centroid[1]),
                timestamp=float(self._frame_count),
            )],
            time_since_seen=0,
            disappeared=False,
        )

    def deregister(self, track_id: int) -> None:
        """Deregister a tracked object.

        Args:
            track_id: ID of the object to remove.
        """
        if track_id in self.objects:
            del self.objects[track_id]

    def update(self, detections: List[Tuple[int, int]]) -> Dict[int, TrackedObject]:
        """Update tracker with new detections.

        Args:
            detections: List of (x, y) centroid coordinates
                from the current frame's object detections.

        Returns:
            Dictionary of tracked objects by ID after update.
        """
        self._frame_count += 1

        # If no detections, increment time_since_seen for all objects
        if len(detections) == 0:
            # Track objects have been missing
            for track_id in self.objects:
                self.objects[track_id].time_since_seen += 1
                self.objects[track_id].disappeared = (
                    self.objects[track_id].time_since_seen
                    >= self.max_disappeared
            )

            # Remove disappeared objects
            to_remove = [
                track_id for track_id, obj in self.objects.items()
                if obj.disappeared
            ]
            for track_id in to_remove:
                self.deregister(track_id)

            return self.objects

        # If we have detections, match them to existing objects
        # Get center positions of existing objects
        object_centroids = [
            obj.last_position for obj in self.objects.values()
        ]

        # Euclidean distance between object centroids and detections
        if len(object_centroids) == 0:
            # No existing tracks, register all detections
            for i, centroid in enumerate(detections):
                self.register(self.next_id + i, centroid)
                self.next_id += len(detections)
            return self.objects

        # Compute distance matrix
        D = np.zeros((len(object_centroids), len(detections)))
        for i, old_c in enumerate(object_centroids):
            for j, new_c in enumerate(detections):
                D[i, j] = np.sqrt(
                    (old_c[0] - new_c[0]) ** 2
                    + (old_c[1] - new_c[1]) ** 2
                )

            # Find the best matches
            rows = D.shape[0]
            cols = D.shape[1]

            if rows > cols:
                # More objects than detections
                D = D.T

            # Row or column without a match will have -1 value
            used_rows = set()
            used_cols = set()

            # Sort rows by minimum distance
            for r in range(D.shape[0]):
                min_val = np.min(D[r])
                min_col = np.argmin(D[r])
                if min_val < self.max_distance and min_col not in used_cols:
                    used_rows.add(r)
                    used_cols.add(min_col)
                    self.objects[list(self.objects.keys())[r]].last_position = \
                        detections[min_col]

            # Register new detections
            for c in range(D.shape[1]):
                if c not in used_cols:
                    self.register(
                        self.next_id,
                        detections[c],
                    )
                    self.next_id += 1

            # Update time_since_seen for matched and unmatched objects
            for track_id in self.objects:
                if track_id not in [list(self.objects.keys())[r] for r in used_rows]:
                    self.objects[track_id].time_since_seen += 1
                    self.objects[track_id].disappeared = (
                        self.objects[track_id].time_since_seen
                        >= self.max_disappeared
                    )

            # Remove disappeared objects
            to_remove = [
                track_id for track_id, obj in self.objects.items()
                if obj.disappeared
            ]
            for track_id in to_remove:
                self.deregister(track_id)

        else:
            # Rows <= cols case
            used_rows = set()
            used_cols = set()

            for r in range(D.shape[0]):
                min_val = np.min(D[r])
                min_col = np.argmin(D[r])
                if min_val < self.max_distance and min_col not in used_cols:
                    used_rows.add(r)
                    used_cols.add(min_col)
                    self.objects[list(self.objects.keys())[r]].last_position = \
                        detections[min_col]

            # Register new detections
            for c in range(D.shape[1]):
                if c not in used_cols:
                    self.register(
                        self.next_id,
                        detections[c],
                    )
                    self.next_id += 1

            # Update time_since_seen
            for track_id in self.objects:
                if track_id not in [list(self.objects.keys())[r] for r in used_rows]:
                    self.objects[track_id].time_since_seen += 1
                    self.objects[track_id].disappeared = (
                        self.objects[track_id].time_since_seen
                        >= self.max_disappeared
                    )

            # Remove disappeared objects
            to_remove = [
                track_id for track_id, obj in self.objects.items()
                if obj.disappeared
            ]
            for track_id in to_remove:
                self.deregister(track_id)

        # Update trajectories
        for track_id, obj in self.objects.items():
            obj.trajectory.append(TrajectoryPoint(
                x=float(obj.last_position[0]),
                y=float(obj.last_position[1]),
                timestamp=float(self._frame_count),
            ))
            # Keep trajectory manageable
            if len(obj.trajectory) > 100:
                obj.trajectory = obj.trajectory[-100:]

        return self.objects

    def get_tracked_objects(self) -> Dict[int, TrackedObject]:
        """Return all currently tracked objects.

        Returns:
            Dictionary mapping track_id to TrackedObject.
        """
        return self.objects

    def get_trajectories(self) -> Dict[int, List[Tuple[float, float]]]:
        """Return trajectory histories for all tracked objects.

        Returns:
            Dictionary mapping track_id to list of (x, y) tuples.
        """
        trajectories = {}
        for track_id, obj in self.objects.items():
            trajectories[track_id] = [
                (p.x, p.y) for p in obj.trajectory
            ]
        return trajectories

    def get_velocities(self) -> Dict[int, Tuple[float, float]]:
        """Return velocity vectors for all tracked objects.

        Returns:
            Dictionary mapping track_id to (vx, vy) velocity.
        """
        velocities = {}
        for track_id, obj in self.objects.items():
            velocities[track_id] = obj.velocity
        return velocities