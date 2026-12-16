/* AI Intelligence Page for Pegasus Eye Dashboard */

import React, { useEffect, useState } from "react";
import { useSocket } from "../hooks/useSocket";

export const AI IntelligencePage: React.FC = () => {
  const [aiProvider, setAiProvider] = useState<string>("local");
  const [analysisText, setAnalysisText] = useState<string>("");
  const [isAnalyzing, setIsAnalyzing] = useState<boolean>(false);
  const [providerOptions, setProviderOptions] = useState<Array<{
    value: string;
    label: string;
    enabled: boolean;
  }>>([]);
  const { socket } = useSocket();

  useEffect(() => {
    // Initialize provider options
    const initProviders = () => {
      const options = [
        { value: "local", label: "Local Computer Vision", enabled: true },
        { value: "gemini", label: "Google Gemini", enabled: false },
        { value: "groq", label: "Groq", enabled: false },
        { value: "huggingface", label: "Hugging Face", enabled: false },
      ];
      setProviderOptions(options);
    };

    initProviders();
  }, []);

  const switchProvider = async (provider: string) => {
    setAiProvider(provider);
    setIsAnalyzing(true);

    try {
      // In full implementation, would call API to configure provider
      // const result = await fetch("/api/v1/intelligence/providers/config", {
      //   method: "POST",
      //   body: JSON.stringify({ provider, api_key: ..., model_name: ... }),
      // });
      // setAiProvider(provider);
      
      // Mock analysis for now
      setAnalysisText(`Analysis using ${provider} provider would appear here.`);
    } catch (e) {
      console.error("AI analysis failed:", e);
      setAnalysisText("AI analysis failed. Check provider configuration.");
    } finally {
      setIsAnalyzing(false);
    }
  };

  const analyzeFrame = async () => {
    setIsAnalyzing(true);
    setAnalysisText("Analyzing frame...");

    try {
      // In full implementation, would send frame to AI service
      // const formData = new FormData();
      // formData.append("frame", frameFile);
      // formData.append("prompt", analysisPrompt);
      // const result = await fetch("/api/v1/intelligence/analyze", {
      //   method: "POST",
      //   body: formData,
      // });
      // setAnalysisText(result.text);
    } catch (e) {
      console.error("Frame analysis failed:", e);
      setAnalysisText("Analysis failed. Please check AI provider configuration.");
    } finally {
      setIsAnalyzing(false);
    }
  };

  return (
    <div className="page">
      <h2 className="page-title">AI Intelligence</h2>

      <div style={{marginBottom: '20px'}}>
        <label style={{display: 'block', marginBottom: '8px', color: 'var(--text-secondary)'}}>
          Select AI Provider:
        </label>
        <div style={{display: 'grid', gap: '8px'}}>
          {providerOptions.map((opt) => (
            <button
              key={opt.value}
              onClick={() => switchProvider(opt.value)}
              style={{
                padding: '8px 12px',
                background: opt.enabled ? 'var(--accent-cyan)' : 'var(--bg-accent)',
                color: opt.enabled ? 'var(--bg-primary)' : 'var(--text-muted)',
                border: 'none', borderRadius: '4px', cursor: opt.enabled ? 'pointer' : 'default',
                fontSize: '0.875rem'
              }}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      <div style={{marginBottom: '20px'}}>
        <button
          onClick={analyzeFrame}
          disabled={isAnalyzing}
          style={{
            padding: '10px 16px',
            background: isAnalyzing ? 'var(--bg-accent)' : 'var(--accent-cyan)',
            color: isAnalyzing ? 'var(--text-muted)' : 'var(--bg-primary)',
            border: 'none', borderRadius: '4px', cursor: isAnalyzing ? 'default' : 'pointer',
            fontSize: '0.875rem'
          }}>
          {isAnalyzing ? "Analyzing..." : "Analyze Frame"}
        </button>
      </div>

      {analysisText && (
        <div style={{
          marginTop: '20px', padding: '15px',
          background: 'var(--bg-tertiary)', borderRadius: '4px',
          border: '1px solid var(--border-color)'
        }}>
          <h3>Analysis Result</h3>
          <p style={{color: 'var(--text-primary)', whiteSpace: 'pre-wrap'}}>
            {analysisText}
          </p>
        </div>
      )}

      <div style={{marginTop: '20px'}}>
        <p style={{color: 'var(--text-muted)', fontSize: '0.875rem'}}>
          Note: Local computer vision provides continuous processing without
          API keys. AI providers are used for periodic scene analysis and
          natural-language queries about processed scenes.
        </p>
      </div>
    </div>
  );
};