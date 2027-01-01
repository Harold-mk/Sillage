import { type FormEvent, useEffect, useState } from "react";
import {
  type Contact,
  type ContactLu,
  demander,
  type EnregistrementSimple,
  type PageFiche,
} from "../pont";
import { ChampCourt, REFUS } from "./Champ";
import { useEchap } from "./echap";
import { useUnSeul } from "./unSeul";

type Props = {
  page: PageFiche;
  recevoir: (page: PageFiche, note: string) => void;
  essayer: (geste: () => Promise<void>) => Promise<void>;
};
type Geste = "lire" | "écrire" | "supprimer";

/** À qui écrire : un contact à la fois, les autres à portée de clic. */
export function Contacts({ page, recevoir, essayer }: Props) {
  const [choisi, setChoisi] = useState<number>();
  const [geste, setGeste] = useState<Geste>("lire");
  const [modifie, setModifie] = useState<ContactLu>(); // rien : c'est un nouveau contact
  const [refus, setRefus] = useState("");
  const [actif, setActif] = useState<{ id: string }>(); // où le clavier reprend
  const enregistrerUneFois = useUnSeul(essayer);
  const contact = page.contacts.find((lu) => lu.numero === choisi) ?? page.contacts[0];
  const autres = page.contacts.filter((lu) => lu !== contact);

  useEffect(() => {
    if (actif) document.getElementById(actif.id)?.focus();
  }, [actif]);

  const passer = (suivant: Geste, id: string) => {
    setGeste(suivant);
    setRefus("");
    setActif({ id });
  };
  const revenir = () => passer("lire", contact ? "contact-modifier" : "contact-ajouter");
  const envoyer = (demande: () => Promise<EnregistrementSimple<PageFiche>>) =>
    enregistrerUneFois(async () => {
      const reponse = await demande();
      if (reponse.etat === "refusee") return setRefus(reponse.message);
      recevoir(reponse.page, reponse.note);
      const { contacts } = reponse.page;
      if (geste === "écrire" && !modifie) setChoisi(contacts.at(-1)?.numero);
      passer("lire", contacts.length > 0 ? "contact-modifier" : "contact-ajouter");
    });
  const ajouter = () => {
    setModifie(undefined);
    passer("écrire", "contact-nom");
  };

  if (geste === "écrire")
    return (
      <Formulaire
        titre={modifie ? "Modifier ce contact" : "Nouveau contact"}
        depart={modifie ?? { nom: "", fonction: "", mail: "", telephone: "" }}
        refus={refus}
        annuler={revenir}
        enregistrer={(champs) =>
          envoyer(() =>
            modifie
              ? demander("modifier_contact", { numero: modifie.numero, ...champs })
              : demander("ajouter_contact", { entreprise: page.numero, ...champs }),
          )
        }
      />
    );
  if (!contact)
    return (
      <Cadre nom="À qui écrire">
        <p className="gris">À qui écrire</p>
        <p className="phrase">Contact à trouver</p>
        <p className="gris">Le nom ou l’adresse mail suffit.</p>
        <div className="gestes">
          <button
            id="contact-ajouter"
            type="button"
            className="bouton bouton-blanc"
            onClick={ajouter}
          >
            Ajouter un contact
          </button>
        </div>
      </Cadre>
    );
  if (geste === "supprimer")
    return (
      <Cadre nom="Supprimer ce contact ?" echap={revenir}>
        <p className="gris">Supprimer ce contact ?</p>
        <p className="phrase">{contact.titre}</p>
        <p className="gris">Son nom disparaît de la fiche.</p>
        <Alerte texte={refus} />
        <div className="gestes">
          <button
            type="button"
            className="bouton bouton-blanc"
            onClick={() => envoyer(() => demander("supprimer_contact", { numero: contact.numero }))}
          >
            Supprimer
          </button>
          <button
            id="contact-garder"
            type="button"
            className="bouton bouton-discret"
            onClick={revenir}
          >
            Annuler
          </button>
        </div>
      </Cadre>
    );
  return (
    <Cadre nom="À qui écrire">
      <p className="gris">À qui écrire</p>
      <p className="phrase">{contact.titre}</p>
      {contact.fonction && <p className="gris fonction">{contact.fonction}</p>}
      {contact.mail && (
        <Adresse key={contact.numero} fiche={page.numero} contact={contact} essayer={essayer} />
      )}
      {contact.telephone && <p className="telephone">{contact.telephone}</p>}
      <div className="gestes serres">
        <button
          id="contact-modifier"
          type="button"
          className="bouton bouton-discret"
          onClick={() => {
            setModifie(contact);
            passer("écrire", "contact-nom");
          }}
        >
          Modifier
        </button>
        <button
          type="button"
          className="bouton bouton-discret"
          onClick={() => passer("supprimer", "contact-garder")}
        >
          Supprimer
        </button>
      </div>
      <div className="autres">
        {autres.map((autre) => (
          <div key={autre.numero} className="autre">
            <button
              type="button"
              className="toute"
              title="Afficher ce contact"
              onClick={() => {
                setChoisi(autre.numero);
                setActif({ id: "contact-modifier" });
              }}
            >
              {autre.titre}
            </button>
            <span className="gris">{autre.fonction}</span>
          </div>
        ))}
        <button id="contact-ajouter" type="button" className="souligne" onClick={ajouter}>
          Ajouter un contact
        </button>
      </div>
    </Cadre>
  );
}

