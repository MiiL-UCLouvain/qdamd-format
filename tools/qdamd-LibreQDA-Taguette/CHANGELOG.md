# Journal des versions — exportlibreQDA (LibreQDA → format qda.md)

Petit convertisseur Python, distinct des apps. Il transforme l'export SQLite d'un projet LibreQDA en projet pour adoq QDA et QDA-md, au **format qda.md 1** commun aux deux logiciels. Jusqu'à la 0.4, il lisait aussi l'export HTML d'un document. Les versions 0.1 et 0.2 écrivaient les anciens formats : `qda-md-etude: 2` pour adoq et le format 0.9.1 pour QDA-md. Format du journal : chaque version liste ce qui a été **ajouté**, **modifié**, **retiré** ou **corrigé**.

---

## 0.6 — 2026-12-16 · dossier à télécharger (Windows, macOS, Linux), marque `format: qda.md 1`

Le convertisseur devient un dossier à dézipper, prêt pour GitHub (emplacement proposé : `tools/exportlibreqda/` du dépôt `qdamd-format`, à côté de `qdamd-refi`). Les conversions ne changent pas, à la marque d'en-tête près.

### Modifié
- **Marque d'en-tête** : les projets portent de nouveau `format: qda.md 1`, la marque de la spécification (§ 4.1), lue par adoq QDA 0.5. C'est aussi le cas dans l'en-tête de chaque fichier de document du dossier.
- Nouvelle option **`--marque ancienne`** : écrit `qda-format: 1`, pour adoq QDA 0.4.x et QDA-md 0.10.

### Ajouté
- **Lanceur macOS `exportlibreQDA.command`** : double-clic, un Terminal s'ouvre, puis la fenêtre de choix du fichier. Il vérifie Python (3.8 ou plus) et indique où le trouver s'il manque. Il ne change pas de dossier courant, pour que les chemins relatifs restent valables.
- **Lanceur Linux `exportlibreQDA.sh`** : `./exportlibreQDA.sh projet.sqlite3`, ou fenêtre de choix sans argument.
- **`.gitattributes`** : `.bat` en CRLF ; `.command`, `.sh`, `.py` et `.md` en LF.
- **Tests** (`tests/test_exportlibreqda.py`), sur une base LibreQDA entièrement inventée :
  - un focus group, un entretien et un corpus Iramuteq avec son `.txt` ;
  - un historique de codes (création, renommage, fusion, suppression) ;
  - une table de compte, dont rien ne doit être repris.
- **README** réécrit pour les trois systèmes :
  - installation de Python ;
  - blocage de macOS au premier lancement, `chmod +x` ;
  - paquet `python3-tk` pour la fenêtre de choix ;
  - résumé en anglais, section Tests, licence EUPL-1.2.
- Message clair quand la fenêtre de choix n'est pas disponible (tkinter absent ou pas d'écran) : il indique de donner le fichier en argument.
- Ce journal est joint au dossier (`CHANGELOG.md`).

### Corrigé
- **Corpus Iramuteq** : une ligne de variables commençant par `****` seul (`**** *ID_101 *age_jeune`) n'était pas reconnue. Les réponses perdaient leur identifiant (`corpus_test-001`…) et le `.txt` d'origine n'était pas utilisé. La forme collée `****ID` était déjà lue.
- **`exportlibreQDA.bat`** : il cherche `py -3`, puis `python`, et explique comment installer Python s'il manque ; un commentaire mentionnait encore l'entrée `.html`.
- Le `.txt` d'origine est fermé après lecture.

### Vérifié
- Les 5 tests passent. Le projet produit par les tests passe le vérificateur strict du format : 3 documents, 10 paragraphes, 8 codages, 0 citation introuvable ; découper redonne le dossier et réunir redonne le fichier unique, à l'octet près.
- Le rapport signale le seul écart attendu : un passage posé sur un nom de locuteur, non repris.
- Non-régression sur le corpus de test (568 paragraphes, 1 384 codages, 268 codes) : sortie identique à la 0.5, à la marque d'en-tête et à l'identifiant du projet près.
- Lanceur Linux essayé, avec chemin relatif ; syntaxe des deux lanceurs Unix contrôlée (`sh -n`) ; droits d'exécution gardés dans le zip.
- Le lanceur macOS n'a pas pu être essayé sur un Mac, ni le `.bat` sous Windows.

