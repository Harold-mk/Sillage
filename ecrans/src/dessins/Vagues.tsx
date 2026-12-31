const GRANDE = "q30 -7 60 0t60 0".repeat(22);
const PETITE = "q20 -5 40 0t40 0".repeat(33);
const LENTE = "q30 -6 60 0t60 0".repeat(22);

/** Les trois vagues sous le titre, communes à tous les écrans. */
export function Vagues() {
  return (
    <div className="mer" aria-hidden="true">
      <Vague trace={`M0 8${GRANDE}`} force="0.34" />
      <Vague trace={`M0 16${PETITE}`} force="0.2" />
      <Vague trace={`M0 24${LENTE}`} force="0.12" />
    </div>
  );
}

function Vague({ trace, force }: { trace: string; force: string }) {
  return (
    <svg viewBox="0 0 2640 32" fill="none" stroke="var(--encre)" strokeOpacity={force}>
      <title>Vague</title>
      <path d={trace} strokeWidth="1.4" />
    </svg>
  );
}
