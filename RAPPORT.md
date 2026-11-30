# Rapport de TP – CI/CD M1

Nom(s) : Floriane Mathonnat, Lynxquou  
Dépôt : https://github.com/Flae-Flo/vincitasks

## Jour 1 – Contrôle des changements et premier pipeline

### Règles de protection choisies et justification

- Restrict deletions : évite la suppression de `main`.
- Block force pushes : évite d'écraser l'historique Git.
- Require a pull request before merging** : empêche les push directs sur `main`.
- Required approvals (1) : évite de fusionner du code sans validation d'une autre personne.
- Dismiss stale pull request approvals : évite de fusionner de nouvelles modifications sans les faire relire.
- Require review from Code Owners : impose la validation par un responsable du code.
- Require conversation resolution before merging : évite de fusionner du code avec des commentaires non résolus.
- Bypass list vide : évite le contournement des règles.

### Preuve du refus de push direct (capture)

![Refus du push direct sur main](preuves/J1/refus-push-main.png)

### Durée du pipeline avant / après cache

- Durée totale du job : 11 secondes.
- Durée de `pip install` : 6 secondes.

![Durées du job](preuves/J1/ci-durees-job.png)

### Difficultés rencontrées

Le ruleset ne ciblait aucune branche. J'ai corrigé le problème en ciblant `main`.

### Échec volontaire du test

Erreur : `AssertionError: assert 'ok' == 'ko'`.

L'erreur a été détectée en moins de 20 secondes. Ce délai permet à l'équipe de corriger rapidement les erreurs avant la fusion.

![Erreur du test health](preuves/J1/ci-logs-erreur.png)

![Retour au vert](preuves/J1/ci-retour-vert.png)

## Jour 2 – Build, versionnement et déploiement continu

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline
