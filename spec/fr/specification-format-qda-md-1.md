---
titre: Spécification du format qda.md (version 1)
auteur: Grégoire Lits
affiliation: UCLouvain, Institut Langage et Communication, Media Innovation and Intelligibility Lab (MiiL)
version-format: 1
statut: brouillon 0.2
date: 2026-11-26
doi: à attribuer
concerne: adoq QDA (version étudiante) et QDA-md (version recherche)
---

# Spécification du format qda.md (version 1)

## Référence

**Auteur** : Grégoire Lits, UCLouvain, Institut Langage et Communication, Media Innovation and Intelligibility Lab de l'UCLouvain (MiiL).

**Statut** : spécification de la version 1 du format qda.md, brouillon 0.2, 26 novembre 2026. Tant que la spécification est à l'état de brouillon, elle peut encore changer ; chaque changement est noté dans l'historique (§ 15).

**Identifiant pérenne** : DOI à attribuer.

**Citation suggérée** : Lits, G. (2026). *Spécification du format qda.md* (version 1, brouillon 0.2). UCLouvain, Media Innovation and Intelligibility Lab.

**Citer une version précise.** Un fichier qda.md déclare la version majeure du format qu'il suit (`format: qda.md 1`). Pour une publication ou un dépôt de données, citez le numéro de brouillon ou de version de la spécification utilisée, et le DOI de cette version. Le DOI commun à toutes les versions désigne la spécification en général.

**Document associé** : Lits, G. (2026). *qda.md : un format ouvert, lisible et pérenne pour les données qualitatives codées* (document de travail, version 1). UCLouvain, Media Innovation and Intelligibility Lab. Ce document de travail présente les raisons du format ; la présente spécification en donne les règles.

**Déclaration d'utilisation de l'IA** : les caractéristiques techniques et méthodologiques du format qda.md ont été définies par Grégoire Lits. La présente spécification a été rédigée par le modèle Opus 5.5 de la société Anthropic, sous sa direction, entre le 25 et le 26 novembre 2026, puis relue par l'auteur, qui en assume la responsabilité.

---

Ce document décrit le format de fichier commun à **adoq QDA** et à **QDA-md**. Un projet écrit selon ce format s'ouvre dans les deux logiciels, se lit et se modifie à la main dans Obsidian ou dans n'importe quel éditeur de texte, et peut passer sans perte d'un fichier unique à un dossier, et inversement.

Un exemple complet accompagne ce document : `exemple-projet.qda.md` (fichier unique) et `exemple-projet-dossier.zip` (le même projet en dossier).

**Nom.** Le format s'appelle **qda.md**, comme l'extension recommandée de ses fichiers (`.qda.md`). Il ne faut pas le confondre avec **QDA-md**, le logiciel de recherche qui l'utilise.

Dans ce texte, **doit** signale une règle obligatoire, **devrait** une recommandation et **peut** une possibilité.

---

## 1. Principes

1. **Un format, deux emballages.** Le même contenu s'écrit soit dans un seul fichier, soit dans un dossier (un fichier pour le projet et un fichier par document). Le fichier unique est exactement le fichier du projet suivi des documents, sans traduction.
2. **Un rôle par élément Markdown.**
   - Les **titres** donnent la structure : sections du projet (`#`), documents (`##`), paragraphes (`###`).
   - Les **champs** `clé:: valeur` portent les métadonnées.
   - Les **encadrés** `> [!type]-` contiennent tout ce qui n'est pas le texte : codage, mémo, fiche, locuteurs. Repliés, ils laissent voir le texte seul.
   - Les **tags** `#identifiant` désignent des codes, et rien d'autre.
3. **Le texte n'est jamais modifié par le codage.** Un codage désigne un passage par une citation exacte.
4. **Des identifiants stables.** Projet, documents, paragraphes et codes ont un identifiant qui ne dépend ni du titre, ni du libellé, ni de la position.
5. **Lecture tolérante, écriture stricte.** Un logiciel accepte les petites variations d'un fichier retouché à la main, mais écrit toujours la forme décrite ici.
6. **Ce qui n'est pas compris est conservé.** Un logiciel réécrit à l'identique toute ligne, tout champ, tout encadré et toute section qu'il ne connaît pas.

---

## 2. Les deux emballages

### 2.1 Fichier unique

```
mon-projet.qda.md
```

L'extension `.qda.md` est recommandée. Elle reste une extension `.md` pour Obsidian et permet au logiciel de reconnaître le fichier.

