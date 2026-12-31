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

export type Enregistrement =
  | { etat: "refusee"; message: string }
  | { etat: "connue"; connue: string }
  | { etat: "enregistree"; page: PageListe; note: string };

type Messages = {
  ouvrir: { envoi: object; reponse: { theme: Theme; page: PageListe | PageErreur } };
  changer_theme: { envoi: object; reponse: { theme: Theme } };
  ouvrir_dossier: { envoi: object; reponse: object };
  verifier_nom: { envoi: { nom: string }; reponse: { connue: string | null } };
  enregistrer: { envoi: { nom: string; autre: boolean }; reponse: Enregistrement };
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
