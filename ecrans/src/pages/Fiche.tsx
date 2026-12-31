import { type ReactNode, useState } from "react";
import { TexteLong } from "../composants/Champ";
import { Contacts } from "../composants/Contacts";
import { EnTete } from "../composants/EnTete";
import { MenuDeroulant, Option } from "../composants/MenuDeroulant";
import { Retour } from "../composants/Retour";
import { Signe } from "../composants/Signes";
import { Immeuble } from "../dessins/Immeuble";
import { demander, type PageFiche, type PageSupprimee } from "../pont";

type Props = {
  page: PageFiche;
  voirLaListe: () => void;
  modifier: () => void;
  archiver: () => void;
  remettre: () => void;
  demanderDeSupprimer: () => void;
  recevoir: (page: PageFiche, note: string) => void;
  essayer: (geste: () => Promise<void>) => Promise<void>;
  avis: ReactNode;
};

export function Fiche({ page, voirLaListe, recevoir, essayer, avis, ...gestes }: Props) {
  const ouvrirSite = (champ: string) =>
    essayer(async () => {
      await demander("ouvrir_site", { numero: page.numero, champ });
    });
  return (
    <main>
      <Retour revenir={voirLaListe} />
      <EnTete titre={page.titre} suite={page.suite} sous={page.sous} dessin={<Immeuble />} />
      <div className="corps">
        <div className="outils">
          {page.archivee ? (
            <button id="modifier" type="button" className="bouton" onClick={gestes.remettre}>
              Remettre dans la liste
            </button>
          ) : (
            <button id="modifier" type="button" className="bouton" onClick={gestes.modifier}>
              Modifier la fiche
            </button>
          )}
          <MenuDeroulant
            id="plus"
            nom="Archiver ou supprimer"
            aspect="bouton"
            bouton={
              <>
                Archiver ou supprimer
                <Signe nom="bas" />
              </>
            }
          >
            {(fermer) => (
              <>
                {!page.archivee && (
                  <Option
                    texte="Archiver"
                    choisir={() => {
                      fermer();
                      gestes.archiver();
                    }}
                  />
                )}
                <Option
                  texte="Supprimer"
                  choisir={() => {
                    fermer();
                    gestes.demanderDeSupprimer();
                  }}
                />
              </>
            )}
          </MenuDeroulant>
        </div>
        <div className="colonnes">
          <div className="large">
            {page.sait.length > 0 && (
              <section aria-label="Ce que tu sais d’eux">
                <h2 className="section">Ce que tu sais d’eux</h2>
                {page.sait.map((texte) => (
                  <p key={texte} className="lisible">
                    {texte}
                  </p>
                ))}
              </section>
            )}
            {page.infos.length > 0 && (
              <section aria-label="La fiche">
                <h2 className="section">La fiche</h2>
                <dl className="infos">
                  {page.infos.map((info) => (
                    <div key={info.titre}>
                      <dt>{info.titre}</dt>
                      <dd>
                        {info.site ? (
                          <button
                            type="button"
                            className="souligne"
                            title="Ouvrir dans ton navigateur"
                            onClick={() => ouvrirSite(info.site)}
                          >
                            {info.texte}
                          </button>
                        ) : (
                          info.texte
                        )}
                      </dd>
                    </div>
                  ))}
                </dl>
              </section>
            )}
          </div>
          <div className="etroite">
            <Contacts key={page.numero} page={page} recevoir={recevoir} essayer={essayer} />
            <Notes key={`notes-${page.numero}`} page={page} essayer={essayer} />
          </div>
        </div>
      </div>
      {avis}
    </main>
  );
}

/** Chaque frappe s'enregistre. Le pont garde l'ordre : la dernière écrite est la dernière gardée. */
function Notes({ page, essayer }: Pick<Props, "page" | "essayer">) {
  const [notes, setNotes] = useState(page.notes);
  const [refus, setRefus] = useState("");
  const noter = (texte: string) => {
    setNotes(texte);
    essayer(async () => {
      const reponse = await demander("noter", { numero: page.numero, notes: texte });
      setRefus(reponse.etat === "refusee" ? reponse.message : "");
    });
  };
  return (
    <section aria-label="Mes notes">
      <h2 className="section">Mes notes</h2>
      <div className="champs">
        <TexteLong
          id="notes"
          titre="Mes notes"
          indication="Ce que tu veux retrouver le jour où ils appellent"
          lignes={4}
          valeur={notes}
          ecrire={noter}
          fautif={false}
        />
      </div>
      {refus ? (
        <p className="aide alerte" role="alert">
          {refus}
        </p>
      ) : (
        <p className="aide">Tes notes s’enregistrent toutes seules.</p>
      )}
    </section>
  );
}

type Supprimees = { page: PageSupprimee; voirLaListe: () => void; avis: ReactNode };

export function Supprimee({ page, voirLaListe, avis }: Supprimees) {
  return (
    <main>
      <Retour revenir={voirLaListe} />
      <EnTete titre={page.titre} suite={page.suite} sous={page.sous} dessin={<Immeuble />} />
      <div className="corps">
        <button id="voir" type="button" className="bouton bouton-plein" onClick={voirLaListe}>
          Voir mes entreprises
        </button>
      </div>
      {avis}
    </main>
  );
}
