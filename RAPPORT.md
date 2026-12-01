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

Nous avons ensuite ajouté l'option `--no-create-home` pour éviter la création d'un répertoire personnel inutile, puis `--shell /usr/sbin/nologin` pour désactiver le shell de connexion de l'utilisateur applicatif. Ces modifications ont été intégrées par les PR n°8 et n°9, conformément aux recommandations vues en cours.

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

Ces mesures ont été réalisées avant les modifications `--no-create-home` et `nologin`.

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

### TP 2B – Déploiement continu en recette et en production

#### Étape 5 – Création des environnements

Nous avons créé deux environnements dans GitHub (Settings > Environments) afin de séparer la recette de la production.

| Configuration | Recette | Production |
|---|---|---|
| Approbation obligatoire | Non | Oui |
| Reviewers | Aucun | Flae-Flo et Lynxquou (configuration finale) |
| Prevent self-review | Non | Oui |
| Branche autorisée | `main` | `main` |
| Tags autorisés | `v*` | `v*` |

La recette permet de tester automatiquement l'image avant son déploiement en production. En production, une validation humaine est nécessaire. Le contournement administrateur était autorisé sur les captures de configuration.

![Configuration de la recette](preuves/J2/environnement-recette.png)

![Configuration initiale de la production avec approbation obligatoire](preuves/J2/environnement-production.png)

#### Étape 6 – Scripts et jobs de déploiement

Nous avons créé un fichier `.gitattributes` avec `*.sh text eol=lf` afin de conserver des fins de ligne compatibles avec Linux, même lorsque les scripts sont modifiés sous Windows.

- `scripts/deploy.sh` : supprime le conteneur de l'environnement s'il existe et démarre l'image demandée sur le port 8000.
- `scripts/smoke-test.sh` : interroge `/health`, réessaie si l'application ne répond pas et vérifie que la version retournée correspond à la version attendue.

Nous avons ajouté deux sorties (`outputs`) au job `image` : la version de l'application et la référence de l'image avec son digest. Ces informations sont utilisées par les deux nouveaux jobs :

- `deploy-recette` : dépend du job `image`, déploie l'image par digest et lance le smoke test.
- `deploy-production` : dépend de `image` et `deploy-recette`, attend l'approbation humaine, déploie la même image et lance le smoke test. Il écrit également un résumé dans `$GITHUB_STEP_SUMMARY`.

Les permissions de ces deux jobs sont limitées à `contents: read` et `packages: read`. Le principe du build unique est respecté : une seule image est construite, puis utilisée en recette et en production grâce au digest.

Les déploiements sont simulés sur les runners GitHub, conformément au sujet. Il ne s'agit pas de serveurs permanents de recette ou de production.

#### Étape 7 – Validation du processus complet

Après la fusion de la PR n°10 (commit `320005b`), le pipeline CD n°5 s'est déclenché automatiquement.

| Étape | Résultat | Durée |
|---|---|---:|
| Construction et publication de l'image | Réussi | 35 s |
| Déploiement et smoke test en recette | Réussi | 18 s |
| Approbation de la production | Obligatoire | Incluse dans la durée totale |
| Déploiement et smoke test en production | Réussi | 14 s |
| Pipeline complet | Réussi | 3 min 18 s |

