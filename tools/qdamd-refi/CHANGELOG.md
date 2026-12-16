# Journal des versions — qdamd-refi (qda.md ⇄ REFI-QDA)

Petit convertisseur Python, distinct des apps, entre le **format qda.md 1** (adoq QDA, QDA-md) et le standard d'échange **REFI-QDA** (`.qdpx`, schéma `Project.xsd` 1.0 ; livre de codes `.qdc`, schéma `Codebook.xsd` 1.0 ; norme 1.5). Depuis la 0.3, il suit la *Spécification du format qda.md* (version 1, brouillon 0.2), lu par MAXQDA, ATLAS.ti, NVivo, QualCoder… Format du journal : chaque version liste ce qui a été **ajouté**, **modifié**, **retiré** ou **corrigé**.

---

## 0.3.1 — 2026-12-16 · publication dans le dépôt qdamd-format (Windows, macOS, Linux)

Le convertisseur rejoint le dépôt du format, dans `tools/qdamd-refi/`, à côté du validateur officiel. Le programme ne change pas : mêmes conversions, mêmes sorties.

### Ajouté
- **Lanceur macOS `qdamd-refi.command`** : double-clic, un Terminal s'ouvre, puis la fenêtre de choix du fichier. Il attend une touche avant de se fermer et indique où trouver Python s'il manque.
- **Lanceur Linux `qdamd-refi.sh`** : `./qdamd-refi.sh projet.qda.md`, ou fenêtre de choix sans argument.
- **`.gitattributes`** : fins de ligne fixées par type de fichier (`.bat` en CRLF, `.sh`, `.command` et `.py` en LF), pour qu'un commit fait sous Windows ne casse pas les lanceurs Mac et Linux.
- **README** : installation de Python et utilisation sur les trois systèmes (blocage de macOS au premier lancement, `chmod +x`, paquets `python-tk` et `python3-tk` pour la fenêtre de choix), court résumé en anglais pour le dépôt.
- **Tests** : dans le dépôt, ils trouvent seuls le validateur officiel (`tools/validate.py`) ; `QDAMD_VALIDATE` reste possible ailleurs.
- Ce journal est joint au dossier (`CHANGELOG.md`).

### Corrigé
- **`qdamd-refi.bat`** : les redirections étaient écrites `>/dev/null`, une forme Unix. Sous Windows, elles affichaient « Le chemin d'accès spécifié est introuvable » au lancement. Elles sont maintenant écrites `>nul`.

### Vérifié
- Dans une copie du dépôt `qdamd-format` : les 14 tests passent, validateur officiel compris (trouvé automatiquement).
- Lanceur Linux : conversion aller et retour du projet d'exemple du dépôt (`examples/`) ; le projet produit passe le validateur officiel. Syntaxe des deux lanceurs Unix contrôlée (`sh -n`) ; droits d'exécution gardés dans le zip.
- Le lanceur macOS n'a pas pu être essayé sur un Mac.

---

## 0.3 — 2026-12-16 · conformité à la spécification du format qda.md 1

Le convertisseur suit la *Spécification du format qda.md* (version 1, brouillon 0.2, 26 novembre 2026), avec le principe du § 1.5 : **lecture tolérante, écriture stricte**.

