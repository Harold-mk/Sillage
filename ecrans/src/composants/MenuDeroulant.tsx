import { type KeyboardEvent, type ReactNode, useEffect, useRef, useState } from "react";
import { Signe } from "./Signes";

type Props = {
  id?: string;
  nom: string;
  aspect: string;
  bouton: ReactNode;
  large?: boolean;
  /** Ce que le menu contient. Un choix qui le ferme appelle « fermer ». */
  children: (fermer: () => void) => ReactNode;
};

/** Le menu foncé qui s'ouvre sous son bouton. Échap ne ferme que lui, et rend le clavier. */
export function MenuDeroulant({ id, nom, aspect, bouton, large = false, children }: Props) {
  const cadre = useRef<HTMLDivElement>(null);
  const menu = useRef<HTMLDivElement>(null);
  const [ouvert, setOuvert] = useState(false);
  const fermer = () => {
    setOuvert(false);
    cadre.current?.querySelector("button")?.focus();
  };

  useEffect(() => {
    if (!ouvert) return;
    const choix = menu.current;
    const premier = choix?.querySelector<HTMLElement>("[aria-checked=true]");
    (premier ?? choix?.querySelector<HTMLElement>("button, input"))?.focus();
    const ailleurs = (geste: PointerEvent | FocusEvent) => {
      if (!cadre.current?.contains(geste.target as Node)) setOuvert(false);
    };
    const echap = (touche: globalThis.KeyboardEvent) => {
      if (touche.key !== "Escape") return;
      touche.stopPropagation(); // la page, elle, reste ouverte
      setOuvert(false);
      cadre.current?.querySelector("button")?.focus();
    };
    window.addEventListener("pointerdown", ailleurs);
    window.addEventListener("focusin", ailleurs);
    window.addEventListener("keydown", echap, true);
    return () => {
      window.removeEventListener("pointerdown", ailleurs);
      window.removeEventListener("focusin", ailleurs);
      window.removeEventListener("keydown", echap, true);
    };
  }, [ouvert]);

  return (
    <div className="deroule" ref={cadre}>
      <button
        id={id}
        type="button"
        className={aspect}
        aria-haspopup="menu"
        aria-expanded={ouvert}
        onClick={() => setOuvert(!ouvert)}
        onKeyDown={(touche) => {
          if (touche.key !== "ArrowDown") return;
          touche.preventDefault();
          setOuvert(true);
        }}
      >
        {bouton}
      </button>
      {ouvert && (
        <div
          className={large ? "deroulant large" : "deroulant"}
          ref={menu}
          role="menu"
          tabIndex={-1}
          aria-label={nom}
          onKeyDown={parcourir}
        >
          {children(fermer)}
        </div>
      )}
    </div>
  );
}

type Choix = { texte: string; choisir: () => void };

/** Une action, ou un choix parmi d'autres : avec « choisie », il porte une coche. */
export function Option({ texte, choisir, choisie }: Choix & { choisie?: boolean }) {
  if (choisie === undefined)
    return (
      <button type="button" role="menuitem" onClick={choisir}>
        {texte}
      </button>
    );
  return (
    <button type="button" role="menuitemradio" aria-checked={choisie} onClick={choisir}>
      {texte}
      {choisie && <Signe nom="coche" />}
    </button>
  );
}

/** Un choix parmi d'autres qui restent possibles en même temps. */
export function Case({ texte, choisir, choisie }: Choix & { choisie: boolean }) {
  return (
    <button type="button" role="menuitemcheckbox" aria-checked={choisie} onClick={choisir}>
      {texte}
      {choisie && <Signe nom="coche" />}
    </button>
  );
}

/** Les flèches passent d'un choix à l'autre, et font le tour. */
function parcourir(touche: KeyboardEvent<HTMLDivElement>) {
  const sens = { ArrowDown: 1, ArrowUp: -1 }[touche.key];
  if (!sens) return;
  touche.preventDefault();
  const choix = [...touche.currentTarget.querySelectorAll<HTMLElement>("[role^=menuitem]")];
  const rang = choix.indexOf(document.activeElement as HTMLElement) + sens;
  choix.at(rang === choix.length ? 0 : rang)?.focus();
}
