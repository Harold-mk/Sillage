import { useEffect, useState } from "react";

const REPOS = 20_000;

/** Les dessins s'endorment pendant qu'on écrit, ou quand on ne touche plus à rien. */
export function useSommeil(): "" | undefined {
  const [dort, setDort] = useState(false);
  useEffect(() => {
    let repos = 0;
    const eveiller = () => {
      setDort(false);
      window.clearTimeout(repos);
      repos = window.setTimeout(() => setDort(true), REPOS);
    };
    const ecrire = (touche: KeyboardEvent) =>
      touche.target instanceof HTMLInputElement || touche.target instanceof HTMLTextAreaElement
        ? setDort(true)
        : eveiller();
    eveiller();
    window.addEventListener("pointermove", eveiller);
    window.addEventListener("keydown", ecrire);
    return () => {
      window.clearTimeout(repos);
      window.removeEventListener("pointermove", eveiller);
      window.removeEventListener("keydown", ecrire);
    };
  }, []);
  return dort ? "" : undefined;
}
