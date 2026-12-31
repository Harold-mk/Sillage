import type { ReactNode } from "react";
import { Bloc } from "../composants/Bloc";
import { EnTete } from "../composants/EnTete";
import { Ville } from "../dessins/Ville";
import type { PageErreur } from "../pont";

type Props = { page: PageErreur; ouvrirLeDossier: () => void; avis: ReactNode };

/** Les données se refusent : Sillage dit pourquoi, et ne touche à rien. */
export function Erreur({ page, ouvrirLeDossier, avis }: Props) {
  return (
    <main>
      <EnTete titre={page.titre} sous={page.sous} dessin={<Ville />} />
      <div className="corps">
        <Bloc haut={page.haut} phrase={page.phrase} texte={page.texte} role="alert">
          {page.bouton && (
            <button type="button" className="bouton bouton-blanc" onClick={ouvrirLeDossier}>
              {page.bouton}
            </button>
          )}
        </Bloc>
      </div>
      {avis}
    </main>
  );
}
