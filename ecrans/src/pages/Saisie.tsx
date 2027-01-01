import { type FormEvent, useEffect, useState } from "react";
import { Bloc } from "../composants/Bloc";
import { ChampChoix, ChampCourt, ChampTexte, TexteLong } from "../composants/Champ";
import { ChampDomaines } from "../composants/ChampDomaines";
import { EnTete } from "../composants/EnTete";
import { Retour } from "../composants/Retour";
import { Signe } from "../composants/Signes";
import { useUnSeul } from "../composants/unSeul";
import { Immeuble } from "../dessins/Immeuble";
import {
  type Connue,
  demander,
  type PageFiche,
  type PageListe,
  type PageSaisie,
  type Refus,
  type Saisie as Saisies,
  type Textes,
} from "../pont";

type Props = {
  page: PageSaisie;
  changer: (champs: Partial<Saisies>) => void;
  abandonner: () => void;
  masquerLeRappel: () => void;
  terminer: (page: PageListe | PageFiche, note: string) => void;
  ouvrirConnue: (nom: string) => void;
  essayer: (geste: () => Promise<void>) => Promise<void>;
};
const RESTE: (keyof Textes)[] = [
  "technologies",
  "site_web",
  "page_carrieres",
  "source",
  "stagiaires",
  "interet",
  "groupe",
  "siren",
];

