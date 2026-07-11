import { motion } from "framer-motion";

interface Props {
  value: number;            // 0..1
  label?: string;
  color?: string;
  size?: number;
}

/** Circular progress ring with an animated stroke, used for confidence /
 *  fake-probability display. */
export default function ConfidenceRing({ value, label, color = "#22d3ee", size = 168 }: Props) {
  const stroke = 12;
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const pct = Math.max(0, Math.min(1, value));

  return (
    <div className="relative" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} stroke="rgb(var(--color-cyber-400) / 0.12)" strokeWidth={stroke} fill="none" />
        <motion.circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          stroke={color}
          strokeWidth={stroke}
          fill="none"
          strokeLinecap="round"
          strokeDasharray={c}
          initial={{ strokeDashoffset: c }}
          animate={{ strokeDashoffset: c * (1 - pct) }}
          transition={{ duration: 1.2, ease: "easeOut" }}
          style={{ filter: `drop-shadow(0 0 6px ${color})` }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="mono text-3xl font-semibold" style={{ color }}>
          {Math.round(pct * 100)}%
        </span>
        {label && <span className="text-xs uppercase tracking-widest text-slate-400 mt-1">{label}</span>}
      </div>
    </div>
  );
}