![Pipeline bloqué en attente d'approbation](preuves/J2/attente-approbation.png)

**Difficulté rencontrée :** initialement, seul Lynxquou était configuré comme reviewer de production. Comme il avait lui-même effectué le merge, il ne pouvait pas approuver son propre déploiement. Nous avons ajouté les deux membres du binôme aux reviewers tout en conservant `Prevent self-review`. Ainsi, celui qui ne déclenche pas le déploiement peut l'approuver.

![Fenêtre de validation avec les deux reviewers](preuves/J2/approbation-production.png)

![Pipeline complet au vert après approbation](preuves/J2/cd-deploiement.png)

Le résumé du déploiement contient la référence de l'image, sa version, le commit et l'auteur du déclenchement. Nous avons récupéré la preuve dans les logs de l'étape de génération du résumé, car nous n'avons pas retrouvé son affichage final dans la page Summary.

- Version : `sha-320005b`
- Commit : `320005b`
- Auteur du déclenchement : Lynxquou
- Digest : `sha256:f6184d955a4d9d3845ce04eed3c9399a86c9e202a331c6b1325ac81ddc748a93`

![Génération du résumé du déploiement dans les logs](preuves/J2/resume-deploiement.png)

##### Utilisation du cache Docker

| Indicateur | Premier CD (2A) | CD avec déploiement (2B) |
|---|---:|---:|
| Cache utilisé | 0 % | 40 % |
| Durée du build Docker | 23 s | 16 s |
| Durée du job image | 53 s | 35 s |

Le cache est bien réutilisé lors des exécutions suivantes. Les durées observées sont plus faibles, même si d'autres facteurs peuvent également influencer le temps d'exécution.

![Résumé du build avec 40 % de cache](preuves/J2/cache-build-docker.png)

##### Difficulté et amélioration – Affichage des smoke tests

Lors des premières exécutions, le smoke test réussissait mais le résultat de l'endpoint `/health` n'était pas visible dans les logs. Le script stockait la réponse du `curl` dans une variable et vérifiait la version sans l'afficher.

Nous avons donc modifié le fichier `cd.yml` dans les jobs de recette et de production, en ajoutant un appel `curl` avant l'appel au script existant :

```yaml
      - name: Smoke test
        run: |
          curl --fail --retry 10 --retry-delay 2 \
          --retry-all-errors --max-time 5 \
          http://127.0.0.1:8000/health
          bash scripts/smoke-test.sh "${{ needs.image.outputs.version }}"
```

Nous avons conservé le script `smoke-test.sh` d'origine afin de vérifier la version attendue. Le premier appel permet désormais d'afficher la réponse de l'API dans les logs.

Lors du test en production, la première tentative de connexion a échoué (`Connection reset by peer`), probablement parce que l'application était encore en cours de démarrage. La nouvelle tentative après deux secondes a réussi.

**Résultat obtenu :** `{"status":"ok","version":"sha-88a8661"}`.

La version retournée correspond à celle attendue par le script. Le smoke test a réussi en 2 secondes et le job de production en 13 secondes. Cette amélioration permet de vérifier visuellement le statut de l'application et la version réellement déployée.

![Preuve du smoke test corrigé : statut ok et version SHA affichés](preuves/J2/smoke-test-production.png)

### TP 2C – Release versionnée et retour arrière

#### Étape 8 – Release automatique

Nous avons ajouté le job `release` au workflow `cd.yml`. Il dépend du job `deploy-production` et s'exécute uniquement lorsque la référence Git commence par `refs/tags/v`. La permission `contents: write` permet de créer la release avec le `GITHUB_TOKEN`.

La commande `gh release create "$GITHUB_REF_NAME" --generate-notes --verify-tag` permet de créer automatiquement la release, de générer les notes de version et de vérifier que le tag existe.

Après la fusion de la PR n°11, le job `release` a bien été ignoré lors du push sur `main` (CD n°6).

![Job release ignoré lors du push sur main](preuves/J2/release-skipped.png)

Nous avons ensuite créé et poussé le tag Git `v1.1.0`. Le pipeline CD n°7 s'est exécuté entièrement, y compris le job `release`, après le déploiement en production.

| Étape | Durée |
|---|---:|
| Image | 32 s |
| Déploiement en recette | 28 s |
| Déploiement en production | 12 s |
| Release | 6 s |
| Durée totale (approbation comprise) | 4 min |

![Pipeline complet pour v1.1.0](preuves/J2/release-pipeline.png)

![Exécution du job de création de release](preuves/J2/release-job.png)

La release `v1.1.0` a été créée automatiquement par `github-actions` pour le commit `fa70149`. L'image Docker `1.1.0` est disponible sur GHCR avec les tags `latest` et `sha-fa70149`.

![Release GitHub et notes de version générées automatiquement](preuves/J2/release-github.png)

![Image Docker 1.1.0 publiée sur GHCR](preuves/J2/ghcr-1-1-0.png)

##### Justification du versionnement

Le versionnement sémantique utilise le format MAJOR.MINOR.PATCH : une version majeure introduit des changements incompatibles, une version mineure des fonctionnalités rétrocompatibles et une version corrective des corrections rétrocompatibles.

Dans le cadre du TP, nous avons utilisé `1.1.0` pour identifier les nouvelles fonctionnalités de notre chaîne CI/CD (déploiement en recette et production, génération des releases), sans rupture de compatibilité connue de l'application. Le champ priorité était déjà présent dans notre version `1.0.0`, il ne constitue donc pas une nouvelle fonctionnalité entre ces deux versions. L'incrément mineur correspond ici au versionnement demandé pour l'exercice et aux évolutions de la chaîne de livraison.

#### Étape 9 – Workflow de retour arrière

Nous avons créé le workflow `rollback.yml`, déclenché manuellement avec `workflow_dispatch`. Une entrée obligatoire `version` permet de sélectionner la version à restaurer.

Le job utilise l'environnement `production` et conserve les permissions minimales `contents: read` et `packages: read`. Le retour arrière reste soumis à l'approbation du binôme.

Le workflow se connecte à GHCR, télécharge l'image demandée avec `docker pull` (ce qui fait échouer le job si elle n'existe pas), puis réutilise `deploy.sh` et `smoke-test.sh`. L'appel `curl` supplémentaire affiche également le statut et la version restaurée. L'image existante est réutilisée sans nouveau build.

