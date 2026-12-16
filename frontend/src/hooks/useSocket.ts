import { useEffect, useRef } from "react";

export const useSocket = () => {
  const socketRef = useRef<WebSocket | null>(null);
  const [connected, setConnected] = useState<boolean>(false);

  useEffect(() => {
    const socket = new WebSocket("ws://localhost:8000/ws");

    socketRef.current = socket;

    socket.onopen = () => {
      setConnected(true);
    };

    socket.onclose = () => {
      setConnected(false);
    };

    socket.onmessage = (event) => {
      // Handle incoming messages
      // const data = JSON.parse(event.data);
    };

    return () => {
      socket.close();
    };
  }, []);

  return { socket: socketRef.current, connected };
};