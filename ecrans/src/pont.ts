/** Le seul chemin vers Python. Un écran envoie un message, et affiche ce qui revient. */

export type Theme = "clair" | "sombre";

export type PageListe = {
  genre: "liste";
  titre: string;
  suite: string;
  sous: string;
  vide: boolean;
  noms: string[];
  numeros: number[]; // dans le même ordre : deux entreprises peuvent porter le même nom
  details: { type: string; domaine: string; contact: string; a_completer: boolean }[];
  pages: Pages | null;
  filtres: {
    cle: Critere;
    titre: string;
    options: { valeur: string | number; texte: string; choisie: boolean }[];
  }[];
  actifs: (Filtre & { texte: string })[];
  voir: string;
  domaines: { numero: number; nom: string; fiches: number }[];
  a_completer: {
    nombre: string;
    toutes: string | null; // « Voir les 5 », quand elles ne tiennent pas toutes
    fiches: { numero: number; nom: string; ajout: string }[];
  } | null;
  archivees: {
    titre: string;
    fiches: { numero: number; nom: string; type: string; domaine: string; le: string }[];
  } | null;
  criteres: Criteres; // ce qu'il faut redemander pour revoir la même liste
};

/** Le bas d'un tableau. Un trou dans les numéros s'affiche « … ». */
export type Pages = {
  ici: string;
  courante: number;
  derniere: number;
  numeros: (number | null)[];
};

type Critere = "tailles" | "types" | "domaines" | "sources";
export type Filtre = { cle: Critere | "a_completer"; valeur: string | number };
export type Criteres = {
  recherche: string;
  tailles: string[];
  types: string[];
  domaines: number[];
  sources: string[];
  a_completer: boolean;
  page: number;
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
  second: string | null; // le bouton à côté d'« Enregistrer »
  rappel: boolean; // importée : la phrase dit ce qui manque encore, au fil de la saisie
  contact: boolean;
  saisie: Saisie;
  choix: Record<"taille" | "type" | "source" | "stagiaires" | "domaines", Choix[]>;
};

export type ContactLu = Contact & { numero: number; titre: string };

export type PageFiche = {
  genre: "fiche";
  numero: number;
  titre: string;
  suite: string;
  sous: string;
  archivee: boolean;
  sait: string[];
  infos: { titre: string; texte: string; site: string }[]; // « site » : il s'ouvre d'un clic
  contacts: ContactLu[];
  notes: string;
  suppression: string;
};

export type PageSupprimee = { genre: "supprimee"; titre: string; suite: string; sous: string };

export type GesteDImport = "modele" | "importer" | "changer" | "voir";
export type PageImport = {
  genre: "import";
  etape: "choix" | "lecture" | "apercu" | "fait";
  titre: string;
  suite: string;
  sous: string;
  refus: string;
  attente?: { phrase: string; texte: string }; // pendant la lecture seulement
  bloc: {
    haut: string;
    phrase: string;
    texte: string;
    boutons: { cle: GesteDImport; texte: string }[];
  };
  groupes: Groupe[];
};
export type Groupe = {
  cle: "ecartees" | "connues" | "nouvelles";
  titre: string;
  nombre: string;
  lignes: {
    nom: string;
    quoi: string;
    plus: string[];
    ligne: string; // « Ligne 8 », celle qu'Excel affiche
    etat: "ecartee" | "prete" | "faite";
    rien: boolean; // déjà connue, et rien ne change
  }[];
  pages: Pages | null;
};

export type Page = PageListe | PageErreur | PageSaisie | PageFiche | PageSupprimee | PageImport;

export type Refus = { message: string; champ?: string };
export type Connue = { connue: string | null; archivee?: true };
type Refusee = { etat: "refusee" } & Refus;
export type EnregistrementSimple<Rendue> =
  Refusee | { etat: "enregistree"; page: Rendue; note: string };
export type Enregistrement<Rendue> = EnregistrementSimple<Rendue> | ({ etat: "connue" } & Connue);

type Numero = { numero: number };
type Import = { envoi: object; reponse: { page: PageImport } };

