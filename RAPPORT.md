# Rapport de TP – CI/CD M1

Nom(s) : Floriane Mathonnat,  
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

### TP 3A – Chasse aux secrets et durcissement

L'objectif de cette partie est d'intégrer des contrôles de sécurité à notre pipeline conformément à la PSSI VinciTasks, notamment les règles R1 (secrets), R4 (analyse automatisée) et R7 (moindre privilège).

#### Prérequis – Installation des outils

Nous avons installé Bandit, pip-audit et pre-commit avec pip, puis Gitleaks via Winget (`winget install --id Gitleaks.Gitleaks --exact`). L'activation de l'environnement virtuel était initialement bloquée par la politique d'exécution PowerShell. Nous avons utilisé `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned` pour limiter le changement à la session en cours. Docker Desktop n'était pas encore prêt lors du premier scan ; `docker version` a ensuite confirmé que le moteur était accessible. Après installation de Gitleaks, nous avons actualisé le PATH de PowerShell.

| Outil | Version affichée lors de la vérification finale |
|---|---|
| Gitleaks | 8.30.1 |
| Bandit | 1.9.4 |
| pip-audit | 2.10.1 |
| pre-commit | 4.6.0 |

Pre-commit avait initialement affiché 4.7.0 dans le venv. La différence après actualisation du PATH peut provenir de l'ordre des chemins Python ; la version réellement utilisée par le hook n'a pas été vérifiée indépendamment.

![Versions des outils](preuves/J3/outils-versions.png)

#### Étape 1 – Inventaire des secrets

Nous avons créé la branche `security/durcissement` et lancé Gitleaks sur l'historique Git, d'abord via Docker puis directement avec `gitleaks git -v --redact`. Le scan local a analysé 25 commits et remonté un secret potentiel.

| Fichier et ligne | Règle Gitleaks | Vrai secret ou faux positif ? | Justification |
|---|---|---|---|
| `app/config.py:10` | `generic-api-key` | Vrai positif pédagogique (secret fictif) | Une clé secrète de stockage est renseignée en dur. Son format et son entropie (5.131556) déclenchent la règle. Sa validité réelle n'a pas été testée. |

![Inventaire Gitleaks local, valeur masquée](preuves/J3/gitleaks-local-initial.png)

Nous avons ensuite lancé `bandit -r app wsgi.py`. Le scan initial a remonté 5 alertes sur 108 lignes de code : 2 faibles, 3 moyennes et aucune haute.

| Règle | Fichier et ligne | Sévérité | Risque |
|---|---|---|---|
| B104 | `wsgi.py:6` | Medium | Écoute sur toutes les interfaces réseau |
| B105 | `app/config.py:8` | Low | Clé secrète Flask en dur |
| B105 | `app/config.py:10` | Low | Clé secrète de stockage en dur |
| B608 | `app/routes.py:67` | Medium | Risque d'injection SQL par concaténation |
| B506 | `app/routes.py:75` | Medium | Chargement YAML non sécurisé |

Les deux outils ne trouvent pas exactement les mêmes éléments. Gitleaks recherche des motifs et des chaînes présentant les caractéristiques de secrets dans l'historique Git. Bandit analyse la structure du code Python et détecte également des usages dangereux. Bandit remonte deux B105, alors que Gitleaks détecte uniquement la clé secrète de stockage. L'identifiant `STORAGE_ACCESS_KEY_ID` (ligne 9) n'a été signalé par aucun des deux outils mais doit également être externalisé. Les outils sont complémentaires.

#### Étape 2 – Procédure de remédiation

Si les secrets étaient réels, la première action serait de les révoquer ou les désactiver afin d'empêcher leur utilisation. La règle R1 impose une révocation sous 24 heures maximum.

1. Révoquer les secrets compromis et informer sans délai le RSSI, l'équipe sécurité et les responsables applicatifs.
2. Conserver les preuves de l'exposition et analyser les journaux du fournisseur, les connexions, les accès aux ressources et les opérations inhabituelles depuis le premier commit exposé jusqu'à la révocation. L'absence de trace suspecte ne garantit pas l'absence d'usage frauduleux si les journaux sont incomplets.
3. Générer de nouveaux secrets, les stocker dans un gestionnaire dédié et rétablir les services avec ces nouvelles valeurs.
4. Modifier le code pour récupérer les secrets via des variables d'environnement, puis vérifier le fonctionnement de l'application.
5. Organiser si nécessaire la purge de l'historique Git avec les collaborateurs et le RSSI, puis relancer les scans et mettre en place des contrôles préventifs.

La réécriture de l'historique permet de retirer les secrets des commits accessibles dans le dépôt réécrit. Elle modifie cependant les SHA des commits, peut perturber les branches, tags, signatures et clones des collaborateurs et nécessite une coordination avec les protections de branche. Elle ne supprime pas les copies, forks ou sauvegardes déjà récupérés et ne rend pas un secret compromis inutilisable. La révocation reste donc prioritaire.

