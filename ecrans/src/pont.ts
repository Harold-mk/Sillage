/** Le seul chemin vers Python. Un écran envoie un message, et affiche ce qui revient. */

export type Theme = "clair" | "sombre";

export type PageListe = {
  genre: "liste";
  titre: string;
  suite: string;
  sous: string;
  noms: string[];
  numeros: number[]; // dans le même ordre : deux entreprises peuvent porter le même nom
};

export type PageErreur = {
  genre: "erreur";
  titre: string;
  sous: string;
  haut: string;
  phrase: string;
  texte: string;
  bouton: string | null;
};

export type Contact = Record<"nom" | "fonction" | "mail" | "telephone", string>;

export type Textes = Record<
  | "nom"
  | "taille"
  | "type"
  | "activite"
  | "actualite"
  | "technologies"
  | "site_web"
  | "page_carrieres"
  | "source"
  | "stagiaires"
  | "interet"
  | "groupe"
  | "siren"
  | `contact_${keyof Contact}`,
  string
>;
export type Saisie = Textes & { domaines: string[] };
export type Choix = { valeur: string; texte: string };

export type PageSaisie = {
  genre: "saisie";
  numero: number | null; // aucun numéro : l'entreprise n'existe pas encore
  titre: string;
  suite: string;
  sous: string;
  haut: string;
  phrase: string;
  texte: string;
  contact: boolean;
  saisie: Saisie;
  choix: Record<"taille" | "type" | "source" | "stagiaires" | "domaines", Choix[]>;
};

export type Page = PageListe | PageErreur | PageSaisie;

export type Refus = { message: string; champ?: string };
export type Connue = { connue: string | null; archivee?: true };
export type Enregistrement<Rendue> =
  | ({ etat: "refusee" } & Refus)
  | ({ etat: "connue" } & Connue)
  | { etat: "enregistree"; page: Rendue; note: string };

type Messages = {
  ouvrir: { envoi: object; reponse: { theme: Theme; page: PageListe | PageErreur } };
  changer_theme: { envoi: object; reponse: { theme: Theme } };
  ouvrir_dossier: { envoi: object; reponse: object };
  commencer_saisie: { envoi: object; reponse: { page: PageSaisie } };
  verifier_nom: { envoi: { nom: string }; reponse: Connue };
  nommer_domaine: {
    envoi: { nom: string; connus: string[] };
    reponse: { nom: string } | { message: string };
  };
  enregistrer: { envoi: Saisie & { autre: boolean }; reponse: Enregistrement<PageListe> };
};

declare global {
  interface Window {
    pywebview?: { api?: { demander?: (message: object) => Promise<unknown> } };
  }
}

/** Python branche le pont juste après l'affichage de la page. */
const branche = new Promise<void>((pret) => {
  if (window.pywebview?.api?.demander) pret();
  else window.addEventListener("pywebviewready", () => pret(), { once: true });
});

export async function demander<Action extends keyof Messages>(
  action: Action,
  envoi: Messages[Action]["envoi"],
): Promise<Messages[Action]["reponse"]> {
  await branche;
  const reponse = await window.pywebview?.api?.demander?.({ action, ...envoi });
  return reponse as Messages[Action]["reponse"];
}