---

## 0.5 — 2026-11-29 · export SQLite seulement, corpus Iramuteq, marque `qda-format: 1`

### Retiré
- **L'entrée HTML** (export d'un document, livre de codes `.csv`). L'export SQLite contient les mêmes informations, de façon plus sûre : codes reliés par leur numéro, positions exactes, projet entier. Un `.html` ou un `.csv` déposé est refusé avec un message qui renvoie à l'export SQLite.

### Ajouté
- **Corpus Iramuteq dans l'export SQLite**, ce que seule l'entrée HTML savait faire :
  - un document dont au moins deux lignes ne contiennent que des variables étoilées (`**** *ID_1373`, `*ID_1373 *age_jeune`) est lu comme un corpus Iramuteq ;
  - chaque réponse devient un paragraphe identifié par son identifiant (`### ID_1373`), et les autres variables vont dans `variables::` ;
  - les lignes d'une même réponse sont réunies en un paragraphe ;
  - le code du document est tiré du nom du corpus (`corpus_confiance`), sans locuteurs.
- **Recalage sur le `.txt` d'origine** pour ces corpus. Le `.txt` est cherché parmi les fichiers déposés, puis dans le dossier de la base, sous le nom du document dans LibreQDA. `--texte-libreqda` garde le texte de LibreQDA.
- Message clair si le fichier déposé est introuvable ou n'est pas une base SQLite.

### Corrigé
- **Marque de format** : l'en-tête porte `qda-format: 1` (projet et fichiers de document), au lieu de `format: qda.md 1`.
  - adoq QDA 0.4.3 et QDA-md 0.10 ne reconnaissent que `qda-format: 1`. Un fichier produit par la 0.3 ou la 0.4 était donc pris pour un ancien projet, et adoq proposait de le « convertir » : codes `D01`… et nouveaux identifiants de paragraphe, avec perte de la correspondance pour les fusions.
  - Le brouillon 0.2 de la spécification annonce `format: qda.md 1`. Il faudra aligner la spécification et les deux logiciels, puis le convertisseur.

### Vérifié
- **Projet test de focus groups** : projet identique à celui de la 0.4, à la marque d'en-tête, à l'identifiant du projet et à la ligne `import` près.
  - Vérificateur qda.md 1 : aucune erreur, découper puis réunir identiques à l'octet près.
  - Pour chacun des 127 codes, le nombre de passages est égal à celui de la base.
- **Corpus Iramuteq** : faute d'export SQLite réel de `corpus_confiance`, une base au modèle LibreQDA a été reconstituée à partir de son export HTML (même texte, mêmes 1 384 passages, positions en octets UTF-8, 268 codes et leur hiérarchie).
  - Avec le `.txt` d'origine : 332 réponses recalées.
  - **Paragraphes, codages et arbre de codes identiques à ceux de l'entrée HTML de la 0.4.** Les 568 identifiants et les 568 textes sont donc toujours ceux du projet `@OA`.
  - Contrôle par code et vérificateur sans erreur, avec et sans le `.txt`.

### Limites connues
- La lecture des corpus Iramuteq suppose que LibreQDA enregistre chaque ligne `**** *ID_…` comme un paragraphe ou un élément de liste à part. C'est ce que montre son export HTML, mais cela n'a pas été vérifié sur un vrai export SQLite d'un tel corpus.
- Ni adoq QDA ni QDA-md n'ont été lancés sur les projets produits.

---

## 0.4 — 2026-11-29 · lecture de l'export SQLite de LibreQDA

