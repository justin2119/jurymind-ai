import { AUDIO_SEGMENT_MS, useAudioCapture } from "../hooks/useAudioCapture";

interface AudioCaptureControlProps {
  candidateId: number | null;
  candidateName: string | null;
}

const METER_BARS = 12;

function barColor(index: number): string {
  if (index < 8) return "bg-success";
  if (index < 10) return "bg-amber";
  return "bg-coral";
}

export default function AudioCaptureControl({ candidateId, candidateName }: AudioCaptureControlProps) {
  const capture = useAudioCapture(candidateId);
  const recording = capture.status === "recording";
  const starting = capture.status === "starting";
  const noCandidate = candidateId === null;

  const toggle = (): void => {
    if (recording) capture.stop();
    else void capture.start();
  };

  return (
    <div className="space-y-3 rounded-xl border border-line bg-bg-deep p-4">
      <div className="flex items-center justify-between gap-2">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">Captation audio</h3>
        {recording ? (
          <span className="flex items-center gap-2 rounded-full bg-coral/15 px-3 py-1 text-xs font-bold text-coral">
            <span className="relative flex h-2.5 w-2.5">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-coral opacity-75" />
              <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-coral" />
            </span>
            REC
          </span>
        ) : (
          <span className="rounded-full bg-surface-raised px-3 py-1 text-xs font-medium text-slate-400">
            {starting ? "Démarrage..." : "Inactive"}
          </span>
        )}
      </div>

      <div
        role="meter"
        aria-label="Niveau sonore du micro"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(capture.level * 100)}
        className="flex h-12 items-end gap-1"
      >
        {Array.from({ length: METER_BARS }, (_, index) => {
          const lit = recording && capture.level >= (index + 1) / METER_BARS;
          return (
            <span
              key={index}
              className={`w-full rounded-sm transition-colors duration-75 ${lit ? barColor(index) : "bg-surface-raised"}`}
              style={{ height: `${((index + 1) / METER_BARS) * 100}%` }}
            />
          );
        })}
      </div>

      <button
        type="button"
        onClick={toggle}
        disabled={starting || (noCandidate && !recording)}
        className={`w-full rounded-xl px-4 py-2 text-sm font-semibold disabled:opacity-50 ${
          recording ? "bg-coral text-white hover:bg-coral/90" : "bg-accent text-bg-deep hover:bg-accent/90"
        }`}
      >
        {recording ? "Arrêter la captation" : "Démarrer la captation"}
      </button>

      <p className="text-xs text-slate-400">
        {candidateName
          ? `Segments de ${AUDIO_SEGMENT_MS / 1000} s transcrits pour ${candidateName}. Envoyés : ${capture.segmentsSent}.`
          : "Sélectionnez un candidat en cours de présentation pour lancer la captation."}
      </p>

      {capture.message && (
        <p role="status" className={`text-sm ${capture.status === "error" ? "text-coral" : "text-amber"}`}>
          {capture.message}
        </p>
      )}
    </div>
  );
}