Contenu, dans cet ordre :

1. l'en-tête YAML du projet (§ 4.1) ;
2. les sections du projet (§ 6) ;
3. la section `# Documents`, **toujours en dernier** ;
4. les blocs de document (§ 7), l'un après l'autre.

### 2.2 Dossier

```
mon-projet/
  arbre.md
  donnees/
    E01.md
    E02.md
    FG1.md
```

- `arbre.md` contient l'en-tête YAML du projet et les sections du projet, **sans** la section `# Documents`.
- Chaque fichier de `donnees/` contient un en-tête YAML de document (§ 4.2), puis **un seul** bloc de document.
- Le nom de chaque fichier est le code du document suivi de `.md` (§ 5.2).
- Les autres fichiers et dossiers (§ 11) ne font pas partie du format.

### 2.3 Passer de l'un à l'autre

**Découper** un fichier unique en dossier :

1. Tout ce qui précède la ligne `# Documents` devient `arbre.md`. Les lignes vides de fin sont réduites à un seul retour à la ligne.
2. Chaque bloc de document devient `donnees/<code>.md`, précédé de l'en-tête de document :
   ```
   ---
   format: qda.md 1
   projet: <id du projet>
   ---

   ```

**Réunir** un dossier en fichier unique :

1. On reprend le contenu d'`arbre.md`.
2. On ajoute une ligne vide, puis `# Documents`, puis une ligne vide.
3. On ajoute chaque fichier de `donnees/`, sans son en-tête YAML, en séparant les blocs par une ligne vide.
4. Les documents sont rangés dans l'**ordre alphabétique de leur code**, sans tenir compte de la casse.

