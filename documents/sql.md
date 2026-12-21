# SQL - les commandes de base

*Fiche alignée sur `INTRODUCTION-AU-SQL.docx` (voir `sources/`).*

## Créer des tables

CREATE TABLE Client (
    id_client INTEGER PRIMARY KEY,
    nom VARCHAR(100) NOT NULL,
    telephone VARCHAR(20)
);

CREATE TABLE Commande (
    id_commande INTEGER PRIMARY KEY,
    date_commande DATE,
    id_client INTEGER,
    FOREIGN KEY (id_client) REFERENCES Client(id_client)
);

Une clé primaire (PRIMARY KEY) identifie chaque ligne. Une clé étrangère (FOREIGN KEY) référence la clé primaire d'une autre table. NOT NULL interdit une valeur vide.

## Interroger des données

SELECT nom, telephone FROM Client;
SELECT C.nom, O.date_commande FROM Client C JOIN Commande O ON C.id_client = O.id_client;
SELECT COUNT(*) FROM Commande;
SELECT statut, COUNT(*) AS nombre FROM Commande GROUP BY statut;
SELECT nom FROM Client ORDER BY nom ASC;
SELECT * FROM Commande WHERE date_commande >= '2026-01-01';

SELECT choisit les colonnes, FROM la table, WHERE filtre les lignes, ORDER BY trie, GROUP BY regroupe. JOIN relie deux tables grâce à leur clé étrangère. COUNT, SUM, AVG, MIN, MAX sont des fonctions d'agrégation.

## Modifier des données

INSERT INTO Client (id_client, nom, telephone) VALUES (1, 'Awa', '770000000');
UPDATE Commande SET statut = 'payee' WHERE id_commande = 12;
DELETE FROM Commande WHERE id_commande = 12;

UPDATE et DELETE doivent presque toujours être accompagnés d'un WHERE, sinon toutes les lignes sont concernées. La commande COMMIT valide une transaction ; ROLLBACK l'annule.

## Contraintes utiles

- PRIMARY KEY : clé primaire, unique et non vide.
- FOREIGN KEY : clé étrangère, référence une autre table.
- UNIQUE : la valeur ne peut pas se répéter.
- NOT NULL : la valeur est obligatoire.
- CHECK : une condition sur une colonne, par exemple CHECK (prix >= 0).