### Ajouté
- **Entrée SQLite** : le fichier `.sqlite3` exporté par LibreQDA, qui contient le projet entier, se dépose seul sur le `.bat`.
  - Tables lues, en lecture seule : `projects`, `documents`, `tags`, `highlights`, `highlight_tags`, `commands`. La table des comptes (`users` : identifiant, e-mail, mot de passe chiffré, jeton de session) n'est jamais lue. Le README conseille de ne pas faire circuler le `.sqlite3`.
  - Les codes d'un passage sont reliés par leur numéro, et la hiérarchie par `parent_id`. Le livre de codes CSV devient inutile.
  - **Positions des passages** : LibreQDA les enregistre en **octets UTF-8** dans le texte du document (balises retirées, entités décodées). Elles sont converties en positions de caractères, puis en positions dans chaque paragraphe. Vérifié sur les 903 passages du projet test : tous tombent exactement sur leur extrait.
  - **Documents** :
    - un document qda.md par document LibreQDA, avec son titre ;
    - code `FG1`, `FG2`… pour 3 locuteurs ou plus, `E1`… pour 1 ou 2, `D1`… pour un document sans locuteur repéré, numérotés dans l'ordre d'import ;
    - fiche avec `source::` (fichier d'origine) et `contexte::` (export LibreQDA). La description d'un document devient son mémo ; celle du projet passe dans l'en-tête (`description:`).
  - **Paragraphes** : un bloc HTML (`<p>`, titres, éléments de liste…) par paragraphe. Ils sont identifiés `<document>-<numéro>` (`FG2-014`), sur 3 chiffres ou plus.
  - **Locuteurs** :
    - une ligne courte (5 mots au plus, sans chiffre ni ponctuation finale, commençant par une lettre) suivie d'un paragraphe qui commence par un horodatage `[mm:ss]`, ou placée en titre (retranscriptions venues d'un PDF), est un nom de locuteur ;
    - elle disparaît du texte, et le nom passe dans `locuteur::` jusqu'au nom suivant et dans l'encadré `[!locuteurs]` ;
    - les horodatages restent dans le texte, protégés par `\` comme le veut le § 8.3.
  - **Rôles** :
    - `intervieweur` pour les personnes désignées dans la fenêtre : le script liste les locuteurs repérés et demande les numéros ; `--intervieweurs "A;B"` évite la question ;
    - `autre` pour les locuteurs non identifiés par l'outil de retranscription (« Other speaker », « Speaker C ») ;
    - `participant` (focus group) ou `répondant` (entretien) pour les autres.

    Les noms des intervieweur·euses ne sont pas inscrits dans le convertisseur.
  - **Passages sur plusieurs paragraphes** : une ligne de codage par paragraphe, avec les mêmes codes, puisque le format demande qu'une citation tienne dans un paragraphe. La partie qui tombe sur une ligne de nom de locuteur est retirée. Plusieurs passages identiques d'un paragraphe sont réunis sur une ligne.
  - **Journal de l'arbre de codes repris de l'historique LibreQDA** (table `commands`) :
    - opérations reprises : création, renommage, déplacement, définition, suppression, fusion ;
    - heures converties du temps universel à l'heure de l'ordinateur ;
    - les codes supprimés depuis sont cités sans identifiant ;
    - LibreQDA garde dans l'historique des numéros de codes parents qui ne correspondent plus à ceux de la base. Les codes sont donc rattachés par leur nom, et le parent n'est écrit que quand il est connu.

    `--sans-historique` désactive la reprise.
  - **Rapport** : code attribué à chaque document (avec ses nombres de paragraphes, de locuteurs et de lignes de codage), passages découpés sur plusieurs paragraphes, raccourcis d'un nom de locuteur, ou non repris.
- Double-clic : la fenêtre de choix accepte un `.sqlite3` ou un `.html`.

### Modifié
- Le code est réorganisé autour d'un modèle commun (codes, documents, paragraphes, journal) et d'une seule fonction d'écriture du format qda.md 1, partagée par les deux entrées.
- **L'entrée HTML est inchangée** : sur `corpus_confiance`, le fichier unique et le dossier produits sont identiques à ceux de la 0.3, à l'identifiant du projet et à l'heure de la ligne `import` près.
- Rapport : le contrôle par code compare au livre de codes (HTML) ou à la base (SQLite).
- README réécrit : comparaison des deux exports, conversion SQLite détaillée (documents, locuteurs, passages, journal), précaution sur le compte contenu dans le `.sqlite3`, nom du codeur.

### Remarque sur le codeur
- `@exportlibreQDA` a été demandé, mais le format n'admet que des minuscules (§ 5.5). Une ligne signée ainsi serait illisible pour adoq QDA et QDA-md. Le codeur reste donc `@exportlibreqda`.

### Vérifié
- **Projet test de focus groups (export SQLite)** :
  - 6 documents : 5 focus groups (`FG1` à `FG5`) et un entretien (`E1`) ;
  - 2 269 paragraphes, 127 codes, 903 passages, 1 290 lignes de codage ;
  - 277 passages découpés sur plusieurs paragraphes, 72 raccourcis d'une ligne de nom, aucun perdu ;
  - 190 opérations sur les codes reprises dans le journal.
  - Vérificateur qda.md 1 : aucune citation orpheline, aucun code hors de l'arbre, aucune erreur ; découper puis réunir identiques à l'octet près.
  - Pour chacun des 127 codes, le nombre de passages convertis est égal à celui de la base.
  - Chaque citation provient de son passage LibreQDA, et l'ensemble des citations d'un passage le couvre entièrement, une fois retirés les noms de locuteurs (903 passages sur 903).
  - Les locuteurs repérés ont été relus document par document : aucun faux nom ; seule la ligne de titre (nom du fichier audio) reste sans locuteur.
  - Les documents `FG5` et `E1` n'ont aucun codage : ils ne sont pas encore codés dans LibreQDA.
- **`corpus_confiance` (export HTML)** : même résultat qu'en 0.3.

### Limites connues
- Le repérage des locuteurs suppose la forme « nom seul sur une ligne, puis `[mm:ss]` texte » des retranscriptions de ce projet. Une autre forme (« Nom : texte » sur une ligne) n'est pas reconnue : les noms restent alors dans le texte.
- Le type d'un document (`FG`, `E`, `D`) est déduit du nombre de locuteurs nommés.
- Ni adoq QDA ni QDA-md n'ont été lancés sur les projets produits ; la conformité a été vérifiée par relecture selon la spécification.

---

## 0.3 — 2026-11-29 · format qda.md 1

### Modifié
- **Le convertisseur écrit le format qda.md 1** (*Spécification du format qda.md*, version 1, brouillon 0.2), au lieu des deux anciens formats. Le même projet est produit sous les deux formes de la spécification (§ 2) :
  - **fichier unique** `<nom>.qda.md`, pour adoq QDA (QDA-md l'ouvre aussi) ;
  - **dossier** `<nom>/arbre.md` + `<nom>/donnees/<code du document>.md`, pour QDA-md.

  Le dossier est exactement le découpage du fichier unique.
- **En-tête du projet** : `format: qda.md 1`, `id` (tiré du nom du corpus, suivi de 6 caractères aléatoires, par exemple `corpus_confiance-ffe038`), `titre`, `methode: thematique`, `verrou: non`. En mode dossier, chaque fichier de document porte l'en-tête `format: qda.md 1` / `projet: <id>`.
- **Document** : `## corpus_confiance`, puis `document:: corpus_confiance`, puis une fiche `[!meta]` avec `source::` (le `.txt` d'origine) et `contexte::` (l'export LibreQDA).
  - Le code du document est tiré du nom du corpus et rendu conforme au § 5.2 : caractères permis, 64 au plus, noms réservés exclus (sinon `D01`).
  - `--document CODE` le choisit.
