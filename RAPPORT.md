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

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline
