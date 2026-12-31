import { useEffect } from "react";
import { Signe } from "./Signes";

type Geste = { texte: string; faire: () => void };
export type Message = {
  texte: string;
  role: "status" | "alert";
  geste?: Geste;
  question?: true; // rien n'est encore fait : « Annuler » remplace « Fermer »
};

export const IMPREVU: Message = {
  texte: "Ça n’a pas marché : problème imprévu. Réessaie. Si cela recommence, rouvre Sillage.",
  role: "alert",
};

/** La note sous la page : ce qui vient de changer et comment l'annuler, ou un clic qui a échoué. */
export function Avis({ avis, fermer }: { avis: Message; fermer: () => void }) {
  const { texte, role, geste, question } = avis;
  const icone = geste && !question;
  useEffect(() => {
    if (question) document.getElementById("fermer")?.focus();
  }, [question]);
  return (
    <div className="avis" role={role}>
      <span>{texte}</span>
      {geste && (
        <button type="button" className="bouton bouton-discret" onClick={geste.faire}>
          {geste.texte}
        </button>
      )}
      <button
        id="fermer"
        type="button"
        className={icone ? "bouton bouton-discret bouton-icone" : "bouton bouton-discret"}
        aria-label={icone ? "Fermer" : undefined}
        title={icone ? "Fermer" : undefined}
        onClick={fermer}
      >
        {icone ? <Signe nom="croix" /> : question ? "Annuler" : "Fermer"}
      </button>
    </div>
  );
}
