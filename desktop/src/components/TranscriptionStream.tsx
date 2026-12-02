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
    return <p className="text-sm text-slate-400">En attente du début de la présentation...</p>;
  }

  return (
    <div className="max-h-64 overflow-y-auto rounded-xl border border-line bg-bg-deep p-4 text-sm leading-relaxed text-slate-300">
      <p className="whitespace-pre-wrap">{text}</p>
      <div ref={endRef} />
    </div>
  );
}
