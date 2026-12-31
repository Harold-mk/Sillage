export type Message = { texte: string; role: "status" | "alert" };

export const IMPREVU: Message = {
  texte: "Ça n’a pas marché : problème imprévu. Réessaie. Si cela recommence, rouvre Sillage.",
  role: "alert",
};

/** La note sous la page : une bonne nouvelle, ou un clic qui a échoué. */
export function Avis({ avis, fermer }: { avis: Message; fermer?: () => void }) {
  return (
    <div className="avis" role={avis.role}>
      <span>{avis.texte}</span>
      {fermer && (
        <button type="button" className="bouton bouton-discret" onClick={fermer}>
          Fermer
        </button>
      )}
    </div>
  );
}