- **Paragraphes** :
  - `### ID_1373`, l'identifiant Iramuteq gardé tel quel (§ 5.3), sans le titre `### *ID_…` ni la section `## ID_…` des anciens formats. Un identifiant absent, non conforme ou en double prend la forme `<document>-<identifiant>` ou `<document>-<numéro>`, et le rapport le signale.
  - Les autres variables Iramuteq du `.txt` vont dans un champ `variables::`. L'identifiant n'y est pas recopié.
- **Texte** sur une ligne, protégé par `\` selon le § 8.3. Le premier caractère déclenche la protection s'il fait partie de la liste `#`, `>`, `-`, `+`, `*`, `=`, `|`, `` ` ``, `~`, `<`, `[`, `!`, `^`, `%`, `\` ; c'est aussi le cas d'un nombre suivi de `.` ou de `)`.
- **Codage** : `(paragraphe entier)` au lieu de `(réponse entière)`. Chaque ligne suit l'expression régulière du § 9.2.
- **Codeur** : forme du § 5.5 (minuscules, chiffres, `.`, `_` et `-`). Le codeur par défaut devient `@exportlibreqda` (au lieu de `@exportlibreQDA`). Un nom donné avec `--codeur` est adapté (`Grégoire L.` → `@gregoire-l`), et le script le signale.
- **Journal de l'arbre de codes** : une ligne `import` qui note la conversion, le nombre de codes et de codages.
- **Option `--format`** : `fichier`, `dossier` ou les deux (par défaut). Elle remplace `adoq` / `qda-md`.
- Écriture « tout ou rien » (fichier temporaire, puis remplacement), en UTF-8 sans BOM, fins de ligne LF, un seul retour à la ligne final.
- README réécrit pour le nouveau format.

