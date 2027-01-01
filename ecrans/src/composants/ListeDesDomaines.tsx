import { type KeyboardEvent, type ReactNode, useState } from "react";
import { demander, type PageListe } from "../pont";
import { useEchap } from "./echap";
import { Signe } from "./Signes";
import { useUnSeul } from "./unSeul";

type Domaine = PageListe["domaines"][number];
type Props = {
  domaines: Domaine[];
  children: ReactNode; // les cases à cocher, tant qu'on ne modifie pas la liste
  relire: () => Promise<void>;
  essayer: (geste: () => Promise<void>) => Promise<void>;
};

/** Les domaines, à cocher ou à modifier. Rien ne change avant « Terminé ». */
export function ListeDesDomaines({ domaines, children, relire, essayer }: Props) {
  const [gardes, setGardes] = useState<Domaine[]>();
  const [nouveau, setNouveau] = useState("");
  const [refus, setRefus] = useState("");
  const enregistrerUneFois = useUnSeul(essayer);

  const montrer = (liste?: Domaine[]) => {
    setGardes(liste);
    setNouveau("");
    setRefus("");
    document.getElementById("domaines")?.focus();
  };
  useEchap(gardes !== undefined, montrer);
  const terminer = (liste: Domaine[]) =>
    enregistrerUneFois(async () => {
      const reponse = await demander("modifier_domaines", {
        numeros: liste.map((domaine) => domaine.numero),
        noms: liste.map((domaine) => domaine.nom),
        nouveau,
      });
      if (reponse.etat === "refusee") return setRefus(reponse.message);
      await relire();
      montrer();
    });
  const renommer = (numero: number, nom: string) =>
    setGardes(
      gardes?.map((domaine) => (domaine.numero === numero ? { ...domaine, nom } : domaine)),
    );
  const clavier = (touche: KeyboardEvent) => {
    if (touche.key === "Enter" && gardes) terminer(gardes);
  };

  return (
    <div className="en-deux">
      {gardes ? (
        <fieldset className="groupe">
          <legend>Domaine</legend>
          <div className="domaines">
            {gardes.map(({ numero, nom, fiches }) => (
              <div key={numero}>
                <input
                  type="text"
                  aria-label="Nom du domaine"
                  autoComplete="off"
                  value={nom}
                  onChange={(saisie) => renommer(numero, saisie.target.value)}
                  onKeyDown={clavier}
                />
                {fiches > 0 ? (
                  <span title="Fiches dans ce domaine">{fiches}</span>
                ) : (
                  <button
                    type="button"
                    className="bouton discret bouton-icone"
                    aria-label={`Supprimer le domaine ${nom}`}
                    title="Supprimer"
                    onClick={() => setGardes(gardes.filter((garde) => garde.numero !== numero))}
                  >
                    <Signe nom="croix" />
                  </button>
                )}
              </div>
            ))}
            <div>
              <input
                type="text"
                aria-label="Nouveau domaine"
                placeholder="Nouveau"
                autoComplete="off"
                value={nouveau}
                onChange={(saisie) => setNouveau(saisie.target.value)}
                onKeyDown={clavier}
              />
            </div>
          </div>
        </fieldset>
      ) : (
        children
      )}
      {refus && (
        <p className="alerte" role="alert">
          {refus}
        </p>
      )}
      <button
        id="domaines"
        type="button"
        className="lien"
        onClick={() => (gardes ? terminer(gardes) : montrer(domaines))}
      >
        {gardes ? "Terminé" : "Modifier la liste"}
      </button>
    </div>
  );
}
