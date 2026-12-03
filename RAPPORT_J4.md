## Jour 4 — DAST, IAST et performance du pipeline

### Étape 1 — DAST avec OWASP ZAP

Nous avons intégré un workflow `dast.yml`, déclenché après un CD réussi ou manuellement. Il reconstruit l'application au commit concerné, démarre le conteneur sur le runner, vérifie `/health`, crée une tâche de test et lance un scan baseline sur `/tasks`. Les rapports HTML et JSON sont archivés même si le scan échoue, avec une conservation configurée à 90 jours (R10).

Le premier scan (DAST #5) a duré 1 min 16 s au total, dont 55 s pour ZAP. Il a retourné un code 1 : 63 règles sans alerte, 1 FAIL, 3 WARN et 1 IGNORE. Les cinq alertes sont détaillées ci-dessous. La sévérité ZAP est distincte de la décision de blocage.

| ID | Alerte | Risque ZAP | Occurrences | Décision | Justification |
|---|---|---|---:|---|---|
| 10021 | X-Content-Type-Options absent | Faible | 1 | FAIL | Évite l'interprétation incorrecte du type MIME ; contrôle bloquant demandé. |
| 10038 | CSP absente | Moyen | 2 | WARN | API JSON ; risque réduit mais correction demandée. |
| 10063 | Permissions Policy absente | Faible | 3 | WARN | Durcissement des fonctionnalités du navigateur, non utilisées par l'API. |
| 90004 | Cross-Origin-Resource-Policy absente ou invalide | Faible | 1 | WARN | Protection complémentaire contre les chargements inter-origines. |
| 10049 | Storable and Cacheable Content | Informatif | 4 | IGNORE | Règle initiale du TP ; données fictives en recette. Le cache reste à proscrire pour les réponses sensibles. |

Nous avons ajouté explicitement les règles 10063 et 90004 au fichier `zap-rules.tsv`. Les tabulations ont été vérifiées. Ces décisions participent à R9 ; toute dérogation réelle doit être validée par le RSSI, justifiée et limitée dans le temps (R8). Le scan baseline est principalement passif ; la racine `/` renvoie 404, ce qui limite l'exploration. Le déclenchement après le CD ne constitue pas une barrière avant production : pour respecter complètement R9, il faudrait conditionner le job de production à un DAST réussi en recette, idéalement sur le même digest.

![Premier scan bloquant](preuves/J4/A-dast-echec.png)

[Rapport HTML](preuves/J4/zap-rapport.html) · [Rapport JSON](preuves/J4/zap-rapport.json) · [Workflow](preuves/J4/A-dast-workflow.png) · [Artefacts](preuves/J4/A-zap-artefacts.png) · [Règles finales](preuves/J4/A-zap-regles-finales.png)

### Étape 2 — Corriger et protéger

Les tests de non-régression des en-têtes ont été exécutés sur quatre routes : `/health`, `/tasks`, `/tasks/search?q=test` et `/tasks/999999` (route d'erreur). Les quatre tests passent. La suite complète contient 19 tests réussis et Ruff ne signale aucune erreur.

La correction demandée porte notamment sur `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'` et `Cache-Control: no-store`. Les résultats locaux sont confirmés. Après correction, le DAST #9 (commit `a569956`) est passé au vert : 1 min 16 s au total, 1 min 12 s pour le job, un artefact archivé. Le détail exact des en-têtes implémentés et les compteurs finaux ZAP ne sont pas fournis ; la réussite confirme le passage du contrôle bloquant configuré, pas l’absence de tout avertissement.

![Tests de non-régression](preuves/J4/B-tests-en-tetes.png)

![DAST après correction](preuves/J4/A-dast-success.png)

### Étape 3 — IAST pédagogique

Le test intercepte les appels à `execute()` de SQLite via une sonde qui représente le puits instrumenté.
Il injecte le marqueur `ZZTAINTZZ` dans les données utilisateur envoyées aux routes `/tasks`, `/tasks/search` et `/tasks/import`.
Si le marqueur apparaît dans le texte SQL plutôt que dans les paramètres liés, le flux est considéré comme non paramétré et le test échoue.

| Version | Résultat observé |
|---|---|
| Code initial (selon le test transmis) | 1 échec, 2 réussites : le marqueur apparaît dans la requête de recherche SQL. |
| Code corrigé | 3 réussites : aucune entrée non paramétrée détectée dans les flux testés. |

![IAST avant correction](preuves/J4/C-iast-avant.png)

![IAST après correction](preuves/J4/C-iast-apres.png)

| Vulnérabilité | Limite du test |
|---|---|
| Secrets en dur | N'analyse pas le code source. |
| Désérialisation YAML non sécurisée | Seul le puits SQL est instrumenté. |
| Dépendances vulnérables | Ne vérifie pas les versions des bibliothèques. |
| En-têtes HTTP absents | Ne contrôle pas les réponses HTTP. |
| Injection SQL sur une route non testée | Seuls les flux exécutés sont observés. |

L'IAST complète Gitleaks, Bandit, Trivy et OWASP ZAP. Il ne garantit pas l'absence de toute vulnérabilité.

### Étape 4 — Performance du pipeline

Nous avons ajouté `concurrency` au workflow Security afin d'annuler les exécutions obsolètes pour une même référence, et un `timeout-minutes: 10` aux 13 jobs des cinq workflows (CI, Security, CD, DAST et Rollback). Le cache pip, le cache Docker du CD et la concurrency de la CI étaient déjà présents. Nous avons conservé les checks obligatoires sans filtre `paths-ignore` pour éviter de bloquer les PR.

| Workflow | Avant | Optimisation | Après | Évolution |
|---|---:|---|---:|---:|
| CI | 31 s | Timeout | 45 s | +45,2 % |
| Security | 42 s | Concurrency + timeout | 48 s | +14,3 % |
| CD | 3 min 04 s | Timeout | 1 min 43 s | −44,0 % |
| DAST | 1 min 16 s | Timeout | 1 min 15 s | −1,3 % |

Les mesures avant (CI #77, Security #45, CD #19, DAST #5) et après (CI #80, Security #48, CD #20, DAST #8) portent sur des exécutions ponctuelles. Les deux scans DAST sont en échec ; les autres workflows réussissent. La baisse du CD ne peut pas être attribuée au timeout, notamment car le délai d'approbation et d'attente varie. Les jobs CD cumulent 49 s avant et 62 s après, hors attente entre jobs. Nos optimisations limitent les exécutions inutiles ou bloquées plutôt que la durée des exécutions normales. Pour mesurer leurs gains propres, il faudrait comparer plusieurs runs équivalents, tester l'annulation d'un run obsolète et vérifier le comportement du timeout en cas de blocage.

[Concurrency](preuves/J4/D-optimisation-concurrency.png) · [Relevé des timeouts](preuves/J4/D-optimisation-timeout.txt)

| Workflow | Preuve avant | Preuve après |
|---|---|---|
| CI | [Capture](preuves/J4/D-ci-avant.png) | [Capture](preuves/J4/D-ci-apres.png) |
| Security | [Capture](preuves/J4/D-securite-avant.png) | [Capture](preuves/J4/D-securite-apres.png) |
| CD | [Capture](preuves/J4/D-cd-avant.png) | [Capture](preuves/J4/D-cd-apres.png) |
| DAST | [Capture](preuves/J4/D-dast-avant.png) | [Capture](preuves/J4/D-dast-apres.png) |

### Étape 5 — Indicateurs DORA et SLO

Commande : `python scripts/dora.py --jours 7`.

| Indicateur | Résultat |
|---|---|
| Fréquence | 20 déploiements, 2,86 par jour |
| Délai de mise en production | Médiane 2,2 min |
| Taux d'échec des changements | 5 % (1 rollback) |
| Temps de restauration | Médiane 1,2 min |
| CI | 85 exécutions ; taux de succès 95 % |
| Durée CI | Médiane 0,6 min ; p95 1,1 min |
| SLO | Respecté selon le script |

![Indicateurs DORA](preuves/J4/E-dora-resultats.png)

Le script considère un CD réussi comme un déploiement, même si les environnements sont simulés. Le délai utilise la date du commit et la dernière mise à jour du workflow, pas la mise en service réelle. Le taux d'échec additionne les CD échoués et tous les rollbacks : un incident peut être compté deux fois et un build raté n'est pas forcément un incident de production. Le temps de restauration commence à la création du rollback réussi et non au début de l'incident. Le SLO est évalué avec un p95 inférieur ou égal à 10 minutes, alors que le texte impose strictement moins de 10 minutes ; il serait préférable de calculer directement la proportion des CI sous ce seuil. Le script récupère au maximum les 200 dernières exécutions de chaque workflow, puis conserve celles terminées dans la période étudiée. En entreprise, nous compléterions ces métriques par les événements réels de déploiement, la supervision et le suivi des incidents.

### Étape 6 · Analyse de cause d'un échec

#### 1. Symptôme

- **Workflow :** Security
- **Job :** Secrets (Gitleaks)
- **Étape :** Scan complet de l'historique Git
- **Erreur :** `leaks found: 1 – Process completed with exit code 1`

Malgré la suppression des secrets présents dans le code source, Gitleaks continuait de détecter une clé dans le fichier `app/config.py`, empêchant la validation du pipeline.

#### 2. Composant défaillant

Le problème concerne la gestion de l'historique Git et des secrets. Gitleaks fonctionnait correctement en détectant une exposition antérieure.

#### 3. Analyse des cinq pourquoi

| Pourquoi ? | Explication |
|---|---|
| Pourquoi le pipeline échoue-t-il ? | Gitleaks détecte un secret. |
| Pourquoi détecte-t-il un secret alors qu'il a été supprimé ? | Le secret reste présent dans un ancien commit. |
| Pourquoi cet ancien commit est-il analysé ? | Le pipeline analyse l'intégralité de l'historique Git. |
| Pourquoi la suppression du secret ne suffit-elle pas ? | Git conserve les versions précédentes des fichiers. |
| Pourquoi le secret a-t-il pu être enregistré initialement ? | Aucun contrôle automatique des secrets n'était en place avant les premiers commits. |

**Cause principale :** absence initiale de contrôle préventif des secrets avant leur intégration dans l'historique Git.

#### 4. Correction appliquée

Les secrets ont été retirés du code source. Un fichier `.gitleaksignore` a été ajouté afin d'exclure précisément l'empreinte du secret historique déclaré révoqué.

Cette exclusion ne supprime pas le secret de l'historique Git et ne remplace pas sa révocation.

#### 5. Contrôles préventifs

Afin de détecter plus tôt ce type d'incident, plusieurs mesures ont été mises en place :

- Installation d'un hook Gitleaks en pre-commit.
- Analyse automatique de l'historique Git dans le pipeline de sécurité.
- Stockage de `SECRET_KEY` dans les secrets de l'environnement GitHub.

Le contrôle pre-commit a été testé en introduisant volontairement un faux jeton GitHub. Le commit a été refusé avant son intégration dans l'historique.

[Empreinte historique déclarée révoquée](preuves/J4/F-gitleaksignore.png) · [Preuve du refus pré-commit](preuves/J4/F-gitleaks-refus.png).

La capture du refus pré-commit illustre le contrôle préventif, et non l’échec du job Security décrit ci-dessus. La capture spécifique de cet échec historique n’a pas été transmise avec les preuves J4 ; elle peut être ajoutée depuis les preuves du jour 3 si disponible. La révocation est déclarée dans le fichier, non vérifiée indépendamment.