### Vérifié sur `corpus_confiance`
- Contrôle strict avec un vérificateur écrit d'après la spécification :
  - en-têtes ;
  - identifiants de codes, de document et de paragraphes, avec leur unicité sans tenir compte de la casse ;
  - structure des paragraphes, protection du texte ;
  - expression régulière des lignes de codage, citations sans espace de bord ;
  - découpage et réunion.

  Le vérificateur a d'abord été validé sur le projet d'exemple de la spécification : 4 documents, 17 paragraphes, 27 codages, 8 codes, découpage et réunion identiques à l'octet près.
- Résultat de la conversion :
  - 1 document, 568 paragraphes, 1 384 codages, 268 codes ;
  - aucune citation orpheline, aucun code hors de l'arbre, aucune erreur ;
  - **découper le fichier unique redonne le dossier, et réunir le dossier redonne le fichier, à l'octet près** ;
  - pour chacun des 268 codes, le nombre de passages est égal à celui du livre de codes LibreQDA ;
  - les 568 identifiants et les 568 textes sont identiques à ceux du projet `@OA` : la fusion « Même corpus » est possible, à condition que le document ait le même code dans les deux projets.

### Limites connues
- Ni adoq QDA 0.4.3 ni QDA-md 0.10 n'ont été lancés sur le projet produit. La conformité a été vérifiée par relecture selon la spécification.
- Une réponse dont le texte commence par `-` reste précédée de `\` dans Obsidian en mode source. C'est le comportement prévu par le format (§ 8.3).

---

## 0.2 — 2026-11-25 · projet QDA-md, texte du corpus d'origine

### Ajouté
- **Projet QDA-md** (version de recherche), écrit à côté de l'export dans un dossier `<nom> QDA-md/` :
  - `arbre.md`, avec l'en-tête `type: arbre-de-codes` ;
  - `donnees/<corpus>.md`, avec l'en-tête `corpus:` / `source:`, une section `## ID_…` par réponse, une ligne `variables::`, le texte, puis l'encadré `> [!codage]-`. Un passage qui couvre toute la réponse s'écrit `(réponse entière)`.
  - Le format suit le projet QDA-md existant de l'utilisateur sur ce corpus (codeur `@OA`).
