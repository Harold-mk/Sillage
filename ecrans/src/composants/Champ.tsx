import type { Choix } from "../pont";
import { MenuDeroulant, Option } from "./MenuDeroulant";
import { Signe } from "./Signes";

/** Ce que tout champ reçoit : son nom, ce qui y est écrit, et s'il faut le corriger. */
export type Lien = {
  id: string;
  valeur: string;
  ecrire: (texte: string) => void;
  fautif: boolean;
};
type Props = Lien & { titre: string; indication?: string };

export const REFUS = "refus"; // le message qui explique ce qu'il faut corriger

function attributs({ id, valeur, ecrire, fautif, indication }: Props) {
  return {
    id,
    value: valeur,
    placeholder: indication,
    autoComplete: "off",
    spellCheck: false,
    "aria-invalid": fautif || undefined,
    "aria-describedby": fautif ? REFUS : undefined,
    onChange: (saisie: { target: { value: string } }) => ecrire(saisie.target.value),
  };
}

export function ChampTexte(props: Props) {
  return (
    <label className="champ">
      <span className="gris">{props.titre}</span>
      <input type="text" {...attributs(props)} />
    </label>
  );
}

/** Un champ sans étiquette à gauche : son nom s'écrit dedans tant qu'il est vide. */
export function ChampCourt(props: Props) {
  return (
    <input
      type="text"
      className="champ-court"
      aria-label={props.titre}
      {...attributs({ ...props, indication: props.titre })}
    />
  );
}

export function TexteLong({ lignes = 2, ...props }: Props & { lignes?: number }) {
  return (
    <textarea
      className="texte-long"
      rows={lignes}
      aria-label={props.titre}
      {...attributs(props)}
      spellCheck
    />
  );
}

/** Le bouton d'un champ qui ouvre un menu. */
export function Affiche({ titre, texte, vide }: { titre: string; texte: string; vide: boolean }) {
  return (
    <>
      <span className="gris">{titre}</span>
      <span className={vide ? "valeur gris" : "valeur"}>
        <span>{texte}</span>
        <Signe nom="bas" />
      </span>
    </>
  );
}

type Menu = { titre: string; indication: string; options: Choix[] };

/** Un seul choix. Cliquer dessus une seconde fois l'enlève. */
export function ChampChoix({
  titre,
  indication,
  options,
  valeur,
  ecrire,
}: Menu & Pick<Lien, "valeur" | "ecrire">) {
  const choisi = valeur && options.find((option) => option.valeur === valeur)?.texte;
  return (
    <MenuDeroulant
      nom={titre}
      aspect="champ"
      bouton={<Affiche titre={titre} texte={choisi || indication} vide={!choisi} />}
    >
      {(fermer) =>
        options.map((option) => (
          <Option
            key={option.valeur}
            texte={option.texte}
            choisie={option.valeur === valeur}
            choisir={() => {
              ecrire(option.valeur === valeur ? "" : option.valeur);
              fermer();
            }}
          />
        ))
      }
    </MenuDeroulant>
  );
}
