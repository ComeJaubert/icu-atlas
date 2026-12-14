---
type: methodologie
projet: ICU-APP
sujet: Bibliométrie — caractériser le poids d'une étude
date: 2026-12-14
tags:
  - bibliometrie
  - methodologie
  - ICU-APP
statut: reference
---

# Bibliométrie : caractériser une étude sans la lire

> [!abstract] Objectif
> Évaluer **sans lire l'article**, à partir de sa seule place dans la littérature : sa **pertinence**, son **poids** dans le paysage scientifique, s'il a produit un **nouveau paradigme** ou s'il a **conforté une hypothèse**.
> Discipline : **bibliométrie / scientométrie**.

> [!warning] À retenir d'abord
> L'**impact factor** mesure le **journal**, pas l'article. Dans un même journal, quelques articles concentrent la majorité des citations. DORA et le Manifeste de Leiden déconseillent de l'utiliser pour juger un article isolé.
> → Privilégier les **métriques au niveau de l'article**, **normalisées** par domaine et par année.

---

## 1. Poids : est-elle plus citée que les articles comparables ?

Le nombre brut de citations est trompeur : il dépend de l'âge de l'article et de la discipline.

| Métrique | Source (gratuite) | Lecture |
|---|---|---|
| **RCR — Relative Citation Ratio** | NIH iCite (PubMed) | Normalisé sur le champ de l'article (articles co-cités avec lui). 1 = médiane ; > 3 = fort ; > 10 = majeur |
| **FWCI — Field-Weighted Citation Impact** | OpenAlex, Scopus | 1 = moyenne mondiale du domaine, de l'année et du type |
| **Percentile normalisé** | OpenAlex, iCite | Top 1 % / top 10 % de son domaine et de son année — **le plus parlant** |
| **Citations par an** | OpenAlex | Vitesse de diffusion ; une accélération indique une étude qui s'impose |

👉 **Métrique prioritaire : percentile normalisé, ou RCR.**

## 2. Confirmation ou contradiction : le ==sens== des citations

Une étude peut être très citée **parce qu'elle a été réfutée**.
- *Rivers 2001 (EGDT)* → contredit par ProCESS / ARISE / ProMISe
- *Van den Berghe 2001 (insulinothérapie intensive)* → contredit par NICE-SUGAR
- À l'inverse, *ARDSNet 2000 (bas volume courant)* → confirmé et intégré aux recommandations

| Outil | Ce qu'il apporte |
|---|---|
| **scite.ai** | Classe chaque citation en *supporting* / *contrasting* / *mentioning* → **meilleur indicateur de confirmation d'une hypothèse** (payant pour le détail) |
| **Semantic Scholar — Influential citations** | Citations où l'article a réellement pesé dans le travail citant |
| **Statut** | Rétraction, *expression of concern*, commentaires PubPeer (OpenAlex, Crossref / Retraction Watch) |

## 3. Nouveau ==paradigme== : rupture ou consolidation ?

- **Indice de disruption (CD index)** — Funk & Owen-Smith 2017 ; Wu, Wang & Evans, *Nature* 2019 ; Park et al., *Nature* 2023.
  - Principe : les articles qui citent l'étude citent-ils encore ses prédécesseurs ?
  - **≈ +1** → ils ne les citent plus : l'étude a **remplacé** la littérature antérieure → **rupture / nouveau paradigme**
  - **≈ −1** → ils les citent encore : **consolidation** d'un courant existant → **hypothèse confortée**
  - Limite : rarement affiché directement ; calculable à partir du réseau de citations OpenAlex (calcul lourd).
- **Analyse de réseau de citations** : Connected Papers, Litmaps, ResearchRabbit, Inciteful. Un article en **nœud central** d'où partent les travaux ultérieurs est un article fondateur.
- **« Sleeping beauty »** (Ke et al., *PNAS* 2015) : article ignoré pendant des années puis redécouvert, souvent une idée en avance sur son temps.

## 4. ==Pertinence== clinique : a-t-elle changé la pratique ?

