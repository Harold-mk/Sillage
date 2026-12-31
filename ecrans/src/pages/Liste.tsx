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
  importer: () => void;
  ouvrir: (numero: number) => void;
  completer: (numero: number, cible: string) => void;
  remettre: (numero: number) => void;
  chercher: (champs: Partial<Criteres>) => void;
  basculer: (filtre: Filtre) => void;
  toutReafficher: (champs?: Partial<Criteres>) => void;
  relire: () => Promise<void>;
  essayer: (geste: () => Promise<void>) => Promise<void>;
};
type Props = Gestes & { page: PageListe };

export function Liste({ page, ...gestes }: Props) {
  const [filtrer, setFiltrer] = useState(false);
  const [ouvertes, setOuvertes] = useState(false); // gardé quand un filtre cache les archivées
  const fermer = () => {
    setFiltrer(false);
    document.getElementById("filtrer")?.focus();
  };
  return (
    <>
      <EnTete titre={page.titre} suite={page.suite} sous={page.sous} dessin={<Ville />} />
      <div className="corps">
        {page.vide ? (
          <Commencer {...gestes} />
        ) : (
          <>
            {page.a_completer && <ACompleter fiches={page.a_completer} {...gestes} />}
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
              <Importer aspect="bouton" importer={gestes.importer} />
              <Ajouter aspect="bouton" ajouter={gestes.ajouter} />
            </div>
            {filtrer && <Filtres page={page} fermer={fermer} {...gestes} />}
            {page.actifs.length > 0 && <Actifs actifs={page.actifs} {...gestes} />}
            {page.noms.length > 0 ? <Tableau page={page} {...gestes} /> : <Rien {...gestes} />}
          </>
        )}
        {page.archivees && (
          <Archivees
            archivees={page.archivees}
            ouvertes={ouvertes}
            basculer={() => setOuvertes(!ouvertes)}
            ouvrir={gestes.ouvrir}
            remettre={gestes.remettre}
          />
        )}
      </div>
    </>
  );
}

/** La liste vide : tout d'un coup avec un fichier, ou une par une. */
function Commencer({ importer, ajouter }: Pick<Gestes, "importer" | "ajouter">) {
  return (
    <div className="commencer">
      <Bloc
        haut="Tu as déjà une liste ?"
        phrase="Importe-la en une fois"
        texte="Sillage te donne un modèle à remplir dans Excel, et te montre tout avant d’enregistrer."
      >
        <Importer aspect="bouton bouton-blanc" importer={importer} />
      </Bloc>
      <section aria-labelledby="une-par-une">
        <h2 id="une-par-une" className="section">
          Ou une par une
        </h2>
        <p className="explication">
          Le nom suffit pour commencer. Le reste s’ajoute quand tu le connais.
        </p>
        <Ajouter aspect="souligne" ajouter={ajouter} />
      </section>
    </div>
  );
}

type Attente = Pick<Gestes, "completer" | "toutReafficher"> & {
  fiches: NonNullable<PageListe["a_completer"]>;
};

/** Les dernières fiches importées auxquelles il manque quelque chose. Toute la carte s'ouvre. */
function ACompleter({ fiches, completer, toutReafficher }: Attente) {
  return (
    <section className="bloc a-completer" aria-labelledby="a-completer">
      <div className="tete">
        <h2 id="a-completer" className="section">
          À compléter
        </h2>
        <p className="gris">{fiches.nombre}</p>
        {fiches.toutes && (
          <button
            type="button"
            className="souligne"
            onClick={() => toutReafficher({ a_completer: true })}
          >
            {fiches.toutes}
          </button>
        )}
      </div>
      <div className="cartes">
        {fiches.fiches.map(({ numero, nom, ajout }) => (
          <div className="carte" key={numero}>
            <div className="fiche">
              <p id={`attente-${numero}`}>{nom}</p>
              <p className="gris">{ajout}</p>
            </div>
            <button
              id={`carte-${numero}`}
              type="button"
              className="toute souligne"
              aria-describedby={`attente-${numero}`}
              onClick={() => completer(numero, `carte-${numero}`)}
            >
              Compléter
            </button>
          </div>
        ))}
      </div>
    </section>
  );
}

function Ajouter({ aspect, ajouter }: Pick<Gestes, "ajouter"> & { aspect: string }) {
  return (
    <button id="ajouter" type="button" className={aspect} onClick={ajouter}>
      Ajouter une entreprise
    </button>
  );
}

function Importer({ aspect, importer }: Pick<Gestes, "importer"> & { aspect: string }) {
  return (
    <button id="importer" type="button" className={aspect} onClick={importer}>
      Importer un fichier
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
      <button type="button" className="bouton bouton-plein" onClick={() => toutReafficher()}>
        Tout réafficher
      </button>
    </div>
  );
}

function Tableau({ page, ouvrir, completer, chercher }: Gestes & { page: PageListe }) {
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
                    {details.a_completer ? (
                      <button
                        id={`completer-${numero}`}
                        type="button"
                        className="bouton doux"
                        aria-describedby={`fiche-${numero}`}
                        onClick={() => completer(numero, `completer-${numero}`)}
                      >
                        Compléter
                      </button>
                    ) : (
                      <Signe nom="ouvrir" />
                    )}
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
  ouvertes: boolean;
  basculer: () => void;
};

function Archivees({ archivees, ouvertes, basculer, ouvrir, remettre }: Cachees) {
  return (
    <>
      <button type="button" className="archivees" aria-expanded={ouvertes} onClick={basculer}>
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
                      aria-describedby={`fiche-${fiche.numero}`}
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
