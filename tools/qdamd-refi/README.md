# qdamd-refi — convertisseur qda.md ⇄ REFI-QDA

Petit outil, distinct d'adoq QDA et de QDA-md, qui convertit un projet au **format qda.md (version 1)** en projet **REFI-QDA** (`.qdpx`), le standard d'échange lu par MAXQDA, ATLAS.ti, NVivo, QualCoder, Transana, etc., et inversement.

Il suit la *Spécification du format qda.md* (version 1, brouillon 0.2, 26 novembre 2026) selon son principe « lecture tolérante, écriture stricte » (§ 1.5) : il lit les variantes qu'accepte adoq QDA, et n'écrit que la forme décrite par la spécification. Chaque rapport de conversion contient un **contrôle de conformité**, calqué sur le validateur officiel (`tools/validate.py` du dépôt `qdamd-format`).

- Python 3.8 ou plus récent, bibliothèque standard seulement : rien d'autre à installer.
- Licence EUPL-1.2. © 2026 Grégoire Lits, UCLouvain (MiiL).

*English: converts qda.md 1 projects to the REFI-QDA exchange standard (`.qdpx` project and `.qdc` codebook), read by MAXQDA, ATLAS.ti, NVivo, QualCoder…, and back. Python 3.8+, no dependencies. Run `python3 qdamd_refi.py project.qda.md` (or `.qdpx`, `.qdc`); `--help` lists the options. Messages and reports are in French.*

## Installation

1. **Python 3** : sous Windows et macOS, installez-le depuis <https://www.python.org/downloads/>. Sous Windows, cochez « Add python.exe to PATH » au début de l'installation. Sous Linux, Python 3 est presque toujours déjà là.
2. **Le convertisseur** : GitHub ne permet pas de télécharger un seul dossier ; on télécharge tout le dépôt, puis on garde ce dont on a besoin.
   - Sur la page <https://github.com/MiiL-UCLouvain/qdamd-format>, cliquez sur le bouton vert **Code**, puis sur **Download ZIP**.
   - Décompressez le fichier téléchargé, puis ouvrez le dossier `tools`, puis `qdamd-refi`.
   - Vous pouvez copier ce dossier `qdamd-refi` où vous voulez (Bureau, Documents…) et supprimer le reste.

   Dans ce dossier, seuls deux fichiers servent à votre système : le programme `qdamd_refi.py`, qu'il ne faut pas ouvrir vous-même, et **le lanceur de votre système**, sur lequel vous cliquez :

   | Système | Lanceur |
   |---|---|
   | Windows | `qdamd-refi.bat` |
   | macOS | `qdamd-refi.command` |
   | Linux | `qdamd-refi.sh` |

   Gardez le lanceur et `qdamd_refi.py` dans le même dossier : le lanceur va chercher le programme à côté de lui.

## Utilisation

**Windows** : glissez le fichier à convertir sur `qdamd-refi.bat`. Un double-clic ouvre une fenêtre de choix.

**macOS** : double-cliquez sur `qdamd-refi.command` ; un Terminal s'ouvre, puis une fenêtre pour choisir le fichier.
- La première fois, macOS peut refuser d'ouvrir un fichier téléchargé : ouvrez *Réglages système › Confidentialité et sécurité* et cliquez sur *Ouvrir quand même*.
- Si le fichier n'est pas exécutable (message « autorisations insuffisantes ») : dans le Terminal, `chmod +x qdamd-refi.command`, ou lancez `sh qdamd-refi.command`.
- Avec le Python de Homebrew, la fenêtre de choix demande `brew install python-tk`. Le Python de python.org l'inclut.

**Linux** : `./qdamd-refi.sh projet.qda.md`. Sans fichier, une fenêtre de choix s'ouvre ; elle demande le paquet `python3-tk` (`sudo apt install python3-tk` sous Debian ou Ubuntu).

Le résultat est toujours écrit **à côté du fichier converti** :

| Fichier converti | Résultat, à côté |
|---|---|
| `projet.qda.md` (fichier unique) | `projet.qdpx` **et** `projet.qdc` (livre de codes) |
| `arbre.md` ou le dossier du projet | `<dossier>.qdpx` **et** `<dossier>.qdc` |
| `projet.qdpx` | `projet.qda.md` **et** le dossier `projet/` (`arbre.md` + `donnees/`) |
| `livre.qdc` | `livre.qda.md` et `livre/` : projet qui ne contient que l'arbre de codes |

