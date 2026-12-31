import type { ReactNode } from "react";
import { Bloc } from "../composants/Bloc";
import { EnTete } from "../composants/EnTete";
import { Ville } from "../dessins/Ville";
import type { PageListe } from "../pont";

type Depart = { ajouter: () => void; ouvrir: (numero: number) => void };
type Props = Depart & { page: PageListe; avis: ReactNode };

export function Liste({ page, avis, ...depart }: Props) {
  return (
    <main>
      <EnTete titre={page.titre} suite={page.suite} sous={page.sous} dessin={<Ville />} />
      <div className="corps">
        {page.noms.length > 0 ? (
          <Tableau page={page} {...depart} />
        ) : (
          <Bloc
            haut="Ta première entreprise"
            phrase="Le nom suffit pour commencer"
            texte="Elle rejoint ta liste, avec ou sans candidature."
          >
            <Ajouter aspect="bouton bouton-blanc" {...depart} />
          </Bloc>
        )}
      </div>
      {avis}
    </main>
  );
}

type Entreprise = { numero: number; nom: string | undefined };

/** Toute la rangée s'ouvre au clic. */
function Rangee({ numero, nom, ouvrir }: Depart & Entreprise) {
  return (
    <tr>
      <td>
        <button
          id={`fiche-${numero}`}
          type="button"
          className="toute"
          onClick={() => ouvrir(numero)}
        >
          {nom}
        </button>
      </td>
    </tr>
  );
}

function Ajouter({ aspect, ajouter }: Pick<Depart, "ajouter"> & { aspect: string }) {
  return (
    <button id="ajouter" type="button" className={aspect} onClick={ajouter}>
      Ajouter une entreprise
    </button>
  );
}

function Tableau({ page, ...depart }: Depart & { page: PageListe }) {
  return (
    <>
      <div className="outils">
        <Ajouter aspect="bouton" {...depart} />
      </div>
      <div className="tableau">
        <table>
          <thead>
            <tr>
              <th scope="col">Entreprise</th>
            </tr>
          </thead>
          <tbody>
            {page.numeros.map((numero, rang) => (
              <Rangee key={numero} numero={numero} nom={page.noms[rang]} {...depart} />
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
