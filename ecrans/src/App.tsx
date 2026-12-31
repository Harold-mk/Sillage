import { useCallback, useEffect, useState } from "react";
import { flushSync } from "react-dom";
import { Menu } from "./composants/Menu";
import { useSommeil } from "./composants/sommeil";
import { Erreur } from "./pages/Erreur";
import { Liste } from "./pages/Liste";
import { Nouvelle } from "./pages/Nouvelle";
import { demander, type PageErreur, type PageListe, type Theme } from "./pont";

export function App() {
  const [theme, setTheme] = useState<Theme>();
  const [page, setPage] = useState<PageListe | PageErreur>();
  const [saisie, setSaisie] = useState(false);
  const [note, setNote] = useState("");
  const dort = useSommeil();
  // Toujours la même fonction : sinon, l'écoute d'Échap serait remplacée pendant la touche.
  const revenir = useCallback(() => setSaisie(false), []);

  useEffect(() => {
    demander("ouvrir", {}).then((depart) => {
      setTheme(depart.theme);
      setPage(depart.page);
    });
  }, []);

  if (!theme || !page) return null; // la fenêtre a déjà la couleur du thème

  const changerTheme = async () => {
    const suivant = (await demander("changer_theme", {})).theme;
    document.startViewTransition(() => flushSync(() => setTheme(suivant)));
  };
  const ajouter = () => {
    setNote("");
    setSaisie(true);
  };
  const terminer = (liste: PageListe, message: string) => {
    setPage(liste);
    setNote(message);
    setSaisie(false);
  };

  if (page.genre === "erreur")
    return (
      <div className="page" data-theme={theme} data-dort={dort}>
        <Menu />
        <Erreur page={page} />
      </div>
    );
  return (
    <div className="page" data-theme={theme} data-dort={dort}>
      <Menu theme={theme} changerTheme={changerTheme} allerALaListe={revenir} />
      {saisie ? (
        <Nouvelle revenir={revenir} terminer={terminer} />
      ) : (
        <Liste page={page} ajouter={ajouter} note={note} fermerLaNote={() => setNote("")} />
      )}
    </div>
  );
}
