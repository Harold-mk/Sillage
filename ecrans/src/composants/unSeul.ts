import { useRef } from "react";

type Essayer = (geste: () => Promise<void>) => Promise<void>;

/** Un geste à la fois : le second clic d'un double-clic n'envoie rien de plus. */
export function useUnSeul(essayer: Essayer): Essayer {
  const enCours = useRef(false);
  return async (geste) => {
    if (enCours.current) return;
    enCours.current = true;
    await essayer(geste);
    enCours.current = false;
  };
}
