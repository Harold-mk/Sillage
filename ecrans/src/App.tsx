import { useEffect, useEffectEvent, useLayoutEffect, useState } from "react";
import { flushSync } from "react-dom";
import { Avis, IMPREVU, type Message } from "./composants/Avis";
import { Menu } from "./composants/Menu";
import { useSommeil } from "./composants/sommeil";
import { Erreur } from "./pages/Erreur";
import { Liste } from "./pages/Liste";
import { Saisie } from "./pages/Saisie";
import { demander, type Saisie as Ecrit, type Page, type PageListe, type Theme } from "./pont";

/** Comment on est arrivé sur la page : où le clavier reprend, et la page d'avant. */
type Arrivee = { cible?: string; avant?: Vue };
type Vue = { page: Page; arrivee: Arrivee; entamee?: boolean };

export function App() {
  const [theme, setTheme] = useState<Theme>();
  const [vue, setVue] = useState<Vue>();
  const [message, setMessage] = useState<Message>();
  const dort = useSommeil();

  const montrer = (suivante: Vue, note?: Message) => {
    setVue(suivante);
    setMessage(note);
  };
  /** Un clic qui échoue se dit toujours, et l'écran reste comme il était. */
  const essayer = async (geste: () => Promise<void>) => {
    setMessage((avant) => (avant === IMPREVU ? undefined : avant));
    await geste().catch(() => setMessage(IMPREVU));
  };
  /** Rien n'est enregistré, et rien n'est perdu : « Reprendre » rend tout ce qui était écrit. */
  const abandonner = () => {
    if (!vue?.arrivee.avant) return;
    const reprendre = () => montrer({ ...vue, arrivee: { ...vue.arrivee } });
    const note: Message = {
      texte: "Saisie abandonnée.",
      role: "status",
      geste: { texte: "Reprendre", faire: reprendre },
    };
    montrer(vue.arrivee.avant, vue.entamee ? note : undefined);
  };
  const echap = useEffectEvent((touche: KeyboardEvent) => {
    if (touche.key === "Escape" && vue?.page.genre === "saisie") abandonner();
  });

  useEffect(() => {
    window.addEventListener("keydown", echap);
    // Sans réponse, il n'y a pas de page : Python ferme la fenêtre, et Windows le dit.
    demander("ouvrir", {}).then((depart) => {
      setTheme(depart.theme);
      setVue({ page: depart.page, arrivee: {} });
    });
    return () => window.removeEventListener("keydown", echap);
  }, []);
  const arrivee = vue?.arrivee;
  useLayoutEffect(() => {
    if (!arrivee) return;
    window.scrollTo(0, 0);
    if (arrivee.cible) document.getElementById(arrivee.cible)?.focus();
  }, [arrivee]);

  if (!theme || !vue) return null; // la fenêtre a déjà la couleur du thème

  const { page } = vue;
  const changerTheme = () =>
    essayer(async () => {
      const suivant = (await demander("changer_theme", {})).theme;
      document.startViewTransition(() => flushSync(() => setTheme(suivant)));
    });
  const ouvrirLeDossier = () =>
    essayer(async () => {
      await demander("ouvrir_dossier", {});
    });
  const ajouter = () =>
    essayer(async () => {
      const depart = await demander("commencer_saisie", {});
      const avant = { page, arrivee: { cible: "ajouter" } };
      montrer({ ...depart, arrivee: { cible: "nom", avant } });
    });
  const changer = (champs: Partial<Ecrit>) =>
    setVue((avant) => {
      if (avant?.page.genre !== "saisie") return avant;
      const saisie = { ...avant.page.saisie, ...champs };
      return { ...avant, page: { ...avant.page, saisie }, entamee: true };
    });
  const terminer = (liste: PageListe, note: string) =>
    montrer({ page: liste, arrivee: { cible: "ajouter" } }, { texte: note, role: "status" });
  const avis = message && <Avis avis={message} fermer={() => setMessage(undefined)} />;

  return (
    <div className="page" data-theme={theme} data-dort={dort}>
      {page.genre === "erreur" ? (
        <Menu />
      ) : (
        <Menu theme={theme} changerTheme={changerTheme} allerALaListe={abandonner} />
      )}
      {page.genre === "erreur" && (
        <Erreur page={page} ouvrirLeDossier={ouvrirLeDossier} avis={avis} />
      )}
      {page.genre === "liste" && <Liste page={page} ajouter={ajouter} avis={avis} />}
      {page.genre === "saisie" && (
        <Saisie
          page={page}
          changer={changer}
          abandonner={abandonner}
          terminer={terminer}
          essayer={essayer}
          avis={avis}
        />
      )}
    </div>
  );
}
