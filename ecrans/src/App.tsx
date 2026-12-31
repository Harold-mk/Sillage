import { useEffect, useEffectEvent, useLayoutEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";
import { Avis, IMPREVU, type Message } from "./composants/Avis";
import { Menu } from "./composants/Menu";
import { useSommeil } from "./composants/sommeil";
import { Erreur } from "./pages/Erreur";
import { Fiche, Supprimee } from "./pages/Fiche";
import { Liste } from "./pages/Liste";
import { Saisie } from "./pages/Saisie";
import {
  type Criteres,
  demander,
  type Saisie as Ecrit,
  type Page,
  type PageFiche,
  type PageListe,
  type PageSaisie,
  type Theme,
} from "./pont";

/** Comment on est arrivé sur la page : où le clavier reprend, et la page d'avant. */
type Arrivee = { cible?: string; avant?: Vue };
type Vue = { page: Page; arrivee: Arrivee; entamee?: boolean };

export function App() {
  const [theme, setTheme] = useState<Theme>();
  const [vue, setVue] = useState<Vue>();
  const [message, setMessage] = useState<Message>();
  const criteres = useRef<Criteres>(null); // la dernière liste vue, pour y revenir
  const dort = useSommeil();

  const montrer = (suivante: Vue, note?: Message) => {
    if (suivante.page.genre === "liste") criteres.current = suivante.page.criteres;
    setVue(suivante);
    setMessage(note);
  };
  /** Un clic qui échoue se dit toujours, et l'écran reste comme il était. */
  const essayer = async (geste: () => Promise<void>) => {
    setMessage((avant) => (avant === IMPREVU ? undefined : avant));
    await geste().catch(() => setMessage(IMPREVU));
  };
  const dire = (texte: string) => setMessage({ texte, role: "alert" });
  /** Rien n'est enregistré, et rien n'est perdu : « Reprendre » rend tout ce qui était écrit. */
  const abandon = (): Message | undefined => {
    if (!vue?.entamee) return undefined;
    const reprendre = () => montrer({ ...vue, arrivee: { ...vue.arrivee } });
    const geste = { texte: "Reprendre", faire: reprendre };
    return { texte: "Saisie abandonnée.", role: "status", geste };
  };
  const abandonner = () => vue?.arrivee.avant && montrer(vue.arrivee.avant, abandon());
  const fermerLaQuestion = () => {
    setMessage(undefined);
    if (message?.question) document.getElementById("plus")?.focus();
  };
  const echap = useEffectEvent((touche: KeyboardEvent) => {
    if (touche.key !== "Escape") return;
    if (message?.question) fermerLaQuestion();
    else if (vue?.page.genre === "saisie") abandonner();
  });

  useEffect(() => {
    window.addEventListener("keydown", echap);
    // Sans réponse, il n'y a pas de page : Python ferme la fenêtre, et Windows le dit.
    demander("ouvrir", {}).then((depart) => {
      setTheme(depart.theme);
      setVue({ page: depart.page, arrivee: {} });
      if (depart.page.genre === "liste") criteres.current = depart.page.criteres;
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
  const commencer = (depart: { page: PageSaisie }, cible: string) =>
    montrer({ ...depart, arrivee: { cible: "nom", avant: { page, arrivee: { cible } } } });
  const ajouter = () =>
    essayer(async () => commencer(await demander("commencer_saisie", {}), "ajouter"));
  const modifier = (numero: number) =>
    essayer(async () =>
      commencer(await demander("commencer_modification", { numero }), "modifier"),
    );
  const voirLaListe = () =>
    essayer(async () => {
      if (!criteres.current) return;
      const cible = page.genre === "fiche" ? `fiche-${page.numero}` : "ajouter";
      montrer({ ...(await demander("lister", criteres.current)), arrivee: { cible } });
    });
  const ouvrir = (numero: number) =>
    essayer(async () =>
      montrer({ ...(await demander("ouvrir_fiche", { numero })), arrivee: { cible: "modifier" } }),
    );
  const ouvrirConnue = (nom: string) =>
    essayer(async () => {
      const fiche = await demander("ouvrir_fiche_connue", { nom });
      montrer({ ...fiche, arrivee: { cible: "modifier" } }, abandon());
    });
  const deplacer = (action: "archiver" | "remettre", numero: number, annule = false) =>
    essayer(async () => {
      const reponse = await demander(action, { numero });
      if (reponse.etat === "refusee") return dire(reponse.message);
      const retour = action === "archiver" ? "remettre" : "archiver";
      const geste = { texte: "Annuler", faire: () => deplacer(retour, numero, true) };
      const note: Message = { texte: reponse.note, role: "status", geste };
      montrer({ page: reponse.page, arrivee: { cible: "modifier" } }, annule ? undefined : note);
    });
  const supprimer = (numero: number) =>
    essayer(async () => {
      const reponse = await demander("supprimer", { numero });
      if (reponse.etat === "refusee") return dire(reponse.message);
      montrer({ page: reponse.page, arrivee: { cible: "voir" } });
    });
  const demanderDeSupprimer = (fiche: PageFiche) => {
    const geste = { texte: "Supprimer", faire: () => supprimer(fiche.numero) };
    setMessage({ texte: fiche.suppression, role: "alert", geste, question: true });
  };
  /** La même fiche, après un geste sur ses contacts : la page ne bouge pas. */
  const recevoir = (fiche: PageFiche, note: string) => {
    setVue((avant) => avant && { ...avant, page: fiche });
    setMessage(note ? { texte: note, role: "status" } : undefined);
  };
  const changer = (champs: Partial<Ecrit>) =>
    setVue((avant) => {
      if (avant?.page.genre !== "saisie") return avant;
      const saisie = { ...avant.page.saisie, ...champs };
      return { ...avant, page: { ...avant.page, saisie }, entamee: true };
    });
  const terminer = (suivante: PageListe | PageFiche, note: string) => {
    const cible = suivante.genre === "liste" ? "ajouter" : "modifier";
    montrer({ page: suivante, arrivee: { cible } }, { texte: note, role: "status" });
  };
  const avis = message && <Avis avis={message} fermer={fermerLaQuestion} />;

  return (
    <div className="page" data-theme={theme} data-dort={dort}>
      {page.genre === "erreur" ? (
        <Menu />
      ) : (
        <Menu
          theme={theme}
          changerTheme={changerTheme}
          allerALaListe={page.genre === "saisie" ? abandonner : voirLaListe}
        />
      )}
      {page.genre === "erreur" && (
        <Erreur page={page} ouvrirLeDossier={ouvrirLeDossier} avis={avis} />
      )}
      {page.genre === "liste" && (
        <Liste page={page} ajouter={ajouter} ouvrir={ouvrir} avis={avis} />
      )}
      {page.genre === "fiche" && (
        <Fiche
          page={page}
          voirLaListe={voirLaListe}
          modifier={() => modifier(page.numero)}
          archiver={() => deplacer("archiver", page.numero)}
          remettre={() => deplacer("remettre", page.numero)}
          demanderDeSupprimer={() => demanderDeSupprimer(page)}
          recevoir={recevoir}
          essayer={essayer}
          avis={avis}
        />
      )}
      {page.genre === "supprimee" && (
        <Supprimee page={page} voirLaListe={voirLaListe} avis={avis} />
      )}
      {page.genre === "saisie" && (
        <Saisie
          page={page}
          changer={changer}
          abandonner={abandonner}
          terminer={terminer}
          ouvrirConnue={ouvrirConnue}
          essayer={essayer}
          avis={avis}
        />
      )}
    </div>
  );
}
