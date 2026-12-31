-- Le strict nécessaire du premier lot : la liste des entreprises et les réglages.
CREATE TABLE entreprise (
  id INTEGER PRIMARY KEY,
  nom TEXT NOT NULL CHECK (trim(nom) <> ''),
  nom_recherche TEXT NOT NULL              -- sans accent, majuscule ni forme juridique (SPO-02)
);
CREATE INDEX entreprise_recherche ON entreprise(nom_recherche);
CREATE TABLE reglage (cle TEXT PRIMARY KEY, valeur TEXT NOT NULL);
