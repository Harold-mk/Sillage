import { Bloc } from "../composants/Bloc";
import { EnTete } from "../composants/EnTete";
import { Ville } from "../dessins/Ville";
import { demander, type PageErreur } from "../pont";

/** Les données se refusent : Sillage dit pourquoi, et ne touche à rien. */
export function Erreur({ page }: { page: PageErreur }) {
  return (
    <main>
      <EnTete titre={page.titre} sous={page.sous} dessin={<Ville />} />
      <div className="corps">
        <Bloc haut={page.haut} phrase={page.phrase} texte={page.texte} role="alert">
          {page.bouton && (
            <button
              type="button"
              className="bouton bouton-blanc"
              onClick={() => demander("ouvrir_dossier", {})}
            >
              {page.bouton}
            </button>
          )}
        </Bloc>
      </div>
    </main>
  );
}