**Meilleur indicateur pour le réanimateur.**
- **Citée dans les recommandations** : SSC, SRLF/SFAR, ESICM, ATS… (outil **Overton**, payant, pour les documents de politique de santé).
- **iCite — *Cited by clinical articles*** et **APT (Approximate Potential to Translate)** : probabilité d'être cité un jour par un essai clinique ou une recommandation.
- **Inclusion dans des méta-analyses / revues Cochrane** : l'étude fait partie de la base de preuves.
- **Éditorial associé** dans le même numéro (NEJM, JAMA) : importance jugée d'emblée par la revue.

## 5. Le journal : indicateur secondaire seulement

- Préférer **SJR** ou **SNIP** (normalisés par discipline) à l'IF ; **quartile** Q1–Q4.
- Hiérarchie usuelle en réanimation :
  1. NEJM, Lancet, JAMA, BMJ
  2. Intensive Care Medicine, AJRCCM, Lancet Respir Med
  3. Crit Care Med, Critical Care, Chest, Annals of Intensive Care

## Limites

- **Délai** : les citations n'ont pas de sens avant **2–3 ans**. Pour un article récent, il ne reste que le journal, l'éditorial et l'Altmetric.
- **Altmetric** : mesure le bruit médiatique, **pas la qualité**.
- **Effet Matthieu** : un article du NEJM est cité en partie *parce qu'il est* dans le NEJM.
- **Aucune métrique ne remplace la méthodologie** (randomisation, puissance, critère de jugement). Les métriques disent **comment la communauté a reçu l'étude**, pas **si elle est juste**.

---

## Grille de triage rapide

| Question | Métrique | Seuil « fort » |
|---|---|---|
| **Poids** | Percentile normalisé / RCR | Top 1–10 % / RCR > 3 |
| **Confirmée ?** | scite *supporting* vs *contrasting* | Nettement plus de *supporting* |
| **Rupture ?** | CD index | > 0 = rupture ; < 0 = consolidation |
| **A changé la pratique ?** | Citée dans les recos / APT iCite | Oui / APT ≥ 75 % |
| **Fiabilité** | Rétraction / PubPeer | Aucune alerte |

---

## Données nécessaires pour l'automatisation

> [!tip] Le **DOI suffit** dans la grande majorité des cas (déjà présent dans le frontmatter des notes Zotero). Aucun PDF ni texte requis.

| Source | Entrée | Données obtenues | Accès |
|---|---|---|---|
| **OpenAlex** | DOI | Citations totales et par an, FWCI, percentile normalisé, rétraction, type, journal, **PMID** | Gratuit (e-mail/clé gratuite éventuelle) |
| **iCite (NIH)** | PMID (fourni par OpenAlex) | RCR, APT, citations cliniques | Gratuit |
| **Semantic Scholar** | DOI | Citations influentes | Gratuit (limité sans clé) |
| **Crossref** | DOI | Rétractions, corrections | Gratuit |
| **scite** | DOI | Supporting / contrasting | **Payant (clé API)** |
| **Overton** | DOI | Citations dans recommandations | **Payant** |

**Cas particuliers**
- Pas de DOI → **PMID** ; à défaut titre + premier auteur + année (correspondance moins fiable, signalée).
- Article hors PubMed → pas de RCR/APT ; données OpenAlex seules.
- Citations dans les recommandations : sans Overton, recherche ciblée, moins exhaustive.

## Intégration prévue dans le pipeline Zotero → Obsidian

1. Lecture du DOI (ou PMID) dans le frontmatter de la note article.
2. Interrogation OpenAlex → iCite → Semantic Scholar → Crossref.
3. Ajout d'une section **« Position bibliométrique »** dans la note, sans modifier le reste (YAML, abstract, Methods/Results/Conclusions, notes personnelles).
4. Étape ultérieure : CD index (calcul sur le réseau OpenAlex), scite si une clé est disponible.

**Prochaine étape** : test sur une seule fiche article.
