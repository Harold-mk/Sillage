import { type DragEvent, useEffect, useEffectEvent, useLayoutEffect, useState } from "react";
import type { Message } from "../composants/Avis";
import { Bloc } from "../composants/Bloc";
import { EnTete } from "../composants/EnTete";
import { Pages } from "../composants/Pages";
import { Retour } from "../composants/Retour";
import { Signe } from "../composants/Signes";
import { Casier } from "../dessins/Casier";
import { confier, demander, type GesteDImport, type Groupe, type PageImport } from "../pont";

type Props = {
  page: PageImport;
  recevoir: (page: PageImport) => void;
  annoncer: (note: Message) => void;
  abandonner: () => void;
  voirLaListe: () => void;
  voirTout: () => void;
  essayer: (geste: () => Promise<void>) => Promise<void>;
};
const DEBUT = 250; // une lecture plus courte ne s'affiche même pas
const ENTRE_DEUX = 50; // l'aperçu d'un gros fichier avance à chaque demande
const COLONNES = [
  ["Identité", "Nom, groupe, SIREN, site web"],
  ["Catégories", "Taille, type, domaine, technologies"],
  ["Un contact", "Nom, fonction, adresse mail, téléphone"],
  ["Prospection", "Source, intérêt, page carrières, stagiaires de l’école"],
  ["Contexte", "Activité, actualité, notes"],
];

export function Importation({ page, recevoir, annoncer, voirLaListe, essayer, ...reste }: Props) {
  const { etape, bloc } = page;

  useLayoutEffect(() => {
    window.scrollTo(0, 0);
    document.getElementById(etape === "choix" ? "choisir" : "agir")?.focus();
  }, [etape]);
  const suivre = useEffectEvent(() =>
    essayer(async () => recevoir((await demander("suivre_lecture", {})).page)),
  );
  // biome-ignore lint/correctness/useExhaustiveDependencies: chaque réponse relance l'attente
  useEffect(() => {
    if (etape !== "lecture") return;
    const attente = setTimeout(suivre, ENTRE_DEUX);
    return () => clearTimeout(attente);
  }, [page]);
  useEffect(
    () => () => {
      // En quittant la page, une lecture en cours s'arrête et l'aperçu s'oublie.
      demander("abandonner_import", {}).catch(() => undefined);
    },
    [],
  );

  const lire = (action: "choisir_fichier" | "lire_fichier_depose") =>
    essayer(async () => {
      let suite = (await demander(action, {})).page;
      if (suite.etape === "lecture") {
        await new Promise((fini) => setTimeout(fini, DEBUT));
        suite = (await demander("suivre_lecture", {})).page;
      }
      recevoir(suite);
    });
  const telecharger = () =>
    essayer(async () => {
      const reponse = await demander("enregistrer_modele", {});
      if (reponse.etat === "enregistree") annoncer({ texte: reponse.note, role: "status" });
      if (reponse.etat === "refusee") annoncer({ texte: reponse.message, role: "alert" });
    });
  const gestes: Record<GesteDImport, () => void> = {
    modele: telecharger,
    importer: () => essayer(async () => recevoir((await demander("importer", {})).page)),
    changer: reste.abandonner,
    voir: reste.voirTout,
  };
  const tourner = (cle: Groupe["cle"], numero: number) =>
    essayer(async () => {
      const pages = { ecartees: 1, connues: 1, nouvelles: 1 };
      for (const groupe of page.groupes) pages[groupe.cle] = groupe.pages?.courante ?? 1;
      recevoir((await demander("tourner_apercu", { ...pages, [cle]: numero })).page);
    });

  return (
    <>
      <Retour revenir={voirLaListe} />
      <EnTete titre={page.titre} suite={page.suite} sous={page.sous} dessin={<Casier />} />
      <div className="corps colonnes">
        {etape === "choix" && (
          <div className="large">
            <Depot
              refus={page.refus}
              choisir={() => lire("choisir_fichier")}
              deposer={() => lire("lire_fichier_depose")}
            />
            <Colonnes />
          </div>
        )}
        {page.attente && <Attente {...page.attente} />}
        {page.groupes.length > 0 && (
          <div className="large apercu">
            {page.groupes.map((groupe) => (
              <UnGroupe
                key={groupe.cle}
                groupe={groupe}
                tourner={(numero) => tourner(groupe.cle, numero)}
              />
            ))}
          </div>
        )}
        <div className="etroite">
          <Bloc {...bloc} alerte={etape === "choix" ? "" : page.refus}>
            {bloc.boutons.map(({ cle, texte }, rang) => (
              <button
                key={texte}
                id={rang === 0 ? "agir" : undefined}
                type="button"
                className={rang === 0 ? "bouton bouton-blanc" : "bouton bouton-discret"}
                // Après « Importer », un autre bouton prend sa place sous un double-clic.
                onClick={(clic) => clic.detail < 2 && gestes[cle]()}
              >
                {texte}
              </button>
            ))}
          </Bloc>
        </div>
      </div>
    </>
  );
}