type Fenetre = { nom: string; echap?: () => void; children: React.ReactNode };

function Cadre({ nom, echap, children }: Fenetre) {
  useEchap(echap !== undefined, () => echap?.());
  return (
    <section className="bloc" aria-label={nom}>
      {children}
    </section>
  );
}

function Alerte({ texte }: { texte: string }) {
  return (
    texte && (
      <p id={REFUS} className="alerte" role="alert">
        {texte}
      </p>
    )
  );
}

type Adresses = { fiche: number; contact: ContactLu; essayer: Props["essayer"] };

function Adresse({ fiche, contact, essayer }: Adresses) {
  const [copiee, setCopiee] = useState(false);
  const copier = () =>
    essayer(async () => {
      await demander("copier_adresse", { numero: fiche, contact: contact.numero });
      setCopiee(true);
    });
  return (
    <div className="adresse">
      <span>{contact.nom && contact.mail}</span>
      <button type="button" className="souligne" aria-live="polite" onClick={copier}>
        {copiee ? "Copiée" : "Copier l’adresse"}
      </button>
    </div>
  );
}

type Saisies = {
  titre: string;
  depart: Contact;
  refus: string;
  annuler: () => void;
  enregistrer: (champs: Contact) => void;
};

function Formulaire({ titre, depart, refus, annuler, enregistrer }: Saisies) {
  const [champs, setChamps] = useState<Contact>({
    nom: depart.nom,
    fonction: depart.fonction,
    mail: depart.mail,
    telephone: depart.telephone,
  });
  const envoyer = (envoi: FormEvent) => {
    envoi.preventDefault();
    enregistrer(champs);
  };
  const lien = (champ: keyof Contact) => ({
    id: `contact-${champ}`,
    valeur: champs[champ],
    ecrire: (texte: string) => setChamps((avant) => ({ ...avant, [champ]: texte })),
    fautif: false,
  });
  return (
    <Cadre nom={titre} echap={annuler}>
      <form onSubmit={envoyer}>
        <p className="gris">{titre}</p>
        <div className="champs">
          <ChampCourt titre="Nom" {...lien("nom")} />
          <ChampCourt titre="Fonction" {...lien("fonction")} />
          <ChampCourt titre="Adresse mail" {...lien("mail")} />
          <ChampCourt titre="Téléphone" {...lien("telephone")} />
        </div>
        <Alerte texte={refus} />
        <div className="gestes">
          <button type="submit" className="bouton bouton-blanc">
            Enregistrer
          </button>
          <button type="button" className="bouton bouton-discret" onClick={annuler}>
            Annuler
          </button>
        </div>
      </form>
    </Cadre>
  );
}
