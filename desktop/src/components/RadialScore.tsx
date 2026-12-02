interface RadialScoreProps {
  /** Score from 0 to 100. */
  value: number;
  size?: number;
}

/** Circular progress indicator for a percentage score. Lime for high, cyan for mid, coral for low. */
export default function RadialScore({ value, size = 56 }: RadialScoreProps) {
  const clamped = Math.min(100, Math.max(0, value));
  const stroke = 5;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - clamped / 100);
  const color = clamped >= 75 ? "#22C55E" : clamped >= 40 ? "#06B6D4" : "#F43F5E";

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90" aria-hidden="true">
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="#334155" strokeWidth={stroke} />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
        />
      </svg>
      <span className="absolute text-xs font-semibold tabular-nums text-white">{clamped.toFixed(0)}%</span>
    </div>
  );
}
