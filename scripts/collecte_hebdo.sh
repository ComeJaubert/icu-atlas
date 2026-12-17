#!/bin/bash
# ICU Atlas : collecte hebdomadaire (lancée par le cron Hermes du profil veilleur, sans agent).
# Détachée en arrière-plan pour ne pas dépasser la limite de durée du cron.
ROOT="$HOME/code/icu-atlas"
LOG="$ROOT/content/veille/collecte.log"
mkdir -p "$ROOT/content/veille"
(
  cd "$ROOT/scripts" || exit 1
  echo "=== $(date '+%F %T') début collecte"
  /usr/bin/python3 veille_pubmed.py 7
  /usr/bin/python3 fetch_ct.py
  # paysage PubMed (≈1 000 requêtes) : une fois par mois, la première semaine
  if [ "$(date +%d)" -le 07 ]; then /usr/bin/python3 paysage_pubmed.py; fi
  # panel de trois agents (Rassembleur, Délimiteur, Décomposeur) : rangement, nouvelles thématiques, questions
  # parent, noms, types ; votes appliqués sans revue humaine, tracés dans data/decisions.csv et dans le commit
  # ci-dessous ; sans majorité, rien ne change et le scrutin va dans la liste « à arbitrer »
  /usr/bin/python3 panel_agents.py --appliquer   # panel de trois agents (note DEV/05 § 9)
  /usr/bin/python3 build.py
  # publication : commit + push → GitHub Pages se met à jour
  cd "$ROOT" && git add -A content docs config data && git commit -qm "Veille hebdomadaire $(date +%F) (regroupements automatiques : voir data/decisions.csv)" && git push -q origin main && echo "publié sur GitHub Pages"
  echo "=== $(date '+%F %T') fin collecte"
) >> "$LOG" 2>&1 < /dev/null &
disown
# stdout vide = pas de notification
