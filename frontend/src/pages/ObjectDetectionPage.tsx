/* Object Detection Page for Pegasus Eye Dashboard */

import React, { useEffect, useState } from "react";
import { useSocket } from "../hooks/useSocket";

export const ObjectDetectionPage: React.FC = () => {
  const [detections, setDetections] = useState<Array<{
    className: string;
    confidence: number;
    bbox: [number, number, number, number];
    centroid: [number, number];
  }>>([]);
  const [confidence, setConfidence] = useState(0.5);
  const { socket } = useSocket();

  useEffect(() => {
    // In full implementation, would connect to detection WS events
    // socket.on("detection:updated", (newDetections) => {
    //   setDetections(newDetections);
    // });
  }, [socket]);

  const handleDetect = async () => {
    // In full implementation, would call detection API
    // const result = await fetch("/api/v1/vision/detect/objects", {
    //   method: "POST",
    //   body: JSON.stringify({ confidence_threshold: confidence }),
    // });
    // setDetections(result.detections);
  };

  return (
    <div className="page">
      <h2 className="page-title">Object Detection</h2>

      <div style={{marginBottom: '15px'}}>
        <label style={{display: 'block', marginBottom: '5px', color: 'var(--text-secondary)'}}>
          Confidence Threshold:
          <input
            type="range"
            min="0.1" max="1" step="0.1"
            value={confidence}
            onChange={(e) => setConfidence(parseFloat(e.target.value))}
            style={{width: '100%'}}
          />
        </label>
        <span style={{marginLeft: '10px', color: 'var(--text-secondary)'}}>
          {confidence.toFixed(2)}
        </span>
      </div>

      <button
        onClick={handleDetect}
        style={{
          padding: '8px 16px', background: 'var(--accent-cyan)',
          color: 'var(--bg-primary)', border: 'none',
          borderRadius: '4px', cursor: 'pointer', marginBottom: '15px'
        }}
      >
        Detect Objects
      </button>

      {detections.length > 0 ? (
        <div style={{marginTop: '20px'}}>
          <h3>Detected Objects ({detections.length})</h3>
          <ul style={{listStyle: 'none', padding: 0}}>
            {detections.map((det, i) => (
              <li key={i} style={{
                padding: '8px', background: 'var(--bg-tertiary)',
                borderRadius: '4px', marginBottom: '8px'
              }}>
                <span style={{fontWeight: 'bold', color: 'var(--accent-cyan)'}}>
                  {det.className}
                </span>
                <span style={{color: 'var(--text-secondary)'}}> (
                  {det.confidence.toFixed(2)}
                </span>
                <span style={{marginLeft: '20px', color: 'var(--text-secondary)'}}>
                  bbox: {det.bbox.map(b => b.toFixed(0)).join(', ')}
                </span>
                <span style={{marginLeft: '40px', color: 'var(--text-secondary)'}}>
                  centroid: {det.centroid.map(c => c.toFixed(0)).join(', ')}
                </span>
              </li>
            ))}
          </ul>
        </div>
      ) : (
        <p style={{color: 'var(--text-muted)', margin: '20px 0'}}>
          No objects detected. Click "Detect Objects" to start.
        </p>
      )}
    </div>
  );
};