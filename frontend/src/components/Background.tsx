import { useMemo } from "react";

/** Animated atmospheric background: gradient mesh + grid + floating particles
 *  + a faint moving scanline, evoking a forensic scanning console. */
export default function Background({ scanning = false }: { scanning?: boolean }) {
  const particles = useMemo(
    () =>
      Array.from({ length: 26 }).map((_, i) => ({
        id: i,
        left: Math.random() * 100,
        top: Math.random() * 100,
        size: 2 + Math.random() * 4,
        delay: Math.random() * 6,
        dur: 6 + Math.random() * 8,
      })),
    []
  );

  return (
    <div className="bg-mesh bg-grid fixed inset-0 -z-10 overflow-hidden">
      {particles.map((p) => (
        <span
          key={p.id}
          className="absolute rounded-full bg-cyber-400/40"
          style={{
            left: `${p.left}%`,
            top: `${p.top}%`,
            width: p.size,
            height: p.size,
            animation: `float ${p.dur}s ease-in-out ${p.delay}s infinite`,
            boxShadow: "0 0 8px rgba(56,189,248,0.6)",
          }}
        />
      ))}
      {scanning && (
        <div
          className="absolute left-0 right-0 h-24 bg-gradient-to-b from-transparent via-cyber-400/20 to-transparent"
          style={{ animation: "scanline 2.4s linear infinite" }}
        />
      )}
    </div>
  );
}