Dans ce TP, les valeurs sont fictives. Nous conservons l'historique et utilisons une exception ciblée dans `.gitleaksignore` avec une date de révocation simulée. Cette exception ne constitue pas une mise en conformité complète avec R1 ; en contexte réel elle devrait être traitée selon la PSSI, notamment R8 pour une éventuelle dérogation.

#### Étape 3 – Externaliser les secrets

Nous avons remplacé les trois valeurs en dur dans `app/config.py` par des variables d'environnement :

```python
SECRET_KEY = os.environ.get("SECRET_KEY", "")
STORAGE_ACCESS_KEY_ID = os.environ.get("STORAGE_ACCESS_KEY_ID", "")
STORAGE_SECRET_ACCESS_KEY = os.environ.get("STORAGE_SECRET_ACCESS_KEY", "")
```

Une nouvelle clé a été générée avec le module Python `secrets` et enregistrée dans GitHub Settings > Environments > production > Environment secrets sous le nom `SECRET_KEY`. Sa valeur n'est pas inscrite dans le dépôt. Le job de production du workflow `cd.yml` transmet la variable via `env:`, puis `scripts/deploy.sh` la transmet au conteneur avec `docker run -e SECRET_KEY`. Les deux variables de stockage sont externalisées mais aucun secret de stockage réel n'a été configuré pour cet exercice.