- **Option `--format adoq | qda-md`**. Par défaut, les deux projets sont produits.
- **Texte du corpus Iramuteq d'origine (`.txt`)** :
  - LibreQDA réécrit le texte dans son export : `'` devient `’`, `"` devient `“ ”`, `...` devient `…`, `-` devient `–`, et quelques `/` disparaissent. Sur `corpus_confiance`, 332 réponses sur 568 sont touchées. Avec ce texte réécrit, une fusion avec un codage fait sur le `.txt` (par exemple `@OA`) échouerait : ses citations ne se retrouveraient pas.
  - Le script reprend donc le texte du `.txt` et y recale chaque passage codé, par alignement caractère par caractère. La ponctuation de fin de passage réécrite (`…` pour `.....`) est gardée entière.
  - Le `.txt` se dépose avec les autres fichiers. Sinon, il est cherché dans le dossier de l'export : d'abord le fichier qui porte le nom indiqué dans l'export (`corpus_confiance.txt`), sinon le seul `.txt` au format Iramuteq du dossier.
  - La ligne `variables::` reprend toutes les variables étoilées du `.txt`.
  - `--texte-export` garde le texte de l'export.
  - Le rapport signale une réponse absente du `.txt` (texte de l'export gardé) ou un texte très différent (ressemblance < 0,9).
- **README** expliquant le fonctionnement du script.

### Modifié
- Le rapport indique la source du texte et les deux projets produits.

### Vérifié sur `corpus_confiance`
- Projet QDA-md et projet adoq relus : 568 réponses, 1 384 lignes de codage, aucune citation orpheline, aucun code hors de l'arbre, aucune ligne illisible. Pour chacun des 268 codes, le nombre de passages est égal à celui du livre de codes LibreQDA.
- Textes identiques, pour les 568 réponses, à ceux du projet QDA-md `@OA` : la fusion des deux codages est possible.
- Chaque citation recalée est identique à celle tirée de l'export, aux remplacements typographiques près.
- Le test a utilisé un `.txt` reconstitué à partir des textes du projet `@OA`, qui viennent eux-mêmes du `.txt` d'origine.

### Limites connues
- QDA-md n'a pas été lancé sur le projet produit : le format a été vérifié par relecture, sur le modèle de l'exemple fourni.

---

## 0.1 — 2026-11-25 · première version

### Ajouté
- **Script `exportlibreQDA.py`** (Python 3.8+, bibliothèque standard seulement) et lanceur `exportlibreQDA.bat` pour Windows.
  - Glisser-déposer l'export `.html` **et** le livre de codes `.csv` de LibreQDA sur le script ou sur le `.bat`.
  - Avec le `.html` seul, le livre de codes est cherché dans le même dossier (fichier `.csv` dont la première colonne est `tag`).
  - Double-clic sans fichier : une fenêtre demande les deux fichiers.
  - Ligne de commande : `python exportlibreQDA.py export.html codebook.csv [--codeur NOM] [--sortie projet.qda.md] [--sans-pause]`.
- **Sortie** à côté de l'export : `<nom>.qda.md` (jamais écrasé : `(2)`, `(3)`…) et `<nom>.rapport-conversion.md`.
- **Contenu du projet** :
  - un document nommé d'après l'export (`corpus_confiance`), un paragraphe par réponse, étiqueté comme dans l'import Iramuteq d'adoq (`### *ID_1373`), sans locuteurs ;
  - l'arbre de codes repris du livre de codes, avec la hiérarchie LibreQDA (colonne `parent`), trié par ordre alphabétique, avec les descriptions comme définitions ;
  - les codages signés `@exportlibreQDA` par défaut (`--codeur` pour changer). Plusieurs codes sur un même passage sont écrits sur une seule ligne ; un passage qui couvre toute la réponse devient `(paragraphe entier)` ; `[n]` est ajouté quand la citation apparaît plusieurs fois.
- **Découpage des listes de codes** : LibreQDA sépare les codes d'un passage par des virgules, alors que beaucoup de noms de codes en contiennent. Le livre de codes sert à découper ces listes sans ambiguïté. Un morceau inconnu devient un code à la racine, signalé dans le rapport.
- **Rapport de conversion** : bilan, contrôle du nombre de passages par code par rapport au livre de codes LibreQDA, codes absents du livre, listes à double lecture, passages surlignés sans code, réponses vides ou sans code.
- Le texte suit les règles de lecture d'adoq : blancs réduits, début de ligne protégé par `\` (par exemple `\- mauvais focus…`).

### Particularité de l'export LibreQDA prise en compte
- Quand un passage termine une réponse, sa liste de codes est placée **après** la fin du paragraphe, dans le bloc de l'identifiant suivant. Elle est rattachée au dernier passage lu.

### Vérifié sur `corpus_confiance`
- 568 réponses, 1 384 passages codés, 268 codes : pour **chacun des 268 codes**, le nombre de passages convertis est égal à celui du livre de codes LibreQDA.
- Relecture du fichier produit avec les règles d'adoq (`parseProject`, `parseCodingLine`, `locate`) : aucune citation orpheline, aucun code hors de l'arbre, aucune ligne illisible ; textes identiques à ceux de l'export pour les 568 réponses.

### Limites connues
- Le texte est celui de l'export LibreQDA (apostrophes typographiques ’), qui peut différer légèrement du `.txt` d'origine. *(Corrigé en 0.2 quand le `.txt` est fourni.)*
- Les couleurs des codes LibreQDA ne sont pas reprises : adoq attribue les siennes.
- Les variables Iramuteq autres que l'identifiant ne figurent pas dans l'export HTML et ne peuvent donc pas être reprises. *(En 0.2, elles sont reprises du `.txt` d'origine quand il est fourni.)*
- Le fichier n'a pas été ouvert dans adoq QDA lui-même, mais relu avec une réécriture Python de ses règles de lecture.
