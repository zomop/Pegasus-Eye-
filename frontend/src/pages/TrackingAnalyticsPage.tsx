/* Tracking Analytics Page for Pegasus Eye Dashboard */

import React, { useEffect, useState } from "react";
import { useSocket } from "../hooks/useSocket";

export const TrackingAnalyticsPage: React.FC = () => {
  const [trackedObjects, setTrackedObjects] = useState<Record<string, any>>({});
  const [trajectories, setTrajectories] = useState<Record<string, any>>({});
  const [velocities, setVelocities] = useState<Record<string, any>>({});
  const { socket } = useSocket();

  useEffect(() => {
    // In full implementation, would track WS events
    // socket.on("track:updated", (data) => {
    //   setTrackedObjects(data.tracked_objects);
    //   setTrajectories(data.trajectories);
    //   setVelocities(data.velocities);
    // });
  }, [socket]);

  return (
    <div className="page">
      <h2 className="page-title">Tracking Analytics</h2>

      <div style={{marginTop: '20px'}}>
        <h3>Tracked Objects</h3>
        
        {Object.keys(trackedObjects).length > 0 ? (
          <div style={{overflowX: 'auto'}}>
            <table style={{width: '100%', borderCollapse: 'collapse', marginTop: '10px'}}>
              <thead>
                <tr style={{color: 'var(--text-secondary)'}}>
                  <th style={{padding: '8px', border: '1px solid var(--border-color)'}}>ID</th>
                  <th style={{padding: '8px', border: '1px solid var(--border-color)'}}>Position</th>
                  <th style={{padding: '8px', border: '1px solid var(--border-color)'}}>Trajectory Points</th>
                  <th style={{padding: '8px', border: '1px solid var(--border-color)'}}>Velocity</th>
                  <th style={{padding: '8px', border: '1px solid var(--border-color)'}}>Status</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(trackedObjects).map(([id, obj]) => (
                  <tr key={id} style={{
                    background: 'var(--bg-tertiary)', color: 'var(--text-primary)',
                    borderBottom: '1px solid var(--border-color)'
                  }}>
                    <td style={{padding: '8px', border: '1px solid var(--border-color)'}}>{id}</td>
                    <td style={{padding: '8px', border: '1px solid var(--border-color)'}}>
                      {JSON.stringify(obj.last_position)}
                    </td>
                    <td style={{padding: '8px', border: '1px solid var(--border-color)'}}>
                      {obj.trajectory_length || 0}
                    </td>
                    <td style={{padding: '8px', border: '1px solid var(--border-color)'}}>
                      {JSON.stringify(obj.velocity || [0, 0])}
                    </td>
                    <td style={{padding: '8px', border: '1px solid var(--border-color)'}}>
                      {obj.disappeared ? "Lost" : "Active"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p style={{color: 'var(--text-muted)', margin: '20px 0'}}>
            No objects being tracked. Start detection and tracking to see results.
          </p>
        )}
      </div>

      <div style={{marginTop: '20px', marginBottom: '20px'}}>
        <h3>Trajectory Visualization</h3>
        <p style={{color: 'var(--text-muted)', fontSize: '0.875rem'}}>
          Trajectories show the movement paths of tracked objects across frames.
          Lines connect consecutive position points, with the most recent
          position highlighted.
        </p>
      </div>

      <div style={{marginTop: '20px'}}>
        <button
          onClick={() => {
            // Reset tracking
            // if (socket) socket.emit("track:reset");
          }}
          style={{
            padding: '8px 16px', background: 'var(--bg-tertiary)',
            color: 'var(--text-secondary)', border: '1px solid var(--border-color)',
            borderRadius: '4px', cursor: 'pointer'
          }}>
          Reset Tracking
        </button>
      </div>
    </div>
  );
};