type Messages = {
  ouvrir: { envoi: object; reponse: { theme: Theme; page: PageListe | PageErreur } };
  changer_theme: { envoi: object; reponse: { theme: Theme } };
  ouvrir_dossier: { envoi: object; reponse: object };
  commencer_saisie: { envoi: object; reponse: { page: PageSaisie } };
  commencer_modification: { envoi: Numero; reponse: { page: PageSaisie } };
  verifier_nom: { envoi: { nom: string }; reponse: Connue };
  verifier_renommage: { envoi: Numero & { nom: string }; reponse: Connue };
  verifier_rappel: {
    envoi: Pick<Saisie, "taille" | "type" | "domaines">;
    reponse: { phrase: string; texte: string };
  };
  masquer_rappel: { envoi: Numero; reponse: EnregistrementSimple<PageSaisie> };
  remettre_rappel: { envoi: Numero; reponse: EnregistrementSimple<PageSaisie> };
  nommer_domaine: {
    envoi: { nom: string; connus: string[] };
    reponse: { nom: string } | { message: string };
  };
  enregistrer: { envoi: Saisie & { autre: boolean }; reponse: Enregistrement<PageListe> };
  modifier: { envoi: Numero & Saisie & { autre: boolean }; reponse: Enregistrement<PageFiche> };
  lister: { envoi: Criteres; reponse: { page: PageListe } };
  modifier_domaines: {
    envoi: { numeros: number[]; noms: string[]; nouveau: string };
    reponse: Refusee | { etat: "enregistree" };
  };
  ouvrir_fiche: { envoi: Numero; reponse: { page: PageFiche } };
  ouvrir_fiche_connue: { envoi: { nom: string }; reponse: { page: PageFiche } };
  archiver: { envoi: Numero; reponse: EnregistrementSimple<PageFiche> };
  remettre: { envoi: Numero; reponse: EnregistrementSimple<PageFiche> };
  supprimer: { envoi: Numero; reponse: EnregistrementSimple<PageSupprimee> };
  noter: { envoi: Numero & { notes: string }; reponse: Refusee | { etat: "enregistree" } };
  ajouter_contact: {
    envoi: { entreprise: number } & Contact;
    reponse: EnregistrementSimple<PageFiche>;
  };
  modifier_contact: { envoi: Numero & Contact; reponse: EnregistrementSimple<PageFiche> };
  supprimer_contact: { envoi: Numero; reponse: EnregistrementSimple<PageFiche> };
  copier_adresse: { envoi: Numero & { contact: number }; reponse: object };
  ouvrir_import: Import;
  choisir_fichier: Import;
  lire_fichier_depose: Import;
  suivre_lecture: Import;
  abandonner_import: Import;
  importer: Import;
  tourner_apercu: { envoi: Record<Groupe["cle"], number>; reponse: { page: PageImport } };
  enregistrer_modele: {
    envoi: object;
    reponse: Refusee | { etat: "enregistree"; note: string } | { etat: "annulee" };
  };
  ouvrir_site: { envoi: Numero & { champ: string }; reponse: { ouverte: boolean } };
};

declare global {
  interface Window {
    pywebview?: { api?: { demander?: (message: object) => Promise<unknown> } };
    chrome?: { webview?: { postMessageWithAdditionalObjects: (mot: string, f: FileList) => void } };
  }
}

/** Python branche le pont juste après l'affichage de la page. */
const branche = new Promise<void>((pret) => {
  if (window.pywebview?.api?.demander) pret();
  else window.addEventListener("pywebviewready", () => pret(), { once: true });
});

/** Les demandes partent une par une, dans l'ordre des gestes : une note écrite avant de changer
 * de page est gardée avant que la page suivante se lise. */
let derniere: Promise<unknown> = branche;

export function demander<Action extends keyof Messages>(
  action: Action,
  envoi: Messages[Action]["envoi"],
): Promise<Messages[Action]["reponse"]> {
  const reponse = derniere
    .catch(() => undefined) // l'échec de la demande d'avant a déjà été dit
    .then(() => window.pywebview?.api?.demander?.({ action, ...envoi }));
  derniere = reponse;
  return reponse as Promise<Messages[Action]["reponse"]>;
}

/** Un fichier lâché sur la page : elle ne connaît que son nom, Python reçoit son chemin. */
export function confier(fichiers: FileList) {
  window.chrome?.webview?.postMessageWithAdditionalObjects("FilesDropped", fichiers);
}
