# Run réel de rattachement — base complète

État : **arrete_par_utilisateur**. Mise à jour UTC : 2026-12-18T14:47:17.428243+00:00.

Base : 2095 publications, 124 questions, 3866 couples candidats.
578 publications et 47 questions ont au moins un candidat.
Publications sans candidat : **1517** ; elles ne sont pas assimilées à des rejets.

À traiter au démarrage : **3786** couples. Décisions appliquées : **109**. Erreurs techniques : **2**. Restants : **3675**.

| Décision | Nombre |
|---|---:|
| directe | 0 |
| indirecte | 5 |
| hors_sujet | 64 |
| ambigu | 40 |

## Méthode

Repérage déterministe sur toute la base, puis lecture PICO sourcée et contre-lecture ; panel de trois rôles pour les ambiguïtés, avec second vote si nécessaire. Les liens déjà acceptés sont conservés. Une publication peut éclairer plusieurs questions. Les cas ambigus sont placés en conflit sans valeur de preuve interprétée. Les erreurs techniques restent à reprendre.

Le dictionnaire de repérage est limité : aucune exhaustivité clinique ne peut être déduite des publications sans candidat. Ce run ne collecte pas de nouvelles publications et ne remplace pas la lecture critique.

## Traces

- `decisions.csv` : décisions appliquées, étape et justification.
- `erreurs.csv` : erreurs techniques.
- `analyses/` : lectures et votes complets, avec citations.
- `publications_sans_candidat.csv` : publications non sélectionnées par le repérage.
- `execution.log` et `etat.json` : suivi du processus.
- Les fichiers `*_avant.csv` conservent la base avant le repérage complet.

## Arrêt demandé

Run arrêté à la demande de l’utilisateur le 2026-12-18T14:47:30.088645+00:00. Tous les processus du groupe ont été arrêtés. Les décisions déjà enregistrées sont conservées ; les appels interrompus ne constituent pas des décisions.
