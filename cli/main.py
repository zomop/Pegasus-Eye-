"""CLI for Pegasus Eye application.

Provides command-line interface for camera management,
object detection, tracking, and system status.
"""

from __future__ import annotations

import sys
import argparse
import asyncio

import cv2

from ...core.config import get_settings

from ...camera.camera_base import CameraFactory, USBCamera, CameraSource
from ...vision.blob_detector import BlobDetector
from ...vision.object_detector import ObjectDetector
from ...tracking.tracker import CentroidTracker
from ...intelligence.ai_manager import AIManager
from ...vision.motion_detector import MotionDetector


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="pegasus-eye",
        description="Pegasus Eye - AI-Powered Visual Intelligence & Object Tracking Platform",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Camera commands
    camera_parser = subparsers.add_parser("camera", help="Camera management commands")
    camera_subparsers = camera_parser.add_subparsers(dest="camera_command")

    # camera list
    list_parser = camera_subparsers.add_parser("list", help="List available camera sources")

    # camera start
    start_parser = camera_subparsers.add_parser("start", help="Start a camera source")
    start_parser.add_argument("--source", choices=["usb", "builtin", "ip", "rtsp", "file"],
                              required=True, help="Camera source type")
    start_parser.add_argument("--index", type=int, default=0, help="Device index")
    start_parser.add_argument("--url", default="", help="URL for IP/RTSP cameras")
    start_parser.add_argument("--file", default="", help="Path to video file")

    # camera stop
    stop_parser = camera_subparsers.add_parser("stop", help="Stop a camera")

    # camera status
    status_parser = camera_subparsers.add_parser("status", help="Get camera status")

    # Detect commands
    detect_parser = subparsers.add_parser("detect", help="Object detection commands")
    detect_subparsers = detect_parser.add_subparsers(dest="detect_command")

    # detect blob
    blob_parser = detect_subparsers.add_parser("blob", help="Detect blobs")
    blob_parser.add_argument("--min-area", type=float, default=100.0)
    blob_parser.add_argument("--max-area", type=float, default=10000.0)
    blob_parser.add_argument("--threshold", type=int, default=127)

    # detect objects
    obj_parser = detect_subparsers.add_parser("objects", help="Detect objects")
    obj_parser.add_argument("--confidence", type=float, default=0.5)
    obj_parser.add_argument("--classes", nargs="+", default=[],
                                help="Class names to detect")

    # Track commands
    track_parser = subparsers.add_parser("track", help="Tracking commands")
    track_subparsers = track_parser.add_subparsers(dest="track_command")

    # track update
    track_update = track_subparsers.add_parser("update", help="Update tracker")
    track_update.add_argument("--detections", nargs="+", type=float, default=[],
                              help="Detection centroids as x1 y1 x2 y2 ...")

    # track objects
    track_objects = track_subparsers.add_parser("objects", help="List tracked objects")

    # Track reset
    track_reset = track_subparsers.add_parser("reset", help="Reset tracker")

    # AI commands
    ai_parser = subparsers.add_parser("ai", help="AI analysis commands")
    ai_subparsers = ai_parser.add_subparsers(dest="ai_command")

    # analyze
    analyze_parser = ai_subparsers.add_parser("analyze", help="Analyze a scene")
    analyze_parser.add_argument("--prompt", default="Describe this scene.")
    analyze_parser.add_argument("--provider", choices=["gemini", "groq", "huggingface"],
                                default=None)

    # System status
    subparsers.add_parser("system", help="System status",
                          aliases=["status"])

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    settings = get_settings()

    if args.command == "camera":
        handle_camera_command(args)
    elif args.command == "detect":
        handle_detect_command(args)
    elif args.command == "track":
        handle_track_command(args)
    elif args.command == "ai":
        handle_ai_command(args)
    elif args.command == "system" or args.command == "status":
        handle_system_command()


def handle_camera_command(args):
    """Handle camera commands."""
    from ...camera.routes import list_camera_sources as list_sources

    if args.camera_command == "list":
        result = asyncio.run(list_sources())
        print(f"Available camera sources: {result}")
    elif args.camera_command == "start":
        source_map = {"usb": "usb", "builtin": "usb", "ip": "ip", "rtsp": "rtsp", "file": "file"}
        source = source_map.get(args.source, "usb")
        result = asyncio.run(
            start_camera(source, args.index, args.url, args.file)
        )
        print(f"Camera start result: {result}")
    elif args.camera_command == "stop":
        print("Stop camera command (implementation-specific)")
    elif args.camera_command == "status":
        print("Status command (implementation-specific)")