### Modifié
- **Marque du format** (§ 4.1) : les projets produits portent `format: qda.md 1`, comme adoq QDA 0.5, au lieu de `qda-format: 1`. C'est aussi le cas dans l'en-tête de chaque fichier de document en mode dossier. Un projet à l'ancienne marque est lu, puis réécrit avec la nouvelle, y compris au retour d'un `.qdpx` produit par le convertisseur. L'option `--marque ancienne` garde `qda-format: 1` pour adoq QDA 0.4 et QDA-md 0.10 (`--marque app` reste accepté). Elle remplace l'ancienne valeur par défaut.
- **Identifiant de paragraphe importé déjà pris** (§ 5.3) : il est préfixé par le code du document (`Q1-ID_1373`), au lieu d'être remplacé par un numéro.
- **Libellés de codes** (§ 6.1) : `#` suivi d'une espace ou d'un nombre seul (« Thème #2 ») est gardé ; seul un `#` qui serait lu comme un identifiant devient `＃`.
- **Noms de locuteurs** (§ 5.6) : `::`, `;` et les retours à la ligne sont remplacés par une virgule.
- La fixture des tests est désormais l'exemple officiel de la spécification. L'ancienne, à la marque `qda-format: 1`, sert au test de la marque.

### Ajouté
- **Contrôle de conformité dans chaque rapport**, calqué sur le validateur officiel (`tools/validate.py`) :
  - vers REFI, il porte sur le projet d'entrée ; depuis REFI, sur le projet produit ;
  - il couvre la marque, l'identifiant du projet, les codes (forme lue, forme écrite, `/`, doublons), les codes et identifiants de documents et de paragraphes, les paragraphes vides et les blancs de bord, les locuteurs absents de l'encadré, les lignes illisibles ou hors de la forme écrite, les codeurs hors du § 5.5, les citations orphelines ou à blanc de bord, les codes hors arbre et `(réponse entière)` ;
  - un projet produit non conforme est signalé en tête du rapport.
- **Locuteurs** (§ 8.2) : un locuteur de paragraphe absent de l'encadré `[!locuteurs]` y est ajouté avec le rôle `autre`, et l'encadré est créé s'il manque. Cela arrive avec les ensembles de réponses qui portent une variable `locuteur`.
- 3 tests (14 au total) :
  - la marque (réécriture, `--marque ancienne` à l'octet près, mode dossier) ;
  - la conformité des projets produits (projet d'exemple avec et sans structure, `.qdpx` NVivo synthétique). Ces projets doivent donner 0 erreur et 0 avertissement au contrôle interne et, si `QDAMD_VALIDATE` est défini, au validateur officiel, en fichier unique et en dossier, et découper puis réunir doit redonner le même fichier ;
  - le signalement des écarts (`qda-format: 1`, `@GL`).

### Vérifié
- **Documents officiels du consortium REFI** (qdasoftware.org) : le schéma `Project.xsd` 1.0 (18 mars 2019) est identique, élément par élément, à celui d'OpenQDA utilisé jusqu'ici, et le texte de la spécification complète est le même. Les `.qdpx` de `confiance-GL` et du projet NVivo sont valides contre le schéma officiel.
- **Validateur officiel** : tous les projets produits par les tests donnent 0 erreur et 0 avertissement, en fichier unique et en dossier, et découper puis réunir redonne le même fichier.
- **`confiance-GL`** (projet adoq QDA) :
  - le contrôle d'entrée signale 3 écarts tolérés : `#réalité` accentué, un `(réponse entière)` et `@OA` en majuscules sur 542 lignes ;
  - le `.qdpx` est valide (542 sélections, 621 codages) ;
  - le retour sans structure donne 0 erreur et 0 avertissement au validateur officiel, et les mêmes codages.
- **Projet NVivo réel** (370 documents, 28 994 paragraphes) :
  - le `.qdpx` est valide (17 084 sélections, 25 379 codages) ;
  - au retour sans structure, le validateur officiel donne 0 erreur et 0 avertissement, et les 25 379 applications de codes sont toutes retrouvées ;
  - le seul changement : le préfixe `GF : ` d'un paragraphe devient le champ `locuteur:: GF`.

---

## 0.2.2 — 2026-12-16 · lignes de codage lues comme adoq QDA

### Corrigé
- **Export vers REFI sans aucun codage** quand la codeuse ou le codeur signe en majuscules (`@OA`, `@Greg`). Le convertisseur suivait la lettre de la spécification (§ 5.5 : minuscules) et jugeait ces lignes « illisibles ». Sur `confiance-GL`, les 542 lignes étaient écartées : le `.qdpx` ne contenait aucun codage, alors que le livre de codes était correct.
- La lecture des lignes de codage reprend celle d'adoq QDA (`parseCodingLine`) :
  - codeur de n'importe quelle casse ;
  - blancs souples autour de `@codeur :` ;
  - `«texte»` sans espaces intérieures ;
  - guillemets droits `"texte"` ;
  - `(paragraphe entier)` et `(réponse entière)` quelle que soit leur casse.

  Un fichier qu'adoq QDA lit est donc lu par le convertisseur.
- Le rapport signale en tête, en gras, quand la plupart des lignes de codage n'ont pas pu être lues.

### Ajouté
- 1 test (11 au total) : variantes d'écriture acceptées ou refusées, export d'un projet codé par `@GL`.

### Vérifié
- **`confiance-GL`** : 542 sélections et 621 codages REFI, aucune citation orpheline ni ligne illisible, `.qdpx` valide contre `Project.xsd`. Chaque sélection retombe sur son texte. Au retour, les 621 applications de codes sont identiques, avec et sans `structure.json`.

---

## 0.2.1 — 2026-12-16 · espaces insécables, caractères perdus, encodage (premier vrai projet NVivo)

Corrections tirées du premier `.qdpx` réel converti : un projet NVivo 15.6 de 370 documents, 28 995 paragraphes et 17 085 lignes de codage. Une fois converti, il s'affichait dans adoq QDA avec des accents illisibles (`Ã©`, `â€™`, `Â«`) et contenait 36 citations orphelines.

### Corrigé
- **Blancs Unicode** : l'espace insécable (U+00A0) et ses variantes (U+202F, U+2007, U+2060, BOM) sont maintenant des blancs, comme dans adoq QDA (`normSpaces`) et à la relecture d'un fichier qda.md. Avant, une insécable en début ou en fin de paragraphe restait dans le texte et dans les citations, alors qu'elle disparaît à la relecture. Sur le projet NVivo, cela donnait :
  - 36 citations orphelines (passage terminé par une insécable) ;
  - un paragraphe vide (une insécable seule) ;
  - 253 avertissements « espace en début ou fin de texte » au validateur.
- **Caractères perdus par le logiciel d'origine** : un `�` (U+FFFD) dans le texte d'une source, en général un symbole ou une puce de PDF perdus par NVivo, est remplacé par `□` et signalé dans le rapport, avec le nombre de caractères touchés. Les positions ne bougent pas. Avant, il passait tel quel dans le qda.md, et un seul `�` suffisait pour qu'adoq QDA relise tout le projet en Windows-1252 : c'était la cause des accents illisibles.
- **Décodage des sources** : quelques octets invalides dans un texte UTF-8 ne font plus relire toute la source en Windows-1252. Seuls ces octets sont remplacés par `□`. La lecture en Windows-1252 est réservée aux textes qui ne sont vraiment pas de l'UTF-8, et les `�` déjà présents dans le texte n'entrent plus dans le décompte.

### Ajouté
- 1 test (10 au total) : insécable en fin de passage, `�` d'origine, octet invalide isolé dans un texte court. Ce dernier cas aurait fait relire toute la source en Windows-1252.

### Vérifié
- **Projet NVivo réel**, déjà converti en 0.2, réparé avec les mêmes règles : 385 paragraphes et 138 citations retouchés, 38 `�` remplacés, le paragraphe vide retiré avec son codage. Il reste **17 084 lignes de codage, 0 citation orpheline**. Le validateur qda.md donne 0 erreur et 0 avertissement (contre 44 erreurs et 253 avertissements), et découper puis réunir redonne le même fichier.
- Tous les tests précédents passent ; `.qdpx` et `.qdc` toujours valides contre leurs schémas.

### Reste à faire, hors du convertisseur
- **adoq QDA** (`readTextFile`, `src/app.js`) relit tout le fichier en Windows-1252 dès qu'il contient un `�`, même si le fichier est de l'UTF-8 valide. Il faudrait ne basculer que si le décodage UTF-8 échoue vraiment (`new TextDecoder('utf-8', { fatal: true })`).

---

## 0.2 — 2026-11-29 · livre de codes REFI-QDA (.qdc)

### Ajouté
- **Livre de codes `.qdc` écrit à chaque export**, à côté du `.qdpx` (`projet.qdc`) : schéma `Codebook.xsd` 1.0, espace de noms par défaut comme dans les exemples de la norme. Il contient l'arbre seul, avec **les mêmes codes et les mêmes GUID** que le `.qdpx` : libellés, hiérarchie, définitions (`Description`), couleurs, codes non codables. `--sans-qdc` évite de l'écrire.
- **Import d'un `.qdc`** : déposé sur le lanceur, il donne un projet qda.md (fichier unique et dossier) qui ne contient que l'arbre de codes. Les identifiants sont tirés des libellés, avec `couleur::` et `codable:: non`. Une ligne `import` est ajoutée au journal ; les ensembles de codes (`Sets`) sont signalés et ne sont pas repris.
- Lanceur, fenêtre de choix et aide acceptent les `.qdc`.
- 1 test (9 au total).

### Vérifié
- Projet d'exemple : `.qdc` **valide contre `Codebook.xsd` 1.0** (`xmllint`), 8 codes aux GUID identiques à ceux du `.qdpx` ; `.qdpx` toujours valide. Au retour, la hiérarchie, les libellés et les définitions sont identiques.
- Livre de codes d'exemple de refi-tools (`example_codebook.qdc`, 44 codes, couleurs, libellés avec `/`) : converti sans erreur.

### Limites connues
- Le format `.qdc` ne prévoit pas de notes : les mémos des codes n'y passent pas (ils restent dans le `.qdpx`).
- Un `.qdc` ne porte pas les identifiants qda.md : au retour, ils sont refaits à partir des libellés.

---

## 0.1 — 2026-11-29 · première version

### Ajouté
- **Script `qdamd_refi.py`** (Python 3.8+, bibliothèque standard seulement) et lanceur **`qdamd-refi.bat`** : glisser un `.qda.md`, un `arbre.md` (ou le dossier du projet) ou un `.qdpx` ; double-clic : fenêtre de choix. Sens de conversion choisi d'après l'extension. Rien n'est écrasé (`(2)`, `(3)`…), écriture « tout ou rien », rapport `….rapport-refi.md`.
- **qda.md → .qdpx** :
  - codeurs → `Users` ; arbre → `CodeBook` imbriqué ; définition → `Description` ; mémo de code → `Note` ; `couleur::` → `color` ; `codable:: non` → `isCodable="false"` ; codes hors arbre ajoutés à la racine (signalé) ;
  - **un document = une `TextSource`** (texte UTF-8, un paragraphe par ligne, `Nom: ` devant chaque prise de parole, `--sans-prefixe-locuteurs` pour l'enlever) ;
  - **document à variables Iramuteq = une `TextSource` par paragraphe** (nommée d'après l'identifiant, `ID_1373`), réunies dans un `Set` au nom du document ; `variables:: *age_jeune` → variable `age` = `jeune` ; choix automatique, ou `--unite document|paragraphe` ;
  - fiche `[!meta]` → variables de la source ; **locuteurs → un `Case` par locuteur** (`locuteur`, `rôle`, caractéristiques) ;
  - ligne de codage → `PlainTextSelection` (positions en caractères Unicode, fin exclue, comme dans les exemples de la norme) avec un `Coding` par code, signé ; `(paragraphe entier)` → sélection du paragraphe ; occurrences `[n]` respectées ;
  - mémos de document et de paragraphe, journal de l'arbre et décisions de consensus → `Note` ;
  - GUID stables (dérivés de l'identifiant du projet) : réexporter le même projet donne les mêmes GUID ;
  - **`qdamd/structure.json`** joint au `.qdpx` (identifiants, champs, en-tête, sections, lignes non exportables) ; `--sans-structure` l'omet.
- **.qdpx → qda.md**, en fichier unique **et** en dossier (`--format`) :
  - sources texte, PDF par leur représentation texte, texte intégré (`PlainTextContent`) ; images, sons, vidéos, liens et graphes signalés, non repris ;
  - BOM retiré ; **fins de ligne Windows** : lecture où les sélections retombent sur leur texte (NVivo, MAXQDA comptent `\r\n` pour deux caractères ; ATLAS.ti, QualCoder pour un), sinon d'après le logiciel d'origine ;
  - une ligne = un paragraphe, blancs réduits (§ 8.3) ; sélection sur plusieurs paragraphes → une ligne de codage par paragraphe ; codes d'un même codeur sur un même passage réunis sur une ligne ; codage d'une source entière → `(paragraphe entier)` sur chaque paragraphe (signalé) ;
  - **locuteurs** repérés en début de paragraphe (`Anne: …`, `Anne : …`), rôle intervieweur reconnu (Interviewer, Enquêteur, Modératrice…) ou donné par `--intervieweurs` ; rôles et caractéristiques repris des cas REFI ;
  - codes de documents `E01`, `FG01`, `D01` (ou `--codes-documents nom`) ; identifiants de codes tirés des libellés, uniques ; codeurs tirés des noms d'utilisateurs (`Grégoire Lits` → `@gregoire-lits`) ; « # » d'un libellé remplacé par « ＃ » ;
  - **ensembles de sources d'un seul paragraphe** (réponses à un questionnaire) réunis en un document : variables communes dans la fiche, les autres en `variables::` ; `--ensembles-en-documents` / `--sans-ensembles` ;
  - variables (texte, booléen, entier, date…) → fiche ; cas → `cas::` et leurs variables ; notes → mémos ; notes libres → `# Notes du projet` ; autres ensembles → `# Ensembles REFI-QDA` ; ligne `import` dans le journal ;
  - documents rangés dans l'ordre de leur code (forme canonique) ; en-tête `qda-format: 1` (marque lue par adoq QDA 0.4.3 et QDA-md 0.10), ou `format: qda.md 1` avec `--marque spec`.
- **Tests** (`python tests/test_qdamd_refi.py`, 8 tests) et README.

### Vérifié
- **Projet d'exemple du format** (4 documents, 17 paragraphes, 27 codages, 8 codes, 3 codeurs dont `@consensus`) :
  - `.qdpx` **valide contre `Project.xsd` 1.0** (`xmllint`) ;
  - **retour à l'octet près** avec `structure.json` (fichier unique et dossier) ; même `.qdpx` depuis le fichier unique et depuis le dossier (hors dates) ;
  - sans `structure.json` : mêmes codages (codes, codeurs, citations, occurrences), locuteurs, rôles, caractéristiques, identifiants `ID_…`, variables, mémos, journal et consensus ; seuls changent les identifiants de codes, les codes de documents et la fiche (`source::`, `contexte::`) ;
  - validateur officiel `validate.py` : 0 erreur, découper puis réunir identiques, dans les deux cas.
- **Corpus Iramuteq synthétique** (600 réponses, 1 763 lignes de codage, 2 codeurs, émojis composés et drapeaux, textes commençant par `-`, `1.`, `#`, `****`, `>`) : `.qdpx` valide (600 sources, 2 621 codages REFI) ; **les 2 612 applications de codes reviennent identiques**, avec et sans `structure.json`, aucune citation orpheline ; conversion en 0,15 s.
- **`.qdpx` étrangers construits d'après la norme**, variantes NVivo (BOM, `\r\n` = 2) et ATLAS.ti (`\r\n` = 1, sélections sans nom) : codages identiques dans les deux variantes ; sélection à cheval sur deux paragraphes et un nom de locuteur correctement coupée ; PDF, texte intégré, variables booléennes et entières, cas, notes de code et de passage, codes homonymes (`#radio`, `#radio-2`), utilisateur inconnu, codage de source entière ; projet produit valide.

### Limites connues
- **Aucun `.qdpx` n'a été ouvert dans MAXQDA, ATLAS.ti ou NVivo**, ni aucun `.qdpx` réel de ces logiciels converti : conformité vérifiée par le schéma et par des fichiers construits d'après la norme.
- Sans `structure.json`, les identifiants sont refaits : la fusion avec le projet d'origine (adoq QDA, QDA-md) ne les reconnaît plus, et `# Décisions de consensus` garde les anciens.
- Une citation qui couvre tout le paragraphe revient en `(paragraphe entier)` (REFI ne distingue pas les deux).
- Positions en caractères Unicode, comme le veut la norme ; un logiciel qui compterait en UTF-16 décalerait les sélections après un émoji.
- Le texte des sources `.docx` sans représentation en texte brut n'est pas lu.