export function Saisie({ page, changer, abandonner, terminer, ouvrirConnue, ...reste }: Props) {
  const { masquerLeRappel, essayer } = reste;
  const { numero, saisie, choix } = page;
  const { nom, taille, type, domaines } = saisie;
  const enregistrerUneFois = useUnSeul(essayer);
  const [connue, setConnue] = useState<Connue>({ connue: null });
  const [autre, setAutre] = useState(false);
  const [refus, setRefus] = useState<Refus>();
  const [aFaire, setAFaire] = useState({ phrase: page.phrase, texte: page.texte });
  const [ouvert, setOuvert] = useState(!page.contact || RESTE.some((champ) => saisie[champ]));

  useEffect(() => {
    let perime = false; // une réponse en retard ne parle plus du nom affiché
    // Un échec ne dit rien ici : Sillage refait la recherche à l'enregistrement.
    const recherche =
      numero === null
        ? demander("verifier_nom", { nom })
        : demander("verifier_renommage", { numero, nom });
    recherche.catch(() => ({ connue: null })).then((trouvee) => perime || setConnue(trouvee));
    return () => {
      perime = true;
    };
  }, [numero, nom]);
  useEffect(() => {
    if (!page.rappel) return;
    // Les réponses arrivent dans l'ordre des demandes. Un échec laisse la phrase d'avant.
    demander("verifier_rappel", { taille, type, domaines }).then(setAFaire, () => undefined);
  }, [page.rappel, taille, type, domaines]);
  useEffect(() => {
    if (refus?.champ) document.getElementById(refus.champ)?.focus();
  }, [refus]);

  const enregistrer = (envoi: FormEvent) => {
    envoi.preventDefault();
    enregistrerUneFois(async () => {
      const reponse = await (numero === null
        ? demander("enregistrer", { ...saisie, autre })
        : demander("modifier", { numero, ...saisie, autre }));
      if (reponse.etat === "enregistree") return terminer(reponse.page, reponse.note);
      if (reponse.etat === "connue") return setConnue(reponse);
      setOuvert((avant) => avant || RESTE.some((champ) => champ === reponse.champ));
      setRefus(reponse);
    });
  };
  const ecrire = (champs: Partial<Saisies>) => {
    changer(champs);
    setRefus(undefined);
    if (autre && "nom" in champs) {
      setAutre(false); // « C’en est une autre » ne valait que pour le nom d’avant
      setConnue({ connue: null });
    }
  };
  const confirmerAutre = () => {
    setAutre(true);
    document.getElementById("nom")?.focus();
  };
  const lien = (champ: keyof Textes) => ({
    id: champ,
    valeur: saisie[champ],
    ecrire: (texte: string) => ecrire({ [champ]: texte }),
    fautif: refus?.champ === champ,
  });

  // « key » : sans elle, le bouton de l’alerte deviendrait « Enregistrer » pendant le clic.
  const alerte = autre ? null : connue.connue;
  return (
    <>
      <Retour revenir={abandonner} />
      <EnTete
        titre={page.titre}
        suite={alerte ? "Tu la connais déjà." : page.suite}
        sous={page.sous}
        dessin={<Immeuble />}
      />
      <form className="corps colonnes" onSubmit={enregistrer}>
        <div className="large">
          <h2 className="section">L’essentiel</h2>
          <div className="champs">
            <ChampTexte titre="Nom" indication="Son nom, seul obligatoire" {...lien("nom")} />
            <ChampChoix
              titre="Taille"
              indication="Choisir"
              options={choix.taille}
              {...lien("taille")}
            />
            <ChampChoix titre="Type" indication="Choisir" options={choix.type} {...lien("type")} />
            <ChampDomaines
              connus={choix.domaines}
              choisis={domaines}
              choisir={(choisis) => ecrire({ domaines: choisis })}
              essayer={essayer}
            />
          </div>
          <h2 className="section">Ce que tu sais d’eux</h2>
          <div className="champs">
            <TexteLong
              titre="Activité"
              indication="Leur activité, en une ou deux phrases"
              {...lien("activite")}
            />
            <TexteLong
              titre="Actualité"
              indication="Leur actualité : un projet, une annonce, une équipe qui grandit"
              {...lien("actualite")}
            />
          </div>
          <p className="aide">Facultatif.</p>
          <button
            type="button"
            className="deplier"
            aria-expanded={ouvert}
            onClick={() => setOuvert(!ouvert)}
          >
            Le reste, si tu le connais
            <Signe nom={ouvert ? "haut" : "bas"} />
          </button>
          {ouvert && (
            <div className="champs">
              <ChampTexte
                titre="Technologies"
                indication="SQL, Python…"
                {...lien("technologies")}
              />
              <ChampTexte titre="Site web" {...lien("site_web")} />
              <ChampTexte titre="Page carrières" {...lien("page_carrieres")} />
              <ChampChoix
                titre="Trouvée grâce à"
                indication="Choisir"
                options={choix.source}
                {...lien("source")}
              />
              <ChampChoix
                titre="Stagiaires de l’école"
                indication="Déjà accueillis ?"
                options={choix.stagiaires}
                {...lien("stagiaires")}
              />
              <ChampTexte titre="Ce qui t’intéresse" {...lien("interet")} />
              <ChampTexte
                titre="Groupe"
                indication="Si elle appartient à un groupe"
                {...lien("groupe")}
              />
              <ChampTexte titre="SIREN" indication="9 chiffres" {...lien("siren")} />
            </div>
          )}
        </div>
        <div className="etroite">
          {alerte ? (
            <Bloc
              key="alerte"
              haut={connue.archivee ? "Déjà dans tes archives" : "Déjà dans ta liste"}
              phrase={alerte}
              texte="Sa fiche existe déjà."
              role="alert"
            >
              <button
                type="button"
                className="bouton bouton-blanc"
                onClick={() => ouvrirConnue(nom)}
              >
                Ouvrir sa fiche
              </button>
              <button type="button" className="bouton bouton-discret" onClick={confirmerAutre}>
                C’en est une autre
              </button>
            </Bloc>
          ) : (
            <Bloc
              key="saisie"
              haut={page.haut}
              phrase={page.rappel ? aFaire.phrase : page.phrase}
              texte={page.rappel ? aFaire.texte : page.texte}
              alerte={refus?.message}
            >
              <button type="submit" className="bouton bouton-blanc">
                Enregistrer
              </button>
              {page.second && (
                <button
                  type="button"
                  className="bouton bouton-discret"
                  onClick={page.rappel ? masquerLeRappel : abandonner}
                >
                  {page.second}
                </button>
              )}
            </Bloc>
          )}
          {page.contact && !alerte && (
            <section aria-label="Un contact">
              <h2 className="section">Un contact</h2>
              <div className="champs">
                <ChampCourt titre="Nom" {...lien("contact_nom")} />
                <ChampCourt titre="Fonction" {...lien("contact_fonction")} />
                <ChampCourt titre="Adresse mail" {...lien("contact_mail")} />
                <ChampCourt titre="Téléphone" {...lien("contact_telephone")} />
              </div>
              <p className="aide">Facultatif. Tu pourras en ajouter d’autres.</p>
            </section>
          )}
        </div>
      </form>
    </>
  );
}
