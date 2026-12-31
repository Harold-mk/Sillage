import { useState } from "react";
import { Bloc } from "../composants/Bloc";
import { EnTete } from "../composants/EnTete";
import { Filtres } from "../composants/Filtres";
import { Pages } from "../composants/Pages";
import { Signe } from "../composants/Signes";
import { Ville } from "../dessins/Ville";
import type { Criteres, Filtre, PageListe } from "../pont";

type Gestes = {
  ajouter: () => void;
  ouvrir: (numero: number) => void;
  remettre: (numero: number) => void;
  chercher: (champs: Partial<Criteres>) => void;
  basculer: (filtre: Filtre) => void;
  toutReafficher: () => void;
  relire: () => Promise<void>;
  essayer: (geste: () => Promise<void>) => Promise<void>;
};
type Props = Gestes & { page: PageListe };

export function Liste({ page, ...gestes }: Props) {
  const [filtrer, setFiltrer] = useState(false);
  const fermer = () => {
    setFiltrer(false);
    document.getElementById("filtrer")?.focus();
  };
  return (
    <>
      <EnTete titre={page.titre} suite={page.suite} sous={page.sous} dessin={<Ville />} />
      <div className="corps">
        {page.vide ? (
          <Bloc
            haut="Ta première entreprise"
            phrase="Le nom suffit pour commencer"
            texte="Elle rejoint ta liste, avec ou sans candidature."
          >
            <Ajouter aspect="bouton bouton-blanc" ajouter={gestes.ajouter} />
          </Bloc>
        ) : (
          <>
            <div className="outils a-droite">
              <button
                id="filtrer"
                type="button"
                className="bouton"
                aria-expanded={filtrer}
                onClick={() => setFiltrer(!filtrer)}
              >
                <Signe nom="filtrer" />
                Filtrer
              </button>
              <Ajouter aspect="bouton" ajouter={gestes.ajouter} />
            </div>
            {filtrer && <Filtres page={page} fermer={fermer} {...gestes} />}
            {page.actifs.length > 0 && <Actifs actifs={page.actifs} {...gestes} />}
            {page.noms.length > 0 ? <Tableau page={page} {...gestes} /> : <Rien {...gestes} />}
          </>
        )}
        {page.archivees && <Archivees archivees={page.archivees} {...gestes} />}
      </div>
    </>
  );
}

function Ajouter({ aspect, ajouter }: Pick<Gestes, "ajouter"> & { aspect: string }) {
  return (
    <button id="ajouter" type="button" className={aspect} onClick={ajouter}>
      Ajouter une entreprise
    </button>
  );
}

type Poses = Pick<Gestes, "basculer"> & Pick<PageListe, "actifs">;

/** Les filtres posés, à retirer d'un clic même quand le panneau est fermé. */
function Actifs({ actifs, basculer }: Poses) {
  return (
    <div className="actifs">
      {actifs.map(({ cle, valeur, texte }) => (
        <button
          key={`${cle} ${valeur}`}
          type="button"
          className="bouton"
          aria-label={`Retirer le filtre ${texte}`}
          onClick={() => basculer({ cle, valeur })}
        >
          {texte}
          <Signe nom="croix" />
        </button>
      ))}
    </div>
  );
}

function Rien({ toutReafficher }: Pick<Gestes, "toutReafficher">) {
  return (
    <div className="rien">
      <p className="phrase">Rien ne correspond à cette recherche.</p>
      <p className="gris">Essaie un autre nom, ou retire un filtre.</p>
      <button type="button" className="bouton bouton-plein" onClick={toutReafficher}>
        Tout réafficher
      </button>
    </div>
  );
}

function Tableau({ page, ouvrir, chercher }: Gestes & { page: PageListe }) {
  return (
    <div className={page.pages ? "tableau plein" : "tableau"}>
      <table aria-label="Entreprises">
        <thead>
          <tr>
            <th scope="col">Entreprise</th>
            <th scope="col">Domaine</th>
            <th scope="col">Contact</th>
          </tr>
        </thead>
        <tbody>
          {page.details.map((details, rang) => {
            const numero = page.numeros[rang];
            return (
              numero && (
                <tr key={numero}>
                  <td>
                    <Nom
                      numero={numero}
                      nom={page.noms[rang]}
                      type={details.type}
                      ouvrir={ouvrir}
                    />
                  </td>
                  <td className="gris">{details.domaine}</td>
                  <td>{details.contact}</td>
                  <td className="bout">
                    <Signe nom="ouvrir" />
                  </td>
                </tr>
              )
            );
          })}
        </tbody>
      </table>
      {page.pages && (
        <Pages pages={page.pages} nom="page" tourner={(numero) => chercher({ page: numero })} />
      )}
    </div>
  );
}

type Entreprise = {
  numero: number;
  nom: string | undefined;
  type: string;
  ouvrir: Gestes["ouvrir"];
};

/** Toute la rangée s'ouvre au clic. */
function Nom({ numero, nom, type, ouvrir }: Entreprise) {
  return (
    <>
      <button id={`fiche-${numero}`} type="button" className="toute" onClick={() => ouvrir(numero)}>
        {nom}
      </button>
      {type && <span className="type">{type}</span>}
    </>
  );
}

type Cachees = Pick<Gestes, "ouvrir" | "remettre"> & {
  archivees: NonNullable<PageListe["archivees"]>;
};

function Archivees({ archivees, ouvrir, remettre }: Cachees) {
  const [ouvertes, setOuvertes] = useState(false);
  return (
    <>
      <button
        type="button"
        className="archivees"
        aria-expanded={ouvertes}
        onClick={() => setOuvertes(!ouvertes)}
      >
        {archivees.titre}
        <Signe nom={ouvertes ? "haut" : "bas"} />
      </button>
      {ouvertes && (
        <div className="tableau">
          <table aria-label="Entreprises archivées">
            <tbody>
              {archivees.fiches.map((fiche) => (
                <tr key={fiche.numero}>
                  <td>
                    <Nom {...fiche} ouvrir={ouvrir} />
                  </td>
                  <td className="gris">{fiche.domaine}</td>
                  <td>{fiche.le}</td>
                  <td className="bout">
                    <button
                      type="button"
                      className="bouton doux"
                      onClick={() => remettre(fiche.numero)}
                    >
                      Remettre
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
