import { Bloc } from "../composants/Bloc";
import { EnTete } from "../composants/EnTete";
import { Ville } from "../dessins/Ville";
import type { PageListe } from "../pont";

type Props = { page: PageListe; ajouter: () => void; note: string; fermerLaNote: () => void };

export function Liste({ page, ajouter, note, fermerLaNote }: Props) {
  return (
    <main>
      <EnTete titre={page.titre} suite={page.suite} sous={page.sous} dessin={<Ville />} />
      <div className="corps">
        {page.noms.length > 0 ? (
          <Tableau page={page} ajouter={ajouter} />
        ) : (
          <Bloc
            haut="Ta première entreprise"
            phrase="Le nom suffit pour commencer"
            texte="Elle rejoint ta liste, avec ou sans candidature."
          >
            <button type="button" className="bouton bouton-blanc" onClick={ajouter}>
              Ajouter une entreprise
            </button>
          </Bloc>
        )}
      </div>
      {note && (
        <div className="avis" role="status">
          <span>{note}</span>
          <button type="button" className="bouton bouton-discret" onClick={fermerLaNote}>
            Fermer
          </button>
        </div>
      )}
    </main>
  );
}

function Tableau({ page, ajouter }: { page: PageListe; ajouter: () => void }) {
  return (
    <>
      <div className="outils">
        <button type="button" className="bouton" onClick={ajouter}>
          Ajouter une entreprise
        </button>
      </div>
      <div className="tableau">
        <table>
          <thead>
            <tr>
              <th scope="col">Entreprise</th>
            </tr>
          </thead>
          <tbody>
            {page.noms.map((nom, rang) => (
              <tr key={page.numeros[rang]}>
                <td>{nom}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
