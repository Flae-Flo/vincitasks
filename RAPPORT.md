# Rapport de TP – CI/CD M1

Nom(s) : Floriane Mathonnat, Lynxquou  
Dépôt : https://github.com/Flae-Flo/vincitasks

## Jour 1 – Contrôle des changements et premier pipeline

### Règles de protection choisies et justification

- Restrict deletions : évite la suppression de `main`.
- Block force pushes : évite d'écraser l'historique Git.
- Require a pull request before merging : empêche les push directs sur `main`.
- Required approvals (1) : évite de fusionner du code sans validation d'une autre personne.
- Dismiss stale pull request approvals : évite de fusionner de nouvelles modifications sans les faire relire.
- Require review from Code Owners : impose la validation par un responsable du code.
- Require conversation resolution before merging : évite de fusionner du code avec des commentaires non résolus.
- Bypass list vide : évite le contournement des règles.
- Require status checks to pass : empêche la fusion si Ruff ou les tests Python 3.11 et 3.12 ne passent pas.
- Require branches to be up to date before merging : évite de fusionner du code qui n’a pas été testé avec la dernière version de `main`.

### Preuve du refus de push direct (capture)

![Refus du push direct sur main](preuves/J1/refus-push-main.png)

### Durée du pipeline avant / après cache

- Durée totale du job : 11 secondes.
- Durée de `pip install` sans cache : 6 secondes.
- Premier passage avec cache : 5 secondes.
- Second passage avec cache : 2 secondes.

Le cache réduit le temps d’installation des dépendances en réutilisant les fichiers déjà téléchargés.

![Durées du job](preuves/J1/ci-durees-job.png)

![Premier passage avec cache](preuves/J1/cache-premier-passage.png)

![Second passage avec cache](preuves/J1/cache-second-passage.png)

### Difficultés rencontrées

Le ruleset ne ciblait aucune branche. J'ai corrigé le problème en ciblant `main`.

### Échec volontaire du test

Erreur : `AssertionError: assert 'ok' == 'ko'`.

L'erreur a été détectée en moins de 20 secondes. Ce délai permet à l'équipe de corriger rapidement les erreurs avant la fusion.

![Erreur du test health](preuves/J1/ci-logs-erreur.png)

![Retour au vert](preuves/J1/ci-retour-vert.png)

### Preuve du blocage de la fusion (capture)

![Fusion bloquée par les checks obligatoires en échec](preuves/J1/fusion-bloquee.png)

## Jour 2 – Build, versionnement et déploiement continu

### TP 2A – Construire et publier l'image

#### Étape 1 – Création du Dockerfile

Nous avons créé un Dockerfile multi-stage avec `python:3.12-slim`. Le premier stage installe les dépendances dans `/install` et le second récupère les dépendances et le code de l'application.

- Utilisateur non root (UID 10001) : limite les privilèges de l'application.
- Gunicorn : permet de démarrer l'application sur le port 8000.
- `APP_VERSION` : permet d'identifier la version de l'application.
- `VINCITASKS_DB=/tmp/vincitasks.db` : permet à l'utilisateur non root d'écrire dans la base SQLite.
- `HEALTHCHECK` : vérifie que l'endpoint `/health` répond.
- `.dockerignore` : exclut `.git`, `.venv`, `tests` et `*.db` du contexte de build.

Nous avons ensuite ajouté l'option `--no-create-home` à la création de l'utilisateur pour éviter de créer un répertoire personnel inutile.

#### Étape 2 – Tests en local

- Build : réussi en 7,5 secondes.
- Endpoint `/health` : `{"status":"ok","version":"0.0.1-local"}`.
- Utilisateur : `appuser` (UID 10001).

![Construction de l'image slim](preuves/J2/build-slim.png)

![Vérification de la version et de l'utilisateur non root](preuves/J2/tests-local.png)

Nous avons ensuite construit une image avec `python:3.12` afin de comparer les tailles.

| Critère | Python 3.12-slim | Python 3.12 |
|---|---:|---:|
| Espace disque | 196 Mo | 1,62 Go |
| Taille du contenu | 47,3 Mo | 416 Mo |
| Durée du build | 7,5 s | 43,7 s |

![Construction de l'image complète](preuves/J2/build-full.png)

![Comparaison des tailles](preuves/J2/comparaison-images.png)

L'image slim permet de réduire l'espace disque utilisé d'environ 88 % et de limiter le nombre de composants présents dans l'image. La différence de durée du build s'explique notamment par le téléchargement de l'image Python complète. Nous avons donc remis `python:3.12-slim` dans le Dockerfile.

Ces mesures ont été réalisées avant l'ajout de `--no-create-home`.

#### Étape 3 – Publication automatique de l'image

Nous avons créé le workflow `cd.yml` qui se déclenche lors d'un push sur `main` ou d'un push de tag `v*.*.*`. Il utilise Buildx pour construire l'image, le `GITHUB_TOKEN` pour se connecter à GHCR et metadata-action pour générer les tags SHA et SemVer. Le cache de build permet de réutiliser les couches lors des prochaines exécutions.

Les permissions du job sont limitées à `contents: read` et `packages: write`.

Après la validation et la fusion de la PR n°7 :

- CI : réussie en 30 secondes (Ruff et tests Python 3.11 et 3.12).
- CD : réussi en 58 secondes.
- Job image : 53 secondes.
- Build Docker : 23 secondes.
- Cache : 0 % lors de cette première exécution.

![CI au vert avant fusion](preuves/J2/ci-conteneurisation.png)

![Pipeline CD réussi](preuves/J2/cd-publication.png)

![Résumé du build Docker](preuves/J2/build-summary.png)

L'image a été publiée sur le registre public `ghcr.io/flae-flo/vincitasks` avec le tag `sha-feb5cd2`.

![Publication de l'image sur GHCR](preuves/J2/ghcr-publication.png)

#### Étape 4 – Première version

Nous avons créé et poussé le tag Git `v1.0.0`, ce qui a déclenché la publication de l'image avec les tags `1.0.0`, `sha-feb5cd2` et `latest`.

Digest de l'image 1.0.0 :

`sha256:72fbd6d4389427cac5890c5b68b02b556a0ce9363b760a1ed06571057ab66a4b`

Un tag permet d'identifier une image avec un nom ou un numéro de version, mais il peut être réattribué à une autre image. Un digest est une empreinte immuable du contenu de l'image qui permet de garantir que l'on déploie exactement la même image.

![Version 1.0.0 et digest](preuves/J2/version-digest.png)

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline
