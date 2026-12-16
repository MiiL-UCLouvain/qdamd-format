# exportlibreQDA — convertir un projet LibreQDA au format qda.md

Version 0.6 — Windows, macOS, Linux — licence EUPL-1.2

> **In English.** `exportlibreQDA` converts the SQLite export of a LibreQDA project (`.sqlite3`) into a project in the open **qda.md** format (version 1), used by adoq QDA and QDA-md: documents, code tree, coded segments, speakers of transcripts, Iramuteq corpus identifiers and code history. It needs Python 3.8+ only (standard library). Windows: drop the `.sqlite3` on `exportlibreQDA.bat`. macOS: double-click `exportlibreQDA.command`. Linux: `./exportlibreQDA.sh project.sqlite3`. Nothing is sent over the network. The interface and this guide are in French.

`exportlibreQDA` transforme l'**export SQLite d'un projet LibreQDA** (`.sqlite3`) en projet au **format qda.md (version 1)**, le format commun à **adoq QDA** et à **QDA-md**.

Le projet est écrit sous les deux formes prévues par le format. Elles ont exactement le même contenu :

- un **fichier unique** `<nom>.qda.md`, à ouvrir dans adoq QDA ;
- un **dossier** `<nom>/`, avec l'arbre de codes (`arbre.md`) et un fichier par document (`donnees/<code>.md`), à ouvrir dans QDA-md.

Référence du format : Lits, G. (2026). *Spécification du format qda.md* (version 1). UCLouvain, Media Innovation and Intelligibility Lab. https://github.com/MiiL-UCLouvain/qdamd-format

---

## 1. Ce qu'il faut

- **Python 3.8 ou plus récent** sur l'ordinateur (voir § 2). Aucune autre installation n'est nécessaire.
- **L'export SQLite du projet**, fait depuis LibreQDA. Il contient tout le projet : documents, codes et leur hiérarchie, passages codés, historique des codes.
- **Pour un corpus Iramuteq** (une réponse par ligne `**** *ID_…`), le fichier `.txt` d'origine, conseillé : voir § 3.2.

L'export HTML d'un document n'est plus accepté depuis la version 0.5. L'export SQLite contient les mêmes informations, de façon plus sûre :
- les codes d'un passage y sont reliés par leur numéro, et non par une liste de noms séparés par des virgules ;
- les positions des passages y sont exactes.

**Attention :** le fichier `.sqlite3` contient aussi votre compte LibreQDA : identifiant, adresse e-mail, mot de passe chiffré, jeton de session. Le convertisseur ne lit jamais ces informations, et elles ne figurent pas dans le projet produit. Ne faites pas circuler le `.sqlite3` lui-même.

---

## 2. Installation et utilisation

Téléchargez le dossier `exportlibreQDA` (fichier `.zip` ou dépôt GitHub) et dézippez-le où vous voulez. Il contient :

| Fichier | Rôle |
|---|---|
| `exportlibreQDA.bat` | lanceur Windows |
| `exportlibreQDA.command` | lanceur macOS |
| `exportlibreQDA.sh` | lanceur Linux |
| `exportlibreQDA.py` | le programme (Python) |
| `README.md`, `CHANGELOG.md` | ce guide et le journal des versions |
| `tests/` | tests automatiques, sur des données inventées |

Quel que soit le système, le déroulement est le même :

1. Le lanceur reçoit le fichier `.sqlite3`, ou ouvre une fenêtre pour le choisir.
2. Pour un corpus Iramuteq, placez le `.txt` d'origine dans le même dossier que le `.sqlite3`, ou donnez-le en même temps.
3. Si les documents sont des retranscriptions, la fenêtre de commandes liste les locuteurs repérés et demande les numéros des intervieweur·euses, par exemple `1, 4`. Appuyez sur Entrée sans rien taper s'il n'y en a pas.
4. Elle affiche ensuite le bilan et l'emplacement des fichiers produits. Appuyez sur Entrée pour la fermer.

### Windows

- **Python** : installez-le depuis https://www.python.org/downloads/windows/ en cochant **« Add python.exe to PATH »**. Le lanceur cherche d'abord `py`, puis `python`.
- **Lancer** : faites glisser le `.sqlite3`, et le `.txt` s'il y en a un, sur **`exportlibreQDA.bat`**. Un double-clic sur le `.bat` ouvre une fenêtre de choix du fichier.
- Si Python manque, le lanceur l'indique et donne l'adresse de téléchargement.

### macOS

