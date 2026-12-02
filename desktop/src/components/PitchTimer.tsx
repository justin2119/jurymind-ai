import { useEffect, useState } from "react";

const DEFAULT_SECONDS = 300;

function format(totalSeconds: number): string {
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
}

/** Local pitch timer. It counts down from the chosen duration and does not talk to the backend. */
export default function PitchTimer() {
  const [duration, setDuration] = useState<number>(DEFAULT_SECONDS);
  const [remaining, setRemaining] = useState<number>(DEFAULT_SECONDS);
  const [running, setRunning] = useState<boolean>(false);

  useEffect(() => {
    if (!running) return;
    const id = window.setInterval(() => {
      setRemaining((value) => {
        if (value <= 1) {
          setRunning(false);
          return 0;
        }
        return value - 1;
      });
    }, 1000);
    return () => window.clearInterval(id);
  }, [running]);

  const reset = (): void => {
    setRunning(false);
    setRemaining(duration);
  };

  const changeDuration = (minutes: number): void => {
    const seconds = minutes * 60;
    setDuration(seconds);
    setRunning(false);
    setRemaining(seconds);
  };

  const overtime = remaining === 0;

  return (
    <div className="flex flex-col items-center gap-4">
      <div
        className={`font-mono text-6xl font-semibold tabular-nums ${overtime ? "text-rose-500" : "text-slate-900 dark:text-slate-100"}`}
        aria-live="polite"
      >
        {format(remaining)}
      </div>
      <div className="flex gap-2">
        <button
          type="button"
          onClick={() => setRunning((value) => !value)}
          disabled={remaining === 0}
          className="rounded-xl bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
        >
          {running ? "Pause" : "Start"}
        </button>
        <button
          type="button"
          onClick={reset}
          className="rounded-xl border border-slate-300 px-4 py-2 text-sm font-medium hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800"
        >
          Reset
        </button>
      </div>
      <label className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
        Duration
        <select
          value={duration / 60}
          onChange={(event) => changeDuration(Number(event.target.value))}
          className="rounded-lg border border-slate-300 bg-transparent px-2 py-1 dark:border-slate-700"
        >
          {[3, 5, 7, 10, 15].map((minutes) => (
            <option key={minutes} value={minutes}>
              {minutes} min
            </option>
          ))}
        </select>
      </label>
    </div>
  );
}
