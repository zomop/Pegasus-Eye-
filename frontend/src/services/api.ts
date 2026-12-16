/* API Service for Pegasus Eye Frontend */

import axios from "axios";

const api = axios.create({
  baseURL: "http://localhost:8000/api/v1",
  timeout: 30000,
  withCredentials: true,
});

// Add authorization header if token available
api.interceptors.request.use(
  (config) => {
    const token = typeof window !== "undefined" ? localStorage.getItem("token") : null;
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

export const cameraAPI = {
  listSources: () => api.get("/camera/sources"),
  start: (cameraData: any) => api.post("/camera/start", cameraData),
  stop: (cameraId: string) => api.post(`/camera/stop/${cameraId}`),
  status: (cameraId: string) => api.get(`/camera/status/${cameraId}`),
};

export const visionAPI = {
  detectBlob: (frameData: Blob, options: any) =>
    api.post("/vision/blob/detect", frameData, {
      headers: { "Content-Type": "multipart/form-data" },
    }),
  detectObject: (frameData: Blob, options: any) =>
    api.post("/vision/object/detect", frameData, {
      headers: { "Content-Type": "multipart/form-data" },
    }),
  detectMotion: (frameData: Blob, options: any) =>
    api.post("/vision/motion/detect", frameData, {
      headers: { "Content-Type": "multipart/form-data" },
    }),
};

export const trackingAPI = {
  update: (detections: any) => api.post("/tracking/update", detections),
  getObjects: () => api.get("/tracking/objects"),
  getTrajectories: (trackIds?: number[]) =>
    api.get(`/tracking/trajectories?track_ids=${trackIds?.join(",")}`),
  getVelocities: (trackIds?: number[]) =>
    api.get(`/tracking/velocities?track_ids=${trackIds?.join(",")}`),
  reset: () => api.post("/tracking/reset"),
};

export const intelligenceAPI = {
  analyze: (frameData: Blob, prompt: string, provider?: string) =>
    api.post("/intelligence/analyze", frameData, {
      headers: { "Content-Type": "multipart/form-data" },
    }),
  summarizeDetections: (detections: any, prompt: string) =>
    api.post("/intelligence/summarize-detections", {
      detections,
      prompt,
    }),
  getProviders: () => api.get("/intelligence/providers"),
  setConfig: (config: any) => api.post("/intelligence/providers/config", config),
};

export const systemAPI = {
  getStatus: () => api.get("/health"),
};

export default api;