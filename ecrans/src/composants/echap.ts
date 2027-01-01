import { useEffect, useEffectEvent } from "react";

const ouverts: (() => void)[] = [];

window.addEventListener(
  "keydown",
  (touche) => {
    const fermer = ouverts.at(-1);
    if (touche.key !== "Escape" || !fermer) return;
    touche.stopPropagation(); // la page, elle, reste ouverte
    touche.preventDefault(); // et la recherche garde son texte
    fermer();
  },
  true,
);

/** Échap ferme ce qui s'est ouvert en dernier, et rien d'autre, où que soit le clavier. */
export function useEchap(ouvert: boolean, fermer: () => void) {
  const fermerCeci = useEffectEvent(fermer);
  useEffect(() => {
    if (!ouvert) return;
    const ceci = () => fermerCeci();
    ouverts.push(ceci);
    return () => {
      ouverts.splice(ouverts.indexOf(ceci), 1);
    };
  }, [ouvert]);
}