- **Python** : installez-le depuis https://www.python.org/downloads/macos/. Cette version comprend la fenêtre de choix du fichier, ce qui n'est pas toujours le cas d'un Python installé autrement (Homebrew).
- **Lancer** : double-cliquez sur **`exportlibreQDA.command`**. Un Terminal s'ouvre, puis une fenêtre demande le `.sqlite3`. Le glisser-déposer sur le lanceur ne fonctionne pas sous macOS.
- **Premier lancement** : macOS bloque les programmes téléchargés. Faites un clic droit (ou Ctrl-clic) sur `exportlibreQDA.command`, puis **Ouvrir**, et confirmez. Si macOS refuse encore, allez dans Réglages Système › Confidentialité et sécurité, puis « Ouvrir quand même ».
- Si le lanceur ne s'ouvre pas du tout (droits perdus en dézippant), ouvrez un Terminal dans le dossier et tapez `chmod +x exportlibreQDA.command`.

### Linux

- **Python** : il est presque toujours installé. Pour la fenêtre de choix du fichier, il faut le paquet `python3-tk` (Debian, Ubuntu : `sudo apt install python3-tk`) ou `python-tk` (Fedora, Arch).
- **Lancer**, dans un terminal ouvert dans le dossier :
  ```
  ./exportlibreQDA.sh chemin/vers/projet.sqlite3
  ```
  Sans argument, une fenêtre de choix s'ouvre. Si le lanceur refuse de démarrer : `chmod +x exportlibreQDA.sh`.

### Options (ligne de commande, facultatif)

```
python3 exportlibreQDA.py projet.sqlite3 [corpus.txt] [options]
./exportlibreQDA.sh projet.sqlite3 [corpus.txt] [options]
```

| Option | Effet |
|---|---|
| `--format fichier` | n'écrit que le fichier unique `.qda.md` |
| `--format dossier` | n'écrit que le dossier `arbre.md` + `donnees/` |
| `--codeur NOM` | signe les codages `@NOM` (par défaut `@exportlibreqda`) |
| `--intervieweurs "A;B"` | noms des intervieweur·euses, sans question posée |
| `--sans-historique` | ne pas reprendre l'historique des codes dans le journal |
| `--texte-libreqda` | corpus Iramuteq : garder le texte de LibreQDA même si le `.txt` est disponible |
| `--marque ancienne` | écrit l'ancienne marque d'en-tête `qda-format: 1`, pour adoq QDA 0.4 et QDA-md 0.10 |
| `--sortie fichier.qda.md` | nom du fichier unique à écrire |
| `--sans-pause` | ne poser aucune question et ne pas attendre Entrée à la fin |
| `--version` | affiche le numéro de version |

**Nom du codeur.** Le format n'admet dans un nom de codeur que des minuscules, des chiffres et les signes `.`, `_` et `-`. Une ligne signée `@exportlibreQDA` serait illisible pour adoq QDA et QDA-md. Le script écrit donc `@exportlibreqda`, et adapte de même tout nom donné avec `--codeur` (`Grégoire L.` → `@gregoire-l`).

---

## 3. Ce que fait la conversion

Le script reconnaît deux sortes de documents : les **retranscriptions** (entretiens, focus groups) et les **corpus Iramuteq** (questionnaires, réponses ouvertes).

### 3.1 Retranscriptions

**Code du document**, d'après le nombre de locuteurs repérés :
- `FG1`, `FG2`… pour un focus group (3 locuteurs ou plus) ;
- `E1`, `E2`… pour un entretien (1 ou 2 locuteurs) ;
- `D1`, `D2`… pour un document sans locuteur repéré.

Les numéros suivent l'ordre d'import dans LibreQDA.

**Paragraphes** : chaque paragraphe de LibreQDA devient un paragraphe du projet, identifié par le code du document et un numéro (`FG2-014`).

**Locuteurs.** Les retranscriptions mettent le nom du locuteur sur une ligne à part, puis son intervention, qui commence par un horodatage :

```
Zoé
[04:03] Je lis surtout le journal le samedi.
```

