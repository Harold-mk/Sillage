import { useLayoutEffect, useRef, useState } from "react";

type Essayer = (geste: () => Promise<void>) => Promise<void>;

/** Un geste à la fois : rien d'autre ne part avant que l'écran montre la réponse au premier. */
export function useUnSeul(essayer: Essayer): Essayer {
  const etat = useRef<"libre" | "parti" | "répondu">("libre");
  const [, montrer] = useState({});
  useLayoutEffect(() => {
    if (etat.current === "répondu") etat.current = "libre";
  });
  return async (geste) => {
    if (etat.current !== "libre") return;
    etat.current = "parti";
    await essayer(geste);
    etat.current = "répondu";
    montrer({});
  };
}
