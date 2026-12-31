import { useCallback, useEffect, useState } from "react";
import { flushSync } from "react-dom";
import { Avis, IMPREVU, type Message } from "./composants/Avis";
import { Menu } from "./composants/Menu";
import { useSommeil } from "./composants/sommeil";
import { Erreur } from "./pages/Erreur";
import { Liste } from "./pages/Liste";
import { Nouvelle } from "./pages/Nouvelle";
import { demander, type PageErreur, type PageListe, type Theme } from "./pont";

export function App() {
  const [theme, setTheme] = useState<Theme>();
  const [page, setPage] = useState<PageListe | PageErreur>();
  const [saisie, setSaisie] = useState<boolean | null>(null); // null : jamais ouverte
  const [message, setMessage] = useState<Message>();
  const dort = useSommeil();
  // Toujours la même fonction : sinon, l'écoute d'Échap serait remplacée pendant la touche.
  const revenir = useCallback(() => setSaisie((avant) => avant && false), []);
  /** Un clic qui échoue se dit toujours, et l'écran reste comme il était. */
  const essayer = async (geste: () => Promise<void>) => {
    setMessage((avant) => (avant === IMPREVU ? undefined : avant));
    await geste().catch(() => setMessage(IMPREVU));
  };

  useEffect(() => {
    // Sans réponse, il n'y a pas de page : Python ferme la fenêtre, et Windows le dit.
    demander("ouvrir", {}).then((depart) => {
      setTheme(depart.theme);
      setPage(depart.page);
    });
  }, []);

  if (!theme || !page) return null; // la fenêtre a déjà la couleur du thème

  const changerTheme = () =>
    essayer(async () => {
      const suivant = (await demander("changer_theme", {})).theme;
      document.startViewTransition(() => flushSync(() => setTheme(suivant)));
    });
  const ouvrirLeDossier = () =>
    essayer(async () => {
      await demander("ouvrir_dossier", {});
    });
  const ajouter = () => {
    setMessage(undefined);
    setSaisie(true);
  };
  const terminer = (liste: PageListe, note: string) => {
    setPage(liste);
    setMessage({ texte: note, role: "status" });
    setSaisie(false);
  };
  const avis = message && <Avis avis={message} fermer={() => setMessage(undefined)} />;

  if (page.genre === "erreur")
    return (
      <div className="page" data-theme={theme} data-dort={dort}>
        <Menu />
        <Erreur page={page} ouvrirLeDossier={ouvrirLeDossier} avis={avis} />
      </div>
    );
  return (
    <div className="page" data-theme={theme} data-dort={dort}>
      <Menu theme={theme} changerTheme={changerTheme} allerALaListe={revenir} />
      {saisie ? (
        <Nouvelle revenir={revenir} terminer={terminer} essayer={essayer} avis={avis} />
      ) : (
        <Liste page={page} ajouter={ajouter} deRetour={saisie === false} avis={avis} />
      )}
    </div>
  );
}
