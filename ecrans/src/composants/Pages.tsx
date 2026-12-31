import type { Pages as PagesDuTableau } from "../pont";
import { Signe } from "./Signes";

type Props = { pages: PagesDuTableau; nom: string; tourner: (page: number) => void };

/** Le bas d'un tableau : ce qu'on voit, et les autres pages. */
export function Pages({ pages, nom, tourner }: Props) {
  const { ici, courante, derniere, numeros } = pages;
  const voisine = (page: number, extremite: number) => {
    // Le bouton cliqué va disparaître : le clavier passe au numéro de la page.
    if (page === extremite) document.getElementById(`${nom}-${page}`)?.focus();
    tourner(page);
  };
  return (
    <div className="pied">
      <p className="gris" role="status">
        {ici}
      </p>
      <nav className="pages" aria-label="Pages du tableau">
        <button
          type="button"
          className={courante === 1 ? "voisine absente" : "voisine"}
          onClick={() => voisine(courante - 1, 1)}
        >
          <Signe nom="retour" />
          Précédente
        </button>
        {numeros.map((numero, rang) =>
          numero === null ? (
            <span key={`trou-${numeros[rang - 1]}`}>…</span>
          ) : (
            <button
              key={numero}
              id={`${nom}-${numero}`}
              type="button"
              aria-label={`Page ${numero} sur ${derniere}`}
              aria-current={numero === courante ? "page" : undefined}
              onClick={() => tourner(numero)}
            >
              {numero}
            </button>
          ),
        )}
        <button
          type="button"
          className={courante === derniere ? "voisine absente" : "voisine"}
          onClick={() => voisine(courante + 1, derniere)}
        >
          Suivante
          <Signe nom="suite" />
        </button>
      </nav>
    </div>
  );
}
