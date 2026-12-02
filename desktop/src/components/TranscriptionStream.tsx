import { useEffect, useRef } from "react";

interface TranscriptionStreamProps {
  text: string;
}

export default function TranscriptionStream({ text }: TranscriptionStreamProps) {
  const endRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [text]);

  if (!text.trim()) {
    return <p className="text-sm text-slate-500 dark:text-slate-400">Waiting for the pitch to start...</p>;
  }

  return (
    <div className="max-h-64 overflow-y-auto rounded-xl bg-slate-50 p-4 text-sm leading-relaxed dark:bg-slate-950">
      <p className="whitespace-pre-wrap">{text}</p>
      <div ref={endRef} />
    </div>
  );
}