**Garantie** : pour un fichier unique écrit sous forme canonique (documents dans l'ordre de leur code, une seule ligne vide entre les blocs), découper puis réunir redonne le fichier **à l'octet près**. C'est vérifié sur le projet d'exemple.

Le découpage doit être refusé si deux documents ont le même code, sans tenir compte de la casse (Windows et macOS ne distinguent pas `e01.md` de `E01.md`).

---

## 3. Règles générales

### 3.1 Encodage et fins de ligne

- **Encodage** : UTF-8. Un BOM est accepté à la lecture et conservé à la réécriture. Un nouveau fichier est écrit sans BOM.
- **Fins de ligne** : LF (`\n`) pour un nouveau fichier. CRLF est accepté à la lecture, et un fichier existant garde ses fins de ligne.
- **Fin de fichier** : un seul retour à la ligne final à l'écriture. L'absence ou l'excès de lignes vides finales est accepté à la lecture.

### 3.2 Lignes vides

- Les éléments (titre, groupe de champs, texte, encadré) sont séparés par **une** ligne vide à l'écriture. Plusieurs lignes vides sont acceptées à la lecture.
- Un encadré se termine à la première ligne qui ne commence pas par `>`. La ligne vide qui suit un encadré est donc nécessaire, y compris pour Obsidian.

### 3.3 Tolérance à la lecture

Un logiciel conforme accepte :
- les espaces en fin de ligne ;
- les tabulations à la place des espaces d'indentation dans l'arbre ;
- un encadré marqué `+` (déplié) ou sans marque au lieu de `-` ;
- des codes utilisés dans les données mais absents de l'arbre ;
- des lignes de codage illisibles, qui sont signalées et conservées telles quelles.

### 3.4 Conservation de l'inconnu

À la réécriture, un logiciel conforme :
- recopie à l'identique, et à leur place, les clés YAML, champs, encadrés, sections et lignes qu'il ne connaît pas ;
- ne reformate une ligne connue que si son contenu change ;
- ne touche à aucune ligne d'un paragraphe ou d'un document qu'il n'a pas modifié.

Un logiciel qui ne gère pas une fonction (par exemple adoq QDA et les champs `origine::` du mode abductif) doit quand même les conserver.

---

## 4. En-têtes YAML

Les en-têtes sont des propriétés YAML, affichées comme « Propriétés » par Obsidian. Seul un sous-ensemble de YAML est utilisé : une ligne `clé: valeur` par propriété, sans liste ni imbrication. Une valeur qui contient `:` suivi d'une espace, `#` en début de valeur ou des guillemets est écrite entre guillemets doubles.

### 4.1 En-tête du projet

En tête du fichier unique ou d'`arbre.md`.

| Clé | Obligatoire | Valeur |
|---|---|---|
| `format` | oui | `qda.md 1` (nom du format et numéro de version majeure) |
| `id` | oui | identifiant du projet (§ 5.1) |
| `titre` | non | texte libre |
| `methode` | non | `thematique` (par défaut) ou `abductive` |
| `verrou` | non | `non` (par défaut), `oui`, ou `sha256:<empreinte>` quand un code de déverrouillage a été choisi |

D'autres clés peuvent être ajoutées. Elles sont conservées par les logiciels qui ne les connaissent pas.

### 4.2 En-tête d'un fichier de document (mode dossier)

```
---
format: qda.md 1
projet: exemple-info-2026
---
```

`projet` permet de détecter un fichier venu d'un autre projet, lors d'une fusion ou d'un copier-coller de fichiers. L'en-tête n'existe pas dans le fichier unique : il est retiré à la réunion et recréé au découpage.

---

## 5. Identifiants

### 5.1 Projet

- Forme : lettres minuscules, chiffres, `-` et `_`, de 1 à 64 caractères (`exemple-info-2026`).
- Créé une fois, jamais modifié. Il sert à reconnaître deux copies d'un même projet lors d'une fusion.

### 5.2 Document

- Forme : `[A-Za-z0-9][A-Za-z0-9_.-]{0,63}`, ne se terminant pas par `.` (`E01`, `FG1`, `tiktok-0457`).
- **Unique dans le projet, sans tenir compte de la casse.**
- Interdits, parce qu'ils sont réservés par Windows ou par le format : `arbre`, `CON`, `PRN`, `AUX`, `NUL`, `COM1` à `COM9`, `LPT1` à `LPT9`.
- Il sert de nom de fichier en mode dossier et de préfixe aux identifiants de paragraphe.
- **Stable.** Le changer impose de renommer le fichier et de réécrire les identifiants de ses paragraphes et les décisions de consensus qui le citent. Un logiciel peut le faire, mais comme une opération délibérée, précédée d'une copie de sécurité et notée dans le journal.
- Le **titre** du document (§ 7.1) est libre et peut changer à tout moment.

### 5.3 Paragraphe

- Forme : `[A-Za-z0-9][A-Za-z0-9_.-]{0,127}`.
- **Unique dans tout le projet, sans tenir compte de la casse.** Ainsi, un lien Obsidian vers un paragraphe n'est jamais ambigu dans le fichier unique.
- Forme créée par les logiciels : `<code du document>-<numéro sur 3 chiffres ou plus>` (`E01-004`). Le numéro est complété par des zéros pour que l'ordre alphabétique suive l'ordre du texte.
- Un identifiant importé (par exemple `ID_1373` d'un corpus Iramuteq) est **gardé tel quel** s'il est unique dans le projet. Sinon, il est préfixé par le code du document (`Q1-ID_1373`).
- **L'identifiant n'est pas une position.** L'ordre des paragraphes est celui du fichier. Un paragraphe ajouté ou découpé après coup reçoit le prochain numéro libre (`E01-087`) ou un suffixe (`E01-012a`). Les paragraphes suivants ne sont jamais renumérotés.
- La clé interne d'un paragraphe reste le couple (document, identifiant). Le préfixe est une sécurité supplémentaire et un repère de lecture.

### 5.4 Code

- Forme écrite par les logiciels : lettres minuscules sans accent, chiffres, `-` et `_`, commençant par une lettre ou un chiffre, et contenant **au moins une lettre** (Obsidian ne reconnaît pas un tag purement numérique) : `defiance-medias`.
- Forme acceptée à la lecture : toute suite de lettres (accentuées comprises), chiffres, `-` et `_`.
- Le caractère `/` est interdit : Obsidian en ferait une hiérarchie de tags, alors que la hiérarchie est donnée par l'arbre.
- **Unique dans l'arbre et stable.** Le libellé du code peut changer librement ; l'identifiant ne change que lors d'une fusion.

### 5.5 Codeur

- Forme : `[a-z0-9][a-z0-9_.-]*`, écrit après `@` (`@gl`, `@zoe`).
- `@consensus` est réservé aux décisions de codage de consensus.
- `@ia-<modèle>` est recommandé pour un codage produit par une IA.

### 5.6 Locuteur

- Nom libre, sans `::`, ni `;`, ni retour à la ligne. Les logiciels remplacent ces caractères par une virgule.
- Unique dans un document. Le même nom peut désigner des personnes différentes dans deux documents.

---

## 6. Sections du projet

Elles se trouvent dans le fichier unique (avant `# Documents`) ou dans `arbre.md`. Chacune commence par un titre de niveau 1, écrit exactement comme ci-dessous. Elles sont écrites dans cet ordre ; un logiciel accepte un autre ordre à la lecture.

| Section | Obligatoire |
|---|---|
| `# Arbre de codes` | oui (peut être vide) |
| `# Mémos des codes` | non |
| `# Décisions de consensus` | non |
| `# Journal de l'arbre de codes` | non |
| `# Documents` | fichier unique seulement, toujours en dernier |

Une section inconnue (par exemple `# Équations`, `# Équipe`) est conservée à sa place. Le texte libre situé entre l'en-tête YAML et la première section est conservé.

### 6.1 Arbre de codes

```markdown
# Arbre de codes

- Défiance envers les médias #defiance-medias
  > Passage où la personne exprime un doute général sur…
  - Dépendance au pouvoir politique #dependance-politique
    > Les médias sont décrits comme soumis aux partis…
- Fatigue informationnelle #fatigue-info
  origine:: inductif
  > Lassitude, évitement ou saturation face à l'actualité.
```

**Ligne de code** : `- <libellé> #<identifiant>`.
- L'identifiant est le **dernier** mot de la ligne commençant par `#`. Le libellé est tout ce qui précède, sans les espaces de bord ; il peut contenir `#` suivi d'une espace ou d'un chiffre seul (« Thème #2 »), mais ce n'est pas recommandé.
- **Hiérarchie** : 2 espaces d'indentation par niveau à l'écriture. À la lecture, une tabulation vaut un niveau, et l'indentation est comparée à celle de la ligne de code précédente.

**Sous une ligne de code**, avec l'indentation de ses sous-codes, dans cet ordre :
1. les **champs** `clé:: valeur`, un par ligne ;
2. la **définition** : une ou plusieurs lignes `> texte`.

Ensuite viennent les sous-codes.

La définition est courte : elle dit quand appliquer le code. Les réflexions longues vont dans `# Mémos des codes` (§ 6.2).

**Champs reconnus** (mode abductif, QDA-md) : `origine::` (`deductif` ou `inductif`), `lentille::`, `theorie::`, `anomalie::`. Tout autre champ est conservé.

Un code utilisé dans les données mais absent de l'arbre reste valide. Les logiciels l'affichent comme « hors arbre » et proposent de l'ajouter.

Une ligne de texte libre au milieu de l'arbre est conservée. Un logiciel peut la reporter en fin de section.

### 6.2 Mémos des codes

```markdown
# Mémos des codes

## Défiance envers les médias #defiance-medias

Code large au départ. Après E02, nous distinguons…

Question ouverte : faut-il un code pour…
```

- Une entrée par code : `## <libellé> #<identifiant>`, puis un texte libre sur un ou plusieurs paragraphes.
- C'est l'identifiant qui relie l'entrée au code. Le libellé n'est qu'un repère : il est mis à jour au renommage du code.
- Une ligne du mémo qui commence par `#` est protégée par `\` pour ne pas être lue comme un titre.
- L'entrée se termine au titre `##` ou `#` suivant.
- Lors d'une fusion de codes, le mémo du code absorbé est ajouté à la fin de celui du code cible.

### 6.3 Décisions de consensus

```markdown
# Décisions de consensus

- écarté :: E01 :: E01-004 :: #fatigue-info
```

- Une ligne par point (paragraphe × code) écarté lors du codage de consensus : `- écarté :: <document> :: <paragraphe> :: #<code>`.
- Les points retenus sont les codages signés `@consensus` dans les données ; ils n'ont pas de ligne ici.
- Les codages de départ des codeurs ne sont jamais modifiés.

### 6.4 Journal de l'arbre de codes

```markdown
# Journal de l'arbre de codes

- 2026-11-20 16:30 · @gl · fusion · « Médias classiques » (#medias-classiques) fusionné dans « Presse et médias traditionnels » (#medias-traditionnels) · 3 codage(s) · motif : doublon
```

- Une ligne par opération, du plus ancien au plus récent, en ajout seulement.
- Forme : `- <AAAA-MM-JJ HH:MM> · @<codeur> · <opération> · <description>`, suivie de segments facultatifs `· <n> codage(s)` et `· motif : <texte>`. Le séparateur est ` · ` (point médian entouré d'espaces).
- **Opérations** : `création`, `renommage`, `définition`, `déplacement`, `fusion`, `scission`, `suppression`, `verrouillage`, `déverrouillage`, `import`, `fusion de copie`, `gel du cadre`, `méthode`.
- D'autres segments ` · clé : valeur` peuvent suivre (par exemple `avancement : 120/412`, `cadre : 34 codes`). Ils sont conservés.
- Le motif peut être ajouté ou corrigé après coup, à la main ou dans le logiciel.
- Le journal décrit le **cadre de codage**. Les codages eux-mêmes ne sont pas journalisés ici (voir § 11).

---

## 7. Bloc de document

### 7.1 Structure

```markdown
## Entretien avec Marie
document:: E01

> [!meta]- Fiche de l'entretien
> date:: 2026-11-12
> intervieweur:: Léa

> [!locuteurs]- Locuteurs
> - Léa :: intervieweur
> - Marie :: répondant :: âge: 24 ; genre: F

> [!memo]- Mémo du document
> Entretien réalisé dans un café…

### E01-001
…
```

Dans cet ordre :

1. **Titre** : `## <titre>`, texte libre.
2. **Champs du document** : la ligne `document:: <code>` (obligatoire, immédiatement sous le titre), puis d'éventuels autres champs `clé:: valeur`. Pas de ligne vide entre le titre et les champs.
3. **Encadrés du document**, séparés par des lignes vides, dans cet ordre à l'écriture : `meta`, `locuteurs`, `memo`, puis les encadrés inconnus.
4. **Paragraphes** (§ 8).

Le bloc se termine au titre `##` ou `#` suivant, ou à la fin du fichier.

### 7.2 Fiche : `> [!meta]-`

- Titre libre après le type (« Fiche de l'entretien », « Fiche du document »).
- Une ligne `> clé:: valeur` par champ.
- **Champs prévus** : `date` (AAAA-MM-JJ), `pseudo`, `intervieweur`, `lieu`, `durée`, `source`, `question`, `contexte`. Les autres sont libres.
- Elle ne doit contenir aucune donnée identifiante (nom réel, adresse) : les logiciels le rappellent à la saisie.

### 7.3 Locuteurs : `> [!locuteurs]-`

```
> - <nom> :: <rôle>[ :: <caractéristique>: <valeur> ; <caractéristique>: <valeur> …]
```

- **Rôles** : `intervieweur`, `répondant`, `participant`, `autre`.
- **Caractéristiques** : paires `nom: valeur` séparées par ` ; `. Dans un nom de caractéristique, les logiciels remplacent `;` et `:` par une virgule ; dans une valeur, ils remplacent `;`.
- Les rôles servent aux fonctions qui distinguent questions et réponses : masquer les questions, exclure les questions du kappa, avancement.
- Un document sans locuteurs (questionnaire, corpus Iramuteq) n'a pas d'encadré `locuteurs`.

### 7.4 Mémo du document : `> [!memo]-`

Texte libre, une ligne `> ` par ligne ; une ligne `>` seule sépare deux paragraphes du mémo.

---

## 8. Bloc de paragraphe

### 8.1 Structure

```markdown
### E01-004
locuteur:: Marie

Franchement, j'ai l'impression qu'ils sont à la solde des politiques. Et puis…

> [!codage]-
> - #defiance-medias #dependance-politique @gl : « à la solde des politiques »

> [!memo]-
> Désaccord sur #fatigue-info : …
```

Dans cet ordre :

1. **Titre** : `### <identifiant>`. **Rien d'autre** sur la ligne : renommer un locuteur ne casse ainsi ni les liens Obsidian (`[[E01#E01-004]]` ou `[[mon-projet.qda#E01-004]]`) ni la fusion de copies.
2. **Champs** : lignes `clé:: valeur` immédiatement sous le titre, sans ligne vide entre elles. Facultatifs.
3. **Une ligne vide.**
4. **Texte** : **une seule ligne** (§ 8.3).
5. **Une ligne vide.**
6. **Encadré de codage** `> [!codage]-`, facultatif (§ 9).
7. **Mémo du paragraphe** `> [!memo]-`, facultatif.
8. Encadrés inconnus éventuels, conservés.

Le bloc se termine au titre `###`, `##` ou `#` suivant, ou à la fin du fichier.

### 8.2 Champs du paragraphe

| Champ | Valeur |
|---|---|
| `locuteur::` | nom d'un locuteur de l'encadré `locuteurs` du document. Un nom absent de l'encadré y est ajouté avec le rôle `autre` |
| `variables::` | variables Iramuteq séparées par des espaces : `*age_jeune *genre_f` |

D'autres champs peuvent être ajoutés et sont conservés.

**Variables et locuteurs** : les caractéristiques d'un locuteur sont écrites une seule fois, dans l'encadré `locuteurs`. Elles ne sont pas recopiées dans `variables::`. À l'export Iramuteq ou CSV, un logiciel combine les variables du paragraphe et les caractéristiques de son locuteur.

### 8.3 Texte

- **Une seule ligne par paragraphe.** Obsidian la présente avec un retour à la ligne automatique. Cette règle garantit qu'une citation ne chevauche jamais deux lignes et que le texte se repère sans ambiguïté.
- Pas d'espace en début ni en fin de ligne. Les espaces multiples, tabulations et retours à la ligne internes sont remplacés par une espace **à l'import**. Ensuite, le texte n'est plus jamais modifié.
- Un paragraphe ne peut pas être vide.
- **Protection** : si la ligne pourrait être lue comme autre chose que du texte, elle est précédée d'une barre oblique inverse `\`. C'est le cas quand elle commence par :
  - l'un des caractères `#` `>` `-` `+` `*` `=` `|` `` ` `` `~` `<` `[` `!` `^` `%` `\` ;
  - un nombre suivi de `.` ou de `)` (`1.`, `12)`) ;
  - `****` (ligne d'en-tête Iramuteq).

  À la lecture, **un** `\` initial est toujours retiré, et un seul. Un logiciel peut protéger plus de lignes que nécessaire sans rien casser.

  À l'affichage, Obsidian masque le `\` devant un signe de ponctuation (`\-` s'affiche `-`). Il reste visible devant un chiffre (`\1. La radio…`). Ce petit défaut de lecture est accepté pour garder une seule règle de protection, simple et sûre.
- Les citations sont comparées au texte **après** retrait du `\`.

### 8.4 Ce que voit le lecteur dans Obsidian

Obsidian met en forme certains caractères à l'intérieur du texte : `*mot*` en italique, `==mot==` surligné, `[[mot]]` en lien. Cela ne change que l'affichage : le fichier, les citations et les exports restent exacts. Seule exception notable : du texte placé entre deux `%%` est masqué en mode lecture (commentaire Obsidian). Il reste présent dans le fichier et dans le logiciel.

---

## 9. Codage

### 9.1 Encadré

```
> [!codage]-
> - <ligne de codage>
> - <ligne de codage>
```

- Une seule ligne de titre, sans texte après `-` (les compteurs du type « Codage (3) » sont proscrits : ils changeraient à chaque opération).
- Une ligne par couple (codeur, passage). L'ordre des lignes n'a pas de sens ; les logiciels ajoutent les nouvelles lignes à la fin.

### 9.2 Ligne de codage

```
> - #code1 #code2 @codeur : « citation exacte »
> - #code @codeur : « citation » [2]
> - #code @codeur : (paragraphe entier)
```

Expression régulière de référence :

```
^> - (#\S+(?: #\S+)*) @([a-z0-9][a-z0-9_.-]*) : (?:« (.+) »(?: \[([1-9]\d*)\])?|\((paragraphe entier|réponse entière)\))\s*$
```

- **Codes** : un ou plusieurs tags, séparés par une espace. Plusieurs codes sur une ligne signifient que le même codeur a appliqué ces codes au même passage.
- **Codeur** : obligatoire.
- **Séparateur** : ` : ` (espace, deux-points, espace).
- **Citation** : entre `« ` et ` »`. Elle est délimitée par le **premier** `« ` et le **dernier** ` »` de la ligne : elle peut donc contenir elle-même des guillemets (`« Je regarde si un « vrai » média en parle aussi »`). Elle ne commence ni ne finit par une espace.
- **Occurrence** : `[n]` après la citation désigne sa n-ième occurrence dans le texte. Sans `[n]`, c'est la première. Les occurrences sont comptées en reprenant la recherche un caractère après le début de l'occurrence précédente.
- **Paragraphe entier** : `(paragraphe entier)`. `(réponse entière)`, l'ancienne forme de QDA-md, est acceptée à la lecture et réécrite en `(paragraphe entier)` seulement si la ligne est modifiée.
- La comparaison est **exacte** : casse, accents, ponctuation et espaces compris.

### 9.3 Cas particuliers

- **Chevauchements** : libres. Plusieurs lignes peuvent désigner des passages qui se recouvrent.
- **Citation orpheline** : si la citation (ou son occurrence `[n]`) est introuvable, la ligne est conservée et signalée ⚠. Elle n'est jamais supprimée automatiquement.
- **Ligne illisible** : conservée telle quelle et signalée.
- **Doublon** : deux lignes identiques du même codeur valent une seule. Un logiciel ne crée jamais de doublon.

---

## 10. Résumé de la grammaire

```
fichier-unique   = en-tête-projet sections-projet "# Documents" bloc-document*
arbre.md         = en-tête-projet sections-projet
fichier-document = en-tête-document bloc-document

sections-projet  = "# Arbre de codes" ligne-code*
                   ["# Mémos des codes" ("## " libellé " #" code texte-libre)*]
                   ["# Décisions de consensus" ligne-consensus*]
                   ["# Journal de l'arbre de codes" ligne-journal*]
                   section-inconnue*

bloc-document    = "## " titre
                   "document:: " code-document
                   champ*
                   encadré-meta? encadré-locuteurs? encadré-memo? encadré-inconnu*
                   bloc-paragraphe*

bloc-paragraphe  = "### " identifiant
                   champ*
                   ligne-vide
                   texte-sur-une-ligne
                   encadré-codage? encadré-memo? encadré-inconnu*
```

---

## 11. Ce qui ne fait pas partie du format

Ces fichiers sont produits ou utilisés par un logiciel. Ils ne sont ni découpés, ni réunis, ni fusionnés, et un projet reste complet sans eux.

| Élément | Logiciel | Rôle |
|---|---|---|
| `.qda/journal.jsonl` | QDA-md | journal d'événements, dont les codages (courbe chronologique de saturation) |
| `.qda/equations.json` | QDA-md | versions figées des équations |
| `.sauvegardes/` | QDA-md | copies de sécurité |
| `analyses/` | QDA-md | rapports (saturation, équations) |
| `cadres/`, `echantillons/` | QDA-md | cadres figés, échantillons de diversité |
| `equations.md`, `verification/`, `equipe.md` | QDA-md | mode abductif et travail d'équipe |
| `extraits_*.md`, `fusion_*.md` | les deux | exports et rapports |
| stockage du navigateur | adoq QDA | sauvegardes automatiques, reprise du travail non enregistré |

Les fichiers du mode abductif (`equations.md`, `verification/`, `equipe.md`) devraient devenir des sections du projet dans une version ultérieure du format, pour pouvoir voyager dans un fichier unique (voir § 14).

---

## 12. Garanties attendues d'un logiciel conforme

1. **Aller-retour** : ouvrir puis enregistrer un fichier sans rien modifier le laisse identique à l'octet près.
2. **Ajouter puis retirer** un codage redonne le fichier de départ.
3. **Coder un paragraphe** ne modifie aucune ligne hors de ce paragraphe (à l'exception du journal et de l'arbre si un code est créé).
4. **Découper puis réunir** un fichier unique canonique redonne le même fichier (§ 2.3).
5. **Écriture en tout ou rien** : un fichier est d'abord écrit dans un fichier temporaire, puis remplacé.
6. **Pas d'écrasement** : avant d'écrire, le logiciel vérifie que le fichier n'a pas changé depuis sa lecture (modification dans Obsidian, synchronisation OneDrive). S'il a changé, il le relit et refait l'opération, ou il refuse et prévient.
7. **Retrait par le contenu** : un codage est retiré en désignant sa ligne par son contenu (codes, codeur, citation, occurrence), jamais par un numéro de ligne seul.

---

## 13. Passage depuis les formats actuels

### 13.1 Depuis QDA-md 0.9.1

| Élément actuel | Format qda.md 1 |
|---|---|
| aucune marque de format | `format: qda.md 1` dans `arbre.md` et dans chaque fichier de document |
| en-tête `corpus:` d'un fichier de données | `## <titre>` + `document:: <code>` ; le code est tiré du nom du document |
| `methode:` dans l'en-tête d'`arbre.md` | inchangé ; ajouter `id:` |
| `## ID_1373` (paragraphe) | `### ID_1373` si unique dans le projet, sinon `### <code>-ID_1373` |
| `variables::` | inchangé |
| texte sur plusieurs lignes (à vérifier selon l'import) | lignes réunies en une seule, séparées par une espace |
| `(réponse entière)` | accepté tel quel ; `(paragraphe entier)` à la prochaine modification |
| **lignes `>` sous un code = mémo** | **déplacées dans `# Mémos des codes`** ; la définition reste vide. C'est le seul changement de sens : la conversion doit le traiter explicitement et le signaler |
| champs `origine::`, `lentille::`, `theorie::`, `anomalie::` | inchangés, placés avant la définition |
| `journal-codes.md` | section `# Journal de l'arbre de codes` d'`arbre.md` ; `journal-codes.md` peut rester un rapport produit, hors format |
| `contextes.md` | champ `contexte::` dans la fiche `[!meta]` de chaque document, ou mémo du document |
| mode « un fichier par paragraphe » | abandonné : réunion en un fichier par document |
| `equations.md`, `verification/`, `cadres/`, `echantillons/`, `equipe.md` | inchangés, hors format (§ 11) |

### 13.2 Depuis adoq QDA 0.3.1

| Élément actuel | Format qda.md 1 |
|---|---|
| `qda-md-etude: 2` | `format: qda.md 1` ; `id`, `titre` et `verrou` inchangés |
| `# Arbre de codes`, lignes `>` = définition | inchangé |
| `# Mémos des codes` | inchangé |
| `## <nom du document>` | inchangé, + `document:: <code>` (codes créés à la conversion : `D01`, `D02`… ou proposés à partir du titre) |
| `### §4 · Marie` | `### <code>-004` + `locuteur:: Marie` |
| `[!meta]`, `[!locuteurs]` | inchangés |
| mémo de document `[!memo]` | placé après les encadrés `meta` et `locuteurs` |
| `- écarté :: <document> :: <paragraphe> :: #code` | document et paragraphe remplacés par leurs nouveaux identifiants |
| `# Journal de l'arbre de codes` | inchangé |
| un paragraphe par ligne quand l'import ne trouve pas de ligne vide | inchangé (chaque ligne est déjà un paragraphe d'une seule ligne) |

**Compatibilité** : adoq QDA et QDA-md devraient lire leur ancien format **et** le format qda.md 1, et proposer la conversion à l'ouverture, après une copie de sécurité. Une ancienne version d'un des logiciels ne doit pas ouvrir un fichier qda.md 1 pour l'enregistrer : elle perdrait ce qu'elle ne connaît pas.

---

## 14. Questions ouvertes

1. **Ordre des documents en mode dossier.** L'ordre alphabétique des codes suffit-il, ou faut-il un ordre explicite dans `arbre.md` (par exemple une section `# Ordre des documents`) ?
2. **Mode abductif dans le fichier unique.** Faut-il des sections `# Équations`, `# Vérifications` et `# Équipe` pour qu'un projet abductif voyage en un seul fichier ?
3. **Espaces insécables.** Faut-il accepter `«` et `»` suivis ou précédés d'une espace insécable, ce que produisent les traitements de texte en français ?
4. **Journal des codages.** Faut-il, à terme, une forme lisible du journal des codages dans le format, ou le laisser dans `.qda/journal.jsonl` ?
5. **Locuteurs dans un questionnaire.** Un répondant de questionnaire est-il un locuteur (avec ses caractéristiques) ou seulement des `variables::` ? Le format permet les deux ; il faudrait choisir une recommandation.
6. **Mots réservés.** Une version majeure ultérieure devrait-elle proposer des mots réservés en anglais (ou indépendants de la langue), et comment un fichier les déclarerait-il ?

---

## 15. Historique

### Brouillon 0.2 — 2026-11-26
- Ajout d'une référence citable : auteur, affiliation, statut, identifiant pérenne, citation suggérée, document associé et déclaration d'utilisation de l'IA.
- Le format s'appelle désormais **qda.md**. La marque de format devient `format: qda.md 1` (au lieu de `qda-format: 1`), dans l'en-tête du projet et dans celui de chaque fichier de document.
- Ajout d'une traduction anglaise (*Specification of the qda.md format*), qui comporte en outre un glossaire des mots réservés.

### Brouillon 0.1 — 2026-11-25
- Première rédaction : deux emballages, identifiants, sections du projet, blocs de document et de paragraphe, codage, conservation de l'inconnu, passage depuis QDA-md 0.9.1 et adoq QDA 0.3.1.
- Projet d'exemple vérifié par script : 8 codes, 4 documents, 17 paragraphes, 27 codages, aucune citation orpheline ; découpage puis réunion identiques à l'octet près.
