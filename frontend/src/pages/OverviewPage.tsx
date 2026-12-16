/* Overview Page for Pegasus Eye Dashboard */

import React, { useEffect, useState } from "react";
import { useSocket } from "../hooks/useSocket";
import { getAnalysisInfo } from "../services/api";

export const OverviewPage: React.FC = () => {
  const [systemHealth, setSystemHealth] = useState<Record<string, any>>({});
  const [aiStatus, setAiStatus] = useState<Record<string, any>>({});
  const { socket } = useSocket();

  useEffect(() => {
    // Request system health info
    // In a full implementation, this would use the API
    const init = async () => {
      try {
        // Could poll API or subscribe to WS events
        setSystemHealth({
          cameras: 0,
          fps: 0,
          objects_tracked: 0,
          events_today: 0,
        });
        setAiStatus({
          provider: "local",
          status: "operational",
        });
      } catch (e) {
        console.error("Failed to init overview:", e);
      }
    };

    init();

    // Subscribe to system health WS events if available
    if (socket) {
      // Listen for health updates
    }
  }, [socket]);

  return (
    <div className="page">
      <h2 className="page-title">Overview</h2>

      <div className="counters">
        <div className="counter-card">
          <div className="label">Cameras Active</div>
          <div className="value">0</div>
        </div>
        <div className="counter-card">
          <div className="label">FPS</div>
          <div className="value">0</div>
        </div>
        <div className="counter-card">
          <div className="label">Objects Tracked</div>
          <div className="value">0</div>
        </div>
        <div className="counter-card">
          <div className="label">Events Today</div>
          <div className="value">0</div>
        </div>
      </div>

      <div className="ai-panel">
        <div className="label">AI Status</div>
        <div>{aiStatus.provider || "Local CV"}</div>
      </div>

      <div className="health-item">
        <span>Camera Connection</span>
        <span className={aiStatus.status === "operational" ? "good" : "bad"}>
          {"OK"}
        </span>
      </div>
    </div>
  );
};