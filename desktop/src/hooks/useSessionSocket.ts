import { useCallback, useEffect, useRef, useState } from "react";
import { wsUrlForSession } from "../lib/api";
import type { WsEventType, WsMessage } from "../lib/types";

const RECONNECT_DELAY_MS = 2000;

export type SocketStatus = "connecting" | "open" | "closed";

export interface SessionSocket {
  status: SocketStatus;
  send: (type: WsEventType, payload?: Record<string, unknown>) => void;
}

/**
 * Subscribes to the backend session WebSocket, reconnects after a drop, and exposes send().
 * The handler is read through a ref, so changing it does not reconnect.
 */
export function useSessionSocket(
  sessionId: number | null,
  onMessage: (message: WsMessage) => void,
): SessionSocket {
  const [status, setStatus] = useState<SocketStatus>("closed");
  const handlerRef = useRef(onMessage);
  const socketRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    handlerRef.current = onMessage;
  }, [onMessage]);

  useEffect(() => {
    if (sessionId === null) {
      setStatus("closed");
      return;
    }

    let socket: WebSocket | null = null;
    let reconnectTimer: number | null = null;
    let disposed = false;

    const connect = (): void => {
      setStatus("connecting");
      socket = new WebSocket(wsUrlForSession(sessionId));
      socketRef.current = socket;
      socket.onopen = () => setStatus("open");
      socket.onmessage = (event: MessageEvent<string>) => {
        try {
          const parsed = JSON.parse(event.data) as WsMessage;
          handlerRef.current(parsed);
        } catch {
          // ignore malformed frames
        }
      };
      socket.onclose = () => {
        setStatus("closed");
        if (!disposed) {
          reconnectTimer = window.setTimeout(connect, RECONNECT_DELAY_MS);
        }
      };
    };

    connect();

    return () => {
      disposed = true;
      if (reconnectTimer !== null) window.clearTimeout(reconnectTimer);
      socketRef.current = null;
      socket?.close();
    };
  }, [sessionId]);

  const send = useCallback((type: WsEventType, payload: Record<string, unknown> = {}): void => {
    const socket = socketRef.current;
    if (socket === null || socket.readyState !== WebSocket.OPEN) return;
    socket.send(JSON.stringify({ type, payload }));
  }, []);

  return { status, send };
}