Un rapport `….rapport-refi.md` accompagne chaque conversion : bilan, points à vérifier, choix faits, et contrôle de conformité au format qda.md 1 (du projet d'entrée vers REFI, du projet produit depuis REFI). Rien n'est jamais écrasé : un fichier qui existe déjà donne `projet (2).qdpx`.

**Ligne de commande**, sur tous les systèmes (sous Windows, `py` au lieu de `python3`) :

```
python3 qdamd_refi.py projet.qda.md
python3 qdamd_refi.py projet.qdpx --format fichier --intervieweurs "Léa;Nadia"
python3 qdamd_refi.py --help
```

## Ce qui passe d'un format à l'autre

| qda.md | REFI-QDA (`project.qde`) |
|---|---|
| projet : `titre`, `description` | `Project name`, `Description` |
| codeurs `@gl` | `Users` (nom et identifiant `gl`) |
| arbre de codes, hiérarchie | `CodeBook` (codes imbriqués) |
| définition d'un code | `Description` du code |
| mémo d'un code | `Note` reliée au code |
| champ `couleur:: #RRGGBB` | attribut `color` |
| document (entretien, focus group) | une `TextSource` ; texte en UTF-8, un paragraphe par ligne, `Nom: ` devant chaque prise de parole |
| document à variables Iramuteq (questionnaire, corpus) | **une `TextSource` par paragraphe** (nommée `ID_1373`), réunies dans un ensemble (`Set`) au nom du document |
| `variables:: *age_jeune` | variable `age`, valeur `jeune` |
| fiche `[!meta]` (`date::`, `lieu::`…) | variables de la source |
| locuteurs, rôles et caractéristiques | un cas (`Case`) par locuteur : `locuteur`, `rôle`, caractéristiques |
| ligne de codage | `PlainTextSelection` (positions en caractères Unicode) avec un `Coding` par code, signé par le codeur |
| `(paragraphe entier)` | sélection du paragraphe entier |
| mémo de document / de paragraphe | `Note` reliée à la source / à une sélection du paragraphe |
| journal de l'arbre, décisions de consensus | notes du projet |

Le fichier `.qdpx` contient en plus `qdamd/structure.json` : identifiants des codes, des documents et des paragraphes, champs, en-tête et sections du projet. **Relu par ce convertisseur, un `.qdpx` qu'il a produit redonne le projet qda.md à l'octet près.** Les autres logiciels ignorent ce fichier ; `--sans-structure` évite de l'ajouter.

## Livre de codes (.qdc)

À chaque export, le convertisseur écrit aussi le **livre de codes REFI-QDA** (`.qdc`, schéma `Codebook.xsd` 1.0) : l'arbre seul, avec les mêmes codes et les mêmes GUID que dans le `.qdpx` (libellés, hiérarchie, définitions, couleurs, codes non codables). Il sert à reprendre un cadre de codage dans un autre logiciel sans les données (Codes › Importer un système de codes dans MAXQDA, par exemple). Le format `.qdc` ne prévoit pas de notes : les mémos des codes n'y figurent pas. `--sans-qdc` évite de l'écrire.

Un `.qdc` déposé sur le lanceur donne un projet qda.md qui ne contient que l'arbre de codes (identifiants tirés des libellés, `couleur::`, `codable:: non`), prêt à recevoir des documents dans adoq QDA ou QDA-md.

## Import d'un .qdpx venu d'un autre logiciel

- **Textes** : sources texte, et PDF par leur représentation en texte. Images, sons et vidéos ne sont pas repris (signalé dans le rapport).
- **Paragraphes** : une ligne du texte = un paragraphe ; blancs multiples réduits à une espace, comme le veut le format.
- **Sélections** sur plusieurs paragraphes : une ligne de codage par paragraphe, avec les mêmes codes. Plusieurs codes appliqués par le même codeur au même passage sont réunis sur une ligne.
- **Fins de ligne Windows** : les logiciels ne comptent pas tous `\r\n` de la même façon (NVivo et MAXQDA : deux caractères ; ATLAS.ti et QualCoder : un). Le convertisseur garde la lecture où les sélections retombent sur leur texte.
- **Locuteurs** : un nom en début de paragraphe (`Anne: …` ou `Anne : …`), présent dans la plupart des paragraphes, devient un locuteur et sort du texte. « Interviewer », « Intervieweur », « Enquêteur », « Modératrice »… sont des intervieweur·euses ; `--intervieweurs "Léa;Nadia"` en désigne d'autres ; `--sans-locuteurs` désactive le repérage. Un cas REFI qui porte une variable `locuteur` donne le rôle et les caractéristiques.
- **Codes des documents** : `E01`… (entretien), `FG01`… (trois participant·es ou plus), `D01`… (sans locuteurs). `--codes-documents nom` les tire du nom de la source.
- **Identifiants des codes** : tirés du libellé (`Défiance envers les médias` → `#defiance-envers-les-medias`), rendus uniques. Un code non codable reçoit `codable:: non`.
- **Ensembles** : un ensemble de sources d'un seul paragraphe chacune (réponses à un questionnaire) devient un document, une source = un paragraphe ; les variables communes vont dans la fiche, les autres dans `variables::`. `--ensembles-en-documents` le fait pour tous les ensembles, `--sans-ensembles` pour aucun. Les autres ensembles sont listés dans une section `# Ensembles REFI-QDA`.
- **Notes** : mémos des codes, des documents et des passages ; les notes non rattachées vont dans `# Notes du projet`.
- **En-tête** : `format: qda.md 1` (§ 4.1), la marque qu'écrit adoq QDA 0.5. Un projet à l'ancienne marque `qda-format: 1` est lu, puis réécrit avec la nouvelle. `--marque ancienne` garde `qda-format: 1` pour adoq QDA 0.4 et QDA-md 0.10, qui ne lisent que celle-là.
- **Texte** (§ 8.3) : une ligne par paragraphe, sans blanc de bord (espaces insécables et fines comprises), jamais vide ; un caractère perdu par le logiciel d'origine (`�`) devient `□`.
- **Identifiants** (§ 5) : codes en minuscules sans accent, avec au moins une lettre ; documents uniques et non réservés ; paragraphes `<document>-001`, ou identifiant d'origine gardé s'il est unique dans le projet, sinon préfixé par le code du document (`Q1-ID_1373`) ; codeurs en minuscules.
- **Locuteurs** (§ 5.6, § 8.2) : sans `::`, `;` ni retour à la ligne ; tout locuteur d'un paragraphe figure dans l'encadré `[!locuteurs]`, avec le rôle `autre` s'il n'était pas connu.

## Lecture des projets qda.md

Le convertisseur lit les variantes qu'accepte adoq QDA, et les signale dans le contrôle de conformité sans bloquer la conversion :

- ancienne marque `qda-format: 1` ;
- codeur en majuscules (`@OA`), alors que le § 5.5 demande des minuscules ;
- `«texte»` sans espaces intérieures, guillemets droits `"texte"`, `(réponse entière)`, blancs souples autour de `@codeur :` ;
- identifiants de codes accentués (`#réalité`), acceptés à la lecture (§ 5.4).

Les citations orphelines et les lignes illisibles ne passent pas dans REFI : elles sont listées dans le rapport et gardées dans `qdamd/structure.json`.

## Limites connues

- **Les `.qdpx` produits n'ont encore été ouverts dans aucun autre logiciel** (MAXQDA, ATLAS.ti, NVivo, QualCoder) : ils sont conformes au schéma `Project.xsd` 1.0, vérifié avec `xmllint`. L'import a été éprouvé sur un vrai projet NVivo 15.6 (370 documents, 17 085 lignes de codage) et sur des `.qdpx` construits d'après la norme REFI-QDA 1.5.
- Un codeur non conforme au § 5.5 (`@OA`) garde son nom au retour d'un `.qdpx` produit par le convertisseur, puisqu'il vient du projet d'origine ; le rapport le signale. Depuis un `.qdpx` venu d'un autre logiciel, les codeurs sont toujours écrits en minuscules.
- Sans `qdamd/structure.json` (projet passé par un autre logiciel), les identifiants des codes, des documents et des paragraphes sont refaits : la fusion avec le projet d'origine dans adoq QDA ou QDA-md ne les reconnaît plus. Les lignes de `# Décisions de consensus` gardent alors les anciens identifiants.
- REFI ne distingue pas une citation qui couvre tout le paragraphe de `(paragraphe entier)` : au retour, c'est `(paragraphe entier)`.
- Les citations orphelines et les lignes de codage illisibles ne passent pas dans REFI ; elles restent dans `structure.json` et reviennent au retour.
- Les liens (`Links`) et les graphes (`Graphs`) REFI ne sont pas repris.
- Les positions sont comptées en caractères Unicode, comme le veut la norme. Un logiciel qui compterait en unités UTF-16 décalerait les sélections situées après un émoji.

## Tests

```
python3 tests/test_qdamd_refi.py
```

Dans le dépôt `qdamd-format`, les tests font aussi passer les projets produits au validateur officiel du format (`tools/validate.py`) : fichier unique et dossier, puis découper et réunir. Ailleurs, `QDAMD_VALIDATE=chemin/validate.py` lui indique où il se trouve. Avec `REFI_XSD=chemin/Project.xsd`, `REFI_XSD_CODEBOOK=chemin/Codebook.xsd` et `xmllint` installé, ils vérifient en plus les schémas REFI.

Les versions sont décrites dans [`CHANGELOG.md`](CHANGELOG.md).

## Références

- Norme REFI-QDA 1.5 et schémas : <https://www.qdasoftware.org> (Rotterdam Exchange Format Initiative), aussi publiés par OpenQDA sur <https://openqda.github.io/refi-tools/>. Le schéma `Project.xsd` 1.0 du site REFI (version du 18 mars 2019) et celui d'OpenQDA sont identiques, élément par élément, et le texte de la spécification complète est le même (vérifié le 16 décembre 2026).
- Format qda.md : <https://github.com/MiiL-UCLouvain/qdamd-format>
