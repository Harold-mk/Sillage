import type { MouseEvent } from "react";
import type { Theme } from "../pont";

type Props = { theme: Theme; changerTheme: () => void; allerALaListe: () => void };

/** Le logo, puis une icône par page livrée. Un écran d'erreur ne garde que le logo. */
export function Menu({ theme, changerTheme, allerALaListe }: Partial<Props>) {
  return (
    <nav className="menu" aria-label="Navigation">
      <svg className="logo" role="img" aria-label="Sillage" viewBox="0 0 34 34">
        <path
          d="M4 23.5c5.5 0 5.5-6 13-6s7.5 6 13 6M4 14.5c5.5 0 5.5-6 13-6s7.5 6 13 6"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.2"
          strokeLinecap="round"
        />
      </svg>
      {allerALaListe && (
        <button
          type="button"
          className="menu-icone"
          aria-label="Entreprises"
          title="Entreprises"
          aria-current="page"
          onClick={allerALaListe}
        >
          <Trait>
            <path d="M4.5 16.7V4.3a1 1 0 0 1 1-1h5.5a1 1 0 0 1 1 1v12.4M12 8.5h2.7a1 1 0 0 1 1 1v7.2M2.8 16.7h14.4" />
            <path className="fenetre" d="M7 7h2.5" />
            <path className="fenetre" d="M7 10h2.5" />
            <path className="fenetre" d="M7 13h2.5" />
          </Trait>
        </button>
      )}
      {changerTheme && <Lune sombre={theme === "sombre"} changer={changerTheme} />}
    </nav>
  );
}

function Lune({ sombre, changer }: { sombre: boolean; changer: () => void }) {
  const nom = sombre ? "Passer en clair" : "Passer en sombre";
  const cliquer = (clic: MouseEvent<HTMLButtonElement>) => {
    const place = clic.currentTarget.getBoundingClientRect(); // le thème s'ouvre depuis la lune
    const racine = document.documentElement.style;
    racine.setProperty("--lune-x", `${place.right}px`);
    racine.setProperty("--lune-y", `${place.bottom}px`);
    changer();
  };
  return (
    <button
      type="button"
      className="menu-icone lune"
      aria-label={nom}
      title={nom}
      onClick={cliquer}
    >
      <Trait>
        <path
          className="rayon"
          d="M10 1.8v1.6M10 16.6v1.6M1.8 10h1.6M16.6 10h1.6M4.2 4.2l1.1 1.1M14.7 14.7l1.1 1.1M4.2 15.8l1.1-1.1M14.7 5.3l1.1-1.1"
        />
        <path className="croissant" d="M16.3 11.6A6.7 6.7 0 1 1 8.4 3.7a5.4 5.4 0 0 0 7.9 7.9Z" />
        <circle className="rond" cx="10" cy="10" r="5.3" />
      </Trait>
    </button>
  );
}

function Trait({ children }: { children: React.ReactNode }) {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 20 20"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.4"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {children}
    </svg>
  );
}