![Secret d'environnement production](preuves/J3/secret-production.png)

| Contrôle | Avant | Après |
|---|---:|---:|
| Valeurs sensibles codées en dur | 3 | 0 |
| Alertes Bandit B105 | 2 | 0 |
| Alertes Bandit totales | 5 | 3 |

Pytest a exécuté 8 tests avec succès en 0,12 s. Ruff ne remonte aucune erreur. Les trois alertes Bandit restantes (B104, B608 et B506) sont de sévérité moyenne ; elles ne sont pas corrigées dans cette partie A. La validation des tests ne prouve pas à elle seule que la clé est correctement injectée en production.

![Tests après externalisation](preuves/J3/pytest-externalisation.png)

![Ruff et Bandit après correction](preuves/J3/bandit-apres.png)

#### Étape 4 – Gitleaks en CI et en pre-commit

##### Analyse en CI

Nous avons créé `.github/workflows/security.yml` sur la PR n°16, avec un job `Secrets (gitleaks)` déclenché sur les PR vers main et les push sur main. Le checkout utilise `fetch-depth: 0` et l'action `gitleaks/gitleaks-action@v2` reçoit le `GITHUB_TOKEN`.

La première exécution a réussi alors que le secret était encore dans l'historique. Les logs montrent que l'action (Gitleaks 8.24.3) analysait uniquement le commit de la PR. Le téléchargement de l'historique complet ne garantit donc pas que le scan le parcourt.

![Premier scan limité à la PR](preuves/J3/gitleaks-ci-scan-partiel.png)

Nous avons conservé l'action demandée et ajouté un scan complet avec l'image Docker `ghcr.io/gitleaks/gitleaks:v8.30.1` et la commande `git /repo --log-opts="--all" -v --redact`. Le second pipeline a échoué avec un code de retour 1 : le secret historique était toujours détecté, même après sa suppression du fichier actuel.

![Échec du pipeline](preuves/J3/gitleaks-ci-echec.png)

![Détection du secret historique](preuves/J3/gitleaks-ci-secret-historique.png)

Nous avons ensuite ajouté `.gitleaksignore` avec l'empreinte exacte du secret pédagogique et un commentaire daté du 02/12/2026. Le scan local complet a analysé 27 commits sans alerte non exemptée. Le troisième pipeline est également revenu au vert.

| Exécution Security | Périmètre | Commits analysés | Secrets signalés | Statut | Durée totale |
|---|---|---:|---:|---|---:|
| n°1 | PR uniquement | 1 | 0 | Succès | 14 s |
| n°2 | Historique complet | 27 | 1 | Échec | 14 s |
| n°3 | Historique complet avec exception | 28 | 0 | Succès | 16 s |

![Scan local avec exception](preuves/J3/gitleaks-local-ignore.png)

![Historique des trois exécutions](preuves/J3/gitleaks-ci-avant-apres.png)

![Scan complet réussi après exception](preuves/J3/gitleaks-ci-scan-complet-ok.png)

L'exception ne supprime pas le secret de l'historique. Elle ignore seulement l'occurrence identifiée par son fingerprint, sans désactiver la règle de détection.

##### Hook pre-commit

Nous avons créé `.pre-commit-config.yaml` avec le dépôt `https://github.com/gitleaks/gitleaks`, la version `v8.30.1` et le hook `gitleaks`, puis exécuté `pre-commit install`.

Le premier test avec un faux jeton composé du préfixe `ghp_` et de 36 lettres identiques a été accepté. Cette chaîne était trop répétitive pour déclencher la règle basée notamment sur l'entropie. Le commit local de test a été annulé avant tout push. Nous avons ensuite généré un jeton fictif alphanumérique plus varié et retenté le commit.

![Premier test accepté](preuves/J3/pre-commit-premier-test.png)

Le deuxième test a été refusé : règle `github-pat`, entropie 4.753056, fichier `test-secret.txt` ligne 1, code de retour 1. Le fichier temporaire a ensuite été retiré de l'index et supprimé. Le faux jeton n'a pas été envoyé sur GitHub.

![Refus du commit par le hook](preuves/J3/pre-commit-refus.png)

##### Protections GitHub

Dans Settings > Code security, nous avons vérifié que Secret Protection (incluant le secret scanning) et Push protection étaient activés. Le hook local intervient avant le commit, Push protection bloque certains secrets au push, et Gitleaks en CI analyse les modifications et l'historique disponible. Ces contrôles se complètent.

![Secret Protection et Push protection activés](preuves/J3/secret-protection.png)

#### Étape 5 – Durcir les workflows

Nous avons durci les quatre workflows `ci.yml`, `cd.yml`, `rollback.yml` et `security.yml` :

- `permissions: {}` au niveau du workflow, puis permissions nécessaires par job ;
- `persist-credentials: false` sur les huit occurrences de checkout ;
- épinglage de `actions/checkout` à `11bd71901bbe5b1630ceea73d27597364c9af683` (v4.2.2) et `actions/setup-python` à `a26af69be951a213d495a4c3e4e4022e16d87065` (v5.6.0) ;
- vérification de l'absence de références directes à `github.event` dans les workflows ; les valeurs d'image et de version utilisées dans les commandes CD sont aussi passées via `env:` et des variables shell entre guillemets ;
- ajout de `SECRET_KEY` au rollback pour transmettre le secret de production comme lors du déploiement normal.

| Job | Contents | Packages | Pull requests |
|---|---|---|---|
| Lint / Test | read | — | — |
| Image | read | write | — |
| Recette / Production / Rollback | read | read | — |
| Release | write | — | — |
| Secrets | read | — | read |

Les commentaires automatiques de Gitleaks ont été désactivés pour ne pas lui attribuer de droits d'écriture sur les PR. L'épinglage par SHA fixe le code exécuté par l'action, contrairement à un tag qui peut évoluer. Les autres actions restent référencées par tag dans cette partie, conformément au périmètre minimal du TP.

![Vérification des SHA, des identifiants et de github.event](preuves/J3/workflows-verifications.png)

Après modification, le workflow Security n°5 a réussi en 18 s (30 commits analysés, aucune alerte non exemptée) et la CI n°37 en 28 s. La PR n°16 présentait les quatre checks réussis ; la revue du code owner était toujours exigée avant fusion. La PR a ensuite été fusionnée par le binôme, et le pull de main a confirmé l'intégration des huit fichiers modifiés.

![Security après durcissement](preuves/J3/security-apres-durcissement.png)

![Historique Security](preuves/J3/security-historique.png)

![CI après durcissement](preuves/J3/ci-apres-durcissement.png)

![Contrôles et revue obligatoire](preuves/J3/pr16-controles-revue.png)

À ce stade, le CD et le rollback restaient à vérifier et Gitleaks n’était pas encore obligatoire. Ces points sont repris dans les parties B et C.

#### Étape 6 – Dependabot

Nous avons créé `.github/dependabot.yml` pour surveiller les trois écosystèmes `pip`, `github-actions` et `docker` à une fréquence hebdomadaire, avec `directory: "/"` pour chacun. Les alertes Dependabot et les mises à jour de sécurité ont également été activées dans les paramètres du dépôt.

![Activation des alertes et mises à jour de sécurité](preuves/J3/dependabot-activation.png)

Nous avons rencontré un problème d'emplacement du fichier : initialement créé à la racine du dépôt, il n'avait pas été ajouté au commit. La branche `security/dependabot` était donc identique à main. Après déplacement dans `.github/`, le commit et la PR ont pu être créés. Les cinq contrôles, dont la validation de la configuration Dependabot, ont réussi. Le binôme a approuvé puis fusionné la PR (commit de fusion `1803ee8`).

![Branches identiques avant correction](preuves/J3/dependabot-branches-identiques.png)

![Cinq contrôles réussis](preuves/J3/dependabot-validation-pr.png)

![Revue et fusion de la PR](preuves/J3/dependabot-fusion.png)

Dans Insights > Dependency graph > Dependabot, les trois écosystèmes sont reconnus.

![Écosystèmes surveillés](preuves/J3/dependabot-ecosystemes.png)

| Écosystème | PR observées | Résultat des jobs |
|---|---:|---|
| pip | 5 | Limite de PR atteinte |
| GitHub Actions | 5 | Limite de PR atteinte |
| Docker | 1 | Analyse réussie |
| **Total** | **11** | |

Les jobs pip et GitHub Actions ont affiché `Dependabot cannot open any more pull requests` après avoir atteint la limite par défaut de cinq PR de version ouvertes par écosystème. Il ne s'agit pas d'une erreur de syntaxe du fichier. Nous avons conservé cette limite.

![Jobs pip](preuves/J3/dependabot-pip.png)

![Jobs GitHub Actions](preuves/J3/dependabot-actions.png)

![Jobs Docker](preuves/J3/dependabot-docker.png)

Dependabot propose notamment des mises à jour de PyYAML (6.0.2 vers 6.0.4), Pytest (8.3.3 vers 9.2.0), Werkzeug (3.0.3 vers 3.1.9), Gunicorn (22.0.0 vers 27.0.1), Flask (3.0.3 vers 3.1.3) et actions/checkout (4.2.2 vers 7.0.1). La PR Flask n°23 présente un contrôle en échec sur la capture ; sa cause n'a pas encore été analysée. Cela montre l'intérêt de vérifier les contrôles avant d'intégrer une mise à jour.

![Onze Pull Requests ouvertes automatiquement](preuves/J3/dependabot-pr-ouvertes.png)

Conformément à la consigne, aucune de ces PR n'a été fusionnée.

### Bilan intermédiaire du jour 3 – Partie A

Les six étapes de la partie A ont été réalisées. Nous avons externalisé les secrets, ajouté la détection dans le pipeline et avant les commits, durci les quatre workflows et configuré la surveillance automatique des dépendances. Les huit tests passent et les alertes Bandit sont passées de cinq à trois. Les trois alertes moyennes restantes, les analyses SAST/SCA complémentaires et les validations du CD/rollback restent à traiter ou à documenter. L'exception Gitleaks est uniquement pédagogique ; l'historique n'a pas été purgé. Les parties B et C ci-dessous poursuivent ces travaux.


### TP 3B – Pipeline de sécurité

#### Étape 7 – Compléter security.yml

Nous avons créé la branche `security/pipeline-securite` à partir de main, puis complété le workflow Security. Les cinq jobs sont indépendants et s'exécutent en parallèle. Le workflow se déclenche sur les push vers main, les PR vers main, chaque lundi à 6 h UTC (`0 6 * * 1`) et manuellement (`workflow_dispatch`). Nous avons conservé les permissions minimales et les SHA de checkout et setup-python introduits en partie A.

| Job | Outil et configuration | Bloquant |
|---|---|---|
| secrets | Gitleaks, scan PR et historique complet | Oui |
| sast | Semgrep en conteneur, règles p/python et p/owasp-top-ten, export SARIF, publication Code scanning | Non |
| bandit | `bandit -r app wsgi.py --severity-level medium` | Oui |
| sca | `pip-audit -r requirements.txt` et Trivy fs | Oui |
| image | Build Docker, Trivy image et SBOM CycloneDX | Oui |

Trivy est configuré avec `severity: HIGH,CRITICAL`, `ignore-unfixed: true` et `exit-code: "1"` pour les scans bloquants. Le job SAST dispose de `security-events: write` pour publier le SARIF. Le scan FS est exécuté même si pip-audit échoue ; le SBOM est généré même si le scan image échoue, à condition que le build ait réussi. Le SARIF Semgrep et le SBOM sont configurés pour une conservation de 90 jours.

La PR n°32 a déclenché Security n°24 : durée totale 43 s, deux jobs réussis et trois en échec. Il s'agit du résultat attendu avant remédiation.

![Premier pipeline de sécurité en échec](preuves/J3/B-pipeline-echec.png)

| Job | Statut | Durée | Résultat |
|---|---|---:|---|
| Secrets | Succès | 9 s | 46 commits analysés, aucune fuite non exemptée |
| SAST | Succès | 36 s | 21 alertes, non bloquant |
| Bandit | Échec | 11 s | 3 alertes Medium |
| SCA | Échec | 24 s | 25 signalements pip-audit ; Trivy FS réussi |
| Image | Échec | 32 s | 1 vulnérabilité HIGH ; SBOM archivé |

#### Inventaire des problèmes détectés

**Bandit** : 108 lignes analysées, trois alertes de sévérité moyenne, aucune haute. Le code de retour 1 bloque le job.

| Outil / règle | Fichier | Sévérité | Confiance | Risque |
|---|---|---|---|---|
| Bandit B104 / CWE-605 | wsgi.py:6 | Medium | Medium | Écoute sur toutes les interfaces |
| Bandit B608 / CWE-89 | app/routes.py:67 | Medium | Low | Injection SQL par concaténation |
| Bandit B506 / CWE-20 | app/routes.py:75 | Medium | High | Chargement YAML permettant l'instanciation d'objets arbitraires |

![Alertes B104 et B608](preuves/J3/B-bandit-1.png)

![Alerte B506 et bilan Bandit](preuves/J3/B-bandit-2.png)

**pip-audit** : 25 signalements dans quatre dépendances, dont 14 identifiants distincts. Le tableau reprend chaque identifiant distinct et le nombre d'occurrences dans les logs. La sévérité n'est pas renseignée par cette sortie ; nous ne l'attribuons pas arbitrairement.

| Outil | Fichier | Paquet / version | Identifiant | Sévérité | Correctif proposé | Occurrences |
|---|---|---|---|---|---|---:|
| pip-audit | requirements.txt | flask 3.0.3 | PYSEC-2026-2151 | Non renseignée | 3.1.3 | 2 |
| pip-audit | requirements.txt | werkzeug 3.0.3 | PYSEC-2026-2045 | Non renseignée | 3.0.6 | 2 |
| pip-audit | requirements.txt | werkzeug 3.0.3 | PYSEC-2026-1860 | Non renseignée | 3.0.6 | 1 |
| pip-audit | requirements.txt | werkzeug 3.0.3 | PYSEC-2026-2046 | Non renseignée | 3.1.4 | 2 |
| pip-audit | requirements.txt | werkzeug 3.0.3 | PYSEC-2026-2044 | Non renseignée | 3.1.5 | 2 |
| pip-audit | requirements.txt | werkzeug 3.0.3 | PYSEC-2026-2320 | Non renseignée | 3.1.6 | 2 |
| pip-audit | requirements.txt | werkzeug 3.0.3 | PYSEC-2026-3417 | Non renseignée | 3.0.6 | 1 |
| pip-audit | requirements.txt | werkzeug 3.0.3 | PYSEC-2026-4312 | Non renseignée | 3.1.9 | 1 |
| pip-audit | requirements.txt | jinja2 3.1.4 | PYSEC-2026-1475 | Non renseignée | 3.1.5 | 2 |
| pip-audit | requirements.txt | jinja2 3.1.4 | PYSEC-2026-1472 | Non renseignée | 3.1.5 | 2 |
| pip-audit | requirements.txt | jinja2 3.1.4 | PYSEC-2026-1471 | Non renseignée | 3.1.6 | 2 |
| pip-audit | requirements.txt | requests 2.31.0 | PYSEC-2026-1873 | Non renseignée | 2.32.0 | 2 |
| pip-audit | requirements.txt | requests 2.31.0 | PYSEC-2026-1872 | Non renseignée | 2.32.4 | 2 |
| pip-audit | requirements.txt | requests 2.31.0 | PYSEC-2026-2275 | Non renseignée | 2.33.0 | 2 |

![Audit des dépendances Python](preuves/J3/B-pip-audit.png)

Trivy FS ne remonte aucune vulnérabilité correspondant aux seuils configurés pour requirements.txt. Les résultats peuvent différer selon les bases de données, les périmètres et les filtres de chaque outil. L'échec SCA provient ici de pip-audit.

**Trivy Image** : image `vincitasks:security`, Debian 13.8.

| Outil | Cible / paquet | CVE | Sévérité | Version installée | Correctif |
|---|---|---|---|---|---|
| Trivy Image | Image Debian / libzstd1 | CVE-2026-124851 | HIGH | 1.5.7+dfsg-1 | 1.5.7+dfsg-1+deb13u1 |

Le risque indiqué dans les logs est une divulgation d'informations via un tampon non initialisé. Les dépendances Python affichées ne remontent aucune alerte dans le périmètre filtré de Trivy. Le scan image échoue car un correctif est disponible.

![Résumé du scan image](preuves/J3/B-trivy-image-1.png)

**Semgrep (SAST)** : 25 fichiers analysés, 564 règles disponibles, 187 exécutées et 21 alertes. Le job reste non bloquant conformément au TP. Le détail individuel des règles, fichiers et sévérités n'est pas disponible dans les logs fournis : le rapport SARIF a été archivé sur GitHub mais son contenu n'a pas été téléchargé dans les preuves locales. Il ne faut donc pas interpréter le succès du job comme une absence de vulnérabilité.

![Résultat Semgrep](preuves/J3/B-semgrep.png)

![Publication SARIF réussie](preuves/J3/B-publication-sarif.png)

Les logs signalent également la dépréciation de CodeQL Action v3 et de Node.js 20 pour certaines actions, ainsi qu'un avertissement de cache Trivy. Ces avertissements ne sont pas la cause des trois échecs de sécurité. Nous avons conservé les versions demandées par le TP.

#### Rapports et preuves

Le pipeline a produit trois artefacts : `gitleaks-results.sarif` (6,61 Ko), `rapport-semgrep` (108 Ko) et `sbom-vincitasks` (12,7 Ko). Le SBOM est un inventaire des composants logiciels, au format CycloneDX. L'archivage a réussi malgré l'échec du scan image. Les fichiers d'artefacts eux-mêmes restent disponibles sur GitHub selon leur durée de rétention ; les extraits de logs sont joints ici.

![Artefacts du premier pipeline](preuves/J3/B-artefacts.png)

Extraits des logs : [Bandit](preuves/J3/logs/bandit.txt), [pip-audit](preuves/J3/logs/pip-audit.txt), [Trivy FS](preuves/J3/logs/trivy-fs.txt), [Trivy Image](preuves/J3/logs/trivy-image.txt), [Semgrep](preuves/J3/logs/semgrep.txt), [publication SARIF](preuves/J3/logs/sarif-publication.txt), [archivage SBOM](preuves/J3/logs/sbom-archivage.txt), [Gitleaks](preuves/J3/logs/gitleaks.txt).

Dans Security and quality, Dependabot affiche 27 alertes ouvertes. Ce total n'est pas directement comparable aux 25 signalements de pip-audit car les fichiers et périmètres diffèrent. Code scanning était filtré sur main et indiquait que cette branche n'avait pas encore été analysée : notre workflow était encore sur la PR n°32.

![Alertes Dependabot](preuves/J3/B-dependabot-alertes.png)

![Code scanning avant fusion](preuves/J3/B-code-scanning-main.png)

#### Étape 8 – Rendre les contrôles obligatoires

Nous avons ajouté Secrets (gitleaks), Bandit, SCA et Image aux trois contrôles CI déjà requis dans le ruleset de main. Semgrep reste informatif. La mise à jour de la branche avant fusion reste obligatoire. La PR n°32 affiche trois contrôles Required en échec et le bouton de fusion est désactivé. Une conversation non résolue constitue également un blocage indépendant.

![Sept contrôles obligatoires](preuves/J3/B-checks-obligatoires.png)

![PR bloquée avant correction](preuves/J3/B-pr32-bloquee.png)

### TP 3C – Remédiation, non-régression et conformité

#### Étape 9 – Corriger le code

Nous avons créé `fix/securite` à partir de `security/pipeline-securite` pour conserver le workflow de la partie B, qui ne pouvait pas encore être fusionné. Nous avons ajouté `tests/test_security.py` avant de modifier le code, selon la méthode RED puis GREEN.

| Test | Avant | Correction | Après |
|---|---|---|---|
| test_sql_injection | Échec : une tâche est retournée | Requête SQL paramétrée avec `?` dans app/routes.py | Succès |
| test_unsafe_yaml | Échec : HTTP 201 au lieu de 400 | `yaml.safe_load`, gestion de yaml.YAMLError et validation de la liste | Succès |
| test_debug_disabled | Échec : debug=True | debug=False dans wsgi.py | Succès |
| test_localhost_only | Échec : 0.0.0.0 | 127.0.0.1 dans wsgi.py | Succès |

Les deux derniers tests inspectent l'arbre syntaxique Python (AST). Ils concernent le serveur de développement Flask et non Gunicorn, qui conserve son écoute sur le port 8000 dans le conteneur. Le test YAML utilise un exemple pédagogique inoffensif pour vérifier le refus de désérialisation. Les quatre tests échouaient avant correction (0,23 s), puis les douze tests (huit existants et quatre nouveaux) réussissent en 0,13 s. Bandit ne remonte plus d'alerte au seuil Medium, sur 115 lignes analysées.

![RED : quatre tests échouent](preuves/J3/C-tests-red.png)

![GREEN : douze tests réussissent](preuves/J3/C-tests-green.png)

![Bandit après correction](preuves/J3/C-bandit-ok.png)

Ruff a signalé W292 (retour à la ligne manquant en fin de tests/test_security.py). Nous avons utilisé `ruff check tests/test_security.py --fix`, puis `ruff check .` : aucun problème restant.

![Erreur de formatage Ruff](preuves/J3/C-ruff-erreur.png)

![Ruff corrigé](preuves/J3/C-ruff-ok.png)

#### Étape 10 – Mettre à jour les dépendances

Nous avons ciblé les versions correctives identifiées par pip-audit et les propositions Dependabot, sans fusionner les PR automatiques.

| Dépendance | Avant | Après | Fichier |
|---|---|---|---|
| Flask | 3.0.3 | 3.1.3 | requirements.txt |
| Werkzeug | 3.0.3 | 3.1.9 | requirements.txt |
| Jinja2 | 3.1.4 | 3.1.6 | requirements.txt |
| Requests | 2.31.0 | 2.33.0 | requirements.txt |
| Pytest | 8.3.3 | 9.2.0 | requirements-dev.txt |

Gunicorn 22.0.0, PyYAML 6.0.2 et Ruff 0.7.4 restent inchangés. requirements-dev.txt importe requirements.txt, ce qui évite de dupliquer les versions. Après installation dans l'environnement virtuel, les douze tests passent en 0,14 s, Ruff est au vert et les deux commandes `pip-audit -r requirements.txt` et `pip-audit -r requirements-dev.txt` affichent `No known vulnerabilities found`. Cette conclusion vaut pour les bases et versions analysées à la date du TP.

![Tests et audits après mise à jour](preuves/J3/C-dependances-ok.png)

#### Étape 11 – Correction de l'image et exception Trivy

La reconstruction avec `docker build --pull --no-cache -t vincitasks:security .` a bien intégré les nouvelles dépendances Python mais n'a pas éliminé CVE-2026-124851 dans libzstd1.

![Vulnérabilité résiduelle après reconstruction](preuves/J3/C-trivy-avant-correctif.png)

Nous avons donc ajouté dans le stage final du Dockerfile, avant le passage à l'utilisateur non-root :

```dockerfile
RUN apt-get update \
    && apt-get install -y --only-upgrade libzstd1 \
    && rm -rf /var/lib/apt/lists/*
```

La mise à jour est ciblée sur le paquet concerné ; les listes APT sont supprimées pour limiter la taille de l'image. Le multi-stage build, l'utilisateur appuser (UID 10001), le healthcheck et Gunicorn sont conservés. Après reconstruction, Trivy ne détecte plus de vulnérabilité HIGH ou CRITICAL avec correctif disponible.

![Scan image sans vulnérabilité bloquante](preuves/J3/C-trivy-apres-correctif.png)

Aucune exception réelle n'est donc nécessaire. Le format pédagogique prévu pour `.trivyignore` est entièrement commenté, afin de ne désactiver aucune détection :

```text
# Exemple fictif de derogation - PSSI R8
# Identifiant : CVE-XXXX-XXXXX
# Justification : Aucun correctif applicable disponible.
# Valide par : RSSI fictif (simulation pedagogique)
# Date de validation : 2026-12-02
# Date d'expiration : 2027-01-01
```

La durée est de 30 jours maximum. Cet exemple ne constitue pas une dérogation réelle. La présence effective du fichier dans main reste à vérifier dans le dépôt final (pas de capture dédiée).

#### Validation finale et déploiement

La PR n°33 (`fix/securite` vers main) contient le pipeline de la partie B et les remédiations. Les neuf checks sont réussis et le binôme a approuvé la PR. Le blocage restant concernait une conversation non résolue ; la PR a ensuite été fusionnée avec le commit `890f996`. Code scanning indique six nouvelles alertes Semgrep sur cette PR : ce nombre ne représente pas nécessairement le total résiduel, et leur détail reste à analyser. Semgrep n'est pas obligatoire.

![Neuf checks réussis après remédiation](preuves/J3/C-pr33-checks.png)

![Approbation et fusion de la PR 33](preuves/J3/C-pr33-fusion.png)

Le CD n°15 déclenché par le push de ce commit sur main réussit en 2 min 18 s. Le job image réussit en 35 s, deploy-recette en 13 s et deploy-production en 11 s. Release est ignoré car aucun tag de version n'a déclenché ce workflow. Le déploiement dans les environnements du TP et les smoke tests sont donc validés ; il ne s'agit pas d'une preuve de déploiement sur une infrastructure persistante externe. Le rollback n'a pas été retesté après durcissement. La fermeture de l'ancienne PR n°32 n'est pas attestée par une capture.

![CD réussi après fusion](preuves/J3/C-cd-final.png)

#### Étape 12 – Matrice de conformité PSSI

Nous distinguons les règles couvertes, partiellement couvertes et non couvertes. Un contrôle au vert ne suffit pas à démontrer une conformité complète. Référence : annexe A du TP, PSSI VinciTasks fictive v2.1, R1 à R10.

| Règle | Contrôle automatisé / couverture | Où dans le pipeline | Preuve produite | Limite ou risque résiduel / proposition |
|---|---|---|---|---|
| R1 – Secrets et révocation sous 24 h | Partielle : Gitleaks, hook local, Secret Protection, Push protection | Security / secrets et GitHub | [Refus pre-commit](preuves/J3/pre-commit-refus.png), [scan complet](preuves/J3/gitleaks-ci-scan-complet-ok.png) | Secret fictif encore dans l'historique, exception par empreinte. Révocation réelle non démontrée ; organiser rotation, audit et purge coordonnée si nécessaire. |
| R2 – Revue et approbation | Couverte pour la fusion observée : ruleset et revue du code owner | PR vers main, environnement production | [PR approuvée](preuves/J3/C-pr33-fusion.png), [CD](preuves/J3/C-cd-final.png) | La revue humaine n'est pas une analyse automatique ; vérifier la séparation des approbateurs de production et l'absence de bypass. |
| R3 – Pas de vulnérabilité haute/critique corrigible | Partielle : pip-audit, Trivy FS et Image bloquants | Security / sca, image | [Audit](preuves/J3/C-dependances-ok.png), [Trivy](preuves/J3/C-trivy-apres-correctif.png) | Scans ponctuels et bases évolutives ; CD reconstruit l'image sans gate explicite sur le digest final. Scanner et promouvoir le même digest. |
| R4 – Analyse de code, Medium ou supérieur bloquant | Partielle : Bandit obligatoire, Semgrep informatif | Security / bandit, sast | [Bandit](preuves/J3/C-bandit-ok.png), [checks](preuves/J3/C-pr33-checks.png) | Semgrep non bloquant et six nouvelles alertes signalées ; étendre les gates selon la sévérité après qualification. |
| R5 – Image minimale, non-root, scan avant publication | Partielle : python slim, multi-stage, USER appuser, Trivy | Dockerfile, Security / image | [Scan image](preuves/J3/C-trivy-apres-correctif.png) | Image scannée et image publiée construites séparément ; lier le scan au digest publié, vérifier régulièrement la base et l'utilisateur effectif. |
| R6 – SBOM pour chaque version livrée | Partielle : CycloneDX archivé 90 jours | Security / image | [Artefacts](preuves/J3/B-artefacts.png), [log SBOM](preuves/J3/logs/sbom-archivage.txt) | SBOM non associé explicitement à chaque digest livré ; produire et publier le SBOM avec chaque release. |
| R7 – Moindre privilège et coffre | Partielle : permissions par job, checkout sans persistance, GitHub Environment Secrets | CI, CD, rollback, Security | [Durcissement](preuves/J3/workflows-verifications.png), [secret](preuves/J3/secret-production.png) | Deux variables de stockage externalisées mais injection non démontrée ; valeurs vides par défaut. Autres actions encore par tag. Vérifier les secrets requis et épingler les autres actions. |
| R8 – Dérogations justifiées, validées, 30 jours | Partielle : modèle commenté .trivyignore et empreinte Gitleaks | Configuration des scanners | [Scan avec exception](preuves/J3/gitleaks-local-ignore.png), modèle étape 11 | Aucune validation réelle RSSI ; expiration Gitleaks non automatisée. Instaurer une revue et un contrôle de dates. |
| R9 – DAST en recette avant production | Non couverte | Aucun job DAST | [CD](preuves/J3/C-cd-final.png) : smoke tests uniquement | Ajouter un scan dynamique (par exemple OWASP ZAP) sur recette et conditionner la production à sa réussite. |
| R10 – Journaux et preuves conservés 90 jours | Partielle : rétention explicite SARIF Semgrep et SBOM | Security / sast, image | [Artefacts](preuves/J3/B-artefacts.png), [log archivage](preuves/J3/logs/sbom-archivage.txt) | Rétention globale des logs et des autres artefacts non vérifiée. Configurer et contrôler la conservation de tous les éléments d'audit. |

### Bilan final du jour 3

| Indicateur | Avant | Après |
|---|---:|---:|
| Secrets codés en dur dans config.py | 3 | 0 |
| Bandit (alertes initiales) | 5 | 0 au seuil Medium après correction |
| Tests de sécurité réussis | 0/4 | 4/4 |
| Tests pytest réussis | 8 | 12 |
| Signalements pip-audit | 25 | 0 |
| Vulnérabilités HIGH/CRITICAL corrigibles dans l'image | 1 | 0 |
| Jobs de sécurité en échec | 3 | 0 |
| Checks obligatoires sur main | 3 | 7 |

Nous avons mis en place une démarche Shift Left : les contrôles commencent avant le commit, se poursuivent dans la PR et bloquent la fusion tant que les critères obligatoires ne sont pas satisfaits. Les tests de non-régression démontrent les corrections ciblées, puis le CD valide le déploiement de l'application corrigée. Les limites de conformité sont explicitées dans la matrice ; les alertes Semgrep doivent encore être qualifiées, le rollback retesté et le DAST ajouté. Les PR Dependabot n'ont pas été fusionnées dans le cadre du TP ; leur état après les mises à jour manuelles n'a pas été vérifié.


## Jour 4 – DAST, non-régression, performance du pipeline

## Jour 4

[Consulter le rapport du TP4](RAPPORT_J4.md)
