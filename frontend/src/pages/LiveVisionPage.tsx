/* Live Vision Page for Pegasus Eye Dashboard */

import React, { useEffect, useState } from "react";
import { useSocket } from "../hooks/useSocket";

export const LiveVisionPage: React.FC = () => {
  const [fps, setFps] = useState(0);
  const [cameraActive, setCameraActive] = useState(false);
  const { socket } = useSocket();
  const [videoSrc, setVideoSrc] = useState<string>("");

  useEffect(() => {
    let fpsInterval: NodeJS.Timeout;
    let frameCount = 0;
    let lastTime = Date.now();

    fpsInterval = setInterval(() => {
      setFps(frameCount);
      frameCount = 0;
    }, 1000);

    // Subscribe to frame updates via WebSocket
    if (socket) {
      // socket.on("frame:received", (frameData) => {
      //   frameCount++;
      // });
    }

    return () => {
      clearInterval(fpsInterval);
    };
  }, [socket]);

  useEffect(() => {
    // Initialize camera preview
    const video = document.querySelector('video') as HTMLVideoElement;
    if (video) {
      // In full implementation, would connect to WS stream
      video.src = videoSrc;
    }
  }, [videoSrc]);

  return (
    <div className="page">
      <h2 className="page-title">Live Vision</h2>

      <div className="fps-indicator">
        FPS: {fps}
      </div>

      <div className="camera-preview">
        <video
          autoPlay
          playsInline
          style={{ width: '100%', height: '500px' }}
          ref={undefined}
        />
        <div className="overlay">
          <div style={{
            position: 'absolute', top: '10px', left: '10px',
            background: 'rgba(0,0,0,0.5)', color: 'var(--accent-cyan)',
            padding: '8px 12px', borderRadius: '4px', fontSize: '0.875rem'
          }}>
            Live Feed
          </div>
        </div>
      </div>

      <div style={{marginTop: '20px'}}>
        <button
          onClick={() => setCameraActive(!cameraActive)}
          style={{
            padding: '10px 20px', background: cameraActive ? 'var(--accent-cyan)' : 'var(--bg-tertiary)',
            color: cameraActive ? 'var(--bg-primary)' : 'var(--text-secondary)',
            border: 'none', borderRadius: '4px', cursor: 'pointer'
          }}>
          {cameraActive ? "Stop Camera" : "Start Camera"}
        </button>
      </div>
    </div>
  );
};