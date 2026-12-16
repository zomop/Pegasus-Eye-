/* Event History Page for Pegasus Eye Dashboard */

import React, { useEffect, useState } from "react";
import { useSocket } from "../hooks/useSocket";

export const EventHistoryPage: React.FC = () => {
  const [events, setEvents] = useState<Array<{
    id: string;
    type: string;
    timestamp: string;
    description: string;
    details?: any;
  }>>([]);
  const { socket } = useSocket();

  useEffect(() => {
    // In full implementation, would listen for event WS events
    // socket.on("event:new", (event) => {
    //   setEvents(prev => [event, ...prev].slice(0, 100));
    // });
  }, [socket]);

  // Mock events for demonstration
  const mockEvents = [
    { id: "1", type: "detection", timestamp: "10:30 AM", description: "3 objects detected" },
    { id: "2", type: "tracking", timestamp: "10:29 AM", description: "Object #5 started moving" },
    { id: "3", type "motion", timestamp: "10:28 AM", description: "Motion detected in zone 2" },
  ];

  return (
    <div className="page">
      <h2 className="page-title">Event History</h2>

      <div style={{marginTop: '20px'}}>
        <h3>Recent Events ({events.length})</h3>

        {events.length > 0 ? (
          <ul style={{listStyle: 'none', padding: 0, margin: 0}}>
            {events.map((event) => (
              <li key={event.id} style={{
                padding: '8px 12px',
                margin: '4px 0',
                background: 'var(--bg-accent)',
                borderRadius: '4px',
                fontSize: '0.875rem',
                color: 'var(--text-secondary)',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center'
              }}>
                <span>
                  <strong>{event.type}</strong> at {event.timestamp}
                </span>
                <span style={{color: 'var(--text-muted)'}}>
                  {event.description}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <p style={{color: 'var(--text-muted)', margin: '20px 0'}}>
            No events recorded. Detection and tracking will generate events.
          </p>
        )}
      </div>

      <div style={{marginTop: '20px'}}>
        <button
          onClick={() => {/* Clear event history */}}
          style={{
            padding: '8px 16px', background: 'var(--bg-tertiary)',
            color: 'var(--text-secondary)', border: '1px solid var(--border-color)',
            borderRadius: '4px', cursor: 'pointer'
          }}>
          Clear History
        </button>
      </div>
    </div>
  );
};