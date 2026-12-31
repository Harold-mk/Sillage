import { useState } from "react";
import { type Choix, demander } from "../pont";
import { Affiche } from "./Champ";
import { Case, MenuDeroulant } from "./MenuDeroulant";

type Props = {
  connus: Choix[];
  choisis: string[];
  choisir: (domaines: string[]) => void;
  essayer: (geste: () => Promise<void>) => Promise<void>;
};

/** Un ou plusieurs domaines. Un nouveau n'existe pour les autres fiches qu'à l'enregistrement. */
export function ChampDomaines({ connus, choisis, choisir, essayer }: Props) {
  const [nouveau, setNouveau] = useState("");
  const [refus, setRefus] = useState("");
  const anciens = connus.map((domaine) => domaine.valeur);
  const proposes = [...anciens, ...choisis.filter((nom) => !anciens.includes(nom))];

  const ajouter = () =>
    essayer(async () => {
      const reponse = await demander("nommer_domaine", { nom: nouveau, connus: proposes });
      if ("message" in reponse) return setRefus(reponse.message);
      if (!choisis.includes(reponse.nom)) choisir([...choisis, reponse.nom]);
      setNouveau("");
    });

  return (
    <MenuDeroulant
      nom="Domaine"
      aspect="champ"
      large
      bouton={
        <Affiche
          titre="Domaine"
          texte={choisis.join(", ") || "Un ou plusieurs"}
          vide={choisis.length === 0}
        />
      }
    >
      {() => (
        <>
          <div className="options">
            {proposes.map((nom) => (
              <Case
                key={nom}
                texte={nom}
                choisie={choisis.includes(nom)}
                choisir={() =>
                  choisir(
                    choisis.includes(nom)
                      ? choisis.filter((choisi) => choisi !== nom)
                      : [...choisis, nom],
                  )
                }
              />
            ))}
          </div>
          <div className="nouveau">
            <input
              type="text"
              aria-label="Nouveau domaine"
              placeholder="Nouveau domaine"
              autoComplete="off"
              value={nouveau}
              onChange={(saisie) => {
                setNouveau(saisie.target.value);
                setRefus("");
              }}
              onKeyDown={(touche) => {
                if (touche.key !== "Enter") return;
                touche.preventDefault(); // la fiche, elle, ne s'enregistre pas encore
                ajouter();
              }}
            />
            <button type="button" className="bouton bouton-discret" onClick={ajouter}>
              Ajouter
            </button>
          </div>
          {refus && (
            <p className="alerte" role="alert">
              {refus}
            </p>
          )}
        </>
      )}
    </MenuDeroulant>
  );
}