async def start_camera(source: str, index: int, url: str, filepath: str):
    """Start a camera source from CLI."""
    from ...camera.camera_base import CameraFactory, CameraSource

    source_enum = CameraSource(source)
    factory = CameraFactory()
    camera = factory.create_camera(source_enum, index=index, url=url, filepath=filepath)
    success = camera.initialize()

    if not success:
        return {"success": False, "error": camera.status.error}

    camera_id = f"{source}_{index}"
    return {
        "success": True,
        "camera_id": camera_id,
        "info": camera.info,
        "status": camera.status,
    }


def handle_detect_command(args):
    """Handle detect commands."""
    import numpy as np

    if args.detect_command == "blob":
        # Read from webcam
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            print("Error: Could not open webcam")
            return

        ret, frame = cap.read()
        cap.release()

        if not ret:
            print("Error: Could not grab frame")
            return

        # Decode and detect
        from ...vision.blob_detector import BlobDetector
        detector = BlobDetector(
            min_area=args.min_area,
            max_area=args.max_area,
            threshold=args.threshold,
        )

        results = detector.detect(frame)
        print(f"Blob detection results: {len(results)} blobs found")

        for i, result in enumerate(results):
            print(f"  Blob {i+1}: centroid={result.centroid}, "
                  f"area={result.area:.1f}, bbox={result.bbox}")

    elif args.detect_command == "objects":
        # Read from webcam
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            print("Error: Could not open webcam")
            return

        ret, frame = cap.read()
        cap.release()

        if not ret:
            print("Error: Could not grab frame")
            return

        # Detect objects
        from ...vision.object_detector import ObjectDetector
        detector = ObjectDetector(
            confidence_threshold=args.confidence,
        )

        result: ObjectDetectionResult = detector.detect(frame)
        print(f"Object detection: {len(result.detections)} objects found "
              f"in {result.inference_time_ms:.1f}ms")

        for i, det in enumerate(result.detections):
            print(f"  Object {i+1}: {det.class_name} "
                  f"(confidence: {det.confidence:.2f}, "
                  f"bbox: {det.bbox}, "
                  f"centroid: {det.centroid})")


def handle_track_command(args):
    """Handle tracking commands."""
    from ...tracking.tracker import CentroidTracker

    if args.track_command == "update":
        # Parse detections
        detections = []
        if args.detections:
            # Parse as list of [x, y] pairs
            for i in range(0, len(args.detections), 2):
                if i + 1 < len(args.detections):
                    detections.append((args.detections[i],
                                      args.detections[i + 1]))

        # Update tracker
        tracker = CentroidTracker()
        tracked = tracker.update(detections)
        print(f"Tracking update: {len(tracked)} objects tracked")

        for track_id, obj in tracker.get_tracked_objects().items():
            print(f"  Track {track_id}: position={obj.last_position}, "
                  f"trajectory points={len(obj.trajectory)}")

    elif args.track_command == "objects":
        tracker = CentroidTracker()
        objects = tracker.get_tracked_objects()
        print(f"Tracked objects: {len(objects)}")

        for track_id, obj in objects.items():
            print(f"  Track {track_id}: last_position={obj.last_position}, "
                  f"disappeared={obj.disappeared}")

    elif args.track_command == "reset":
        tracker = CentroidTracker()
        print("Tracker reset successfully")


def handle_ai_command(args):
    """Handle AI commands."""
    from ...intelligence.ai_manager import AIManager

    manager = AIManager()

    if args.ai_command == "analyze":
        # Read from webcam
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            print("Error: Could not open webcam")
            return

        ret, frame = cap.read()
        cap.release()

        if not ret:
            print("Error: Could not grab frame")
            return

        # Encode frame as JPEG
        import numpy as np
        ret, buffer = cv2.imencode('.jpg', frame)
        frame_data = buffer.tobytes()

        # Analyze scene
        result = manager.analyze_with_fallback(
            frame_data, args.prompt
        )

        if result.success:
            print(f"AI Analysis ({result.provider}): {result.text}")
        else:
            print(f"AI Analysis failed: {result.error}")
            print("(This is expected if no AI API keys are configured)")


def handle_system_command():
    """Handle system status command."""
    from ...core.config import get_settings

    settings = get_settings()
    print("Pegasus Eye System Status")
    print("=" * 40)
    print(f"Environment: {settings.app_env}")
    print(f"Debug mode: {settings.debug}")
    print(f"Camera width: {settings.camera_width}")
    print(f"Camera height: {settings.camera_height}")
    print(f"Camera FPS: {settings.camera_fps}")
    print(f"Database: {settings.database_url}")
    print()
    print("Vision Modules:")
    print("  - Blob detection: Available")
    print("  - Object detection: Available (COSS / YOLO)")
    print("  - Multi-object tracking: Available")
    print("  - Motion detection: Available")
    print()
    print("AI Providers:")
    available = manager.get_available_providers()
    print(f"  - Configured providers: {', '.join(available) if available else 'None'}")
    print(f"  - Can operate without AI key: {len(available) == 0}")


if __name__ == "__main__":
    main()