-- Schéma d'essai du banc : il sert seulement à éprouver les contrôles.
PRAGMA foreign_keys = ON;
CREATE TABLE entreprise (
  id INTEGER PRIMARY KEY,
  nom TEXT NOT NULL CHECK (trim(nom) <> ''),
  nom_recherche TEXT NOT NULL
);
CREATE TABLE campagne (id INTEGER PRIMARY KEY, nom TEXT NOT NULL UNIQUE);
CREATE TABLE candidature (
  id INTEGER PRIMARY KEY,
  entreprise_id INTEGER REFERENCES entreprise ON DELETE RESTRICT,
  campagne_id INTEGER NOT NULL REFERENCES campagne ON DELETE RESTRICT,
  type TEXT NOT NULL CHECK (type IN ('offre','spontanée')),
  intitule TEXT NOT NULL,
  source TEXT NOT NULL,
  creee_le TEXT NOT NULL
);
CREATE TABLE relance (
  id INTEGER PRIMARY KEY,
  candidature_id INTEGER NOT NULL REFERENCES candidature ON DELETE CASCADE,
  origine TEXT NOT NULL CHECK (origine IN ('envoi','relance','entretien')),
  prevue_le TEXT NOT NULL,
  etat TEXT NOT NULL DEFAULT 'à faire' CHECK (etat IN ('à faire','faite','écartée','annulée'))
);