Une ligne est reconnue comme un nom si elle remplit trois conditions :
- elle est courte : 5 mots au plus, sans chiffre ni ponctuation finale ;
- le paragraphe suivant commence par `[mm:ss]`, ou la ligne est un titre (retranscription venue d'un PDF) ;
- elle commence par une lettre.

La ligne de nom disparaît du texte. Le nom passe dans le champ `locuteur::` des paragraphes suivants, jusqu'au nom suivant, et dans l'encadré `[!locuteurs]` du document :

```
### FG1-007
locuteur:: Léa

\[01:39] Pour commencer, pouvez-vous me dire comment vous vous informez ?
```

Les horodatages restent dans le texte. La ligne est protégée par `\` parce qu'elle commence par `[`, comme le demande le format ; Obsidian n'affiche pas ce `\`.

**Rôles :**
- `intervieweur` pour les personnes désignées dans la fenêtre ou avec `--intervieweurs` ;
- `autre` pour les locuteurs non identifiés par l'outil de retranscription (« Other speaker », « Speaker C ») ;
- `participant` pour les autres dans un focus group, `répondant` dans un entretien.

Les rôles se corrigent ensuite dans adoq QDA ou QDA-md, ou à la main dans l'encadré `[!locuteurs]`.

### 3.2 Corpus Iramuteq

Un document dont plusieurs lignes ne contiennent que des variables étoilées (`**** *ID_1373`, ou `*ID_1373 *age_jeune`) est lu comme un corpus Iramuteq :

- son **code** est tiré du nom du corpus (`corpus_confiance.txt` → `corpus_confiance`) ;
- chaque réponse devient un paragraphe identifié par son **identifiant Iramuteq** (`### ID_1373`). Les autres variables vont dans un champ `variables::`. Les lignes d'une même réponse sont réunies en un seul paragraphe ;
- **texte d'origine** : LibreQDA modifie le texte à l'import (`'` devient `’`, `"` devient `“ ”`, `...` devient `…`, `-` devient `–`, quelques `/` disparaissent). Si le `.txt` d'origine est disponible, le script reprend son texte exact et y replace chaque passage codé. C'est indispensable pour **fusionner** ce codage avec un autre codage fait sur le même `.txt` : la fusion n'accepte que des citations qu'elle retrouve à l'identique.

  Le `.txt` est cherché parmi les fichiers déposés, puis dans le dossier du `.sqlite3`, sous le nom du document dans LibreQDA (`corpus_confiance.txt`). Sans lui, le texte de LibreQDA est gardé, et le rapport le signale.

### 3.3 Dans tous les cas

**Passages codés :**
- un passage qui tient dans un paragraphe devient une ligne de codage `« citation »`, ou `(paragraphe entier)` s'il le couvre en entier ;
- **un passage qui s'étend sur plusieurs paragraphes** devient une ligne de codage par paragraphe, avec les mêmes codes, car le format demande qu'une citation tienne dans un paragraphe ;
- la partie d'un passage qui tombe sur une ligne de nom de locuteur, ou d'identifiant Iramuteq, est retirée ;
- plusieurs passages identiques dans un même paragraphe sont réunis sur une seule ligne, avec tous leurs codes.

**Codes et journal de l'arbre :**
- Tous les codes sont repris, avec leur parent et leur description, triés par ordre alphabétique à chaque niveau. Chaque code reçoit un identifiant tiré de son libellé (`Presse locale` → `#presse-locale`).
- L'**historique** des codes enregistré par LibreQDA alimente la section `# Journal de l'arbre de codes`, avec la date et l'heure de chaque opération :
  - créations ;
  - renommages ;
  - déplacements ;
  - définitions modifiées ;
  - suppressions et fusions.

  Les heures sont converties du temps universel à l'heure de l'ordinateur. Un code supprimé depuis apparaît sans identifiant.
- Une dernière ligne `import` note la conversion.
- Les couleurs de LibreQDA ne sont pas reprises.

**Fiche du document** : `source::` (fichier d'origine) et `contexte::` (export LibreQDA). La description d'un document devient son mémo ; celle du projet passe dans l'en-tête (`description:`).

**Marque de format.** L'en-tête porte `format: qda.md 1`, la marque de la spécification (§ 4.1), lue par adoq QDA à partir de la version 0.5. Pour adoq QDA 0.4.x et QDA-md 0.10, qui ne connaissent que l'ancienne marque, utilisez `--marque ancienne` (`qda-format: 1`). Sinon, ces versions prendraient le projet pour un ancien format et proposeraient de le « convertir ».

---

## 4. Ce qui est produit

Tout est écrit **dans le dossier du `.sqlite3`**, jamais dans celui du script :

```
<nom>.qda.md                   ← fichier unique (adoq QDA)
<nom>/                         ← dossier (QDA-md)
├── arbre.md
└── donnees/
    ├── E1.md
    ├── FG1.md
    └── …
<nom>.rapport-conversion.md    ← rapport
```

Un fichier ou un dossier déjà présent n'est jamais écrasé : le nouveau prend le suffixe `(2)`, `(3)`… Windows masque souvent les extensions : `<nom>.qda.md` peut apparaître sous le nom `<nom>.qda`.

**Ouvrir le projet :**
- **adoq QDA** : « Ouvrir un projet », puis choisir le fichier `.qda.md`.
- **QDA-md** : ouvrir le dossier, ou passer par « Ouvrir un projet adoq QDA (.qda.md)… » du lanceur.
- **Fusionner avec un autre codage du même corpus** : « Fusionner un codage… », avec l'option « Même corpus ». Les paragraphes sont retrouvés par leur document et leur identifiant.

### Le rapport de conversion

À lire après chaque conversion. Il donne :
- la source du texte de chaque corpus Iramuteq (le `.txt` d'origine ou le texte de LibreQDA) et le nombre de réponses recalées ;
- le **bilan** : documents, paragraphes, passages, lignes de codage, codes, opérations reprises dans le journal ;
- le **contrôle par code** : pour chaque code, le nombre de passages convertis est comparé à celui de la base LibreQDA. S'ils sont tous égaux, le rapport le dit en une ligne ; sinon, il liste les codes en écart ;
- le code attribué à chaque document, avec ses nombres de paragraphes, de locuteurs et de lignes de codage ;
- le nombre de passages découpés sur plusieurs paragraphes, raccourcis d'un nom de locuteur, ou non repris ;
- les avertissements : réponses absentes du `.txt`, textes trop différents, identifiants remplacés.

---

## 5. En cas de problème

| Symptôme | Cause probable et solution |
|---|---|
| Windows : la fenêtre noire s'ouvre et se ferme aussitôt | Python n'est pas installé, ou pas trouvé. Installez-le depuis python.org en cochant « Add python.exe to PATH ». |
| « lit seulement l'export SQLite » | Vous avez déposé un export HTML ou un livre de codes CSV. Dans LibreQDA, exportez le projet entier en SQLite. |
| « n'est pas une base SQLite » | Le fichier déposé n'est pas l'export SQLite de LibreQDA, ou il est abîmé. Refaites l'export. |
| adoq ou QDA-md propose de « convertir » le projet produit | Votre version du logiciel ne connaît que l'ancienne marque d'en-tête. Mettez adoq QDA à jour (0.5 ou plus), ou refaites la conversion avec `--marque ancienne`. |
| macOS : « impossible d'ouvrir, développeur non identifié » | Clic droit sur `exportlibreQDA.command`, puis Ouvrir (voir § 2, macOS). |
| Linux : « la fenêtre de choix du fichier n'est pas disponible » | Installez `python3-tk`, ou donnez le fichier en argument : `./exportlibreQDA.sh projet.sqlite3`. |
| « Texte de LibreQDA gardé » (corpus Iramuteq) | Le `.txt` d'origine n'a pas été trouvé. Déposez-le avec le `.sqlite3` et relancez. |
| Un locuteur manque, ou une phrase courte a été prise pour un nom | La retranscription ne suit pas la forme « nom seul sur une ligne, puis `[mm:ss]` texte ». Corrigez le locuteur dans le logiciel (« 👥 Locuteurs ») ou dans le fichier. |
| Je ne trouve pas les fichiers produits | Ils sont dans le dossier du `.sqlite3`. Le chemin exact est affiché dans la fenêtre de commandes. |

---

## 6. Comment ça marche (pour les curieux)

Le script ouvre la base en lecture seule et lit six tables : `projects`, `documents`, `tags`, `highlights`, `highlight_tags` et `commands`.

Le texte de chaque document y est enregistré en HTML : un `<p>`, un titre ou un élément de liste par paragraphe. Les positions des passages sont des positions en **octets UTF-8** dans ce texte, une fois les balises retirées. Le script les convertit en positions de caractères, puis en positions dans chaque paragraphe. Pour un corpus Iramuteq, il aligne ensuite caractère par caractère le texte de LibreQDA sur celui du `.txt` d'origine, et y reporte chaque passage.

Le projet est écrit au format qda.md 1 sous forme canonique : texte d'une seule ligne par paragraphe, blancs réduits, protection des débuts de ligne, identifiants conformes. Le dossier est exactement le découpage du fichier unique : réunir le dossier redonne le fichier à l'octet près.

Le script n'utilise que la bibliothèque standard de Python. Il ne modifie jamais les fichiers d'origine et n'accède pas à Internet.

---

## 7. Tests

Le dossier `tests/` construit une petite base LibreQDA **inventée** (un focus group, un entretien, un corpus Iramuteq et son `.txt`, un historique de codes) et vérifie la conversion :

```
python3 tests/test_exportlibreqda.py
```

Il contrôle :
- les locuteurs, les rôles et les codes des documents ;
- les citations : positions en octets avec un émoji, passage sur trois paragraphes, passage limité à un nom ;
- le recalage sur le `.txt` d'origine ;
- le journal de l'arbre ;
- l'identité entre le fichier unique et le dossier ;
- les deux marques d'en-tête.

Aucune donnée réelle n'est jointe au dépôt.

## 8. Licence et citation

Licence EUPL-1.2. Auteur : Grégoire Lits, Media Innovation and Intelligibility Lab (MiiL), UCLouvain. Le format qda.md et sa spécification : https://github.com/MiiL-UCLouvain/qdamd-format
