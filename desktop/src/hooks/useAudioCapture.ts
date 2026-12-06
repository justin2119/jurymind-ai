import { useEffect, useRef, useState } from "react";
import { ApiError, api } from "../lib/api";

/** Duration of one audio segment sent to the backend for transcription. */
export const AUDIO_SEGMENT_MS = 6000;
/** Segments smaller than this are silence or an interrupted capture, and are not uploaded. */
const MIN_SEGMENT_BYTES = 2048;

export type AudioCaptureStatus = "idle" | "starting" | "recording" | "error";

export interface AudioCapture {
  status: AudioCaptureStatus;
  /** Normalized microphone level between 0 and 1 (RMS of the current window). */
  level: number;
  segmentsSent: number;
  message: string | null;
  start: () => Promise<void>;
  stop: () => void;
}

function pickMimeType(): string {
  const candidates = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4"];
  return candidates.find((type) => MediaRecorder.isTypeSupported(type)) ?? "";
}

function describeMicError(error: unknown): string {
  const name = error instanceof DOMException ? error.name : "";
  if (name === "NotAllowedError" || name === "SecurityError") {
    return "Accès au micro refusé. Autorisez le micro pour JuryMind AI dans les réglages système.";
  }
  if (name === "NotFoundError") return "Aucun micro détecté sur cet ordinateur.";
  if (name === "NotReadableError") return "Le micro est utilisé par une autre application.";
  return "Impossible de démarrer la captation audio.";
}

function describeUploadError(error: unknown): string {
  if (error instanceof ApiError) {
    switch (error.status) {
      case 422:
        return "Segment vide ou sans parole détectée.";
      case 413:
        return "Segment audio trop volumineux pour le serveur.";
      case 404:
        return "Candidat introuvable côté serveur.";
      case 503:
        return "Transcription indisponible : la clé de transcription n'est pas configurée sur le serveur.";
      case 502:
        return "Le service de transcription a échoué pour ce segment.";
      default:
        return error.message;
    }
  }
  if (error instanceof TypeError) return "Backend injoignable : segment audio non envoyé.";
  return "Erreur inconnue lors de l'envoi du segment audio.";
}

/**
 * Captures the microphone, exposes a live level for a VU meter, and uploads consecutive
 * segments to /api/transcriptions/audio attributed to the active candidate.
 *
 * Each segment is a separate MediaRecorder run. Stopping and restarting the recorder makes
 * every blob a complete, standalone file, which the transcription endpoint needs.
 * A candidate change closes the segment in progress, so its audio is attributed to the
 * previous candidate.
 */
