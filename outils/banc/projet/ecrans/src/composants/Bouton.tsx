import type { ReactNode } from "react";
import "./Bouton.css";

type Props = { children: ReactNode; action: () => void };

/** Le bouton principal : un seul par écran. */
export function Bouton({ children, action }: Props) {
  return (
    <button type="button" className="bouton" onClick={action}>
      {children}
    </button>
  );
}