#### Étape 10 – Simulation d'un incident

Le support déclare la version `1.1.0` défectueuse. Nous avons simulé un retour à la version `1.0.0` en lançant manuellement le workflow **Rollback production** depuis `main`.

![Lancement manuel du rollback avec la version 1.0.0](preuves/J2/rollback-lancement.png)

Le workflow n°1 a attendu l'approbation de la production avant de commencer. Flae-Flo a lancé le workflow et Lynxquou l'a approuvé.

![Rollback en attente d'approbation](preuves/J2/rollback-attente.png)

![Approbation du rollback par le binôme](preuves/J2/rollback-approbation.png)

Le téléchargement de l'image, le redéploiement et le smoke test ont réussi. L'endpoint `/health` a retourné :

```json
{"status":"ok","version":"1.0.0"}
```

![Rollback réussi et preuve du retour à la version 1.0.0](preuves/J2/rollback-smoke-test.png)

##### Temps de restauration

| Événement | Heure / durée |
|---|---|
| Décision de rollback (capture de préparation) | 16h37 |
| Approbation du binôme | 16h39 |
| Smoke test réussi (estimé d'après les logs et la capture) | Vers 16h40 |
| Capture de confirmation | 16h41 |
| Durée du job rollback | 14 s |
| Durée du smoke test | 2 s |

Le temps de restauration est estimé à environ **3 minutes** (heure de décision jusqu'au smoke test réussi). Les heures n'ayant pas été relevées à la seconde, il s'agit d'une estimation à partir des captures, et non d'une mesure exacte. La durée du job de 14 secondes ne comprend pas toute l'attente de validation humaine.

Deux pistes pour réduire ce temps :

- Mettre en place une notification automatique du reviewer afin de réduire le délai d'approbation tout en conservant la validation humaine.
- Dans un environnement réel, conserver les dernières images stables en cache sur le serveur de production afin de réduire le temps de téléchargement.

### Bilan du jour 2

Nous avons automatisé la construction et la publication des images Docker, le déploiement en recette et en production avec approbation humaine, ainsi que la génération des releases. Le rollback a permis de vérifier que nous pouvons redéployer une ancienne version sans reconstruire l'image et contrôler son bon fonctionnement grâce au smoke test.

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline
