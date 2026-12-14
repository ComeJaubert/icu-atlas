#!/bin/bash
# ICU Atlas : étapes 3 et 4 de la migration (notes Obsidian + nettoyage du vault).
# À lancer dans le Terminal de macOS :  bash ~/code/icu-atlas/scripts/finaliser_obsidian.sh
set -euo pipefail
V="$HOME/Library/Mobile Documents/iCloud~md~obsidian/Documents/ICU/03_PROJETS/ICU-APP"
R="$HOME/code/icu-atlas"
N="$HOME/code/icu-atlas/.migration"

ls "$V" >/dev/null 2>&1 || { echo "❌ Accès au vault refusé : donner l'Accès complet au disque au Terminal."; exit 1; }

# Garde-fous : tout doit être dans le dépôt avant de supprimer quoi que ce soit
nq=$(find "$R/content/questions" -name '*.md' | wc -l | tr -d ' ')
np=$(ls "$R/content/propositions/"*.md | wc -l | tr -d ' ')
[ "$nq" -ge 46 ] && [ "$np" -ge 4 ] || { echo "❌ Dépôt incomplet ($nq fiches, $np propositions) : rien n'est supprimé."; exit 1; }
for f in 00_Projet_et_structure.md 10_TODO.md 11_Journal_decisions.md; do [ -s "$N/$f" ] || { echo "❌ Note manquante : $f"; exit 1; }; done
# Fiches modifiées dans le vault après la copie ? (le dépôt a pu évoluer, l'inverse ne doit pas arriver)
newer=$(find "$V/Questions" "$V/Propositions" "$V"/0[123]_*.md -name '*.md' -newermt "2026-12-14 19:55" 2>/dev/null | wc -l | tr -d ' ')
[ "$newer" = "0" ] || { echo "⚠️  $newer fichier(s) du vault modifiés après la migration : rien n'est supprimé, me prévenir."; exit 1; }

# Étape 3 : notes de développement
cp "$N/00_Projet_et_structure.md" "$N/10_TODO.md" "$N/11_Journal_decisions.md" "$V/"
# notes de méthode : la version du dépôt (mise à jour sans validation humaine) remplace celle du vault
cp "$R/methode/01_Methode_classement.md" "$R/methode/02_Grille_maturite.md" "$R/methode/03_Exhaustivite.md" "$V/"

# Étape 4 : suppression de ce qui a migré (le vault est sauvegardé par git : récupérable)
rm -rf "$V/app" "$V/Questions" "$V/Veille" "$V/Propositions" "$V/_templates"
rm -f "$V/ICU-Atlas.html" "$V/00_README.md" "$V/.DS_Store"

echo "✅ Terminé. Contenu du dossier Obsidian :"
ls -1 "$V"
