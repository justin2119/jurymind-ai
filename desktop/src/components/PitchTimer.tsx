import { useEffect, useState } from "react";
import type { TimerSnapshot, WsEventType } from "../lib/types";

const DEFAULT_SECONDS = 300;
const DURATION_OPTIONS_MINUTES = [3, 5, 7, 10, 15];
const HEARTBEAT_MS = 5000;

function format(totalSeconds: number): string {
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
}

interface PitchTimerProps {
  candidateId: number;
  /** Latest server snapshot, or null before any timer event. */
  timer: TimerSnapshot | null;
  /** Local time the snapshot arrived, used to count down smoothly while running. */
  receivedAt: number | null;
  send: (type: WsEventType, payload?: Record<string, unknown>) => void;
}

/**
 * Controlled pitch timer. Buttons send TIMER_* events, and the server snapshot drives the display,
 * so every connected desktop and mobile client shows the same countdown.
 */
export default function PitchTimer({ candidateId, timer, receivedAt, send }: PitchTimerProps) {
  const [duration, setDuration] = useState<number>(DEFAULT_SECONDS);
  const [, setTick] = useState<number>(0);

  const snapshot = timer !== null && timer.candidate_id === candidateId ? timer : null;
  const running = snapshot?.is_running ?? false;

  let remainingRaw = duration;
  if (snapshot !== null) {
    remainingRaw =
      snapshot.is_running && receivedAt !== null
        ? snapshot.remaining_seconds - (Date.now() - receivedAt) / 1000
        : snapshot.remaining_seconds;
  }
  const remaining = Math.max(0, Math.floor(remainingRaw));
  const overtime = snapshot !== null && remaining === 0;

  const serverDuration = snapshot?.duration_seconds;
  useEffect(() => {
    if (serverDuration !== undefined) setDuration(serverDuration);
  }, [serverDuration]);

  useEffect(() => {
    if (!running) return;
    // Redraw each half second for a smooth countdown, and send a heartbeat tick so late joiners stay current.
    const redraw = window.setInterval(() => setTick((value) => value + 1), 500);
    const heartbeat = window.setInterval(() => send("TIMER_TICK"), HEARTBEAT_MS);
    return () => {
      window.clearInterval(redraw);
      window.clearInterval(heartbeat);
    };
  }, [running, send]);

  useEffect(() => {
    // The server does not stop the clock at zero, so the president's client pauses it.
    if (running && remaining === 0) send("TIMER_PAUSE");
  }, [running, remaining, send]);

  const start = (): void => send("TIMER_START", { candidate_id: candidateId, duration_seconds: duration });
  const pause = (): void => send("TIMER_PAUSE");
  const reset = (): void => send("TIMER_RESET");

  const displayColor = overtime ? "text-coral" : running ? "text-amber" : "text-white";

  return (
    <div className="flex flex-col items-center gap-4">
      <div className={`font-mono text-6xl font-semibold tabular-nums ${displayColor}`} aria-live="polite">
        {format(remaining)}
      </div>
      <div className="flex gap-2">
        <button
          type="button"
          onClick={running ? pause : start}
          disabled={remaining === 0 && !running}
          className={`rounded-xl px-4 py-2 text-sm font-semibold disabled:opacity-50 ${
            running ? "bg-coral text-white hover:bg-coral/90" : "bg-accent text-bg-deep hover:bg-accent/90"
          }`}
        >
          {running ? "Pause" : "Start"}
        </button>
        <button
          type="button"
          onClick={reset}
          className="rounded-xl border border-line bg-surface-raised px-4 py-2 text-sm font-medium text-slate-200 hover:border-line-strong"
        >
          Reset
        </button>
      </div>
      <label className="flex items-center gap-2 text-xs text-slate-400">
        Duration
        <select
          value={duration / 60}
          disabled={running}
          onChange={(event) => setDuration(Number(event.target.value) * 60)}
          className="rounded-lg border border-line bg-bg-deep px-2 py-1 text-slate-200 disabled:opacity-50"
        >
          {DURATION_OPTIONS_MINUTES.map((minutes) => (
            <option key={minutes} value={minutes}>
              {minutes} min
            </option>
          ))}
        </select>
      </label>
    </div>
  );
}
