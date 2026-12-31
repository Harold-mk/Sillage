import type { ReactNode } from "react";
import { REFUS } from "./Champ";

type Props = {
  haut: string;
  phrase: string;
  texte?: string;
  alerte?: string | undefined;
  role?: "alert";
  children?: ReactNode;
};

/** Le seul bloc foncé de l'écran : ce qu'il y a à faire. */
export function Bloc({ haut, phrase, texte, alerte, role, children }: Props) {
  return (
    <section className="bloc" aria-label={haut} role={role}>
      <p className="gris">{haut}</p>
      <p className="phrase">{phrase}</p>
      {texte && <p className="gris">{texte}</p>}
      {alerte && (
        <p id={REFUS} className="alerte" role="alert">
          {alerte}
        </p>
      )}
      {children && <div className="gestes">{children}</div>}
    </section>
  );
}
