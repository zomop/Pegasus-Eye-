/* System Configuration Page for Pegasus Eye Dashboard */

import React, { useEffect, useState } from "react";

export const SystemConfigurationPage: React.FC = () => {
  const [config, setConfig] = useState<Record<string, any>>({
    camera: {
      width: 640,
      height: 480,
      fps: 30,
    },
    vision: {
      blob_min_area: 100,
      blob_max_area: 10000,
      object_confidence: 0.5,
    },
    tracking: {
      max_disappeared: 50,
      max_distance: 50,
    },
    ai: {
      provider: "local",
      enabled: false,
    },
  });

  const handleChange = (e: React.ChangeEvent<any>) => {
    const { name, value, type } = e.target;
    setConfig(prev => ({
      ...prev,
      [name]: type === "number" ? parseFloat(value) : value,
    }));
  };

  const saveConfig = async () => {
    // In full implementation, would save to backend
    // await fetch("/api/v1/config", {
    //   method: "POST",
    //   body: JSON.stringify(config),
    // });
    console.log("Configuration saved:", config);
    alert("Configuration saved successfully");
  };

  return (
    <div className="page">
      <h2 className="page-title">System Configuration</h2>

      <div style={{marginBottom: '20px'}}>
        <h3>Camera Settings</h3>

        <div style={{marginBottom: '12px'}}>
          <label style={{display: 'block', marginBottom: '4px', color: 'var(--text-secondary)'}}>
            Camera Width:
            <input
              type="number"
              name="camera_width"
              value={config.camera.width}
              onChange={handleChange}
              style={{width: '100%', padding: '6px', borderRadius: '4px', border: '1px solid var(--border-color)'}
            />
          </label>
          <label style={{display: 'block', marginBottom: '4px', marginTop: '8px', color: 'var(--text-secondary)'}}>
            Camera Height:
            <input
              type="number"
              name="camera_height"
              value={config.camera.height}
              onChange={handleChange}
              style={{width: '100%', padding: '6px', borderRadius: '4px', border: '1px solid var(--border-color)'}
            />
          </label>
          <label style={{display: 'block', marginBottom: '4px', marginTop: '8px', color: 'var(--text-secondary)'}}>
            Camera FPS:
            <input
              type="number"
              name="camera_fps"
              value={config.camera.fps}
              onChange={handleChange}
              style={{width: '100%', padding: '6px', borderRadius: '4px', border: '1px solid var(--border-color)'}
            />
          </label>
        </div>
      </div>

      <div style={{marginBottom: '20px'}}>
        <h3>Vision Settings</h3>

        <div style={{marginBottom: '12px'}}>
          <label style={{display: 'block', marginBottom: '4px', color: 'var(--text-secondary)'}}>
            Blob Min Area:
            <input
              type="number"
              name="blob_min_area"
              value={config.vision.blob_min_area}
              onChange={handleChange}
              style={{width: '100%', padding: '6px', borderRadius: '4px', border: '1px solid var(--border-color)'}
            />
          </label>
          <label style={{display: 'block', marginBottom: '4px', marginTop: '8px', color: 'var(--text-secondary)'}}>
            Blob Max Area:
            <input
              type="number"
              name="blob_max_area"
              value={config.vision.blob_max_area}
              onChange={handleChange}
              style={{width: '100%', padding: '6px', borderRadius: '4px', border: '1px solid var(--border-color)'}
            />
          </label>
        </div>

        <div style={{marginBottom: '12px'}}>
          <label style={{display: 'block', marginBottom: '4px', color: 'var(--text-secondary)'}}>
            Object Confidence Threshold:
            <input
              type="number"
              name="object_confidence"
              min="0.1" max="1" step="0.1"
              value={config.vision.object_confidence}
              onChange={handleChange}
              style={{width: '100%', padding: '6px', borderRadius: '4px', border: '1px solid var(--border-color)'}
            />
          </label>
        </div>
      </div>

      <div style={{marginBottom: '20px'}}>
        <h3>Tracking Settings</h3>

        <div style={{marginBottom: '12px'}}>
          <label style={{display: 'block', marginBottom: '4px', color: 'var(--text-secondary)'}}>
            Max Disappeared Frames:
            <input
              type="number"
              name="max_disappeared"
              value={config.tracking.max_disappeared}
              onChange={handleChange}
              style={{width: '100%', padding: '6px', borderRadius: '4px', border: '1px solid var(--border-color)'}
            />
          </label>
        </div>

        <div style={{marginBottom: '12px'}}>
          <label style={{display: 'block', marginBottom: '4px', color: 'var(--text-secondary)'}}>
            Max Distance (px):
            <input
              type="number"
              name="max_distance"
              value={config.tracking.max_distance}
              onChange={handleChange}
              style={{width: '100%', padding: '6px', borderRadius: '4px', border: '1px solid var(--border-color)'}
            />
          </label>
        </div>
      </div>

      <div style={{marginBottom: '20px'}}>
        <h3>AI Provider Settings</h3>

        <div style={{marginBottom: '12px'}}>
          <label style={{display: 'block', marginBottom: '4px', color: 'var(--text-secondary)'}}>
            AI Provider:
            <select
              name="ai_provider"
              value={config.ai.provider}
              onChange={handleChange}
              style={{width: '100%', padding: '6px', borderRadius: '4px', border: '1px solid var(--border-color)'}
            >
              <option value="local">Local Computer Vision (default)</option>
              <option value="gemini">Google Gemini</option>
              <option value="groq">Groq</option>
              <option value="huggingface">Hugging Face</option>
            </select>
          </label>
        </div>

        <div style={{marginBottom: '12px'}}>
          <label style={{display: 'block', marginBottom: '4px', color: 'var(--text-secondary)'}}>
            AI Enabled:
            <select
              name="ai_enabled"
              value={config.ai.enabled ? "true" : "false"}
              onChange={handleChange}
              style={{width: '100%', padding: '6px', borderRadius: '4px', border: '1px solid var(--border-color)'}
            >
              <option value="true">Yes</option>
              <option value="false">No</option>
            </select>
          </label>
        </div>
      </div>

      <div style={{textAlign: 'right', marginTop: '30px'}}>
        <button
          onClick={saveConfig}
          style={{
            padding: '10px 20px', background: 'var(--accent-cyan)',
            color: 'var(--bg-primary)', border: 'none',
            borderRadius: '4px', cursor: 'pointer'
          }}>
          Save Configuration
        </button>
      </div>
    </div>
  );
};