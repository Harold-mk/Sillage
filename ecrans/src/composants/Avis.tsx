import { Signe } from "./Signes";

type Geste = { texte: string; faire: () => void };
export type Message = { texte: string; role: "status" | "alert"; geste?: Geste };

export const IMPREVU: Message = {
  texte: "Ça n’a pas marché : problème imprévu. Réessaie. Si cela recommence, rouvre Sillage.",
  role: "alert",
};

/** La note sous la page : ce qui vient de changer et comment l'annuler, ou un clic qui a échoué. */
export function Avis({ avis, fermer }: { avis: Message; fermer: () => void }) {
  return (
    <div className="avis" role={avis.role}>
      <span>{avis.texte}</span>
      {avis.geste ? (
        <>
          <button type="button" className="bouton bouton-discret" onClick={avis.geste.faire}>
            {avis.geste.texte}
          </button>
          <button
            type="button"
            className="bouton bouton-discret bouton-icone"
            aria-label="Fermer"
            title="Fermer"
            onClick={fermer}
          >
            <Signe nom="croix" />
          </button>
        </>
      ) : (
        <button type="button" className="bouton bouton-discret" onClick={fermer}>
          Fermer
        </button>
      )}
    </div>
  );
}
