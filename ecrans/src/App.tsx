import { useEffect, useEffectEvent, useLayoutEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";
import { Avis, IMPREVU, type Message } from "./composants/Avis";
import { useEchap } from "./composants/echap";
import { Menu } from "./composants/Menu";
import { Recherche } from "./composants/Recherche";
import { useSommeil } from "./composants/sommeil";
import { useUnSeul } from "./composants/unSeul";
import { Erreur } from "./pages/Erreur";
import { Fiche, Supprimee } from "./pages/Fiche";
import { Importation } from "./pages/Importation";
import { Liste } from "./pages/Liste";
import { Saisie } from "./pages/Saisie";
import {
  type Criteres,
  demander,
  type Saisie as Ecrit,
  type Filtre,
  type Page,
  type PageFiche,
  type PageImport,
  type PageListe,
  type PageSaisie,
  type Theme,
} from "./pont";

/** Comment on est arrivé sur la page : où le clavier reprend, et la page d'avant. */
type Arrivee = { cible?: string; avant?: Vue };
type Vue = { page: Page; arrivee: Arrivee; entamee?: boolean };

/** Un fichier lâché à côté de la zone prévue remplacerait la page de Sillage par son contenu. */
const retenir = (depot: DragEvent) => {
  if (!depot.dataTransfer?.types.includes("Files")) return;
  depot.preventDefault();
  const zone = depot.target instanceof Element && depot.target.closest(".depot");
  if (!zone) depot.dataTransfer.dropEffect = "none";
};

const SANS_FILTRE: Criteres = {
  recherche: "",
  tailles: [],
  types: [],
  domaines: [],
  sources: [],
  a_completer: false,
  page: 1,
};

export function App() {
  const [theme, setTheme] = useState<Theme>();
  const [vue, setVue] = useState<Vue>();
  const [message, setMessage] = useState<Message>();
  const [recherche, setRecherche] = useState("");
  const criteres = useRef(SANS_FILTRE); // la dernière liste vue, pour y revenir
  const dort = useSommeil();

  const montrer = (suivante: Vue, note?: Message) => {
    const liste = suivante.page.genre === "liste" ? suivante.page.criteres : null;
    if (liste) criteres.current = liste;
    setRecherche(liste?.recherche ?? "");
    setVue(suivante);
    setMessage(note);
  };
  /** Un clic qui échoue se dit toujours, et l'écran reste comme il était. */
  const essayer = async (geste: () => Promise<void>) => {
    setMessage((avant) => (avant === IMPREVU ? undefined : avant));
    await geste().catch(() => setMessage(IMPREVU));
  };
  const changerUneFois = useUnSeul(essayer);
  const dire = (texte: string) => setMessage({ texte, role: "alert" });
  /** Rien n'est enregistré, et rien n'est perdu : « Reprendre » rend tout ce qui était écrit. */
  const abandon = (): Message | undefined => {
    if (!vue?.entamee) return undefined;
    const reprendre = () => montrer({ ...vue, arrivee: { ...vue.arrivee } });
    const geste = { texte: "Reprendre", faire: reprendre };
    return { texte: "Saisie abandonnée.", role: "status", geste };
  };
  /** La page d'avant se relit : une note ou un domaine a pu changer depuis. */
  const abandonner = () =>
    essayer(async () => {
      const avant = vue?.arrivee.avant;
      if (!avant) return;
      const relue = await (avant.page.genre === "fiche"
        ? demander("ouvrir_fiche", { numero: avant.page.numero })
        : demander("lister", criteres.current));
      montrer({ ...relue, arrivee: avant.arrivee }, abandon());
    });
  const fermerLaQuestion = () => {
    setMessage(undefined);
    if (message?.question) document.getElementById("plus")?.focus();
  };
  useEchap(message?.question === true, fermerLaQuestion);
  const voirLaListe = (choix: Criteres, cible: string) =>
    essayer(async () => montrer({ ...(await demander("lister", choix)), arrivee: { cible } }));
  const importer = () =>
    essayer(async () => montrer({ ...(await demander("ouvrir_import", {})), arrivee: {} }));
  const recevoirLImport = (page: PageImport) => {
    setMessage(undefined);
    setVue((avant) => (avant?.page.genre === "import" ? { ...avant, page } : avant));
  };
  const abandonnerLImport = () =>
    essayer(async () => recevoirLImport((await demander("abandonner_import", {})).page));
  /** Échap annule d'abord la lecture ou l'aperçu, puis revient à la liste. */
  const quitterLImport = ({ etape }: PageImport) =>
    etape === "lecture" || etape === "apercu"
      ? abandonnerLImport()
      : voirLaListe(criteres.current, "importer");
  const echap = useEffectEvent((touche: KeyboardEvent) => {
    if (touche.key !== "Escape") return;
    if (vue?.page.genre === "saisie") abandonner();
    else if (vue?.page.genre === "import") quitterLImport(vue.page);
  });

  useEffect(() => {
    window.addEventListener("keydown", echap);
    window.addEventListener("dragover", retenir);
    window.addEventListener("drop", retenir);
    // Sans réponse, il n'y a pas de page : Python ferme la fenêtre, et Windows le dit.
    demander("ouvrir", {}).then((depart) => {
      setTheme(depart.theme);
      setVue({ page: depart.page, arrivee: {} });
    });
    return () => {
      window.removeEventListener("keydown", echap);
      window.removeEventListener("dragover", retenir);
      window.removeEventListener("drop", retenir);
    };
  }, []);
  const arrivee = vue?.arrivee;
  useLayoutEffect(() => {
    if (!arrivee) return;
    window.scrollTo(0, 0);
    if (!arrivee.cible) return;
    const cible = document.getElementById(arrivee.cible);
    (cible ?? document.getElementById("ajouter"))?.focus(); // la rangée a pu quitter la liste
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
  const modifier = (numero: number, cible: string) =>
    essayer(async () => commencer(await demander("commencer_modification", { numero }), cible));
  const revenir = () => {
    const cibles = {
      fiche: page.genre === "fiche" ? `fiche-${page.numero}` : "",
      import: "importer",
    };
    const cible =
      page.genre === "fiche" || page.genre === "import" ? cibles[page.genre] : "ajouter";
    voirLaListe(criteres.current, cible);
  };
  /** La même page, avec d'autres entreprises : ni le clavier ni l'écran ne bougent. */
  const relister = async (champs: Partial<Criteres>) => {
    const avant = criteres.current;
    criteres.current = { ...avant, page: 1, ...champs };
    const liste = await demander("lister", criteres.current).catch((faute) => {
      criteres.current = avant; // comme à l'écran, qui n'a pas changé
      throw faute;
    });
    setVue((vue) => (vue?.page.genre === "liste" ? { ...vue, ...liste } : vue));
  };
  const chercher = (champs: Partial<Criteres>) => essayer(() => relister(champs));
  const toutReafficher = (champs?: Partial<Criteres>) => {
    setRecherche("");
    chercher({ ...SANS_FILTRE, ...champs });
  };
  /** Pose ce filtre, ou l'enlève. */
  const basculer = ({ cle, valeur }: Filtre) => {
    if (cle === "a_completer") return chercher({ a_completer: !criteres.current.a_completer });
    const choisis: (string | number)[] = criteres.current[cle];
    const reste = choisis.filter((choisi) => choisi !== valeur);
    chercher({ [cle]: reste.length < choisis.length ? reste : [...choisis, valeur] });
  };
  const ecrireLaRecherche = (texte: string) => {
    setRecherche(texte);
    if (page.genre === "liste") chercher({ recherche: texte });
  };
  /** Entrée, depuis une autre page : la liste s'ouvre, avec cette recherche seule. */
  const validerLaRecherche = () =>
    essayer(async () => {
      if (page.genre === "liste") return;
      const liste = await demander("lister", { ...SANS_FILTRE, recherche });
      montrer({ ...liste, arrivee: { cible: "recherche" } }, abandon());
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
    changerUneFois(async () => {
      const reponse = await demander(action, { numero });
      if (reponse.etat === "refusee") return dire(reponse.message);
      const retour = action === "archiver" ? "remettre" : "archiver";
      const geste = { texte: "Annuler", faire: () => deplacer(retour, numero, true) };
      const note: Message = { texte: reponse.note, role: "status", geste };
      if (page.genre !== "liste")
        return montrer(
          { page: reponse.page, arrivee: { cible: "modifier" } },
          annule ? undefined : note,
        );
      setMessage(annule ? undefined : note);
      await relister({ page: criteres.current.page });
    });
  /** Le formulaire reste ouvert, avec tout ce qui y est écrit : seul le rappel change. */
  const changerLeRappel = (action: "masquer_rappel" | "remettre_rappel", numero: number) =>
    changerUneFois(async () => {
      const reponse = await demander(action, { numero });
      if (reponse.etat === "refusee") return dire(reponse.message);
      const faire = () => changerLeRappel("remettre_rappel", numero);
      const { note } = reponse;
      setMessage(
        note ? { texte: note, role: "status", geste: { texte: "Annuler", faire } } : undefined,
      );
      setVue((avant) => {
        if (avant?.page.genre !== "saisie") return avant;
        const page = { ...reponse.page, saisie: avant.page.saisie };
        return { ...avant, page, arrivee: { ...avant.arrivee } }; // le clavier reprend dans le nom
      });
    });
  const supprimer = (numero: number) =>
    changerUneFois(async () => {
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

  return (
    <div className="page" data-theme={theme} data-dort={dort}>
      {page.genre === "erreur" ? (
        <Menu />
      ) : (
        <Menu
          theme={theme}
          changerTheme={changerTheme}
          allerALaListe={page.genre === "saisie" ? abandonner : revenir}
        />
      )}
      <main>
        {page.genre !== "erreur" && (
          <Recherche texte={recherche} ecrire={ecrireLaRecherche} valider={validerLaRecherche} />
        )}
        {page.genre === "erreur" && <Erreur page={page} ouvrirLeDossier={ouvrirLeDossier} />}
        {page.genre === "liste" && (
          <Liste
            page={page}
            ajouter={ajouter}
            importer={importer}
            ouvrir={ouvrir}
            remettre={(numero) => deplacer("remettre", numero)}
            chercher={chercher}
            completer={modifier}
            basculer={basculer}
            toutReafficher={toutReafficher}
            relire={() => relister({ page: criteres.current.page })}
            essayer={essayer}
          />
        )}
        {page.genre === "fiche" && (
          <Fiche
            page={page}
            voirLaListe={revenir}
            modifier={() => modifier(page.numero, "modifier")}
            archiver={() => deplacer("archiver", page.numero)}
            remettre={() => deplacer("remettre", page.numero)}
            demanderDeSupprimer={() => demanderDeSupprimer(page)}
            recevoir={recevoir}
            essayer={essayer}
          />
        )}
        {page.genre === "supprimee" && <Supprimee page={page} voirLaListe={revenir} />}
        {page.genre === "import" && (
          <Importation
            page={page}
            recevoir={recevoirLImport}
            annoncer={setMessage}
            abandonner={abandonnerLImport}
            voirLaListe={revenir}
            voirTout={() => voirLaListe(SANS_FILTRE, "filtrer")}
            essayer={essayer}
          />
        )}
        {page.genre === "saisie" && (
          <Saisie
            page={page}
            changer={changer}
            abandonner={abandonner}
            masquerLeRappel={() =>
              page.numero !== null && changerLeRappel("masquer_rappel", page.numero)
            }
            terminer={terminer}
            ouvrirConnue={ouvrirConnue}
            essayer={essayer}
          />
        )}
        {message && <Avis avis={message} fermer={fermerLaQuestion} />}
      </main>
    </div>
  );
}
