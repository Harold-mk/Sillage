import type { Filtre, PageListe } from "../pont";
import { useEchap } from "./echap";
import { ListeDesDomaines } from "./ListeDesDomaines";

type Gestes = {
  basculer: (filtre: Filtre) => void;
  toutReafficher: () => void;
  relire: () => Promise<void>;
  essayer: (geste: () => Promise<void>) => Promise<void>;
};
type Props = Gestes & { page: PageListe; fermer: () => void };

/** Les quatre groupes de filtres. Chaque case répond tout de suite, dans la liste dessous. */
export function Filtres({ page, fermer, basculer, toutReafficher, relire, essayer }: Props) {
  useEchap(true, fermer);
  return (
    <section className="panneau" aria-label="Filtres">
      <div className="groupes">
        {page.filtres.map(({ cle, titre, options }) => {
          const cases = (
            <Cases cle={cle} titre={titre} options={options} key={cle} basculer={basculer} />
          );
          return cle === "domaines" ? (
            <ListeDesDomaines key={cle} domaines={page.domaines} relire={relire} essayer={essayer}>
              {cases}
            </ListeDesDomaines>
          ) : (
            cases
          );
        })}
      </div>
      <div className="fin">
        <button type="button" className="bouton discret" onClick={() => toutReafficher()}>
          Tout effacer
        </button>
        <button type="button" className="bouton bouton-plein" onClick={fermer}>
          {page.voir}
        </button>
      </div>
    </section>
  );
}

type Groupe = PageListe["filtres"][number] & Pick<Gestes, "basculer">;

function Cases({ cle, titre, options, basculer }: Groupe) {
  return (
    <fieldset className="groupe">
      <legend>{titre}</legend>
      <div className="choix">
        {options.map(({ valeur, texte, choisie }) => (
          <button
            key={valeur}
            type="button"
            className="case"
            aria-pressed={choisie}
            onClick={() => basculer({ cle, valeur })}
          >
            <svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none">
              <rect x="1" y="1" width="14" height="14" rx="5" />
              <path d="m4.6 8.3 2.3 2.3 4.5-5" />
            </svg>
            {texte}
          </button>
        ))}
      </div>
    </fieldset>
  );
}
