/* Camera Sources Page for Pegasus Eye Dashboard */

import React, { useEffect, useState } from "react";
import { useSocket } from "../hooks/useSocket";

export const CameraSourcesPage: React.FC = () => {
  const [cameras, setCameras] = useState<Array<{
    id: string;
    name: string;
    source: string;
    status: string;
    resolution: string;
  }>>([]);
  const { socket } = useSocket();

  useEffect(() => {
    // Initial camera discovery
    const discoverCameras = async () => {
      // In full implementation, would call API endpoint
      // const result = await fetch("/api/v1/camera/sources");
      // setCameras(result.available_sources);
      
      // Mock data for now
      setCameras([
        { id: "usb_0", name: "Built-in Camera", source: "usb", status: "available", resolution: "1280x720" },
        { id: "ip_1", name: "Office IP Cam", source: "ip", status: "configured", resolution: "1920x1080" },
      ]);
    };

    discoverCameras();

    // Listen for camera addition/removal events
    if (socket) {
      // socket.on("camera:added", ...)
      // socket.on("camera:removed", ...)
    }
  }, [socket]);

  return (
    <div className="page">
      <h2 className="page-title">Camera Sources</h2>

      <div className="counters">
        <div className="counter-card">
          <div className="label">Available</div>
          <div className="value">{cameras.filter(c => c.status === "available").length}</div>
        </div>
        <div className="counter-card">
          <div className="label">Configured</div>
          <div className="value">{cameras.filter(c => c.status === "configured").length}</div>
        </div>
      </div>

      <div className="camera-preview">
        <video autoPlay playsInline ref={undefined} />
        <div className="overlay">
          <p>No camera selected</p>
        </div>
      </div>

      <div style={{marginTop: '20px'}}>
        <button style={{padding: '10px 20px', background: 'var(--accent-cyan)', color: 'var(--bg-primary)', border: 'none', borderRadius: '4px', cursor: 'pointer'}}>
          Add Camera Source
        </button>
      </div>
    </div>
  );
};