type AuDepot = { refus: string; choisir: () => void; deposer: () => void };

function Depot({ refus, choisir, deposer }: AuDepot) {
  const [survole, setSurvole] = useState(false);
  const lacher = (depot: DragEvent) => {
    setSurvole(false);
    confier(depot.dataTransfer.files);
    deposer();
  };
  return (
    <section
      className={survole ? "depot survole" : "depot"}
      aria-label="Ton fichier"
      onDragOver={() => setSurvole(true)}
      onDragLeave={() => setSurvole(false)}
      onDrop={lacher}
    >
      <p className="phrase">Dépose ton fichier ici</p>
      <button
        id="choisir"
        type="button"
        className="bouton bouton-plein"
        onClick={(clic) => clic.detail < 2 && choisir()} // un double-clic n'ouvre qu'une fenêtre
      >
        Choisir un fichier
      </button>
      {refus && (
        <p className="alerte" role="alert">
          {refus}
        </p>
      )}
    </section>
  );
}

function Colonnes() {
  return (
    <section aria-labelledby="colonnes">
      <h2 id="colonnes" className="section">
        Les colonnes
      </h2>
      <p className="explication">
        Seul le nom est obligatoire. Tu complètes le reste plus tard, dans Sillage.
      </p>
      <dl className="infos">
        {COLONNES.map(([famille, colonnes]) => (
          <div key={famille}>
            <dt>{famille}</dt>
            <dd>{colonnes}</dd>
          </div>
        ))}
      </dl>
      <p className="explication">
        Pas de colonne pour la ville : elle se note sur chaque candidature.
      </p>
    </section>
  );
}

function Attente({ phrase, texte }: { phrase: string; texte: string }) {
  return (
    <div className="large" role="status">
      <p>{phrase}</p>
      <p className="gris">{texte}</p>
      <div className="patience" aria-hidden="true">
        {["un", "deux", "trois", "quatre", "cinq", "six"].map((rang) => (
          <div key={rang} className="ligne" />
        ))}
      </div>
    </div>
  );
}

function UnGroupe({ groupe, tourner }: { groupe: Groupe; tourner: (page: number) => void }) {
  const titre = `groupe-${groupe.cle}`;
  return (
    <section aria-labelledby={titre}>
      <div className="titre-groupe">
        <h2 id={titre} className="section">
          {groupe.titre}
        </h2>
        <span className="gris">{groupe.nombre}</span>
      </div>
      <ul>
        {groupe.lignes.map((ligne) => (
          <li key={ligne.ligne} className={ligne.rien ? "ligne pale" : "ligne"}>
            <span className={`nom ${ligne.etat}`}>
              {ligne.etat === "faite" && <Signe nom="coche" />}
              <span>{ligne.nom}</span>
            </span>
            <span className="gris">
              {ligne.quoi}
              {ligne.plus.map((phrase) => (
                <span key={phrase} className="plus">
                  {phrase}
                </span>
              ))}
            </span>
            <span className="gris">{ligne.ligne}</span>
          </li>
        ))}
      </ul>
      {groupe.pages && <Pages pages={groupe.pages} nom={groupe.cle} tourner={tourner} />}
    </section>
  );
}
