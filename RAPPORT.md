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

La réexécution du CD et du rollback avec les nouveaux paramètres n'a pas encore été documentée. Gitleaks passe sur les PR mais n'est pas encore configuré comme check obligatoire dans le ruleset de main (contrairement aux trois checks CI).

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

Les six étapes de la partie A ont été réalisées. Nous avons externalisé les secrets, ajouté la détection dans le pipeline et avant les commits, durci les quatre workflows et configuré la surveillance automatique des dépendances. Les huit tests passent et les alertes Bandit sont passées de cinq à trois. Les trois alertes moyennes restantes, les analyses SAST/SCA complémentaires et les validations du CD/rollback restent à traiter ou à documenter. L'exception Gitleaks est uniquement pédagogique ; l'historique n'a pas été purgé. Les parties B et C seront complétées lorsque les sujets seront disponibles.

## Jour 4 – DAST, non-régression, performance du pipeline
