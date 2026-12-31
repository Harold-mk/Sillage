import { useEffect, useState } from "react";
import { flushSync } from "react-dom";
import { Menu } from "./composants/Menu";
import { useSommeil } from "./composants/sommeil";
import { Liste } from "./pages/Liste";
import { demander, type PageErreur, type PageListe, type Theme } from "./pont";

export function App() {
  const [theme, setTheme] = useState<Theme>();
  const [page, setPage] = useState<PageListe | PageErreur>();
  const [note, setNote] = useState("");
  const dort = useSommeil();

  useEffect(() => {
    demander("ouvrir", {}).then((depart) => {
      setTheme(depart.theme);
      setPage(depart.page);
    });
  }, []);

  if (!theme || page?.genre !== "liste") return null; // la fenêtre a déjà la couleur du thème

  const changerTheme = async () => {
    const suivant = (await demander("changer_theme", {})).theme;
    document.startViewTransition(() => flushSync(() => setTheme(suivant)));
  };
  const fermerLaNote = () => setNote("");
  return (
    <div className="page" data-theme={theme} data-dort={dort}>
      <Menu theme={theme} changerTheme={changerTheme} allerALaListe={fermerLaNote} />
      <Liste page={page} ajouter={fermerLaNote} note={note} fermerLaNote={fermerLaNote} />
    </div>
  );
}