export function useAudioCapture(candidateId: number | null): AudioCapture {
  const [status, setStatus] = useState<AudioCaptureStatus>("idle");
  const [level, setLevel] = useState(0);
  const [segmentsSent, setSegmentsSent] = useState(0);
  const [message, setMessage] = useState<string | null>(null);

  const candidateRef = useRef<number | null>(candidateId);
  const activeRef = useRef(false);
  const disposedRef = useRef(false);
  const mimeRef = useRef("");
  const streamRef = useRef<MediaStream | null>(null);
  const contextRef = useRef<AudioContext | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const segmentTimerRef = useRef<number | null>(null);
  const frameRef = useRef<number | null>(null);

  const uploadSegment = async (candidate: number, blob: Blob): Promise<void> => {
    if (blob.size < MIN_SEGMENT_BYTES) return;
    const extension = blob.type.includes("mp4") ? "m4a" : "webm";
    try {
      await api.uploadAudioSegment(candidate, blob, `segment-${Date.now()}.${extension}`);
      setSegmentsSent((count) => count + 1);
      setMessage(null);
    } catch (caught) {
      setMessage(describeUploadError(caught));
    }
  };

  const releaseResources = (): void => {
    if (frameRef.current !== null) cancelAnimationFrame(frameRef.current);
    frameRef.current = null;
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    void contextRef.current?.close();
    contextRef.current = null;
    setLevel(0);
  };

  /** Ends the segment in progress. Its onstop handler uploads the audio collected so far. */
  const stopSegment = (): void => {
    if (segmentTimerRef.current !== null) window.clearTimeout(segmentTimerRef.current);
    segmentTimerRef.current = null;
    const recorder = recorderRef.current;
    if (recorder !== null && recorder.state !== "inactive") recorder.stop();
  };

  const finish = (errorMessage: string | null): void => {
    activeRef.current = false;
    setMessage(errorMessage);
    setStatus(errorMessage === null ? "idle" : "error");
    stopSegment();
    if (recorderRef.current === null) releaseResources();
  };

  const runSegment = (): void => {
    const stream = streamRef.current;
    if (!activeRef.current || stream === null) return;
    const candidate = candidateRef.current;
    if (candidate === null) {
      finish("Aucun candidat actif : captation arrêtée.");
      return;
    }

    const recorder = new MediaRecorder(stream, mimeRef.current ? { mimeType: mimeRef.current } : undefined);
    const parts: Blob[] = [];
    recorder.ondataavailable = (event: BlobEvent) => {
      if (event.data.size > 0) parts.push(event.data);
    };
    recorder.onstop = () => {
      recorderRef.current = null;
      const blob = new Blob(parts, { type: recorder.mimeType || mimeRef.current });
      void uploadSegment(candidate, blob);
      if (activeRef.current) runSegment();
      else releaseResources();
    };
    recorderRef.current = recorder;
    recorder.start();
    segmentTimerRef.current = window.setTimeout(stopSegment, AUDIO_SEGMENT_MS);
  };

  const startMeter = (analyser: AnalyserNode): void => {
    const samples = new Float32Array(analyser.fftSize);
    const tick = (): void => {
      analyser.getFloatTimeDomainData(samples);
      let sum = 0;
      samples.forEach((sample) => {
        sum += sample * sample;
      });
      const rms = Math.sqrt(sum / samples.length);
      setLevel(Math.min(1, rms * 4));
      frameRef.current = requestAnimationFrame(tick);
    };
    frameRef.current = requestAnimationFrame(tick);
  };

  const start = async (): Promise<void> => {
    if (activeRef.current) return;
    if (candidateRef.current === null) {
      setMessage("Sélectionnez un candidat en cours de présentation avant de lancer la captation.");
      setStatus("error");
      return;
    }
    setStatus("starting");
    setMessage(null);
    setSegmentsSent(0);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (disposedRef.current) {
        stream.getTracks().forEach((track) => track.stop());
        return;
      }
      streamRef.current = stream;
      const context = new AudioContext();
      contextRef.current = context;
      const analyser = context.createAnalyser();
      analyser.fftSize = 2048;
      context.createMediaStreamSource(stream).connect(analyser);
      mimeRef.current = pickMimeType();
      activeRef.current = true;
      setStatus("recording");
      startMeter(analyser);
      runSegment();
    } catch (caught) {
      releaseResources();
      setStatus("error");
      setMessage(describeMicError(caught));
    }
  };

  // Keeps the segment attribution in sync with the active candidate while recording.
  useEffect(() => {
    const previous = candidateRef.current;
    candidateRef.current = candidateId;
    if (!activeRef.current || previous === candidateId) return;
    if (candidateId === null) finish("Aucun candidat actif : captation arrêtée.");
    else stopSegment();
    // finish and stopSegment only use refs and stable setters, so the effect needs only candidateId.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [candidateId]);

  // Releases the microphone and the audio context when the component unmounts.
  useEffect(() => {
    disposedRef.current = false;
    return () => {
      disposedRef.current = true;
      activeRef.current = false;
      stopSegment();
      releaseResources();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return {
    status,
    level,
    segmentsSent,
    message,
    start,
    stop: () => finish(null),
  };
}
