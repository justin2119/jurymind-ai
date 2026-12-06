import { useEffect, useState } from "react";
import { QRCodeSVG } from "qrcode.react";
import type { Session } from "../lib/types";

declare global {
  interface Window {
    juryMindDesktop?: { getLanAddress?: () => Promise<string | null> };
  }
}

const FALLBACK_BASE_URL: string = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

/** Replaces the host of the base URL with the LAN address so a phone can reach the backend. */
export function withHost(baseUrl: string, host: string): string {
  const url = new URL(baseUrl);
  url.hostname = host;
  return url.origin;
}

export function buildJoinPayload(accessCode: string, serverUrl: string): string {
  return JSON.stringify({ v: 1, code: accessCode, server_url: serverUrl });
}

interface SessionQrCodeProps {
  session: Session;
}

export default function SessionQrCode({ session }: SessionQrCodeProps) {
  const [serverUrl, setServerUrl] = useState<string>(FALLBACK_BASE_URL);

  useEffect(() => {
    let cancelled = false;
    const resolveLan = async (): Promise<void> => {
      try {
        const lan = await window.juryMindDesktop?.getLanAddress?.();
        if (lan && !cancelled) setServerUrl(withHost(FALLBACK_BASE_URL, lan));
      } catch {
        // Pas de pont Electron (navigateur) : on garde l'adresse configurée
      }
    };
    void resolveLan();
    return () => {
      cancelled = true;
    };
  }, []);

  const isLocalOnly = /\/\/(localhost|127\.0\.0\.1)(:|\/|$)/.test(serverUrl);

  return (
    <div className="flex flex-col items-center gap-3">
      <div className="rounded-xl bg-white p-3">
        <QRCodeSVG
          value={buildJoinPayload(session.access_code, serverUrl)}
          size={176}
          level="M"
          marginSize={1}
          aria-label={`QR code pour rejoindre la session ${session.title}`}
        />
      </div>
      <p className="text-center text-xs text-slate-400">Les membres du jury scannent ce QR code avec l'application mobile.</p>
      {isLocalOnly && (
        <p className="text-center text-xs text-amber">
          Adresse locale uniquement : les téléphones ne pourront pas se connecter tant que le poste n'a pas d'adresse réseau.
        </p>
      )}
    </div>
  );
}
