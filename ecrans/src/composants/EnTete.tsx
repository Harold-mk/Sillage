import type { ReactNode } from "react";
import { Vagues } from "../dessins/Vagues";

type Props = { titre: string; suite?: string; sous?: string; dessin: ReactNode };

/** Le titre en deux tons, sa phrase, et le dessin posé sur les vagues. */
export function EnTete({ titre, suite, sous, dessin }: Props) {
  return (
    <header className="entete">
      <div>
        <h1 className="titre" aria-live="polite">
          {titre} {suite && <span>{suite}</span>}
        </h1>
        {sous && <p className="gris">{sous}</p>}
      </div>
      <div className="decor">{dessin}</div>
      <Vagues />
    </header>
  );
}
