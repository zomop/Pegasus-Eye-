/* Main Application Component for Pegasus Eye Dashboard */

import React from "react";
import { BrowserRouter as Router, Routes, Route, Link } from "react-router-dom";
import "./index.css";

// Page imports
import { OverviewPage } from "./pages/OverviewPage";
import { CameraSourcesPage } from "./pages/CameraSourcesPage";
import { LiveVisionPage } from "./pages/LiveVisionPage";
import { ObjectDetectionPage } from "./pages/ObjectDetectionPage";
import { TrackingAnalyticsPage } from "./pages/TrackingAnalyticsPage";
import { AI IntelligencePage } from "./pages/AI IntelligencePage";
import { EventHistoryPage } from "./pages/EventHistoryPage";
import { SystemConfigurationPage } from "./pages/SystemConfigurationPage";

const App: React.FC = () => {
  return (
    <Router>
      <div className="app-shell">
        {/* Sidebar */}
        <aside className="sidebar">
          <div className="sidebar-header">Pegasus Eye</div>
          
          <nav className="sidebar-nav">
            <Link to="/" style={{textDecoration: 'none'}}>
              <button style={{color: 'var(--accent-cyan)', fontWeight: '600'}}>
                Overview
              </button>
            </Link>
            <button onClick={() => {}}>Camera Sources</button>
            <Link to="/live-vision" style={{textDecoration: 'none'}}>
              <button>Live Vision</button>
            </Link>
            <Link to="/object-detection" style={{textDecoration: 'none'}}>
              <button>Object Detection</button>
            </Link>
            <Link to="/tracking-analytics" style={{textDecoration: 'none'}}>
              <button>Tracking Analytics</button>
            </Link>
            <Link to="/ai-intelligence" style={{textDecoration: 'none'}}>
              <button>AI Intelligence</button>
            </Link>
            <Link to="/event-history" style={{textDecoration: 'none'}}>
              <button>Event History</button>
            </Link>
            <Link to="/system-config" style={{textDecoration: 'none'}}>
              <button>System Configuration</button>
            </Link>
          </nav>
        </aside>

        {/* Main content */}
        <main className="main-content">
          <header className="page-header">
            <h1 className="page-title">Pegasus Eye</h1>
            <small>AI-Powered Visual Intelligence & Object Tracking</small>
          </header>

          <Routes>
            <Route path="/" element={<OverviewPage />} />
            <Route path="/camera-sources" element={<CameraSourcesPage />} />
            <Route path="/live-vision" element={<LiveVisionPage />} />
            <Route path="/object-detection" element={<ObjectDetectionPage />} />
            <Route path="/tracking-analytics" element={<TrackingAnalyticsPage />} />
            <Route path="/ai-intelligence" element={<AI IntelligencePage />} />
            <Route path="/event-history" element={<EventHistoryPage />} />
            <Route path="/system-config" element={<SystemConfigurationPage />} />
          </Routes>
        </main>
      </div>
    </Router>
  );
};

export default App;