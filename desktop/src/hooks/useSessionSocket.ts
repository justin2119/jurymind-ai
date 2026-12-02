import { useEffect, useRef, useState } from "react";
import { wsUrlForSession } from "../lib/api";
import type { WsMessage } from "../lib/types";

const RECONNECT_DELAY_MS = 2000;

export type SocketStatus = "connecting" | "open" | "closed";

/**
 * Subscribes to the backend session WebSocket and reconnects after a drop.
 * The handler is read through a ref, so changing it does not reconnect.
 */
export function useSessionSocket(
  sessionId: number | null,
  onMessage: (message: WsMessage) => void,
): SocketStatus {
  const [status, setStatus] = useState<SocketStatus>("closed");
  const handlerRef = useRef(onMessage);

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
      socket?.close();
    };
  }, [sessionId]);

  return status;
}
