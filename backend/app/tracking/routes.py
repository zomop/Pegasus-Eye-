"""Tracking API routes for Pegasus Eye backend."""

from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from typing import Dict, List, Any, Optional

from ...tracking.tracker import CentroidTracker, TrackedObject, TrajectoryPoint
from ...vision.object_detector import Detection
from ...core.config import get_settings

settings = get_settings()

# Create router
router = APIRouter(tags=["tracking"])

# Global tracker instance
tracker: Optional[CentroidTracker] = None


def get_tracker() -> CentroidTracker:
    """Get or create a tracker instance."""
    global tracker
    if tracker is None:
        tracker = CentroidTracker()
    return tracker


@router.post("/update", response_model=Dict[str, Any])
async def update_tracking(
    detections: List[Dict[str, Any]],
):
    """Update tracker with new detections.

    Args:
        detections: List of detection dictionaries with
            'centroid' (x, y) keys.

    Returns:
        Updated tracked objects with IDs and trajectories.
    """
    global tracker

    # Convert detection dicts to centroid tuples
    centroids = []
    for det in detections:
        if isinstance(det, dict) and "centroid" in det:
            centroids.append(tuple(det["centroid"]))
        elif isinstance(det, (list, tuple)) and len(det) >= 2:
            centroids.append((float(det[0]), float(det[1])))

    # Get tracker and update
    tracker = get_tracker()
    tracked_objects = tracker.update(centroids)

    # Convert to serializable format
    objects_dict = {}
    for track_id, obj in tracker.get_tracked_objects().items():
        trajectories = [
            [p.x, p.y] for p in obj.trajectory
        ]
        velocities = obj.velocity

        objects_dict[track_id] = {
            "track_id": obj.track_id,
            "last_position": list(obj.last_position),
            "trajectory": trajectories,
            "time_since_seen": obj.time_since_seen,
            "disappeared": obj.disappeared,
            "velocity": list(velocities),
        }

    return {
        "tracked_objects": objects_dict,
        "total_tracked": len(objects_dict),
        "next_id": tracker.next_id,
    }


@router.get("/objects", response_model=Dict[str, Any])
async def get_tracked_objects():
    """Get all currently tracked objects.

    Returns:
        Dictionary of tracked objects with their properties.
    """
    global tracker

    if tracker is None:
        return {"tracked_objects": {}, "total_tracked": 0}

    objects = tracker.get_tracked_objects()

    objects_dict = {}
    for track_id, obj in objects.items():
        trajectories = [
            [p.x, p.y] for p in obj.trajectory
        ]

        objects_dict[track_id] = {
            "track_id": obj.track_id,
            "last_position": list(obj.last_position),
            "trajectory_length": len(obj.trajectory),
            "time_since_seen": obj.time_since_seen,
            "disappeared": obj.disappeared,
        }

    return {
        "tracked_objects": objects_dict,
        "total_tracked": len(objects_dict),
    }


@router.post("/trajectories", response_model=Dict[str, Any])
async def get_trajectories(
    track_ids: Optional[List[int]] = None,
):
    """Get trajectory histories for tracked objects.

    Args:
        track_ids: Optional list of specific track IDs.

    Returns:
        Trajectory histories for requested objects.
    """
    global tracker

    if tracker is None:
        return {"trajectories": {}}

    all_trajectories = tracker.get_trajectories()

    # Filter if specific IDs requested
    if track_ids is not None:
        trajectories = {
            tid: all_trajectories.get(tid, [])
            for tid in track_ids
            if tid in all_trajectories
        }
    else:
        trajectories = all_trajectories

    return {
        "trajectories": trajectories,
    }


@router.post("/velocities", response_model=Dict[str, Any])
async def get_velocities(
    track_ids: Optional[List[int]] = None,
):
    """Get velocity vectors for tracked objects.

    Args:
        track_ids: Optional list of specific track IDs.

    Returns:
        Velocity vectors for requested objects.
    """
    global tracker

    if tracker is None:
        return {"velocities": {}}

    all_velocities = tracker.get_velocities()

    # Filter if specific IDs requested
    if track_ids is not None:
        velocities = {
            tid: all_velocities.get(tid, (0.0, 0.0))
            for tid in track_ids
            if tid in all_velocities
        }
    else:
        velocities = all_velocities

    return {
        "velocities": velocities,
    }


@router.post("/reset", response_model=Dict[str, Any])
async def reset_tracking():
    """Reset the tracker, clearing all objects and trajectories."""
    global tracker

    tracker = CentroidTracker()

    return {
        "message": "Tracker reset successfully",
        "total_tracked": 0,
    }