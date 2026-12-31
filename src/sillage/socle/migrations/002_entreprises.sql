-- La fiche complète d'une entreprise, ses domaines et ses contacts.
ALTER TABLE entreprise ADD COLUMN groupe TEXT;
ALTER TABLE entreprise ADD COLUMN siren TEXT;
ALTER TABLE entreprise ADD COLUMN site_web TEXT;
ALTER TABLE entreprise ADD COLUMN taille TEXT
  CHECK (taille IN ('moins de 10', '10 à 249', '250 à 4 999', '5 000 et plus'));
ALTER TABLE entreprise ADD COLUMN type TEXT
  CHECK (type IN ('grand groupe', 'PME', 'start-up', 'ESN ou conseil', 'cabinet de recrutement',
                  'secteur public', 'association'));
ALTER TABLE entreprise ADD COLUMN technologies TEXT;
ALTER TABLE entreprise ADD COLUMN source TEXT;
ALTER TABLE entreprise ADD COLUMN interet TEXT;
ALTER TABLE entreprise ADD COLUMN page_carrieres TEXT;
ALTER TABLE entreprise ADD COLUMN stagiaires_ecole INTEGER CHECK (stagiaires_ecole IN (0, 1));
ALTER TABLE entreprise ADD COLUMN activite TEXT;
ALTER TABLE entreprise ADD COLUMN actualite TEXT;
ALTER TABLE entreprise ADD COLUMN notes TEXT;
ALTER TABLE entreprise ADD COLUMN a_completer INTEGER NOT NULL DEFAULT 0;  -- ENT-10
ALTER TABLE entreprise ADD COLUMN importee_le TEXT;                        -- AAAA-MM-JJ
ALTER TABLE entreprise ADD COLUMN archivee_le TEXT;                        -- ENT-01

-- La règle qui reconnaît un nom a changé : elle vaut aussi pour les noms déjà enregistrés.
UPDATE entreprise SET nom_recherche = nom_de_recherche(nom);

CREATE TABLE domaine (id INTEGER PRIMARY KEY, nom TEXT NOT NULL UNIQUE);
INSERT INTO domaine (nom) VALUES
  ('Banque'), ('Assurance'), ('Santé'), ('Industrie'), ('Énergie'), ('Commerce'),
  ('Transport'), ('Numérique'), ('Conseil'), ('Médias'), ('Éducation'), ('Public');
CREATE TABLE entreprise_domaine (
  entreprise_id INTEGER NOT NULL REFERENCES entreprise ON DELETE CASCADE,
  domaine_id INTEGER NOT NULL REFERENCES domaine,
  PRIMARY KEY (entreprise_id, domaine_id)
);
CREATE INDEX entreprise_domaine_domaine ON entreprise_domaine(domaine_id);
CREATE TABLE contact (
  id INTEGER PRIMARY KEY,
  entreprise_id INTEGER NOT NULL REFERENCES entreprise ON DELETE CASCADE,
  nom TEXT, fonction TEXT, mail TEXT, telephone TEXT
);
CREATE INDEX contact_entreprise ON contact(entreprise_id);
