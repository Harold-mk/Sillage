import { type FormEvent, type ReactNode, useEffect, useRef, useState } from "react";
import { Bloc } from "../composants/Bloc";
import { EnTete } from "../composants/EnTete";
import { Immeuble } from "../dessins/Immeuble";
import { demander, type PageListe } from "../pont";

type Props = {
  revenir: () => void;
  terminer: (liste: PageListe, note: string) => void;
  essayer: (geste: () => Promise<void>) => Promise<void>;
  avis: ReactNode;
};

export function Nouvelle({ revenir, terminer, essayer, avis }: Props) {
  const champ = useRef<HTMLInputElement>(null);
  const enCours = useRef(false);
  const [nom, setNom] = useState("");
  const [connue, setConnue] = useState<string | null>(null);
  const [autre, setAutre] = useState(false);
  const [refus, setRefus] = useState("");

  useEffect(() => champ.current?.focus(), []);
  useEffect(() => {
    const echap = (touche: KeyboardEvent) => touche.key === "Escape" && revenir();
    window.addEventListener("keydown", echap);
    return () => window.removeEventListener("keydown", echap);
  }, [revenir]);
  useEffect(() => {
    let perime = false; // une réponse en retard ne parle plus du nom affiché
    // Un échec ne dit rien ici : Sillage refait la recherche à l'enregistrement.
    demander("verifier_nom", { nom })
      .then((reponse) => reponse.connue)
      .catch(() => null)
      .then((trouvee) => perime || setConnue(trouvee));
    return () => {
      perime = true;
    };
  }, [nom]);

  const enregistrer = async (envoi: FormEvent) => {
    envoi.preventDefault();
    if (enCours.current) return;
    enCours.current = true;
    await essayer(async () => {
      const reponse = await demander("enregistrer", { nom, autre });
      if (reponse.etat === "enregistree") terminer(reponse.page, reponse.note);
      else if (reponse.etat === "connue") setConnue(reponse.connue);
      else setRefus(reponse.message);
    });
    enCours.current = false;
  };
  const ecrire = (texte: string) => {
    setNom(texte);
    setRefus("");
    if (autre) {
      setAutre(false); // « C’en est une autre » ne valait que pour le nom d’avant
      setConnue(null);
    }
  };
  const confirmerAutre = () => {
    setAutre(true);
    champ.current?.focus();
  };

  // « key » : sans elle, le bouton de l’alerte deviendrait « Enregistrer » pendant le clic.
  const alerte = connue !== null && !autre;
  return (
    <main>
      <button type="button" className="retour" onClick={revenir}>
        <Fleche />
        Entreprises
      </button>
      <EnTete
        titre="Nouvelle entreprise."
        suite={alerte ? "Tu la connais déjà." : "Qui est-ce ?"}
        sous="Elle rejoint ta liste, avec ou sans candidature."
        dessin={<Immeuble />}
      />
      <form className="corps colonnes" onSubmit={enregistrer}>
        <div className="large">
          <h2 className="section">L’essentiel</h2>
          <label className="champ">
            <span className="gris">Nom</span>
            <input
              ref={champ}
              type="text"
              autoComplete="off"
              spellCheck={false}
              value={nom}
              onChange={(saisie) => ecrire(saisie.target.value)}
            />
          </label>
        </div>
        {alerte ? (
          <Bloc key="alerte" haut="Déjà dans ta liste" phrase={connue} role="alert">
            <button type="button" className="bouton bouton-blanc" onClick={confirmerAutre}>
              C’en est une autre
            </button>
          </Bloc>
        ) : (
          <Bloc key="saisie" haut="Nouvelle entreprise" phrase="Le nom suffit" alerte={refus}>
            <button type="submit" className="bouton bouton-blanc">
              Enregistrer
            </button>
          </Bloc>
        )}
      </form>
      {avis}
    </main>
  );
}

function Fleche() {
  return (
    <svg
      aria-hidden="true"
      width="14"
      height="12"
      viewBox="0 0 14 12"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M13 6H1.5M6 1.5 1.5 6 6 10.5" />
    </svg>
  );
}
