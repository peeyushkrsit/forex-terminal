import { useEffect, useRef, useState, useCallback } from 'react';

interface UseWebSocketOptions {
  onMessage?: (data: unknown) => void;
  reconnectInterval?: number;
  maxRetries?: number;
}

interface UseWebSocketReturn {
  isConnected: boolean;
  lastMessage: unknown;
  disconnect: () => void;
  reconnect: () => void;
}

/**
 * Hook for a WebSocket connection with automatic reconnection.
 */
export function useWebSocket(
  url: string,
  options: UseWebSocketOptions = {},
): UseWebSocketReturn {
  const { onMessage, reconnectInterval = 3000, maxRetries = 10 } = options;

  const wsRef = useRef<WebSocket | null>(null);
  const retriesRef = useRef(0);
  const mountedRef = useRef(true);

  const [isConnected, setIsConnected] = useState(false);
  const [lastMessage, setLastMessage] = useState<unknown>(null);

  const connect = useCallback(() => {
    if (!mountedRef.current) return;

    const ws = new WebSocket(url);
    wsRef.current = ws;

    ws.onopen = () => {
      if (!mountedRef.current) return;
      setIsConnected(true);
      retriesRef.current = 0;
    };

    ws.onmessage = (event) => {
      if (!mountedRef.current) return;
      try {
        const parsed = JSON.parse(event.data as string);
        setLastMessage(parsed);
        onMessage?.(parsed);
      } catch {
        setLastMessage(event.data);
        onMessage?.(event.data);
      }
    };

    ws.onerror = () => {
      if (!mountedRef.current) return;
      setIsConnected(false);
    };

    ws.onclose = () => {
      if (!mountedRef.current) return;
      setIsConnected(false);
      if (retriesRef.current < maxRetries) {
        retriesRef.current += 1;
        setTimeout(connect, reconnectInterval);
      }
    };
  }, [url, onMessage, reconnectInterval, maxRetries]);

  useEffect(() => {
    mountedRef.current = true;
    connect();
    return () => {
      mountedRef.current = false;
      wsRef.current?.close();
    };
  }, [connect]);

  const disconnect = useCallback(() => {
    mountedRef.current = false;
    wsRef.current?.close();
    setIsConnected(false);
  }, []);

  const reconnect = useCallback(() => {
    wsRef.current?.close();
    retriesRef.current = 0;
    mountedRef.current = true;
    connect();
  }, [connect]);

  return { isConnected, lastMessage, disconnect, reconnect };
}
