---
name: Specification of the qda.md format (version 1)
author: Grégoire Lits
affiliation: UCLouvain, Institut Langage et Communication, Media Innovation and Intelligibility Lab (MiiL)
format-version: 1
status: draft 0.2
date: 2026-11-26
doi: to be assigned
applies-to: adoq QDA (student version) and QDA-md (research version)
translation-of: Spécification du format qda.md (version 1), brouillon 0.2
---

# Specification of the qda.md format (version 1)

## Reference

**Author**: Grégoire Lits, UCLouvain, Institut Langage et Communication, Media Innovation and Intelligibility Lab, UCLouvain (MiiL).

**Status**: specification of version 1 of the qda.md format, draft 0.2, 26 November 2026. As long as the specification is a draft, it may still change; every change is recorded in the history (§ 15). This is an English translation of the French original, *Spécification du format qda.md (version 1)*, draft 0.2. In case of discrepancy, the French text prevails.

**Persistent identifier**: DOI to be assigned.

**Suggested citation**: Lits, G. (2026). *Specification of the qda.md format* (version 1, draft 0.2). UCLouvain, Media Innovation and Intelligibility Lab.

**Citing a specific version.** A qda.md file declares the major version of the format it follows (`format: qda.md 1`). In a publication or a data deposit, cite the draft or version number of the specification you used, and the DOI of that version. The DOI shared by all versions refers to the specification in general.

**Related document**: Lits, G. (2026). *qda.md: An open, readable and durable format for coded qualitative data* (Working paper, version 1). UCLouvain, Media Innovation and Intelligibility Lab. The working paper sets out the reasons for the format; this specification sets out its rules.

**Statement on the use of AI**: the technical and methodological features of the qda.md format were defined by Grégoire Lits. This specification was written by Anthropic's Opus 5.5 model under his direction between 25 and 26 November 2026, and then reviewed by the author, who takes responsibility for it. The English translation was produced by Opus 5.5.

---

This document describes the file format shared by **adoq QDA** and **QDA-md**. A project written in this format opens in both programs, can be read and edited by hand in Obsidian or any text editor, and can move without loss from a single file to a folder and back.

A complete example accompanies this document: `exemple-projet.qda.md` (single file) and `exemple-projet-dossier.zip` (the same project as a folder).

**Name.** The format is called **qda.md**, like the recommended extension of its files (`.qda.md`). It should not be confused with **QDA-md**, the research software that uses it.

In this text, **must** marks a mandatory rule, **should** a recommendation and **may** an option.

**Reserved words.** In version 1, the format's reserved words are in French: section titles, callout types, field names, roles and keywords. They must be written exactly as shown, including accents. The table below translates them for reference only; the English forms are not valid in a file.

| Reserved word | Meaning |
|---|---|
| `# Arbre de codes` | code tree |
| `# Mémos des codes` | code memos |
| `# Décisions de consensus` | consensus decisions |
| `# Journal de l'arbre de codes` | code tree log |
| `# Documents` | documents |
| `[!codage]` | coding (callout) |
| `[!locuteurs]` | speakers (callout) |
| `[!meta]` | record (callout: interview or document record) |
| `[!memo]` | memo (callout) |
| `document::`, `locuteur::`, `variables::` | document, speaker, variables (fields) |
| `titre`, `methode`, `verrou`, `projet` | title, method, lock, project (YAML keys) |
| `thematique`, `abductive` | thematic, abductive (methods) |
| `intervieweur`, `répondant`, `participant`, `autre` | interviewer, respondent, participant, other (roles) |
| `(paragraphe entier)` | whole paragraph |
| `écarté` | discarded (consensus decision) |
| `arbre.md`, `donnees/` | tree file, data folder |

---

## 1. Principles

1. **One format, two packagings.** The same content is written either in a single file or in a folder (one file for the project and one file per document). The single file is exactly the project file followed by the documents, with no translation.
2. **One role per Markdown element.**
   - **Headings** give the structure: project sections (`#`), documents (`##`), paragraphs (`###`).
   - **Fields** `key:: value` carry metadata.
   - **Callouts** `> [!type]-` hold everything that is not the text: coding, memo, record, speakers. When collapsed, they leave only the text visible.
   - **Tags** `#identifier` denote codes and nothing else.
3. **Coding never modifies the text.** A coding points to a passage through an exact quotation.
4. **Stable identifiers.** Projects, documents, paragraphs and codes have an identifier that depends neither on the title, nor on the label, nor on the position.
5. **Tolerant reading, strict writing.** Software accepts minor variations in a hand-edited file, but always writes the form described here.
6. **What is not understood is preserved.** Software rewrites unchanged any line, field, callout or section it does not know.

---

## 2. The two packagings

### 2.1 Single file

```
mon-projet.qda.md
```

The `.qda.md` extension is recommended. It remains a `.md` extension for Obsidian and lets software recognise the file.

Contents, in this order:

1. the project YAML header (§ 4.1);
2. the project sections (§ 6);
3. the `# Documents` section, **always last**;
4. the document blocks (§ 7), one after the other.

### 2.2 Folder

```
mon-projet/
  arbre.md
  donnees/
    E01.md
    E02.md
    FG1.md
```

- `arbre.md` contains the project YAML header and the project sections, **without** the `# Documents` section.
- Each file in `donnees/` contains a document YAML header (§ 4.2), followed by **a single** document block.
- Each file is named after the document code followed by `.md` (§ 5.2).
- Other files and folders (§ 11) are not part of the format.

### 2.3 Moving from one to the other

**Splitting** a single file into a folder:

1. Everything before the `# Documents` line becomes `arbre.md`. Trailing blank lines are reduced to a single line break.
2. Each document block becomes `donnees/<code>.md`, preceded by the document header:
   ```
   ---
   format: qda.md 1
   projet: <project id>
   ---

   ```

**Joining** a folder into a single file:

1. Take the contents of `arbre.md`.
2. Add a blank line, then `# Documents`, then a blank line.
3. Add each file from `donnees/`, without its YAML header, separating blocks with a blank line.
4. Documents are ordered **alphabetically by code**, ignoring case.

**Guarantee**: for a single file written in canonical form (documents in code order, a single blank line between blocks), splitting then joining yields the file **byte for byte**. This has been checked on the example project.

Splitting must be refused if two documents have the same code, ignoring case (Windows and macOS do not distinguish `e01.md` from `E01.md`).

---

## 3. General rules

### 3.1 Encoding and line endings

- **Encoding**: UTF-8. A BOM is accepted on reading and preserved on rewriting. A new file is written without a BOM.
- **Line endings**: LF (`\n`) for a new file. CRLF is accepted on reading, and an existing file keeps its line endings.
- **End of file**: a single final line break on writing. Missing or extra trailing blank lines are accepted on reading.

### 3.2 Blank lines

- Elements (heading, group of fields, text, callout) are separated by **one** blank line on writing. Several blank lines are accepted on reading.
- A callout ends at the first line that does not start with `>`. The blank line after a callout is therefore required, including for Obsidian.

### 3.3 Tolerant reading

A conforming program accepts:
- trailing spaces;
- tabs instead of indentation spaces in the tree;
- a callout marked `+` (expanded) or unmarked instead of `-`;
- codes used in the data but missing from the tree;
- unreadable coding lines, which are flagged and kept as they are.

### 3.4 Preserving the unknown

On rewriting, a conforming program:
- copies unchanged, and in place, the YAML keys, fields, callouts, sections and lines it does not know;
- reformats a known line only if its content changes;
- touches no line of a paragraph or document it has not modified.

A program that does not support a feature (for example adoq QDA and the `origine::` fields of the abductive mode) must still preserve them.

---

## 4. YAML headers

Headers are YAML properties, displayed as "Properties" by Obsidian. Only a subset of YAML is used: one `key: value` line per property, with no lists or nesting. A value that contains `:` followed by a space, starts with `#`, or contains quotation marks is written between double quotes.

### 4.1 Project header

At the top of the single file or of `arbre.md`.

| Key | Required | Value |
|---|---|---|
| `format` | yes | `qda.md 1` (format name and major version number) |
| `id` | yes | project identifier (§ 5.1) |
| `titre` | no | free text (title) |
| `methode` | no | `thematique` (default) or `abductive` |
| `verrou` | no | `non` (default), `oui`, or `sha256:<hash>` when an unlock code has been chosen |

Other keys may be added. They are preserved by programs that do not know them.

### 4.2 Document file header (folder mode)

```
---
format: qda.md 1
projet: exemple-info-2026
---
```

`projet` makes it possible to detect a file coming from another project, during a merge or when files are copied by hand. The header does not exist in the single file: it is removed on joining and recreated on splitting.

---

## 5. Identifiers

### 5.1 Project

- Form: lowercase letters, digits, `-` and `_`, from 1 to 64 characters (`exemple-info-2026`).
- Created once, never changed. It is used to recognise two copies of the same project during a merge.

### 5.2 Document

- Form: `[A-Za-z0-9][A-Za-z0-9_.-]{0,63}`, not ending with `.` (`E01`, `FG1`, `tiktok-0457`).
- **Unique within the project, ignoring case.**
- Forbidden, because they are reserved by Windows or by the format: `arbre`, `CON`, `PRN`, `AUX`, `NUL`, `COM1` to `COM9`, `LPT1` to `LPT9`.
- It serves as the file name in folder mode and as the prefix of paragraph identifiers.
- **Stable.** Changing it requires renaming the file and rewriting the identifiers of its paragraphs and the consensus decisions that refer to it. Software may do so, but as a deliberate operation, preceded by a backup and recorded in the log.
- The document **title** (§ 7.1) is free and may change at any time.

### 5.3 Paragraph

- Form: `[A-Za-z0-9][A-Za-z0-9_.-]{0,127}`.
- **Unique across the whole project, ignoring case.** An Obsidian link to a paragraph is therefore never ambiguous in the single file.
- Form created by software: `<document code>-<number of 3 or more digits>` (`E01-004`). The number is zero-padded so that alphabetical order follows text order.
- An imported identifier (for example `ID_1373` from an Iramuteq corpus) is **kept as it is** if it is unique within the project. Otherwise it is prefixed with the document code (`Q1-ID_1373`).
- **The identifier is not a position.** Paragraph order is the order in the file. A paragraph added or split later receives the next free number (`E01-087`) or a suffix (`E01-012a`). Following paragraphs are never renumbered.
- The internal key of a paragraph remains the pair (document, identifier). The prefix is an extra safeguard and a reading aid.

### 5.4 Code

- Form written by software: unaccented lowercase letters, digits, `-` and `_`, starting with a letter or a digit, and containing **at least one letter** (Obsidian does not recognise a purely numeric tag): `defiance-medias`.
- Form accepted on reading: any sequence of letters (including accented letters), digits, `-` and `_`.
- The `/` character is forbidden: Obsidian would turn it into a tag hierarchy, whereas the hierarchy is given by the tree.
- **Unique within the tree and stable.** The code label may change freely; the identifier changes only in a merge.

### 5.5 Coder

- Form: `[a-z0-9][a-z0-9_.-]*`, written after `@` (`@gl`, `@zoe`).
- `@consensus` is reserved for consensus coding decisions.
- `@ia-<model>` is recommended for coding produced by an AI.

### 5.6 Speaker

- Free name, without `::`, `;` or line breaks. Software replaces these characters with a comma.
- Unique within a document. The same name may refer to different people in two documents.

---

## 6. Project sections

They are found in the single file (before `# Documents`) or in `arbre.md`. Each starts with a level-1 heading, written exactly as below. They are written in this order; software accepts another order on reading.

| Section | Required |
|---|---|
| `# Arbre de codes` (code tree) | yes (may be empty) |
| `# Mémos des codes` (code memos) | no |
| `# Décisions de consensus` (consensus decisions) | no |
| `# Journal de l'arbre de codes` (code tree log) | no |
| `# Documents` | single file only, always last |

An unknown section (for example `# Équations`, `# Équipe`) is preserved in place. Free text between the YAML header and the first section is preserved.

### 6.1 Code tree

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

**Code line**: `- <label> #<identifier>`.
- The identifier is the **last** word of the line starting with `#`. The label is everything before it, without surrounding spaces; it may contain `#` followed by a space or by a lone digit ("Theme #2"), but this is not recommended.
- **Hierarchy**: 2 spaces of indentation per level on writing. On reading, a tab counts as one level, and indentation is compared with that of the previous code line.

**Under a code line**, at the indentation of its sub-codes, in this order:
1. the **fields** `key:: value`, one per line;
2. the **definition**: one or more `> text` lines.

Sub-codes come next.

The definition is short: it says when to apply the code. Longer reflections go in `# Mémos des codes` (§ 6.2).

**Recognised fields** (abductive mode, QDA-md): `origine::` (origin: `deductif` or `inductif`), `lentille::` (lens), `theorie::` (theory), `anomalie::` (anomaly). Any other field is preserved.

A code used in the data but missing from the tree remains valid. Software displays it as "outside the tree" and offers to add it.

A line of free text in the middle of the tree is preserved. Software may move it to the end of the section.

### 6.2 Code memos

```markdown
# Mémos des codes

## Défiance envers les médias #defiance-medias

Code large au départ. Après E02, nous distinguons…

Question ouverte : faut-il un code pour…
```

- One entry per code: `## <label> #<identifier>`, followed by free text over one or more paragraphs.
- The identifier links the entry to the code. The label is only a reading aid: it is updated when the code is renamed.
- A memo line starting with `#` is escaped with `\` so that it is not read as a heading.
- The entry ends at the next `##` or `#` heading.
- When codes are merged, the memo of the absorbed code is appended to that of the target code.

### 6.3 Consensus decisions

```markdown
# Décisions de consensus

- écarté :: E01 :: E01-004 :: #fatigue-info
```

- One line per item (paragraph × code) discarded during consensus coding: `- écarté :: <document> :: <paragraph> :: #<code>`.
- Retained items are the codings signed `@consensus` in the data; they have no line here.
- The coders' original codings are never modified.

### 6.4 Code tree log

```markdown
# Journal de l'arbre de codes

- 2026-11-20 16:30 · @gl · fusion · « Médias classiques » (#medias-classiques) fusionné dans « Presse et médias traditionnels » (#medias-traditionnels) · 3 codage(s) · motif : doublon
```

- One line per operation, from oldest to newest, append-only.
- Form: `- <YYYY-MM-DD HH:MM> · @<coder> · <operation> · <description>`, followed by optional segments `· <n> codage(s)` (number of codings) and `· motif : <text>` (rationale). The separator is ` · ` (middle dot surrounded by spaces).
- **Operations**: `création` (creation), `renommage` (renaming), `définition` (definition), `déplacement` (move), `fusion` (merge), `scission` (split), `suppression` (deletion), `verrouillage` (locking), `déverrouillage` (unlocking), `import`, `fusion de copie` (merge of a copy), `gel du cadre` (frame freeze), `méthode` (method).
- Other ` · key : value` segments may follow (for example `avancement : 120/412`, `cadre : 34 codes`). They are preserved.
- The rationale may be added or corrected afterwards, by hand or in the software.
- The log describes the **coding frame**. Codings themselves are not logged here (see § 11).

---

## 7. Document block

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

In this order:

1. **Heading**: `## <title>`, free text.
2. **Document fields**: the line `document:: <code>` (required, immediately below the heading), then any other `key:: value` fields. No blank line between the heading and the fields.
3. **Document callouts**, separated by blank lines, written in this order: `meta`, `locuteurs`, `memo`, then unknown callouts.
4. **Paragraphs** (§ 8).

The block ends at the next `##` or `#` heading, or at the end of the file.

### 7.2 Record: `> [!meta]-`

- Free title after the type ("Fiche de l'entretien", "Fiche du document").
- One `> key:: value` line per field.
- **Predefined fields**: `date` (YYYY-MM-DD), `pseudo` (pseudonym), `intervieweur` (interviewer), `lieu` (place), `durée` (duration), `source`, `question`, `contexte` (context). Others are free.
- It must not contain any identifying data (real name, address): software reminds users of this when they enter it.

### 7.3 Speakers: `> [!locuteurs]-`

```
> - <name> :: <role>[ :: <characteristic>: <value> ; <characteristic>: <value> …]
```

- **Roles**: `intervieweur` (interviewer), `répondant` (respondent), `participant`, `autre` (other).
- **Characteristics**: `name: value` pairs separated by ` ; `. In a characteristic name, software replaces `;` and `:` with a comma; in a value, it replaces `;`.
- Roles are used by features that distinguish questions from answers: hiding questions, excluding questions from kappa, progress tracking.
- A document without speakers (questionnaire, Iramuteq corpus) has no `locuteurs` callout.

### 7.4 Document memo: `> [!memo]-`

Free text, one `> ` line per line; a lone `>` line separates two paragraphs of the memo.

---

## 8. Paragraph block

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

In this order:

1. **Heading**: `### <identifier>`. **Nothing else** on the line: renaming a speaker thus breaks neither Obsidian links (`[[E01#E01-004]]` or `[[mon-projet.qda#E01-004]]`) nor the merging of copies.
2. **Fields**: `key:: value` lines immediately below the heading, with no blank line between them. Optional.
3. **A blank line.**
4. **Text**: **a single line** (§ 8.3).
5. **A blank line.**
6. **Coding callout** `> [!codage]-`, optional (§ 9).
7. **Paragraph memo** `> [!memo]-`, optional.
8. Any unknown callouts, preserved.

The block ends at the next `###`, `##` or `#` heading, or at the end of the file.

### 8.2 Paragraph fields

| Field | Value |
|---|---|
| `locuteur::` (speaker) | name of a speaker in the document's `locuteurs` callout. A name missing from the callout is added to it with the role `autre` |
| `variables::` | Iramuteq variables separated by spaces: `*age_jeune *genre_f` |

Other fields may be added and are preserved.

**Variables and speakers**: a speaker's characteristics are written only once, in the `locuteurs` callout. They are not copied into `variables::`. On Iramuteq or CSV export, software combines the paragraph's variables with the characteristics of its speaker.

### 8.3 Text

- **One line per paragraph.** Obsidian displays it with automatic wrapping. This rule ensures that a quotation never spans two lines and that the text can be located without ambiguity.
- No leading or trailing spaces. Multiple spaces, tabs and internal line breaks are replaced with a single space **on import**. After that, the text is never modified.
- A paragraph cannot be empty.
- **Escaping**: if the line could be read as something other than text, it is preceded by a backslash `\`. This is the case when it starts with:
  - one of the characters `#` `>` `-` `+` `*` `=` `|` `` ` `` `~` `<` `[` `!` `^` `%` `\`;
  - a number followed by `.` or `)` (`1.`, `12)`);
  - `****` (Iramuteq header line).

  On reading, **one** leading `\` is always removed, and only one. Software may escape more lines than necessary without breaking anything.

  On display, Obsidian hides the `\` before a punctuation mark (`\-` displays as `-`). It remains visible before a digit (`\1. La radio…`). This small reading flaw is accepted in order to keep a single, simple and safe escaping rule.
- Quotations are compared with the text **after** the `\` has been removed.

### 8.4 What the reader sees in Obsidian

Obsidian formats certain characters inside the text: `*word*` in italics, `==word==` highlighted, `[[word]]` as a link. This changes only the display: the file, quotations and exports remain exact. One notable exception: text between two `%%` is hidden in reading view (Obsidian comment). It remains present in the file and in the software.

---

## 9. Coding

### 9.1 Callout

```
> [!codage]-
> - <coding line>
> - <coding line>
```

- A single title line, with no text after `-` (counters such as "Codage (3)" are forbidden: they would change with every operation).
- One line per (coder, passage) pair. Line order has no meaning; software appends new lines at the end.

### 9.2 Coding line

```
> - #code1 #code2 @codeur : « citation exacte »
> - #code @codeur : « citation » [2]
> - #code @codeur : (paragraphe entier)
```

Reference regular expression:

```
^> - (#\S+(?: #\S+)*) @([a-z0-9][a-z0-9_.-]*) : (?:« (.+) »(?: \[([1-9]\d*)\])?|\((paragraphe entier|réponse entière)\))\s*$
```

- **Codes**: one or more tags, separated by a space. Several codes on one line mean that the same coder applied these codes to the same passage.
- **Coder**: required.
- **Separator**: ` : ` (space, colon, space).
- **Quotation**: between `« ` and ` »` (French guillemets). It is delimited by the **first** `« ` and the **last** ` »` of the line, so it may itself contain guillemets (`« Je regarde si un « vrai » média en parle aussi »`). It neither starts nor ends with a space.
- **Occurrence**: `[n]` after the quotation denotes its n-th occurrence in the text. Without `[n]`, it is the first. Occurrences are counted by resuming the search one character after the start of the previous occurrence.
- **Whole paragraph**: `(paragraphe entier)`. `(réponse entière)`, the older QDA-md form ("whole answer"), is accepted on reading and rewritten as `(paragraphe entier)` only if the line is modified.
- Matching is **exact**: case, accents, punctuation and spaces included.

### 9.3 Special cases

- **Overlaps**: free. Several lines may point to overlapping passages.
- **Orphaned quotation**: if the quotation (or its occurrence `[n]`) cannot be found, the line is preserved and flagged ⚠. It is never deleted automatically.
- **Unreadable line**: kept as it is and flagged.
- **Duplicate**: two identical lines from the same coder count as one. Software never creates a duplicate.

---

## 10. Grammar summary

```
single-file      = project-header project-sections "# Documents" document-block*
arbre.md         = project-header project-sections
document-file    = document-header document-block

project-sections = "# Arbre de codes" code-line*
                   ["# Mémos des codes" ("## " label " #" code free-text)*]
                   ["# Décisions de consensus" consensus-line*]
                   ["# Journal de l'arbre de codes" log-line*]
                   unknown-section*

document-block   = "## " title
                   "document:: " document-code
                   field*
                   meta-callout? speakers-callout? memo-callout? unknown-callout*
                   paragraph-block*

paragraph-block  = "### " identifier
                   field*
                   blank-line
                   single-line-text
                   coding-callout? memo-callout? unknown-callout*
```

---

## 11. What is not part of the format

These files are produced or used by software. They are never split, joined or merged, and a project is complete without them.

| Item | Software | Role |
|---|---|---|
| `.qda/journal.jsonl` | QDA-md | event log, including codings (chronological saturation curve) |
| `.qda/equations.json` | QDA-md | frozen versions of equations |
| `.sauvegardes/` | QDA-md | backups |
| `analyses/` | QDA-md | reports (saturation, equations) |
| `cadres/`, `echantillons/` | QDA-md | frozen frames, diversity samples |
| `equations.md`, `verification/`, `equipe.md` | QDA-md | abductive mode and team work |
| `extraits_*.md`, `fusion_*.md` | both | exports and reports |
| browser storage | adoq QDA | automatic backups, recovery of unsaved work |

The abductive-mode files (`equations.md`, `verification/`, `equipe.md`) should become project sections in a later version of the format, so that they can travel in a single file (see § 14).

---

## 12. Guarantees expected from conforming software

1. **Round trip**: opening and saving a file without changing anything leaves it identical byte for byte.
2. **Adding then removing** a coding yields the original file.
3. **Coding a paragraph** modifies no line outside that paragraph (except the log and the tree if a code is created).
4. **Splitting then joining** a canonical single file yields the same file (§ 2.3).
5. **All-or-nothing writes**: a file is first written to a temporary file, then replaced.
6. **No overwriting**: before writing, software checks that the file has not changed since it was read (edit in Obsidian, OneDrive sync). If it has, software rereads it and repeats the operation, or refuses and warns the user.
7. **Removal by content**: a coding is removed by identifying its line by its content (codes, coder, quotation, occurrence), never by a line number alone.

---

## 13. Migration from current formats

### 13.1 From QDA-md 0.9.1

| Current item | qda.md 1 format |
|---|---|
| no format marker | `format: qda.md 1` in `arbre.md` and in each document file |
| `corpus:` header of a data file | `## <title>` + `document:: <code>`; the code is derived from the document name |
| `methode:` in the `arbre.md` header | unchanged; add `id:` |
| `## ID_1373` (paragraph) | `### ID_1373` if unique within the project, otherwise `### <code>-ID_1373` |
| `variables::` | unchanged |
| text over several lines (to be checked depending on the import) | lines joined into one, separated by a space |
| `(réponse entière)` | accepted as is; `(paragraphe entier)` at the next modification |
| **`>` lines under a code = memo** | **moved to `# Mémos des codes`**; the definition stays empty. This is the only change of meaning: the conversion must handle it explicitly and report it |
| `origine::`, `lentille::`, `theorie::`, `anomalie::` fields | unchanged, placed before the definition |
| `journal-codes.md` | `# Journal de l'arbre de codes` section of `arbre.md`; `journal-codes.md` may remain a generated report, outside the format |
| `contextes.md` | `contexte::` field in each document's `[!meta]` record, or document memo |
| "one file per paragraph" mode | abandoned: joined into one file per document |
| `equations.md`, `verification/`, `cadres/`, `echantillons/`, `equipe.md` | unchanged, outside the format (§ 11) |

### 13.2 From adoq QDA 0.3.1

| Current item | qda.md 1 format |
|---|---|
| `qda-md-etude: 2` | `format: qda.md 1`; `id`, `titre` and `verrou` unchanged |
| `# Arbre de codes`, `>` lines = definition | unchanged |
| `# Mémos des codes` | unchanged |
| `## <document name>` | unchanged, + `document:: <code>` (codes created at conversion: `D01`, `D02`… or suggested from the title) |
| `### §4 · Marie` | `### <code>-004` + `locuteur:: Marie` |
| `[!meta]`, `[!locuteurs]` | unchanged |
| document memo `[!memo]` | placed after the `meta` and `locuteurs` callouts |
| `- écarté :: <document> :: <paragraph> :: #code` | document and paragraph replaced by their new identifiers |
| `# Journal de l'arbre de codes` | unchanged |
| one paragraph per line when the import finds no blank line | unchanged (each line is already a single-line paragraph) |

**Compatibility**: adoq QDA and QDA-md should read their old format **and** the qda.md 1 format, and offer conversion on opening, after a backup. An older version of either program must not open a qda.md 1 file to save it: it would lose what it does not know.

---

## 14. Open questions

1. **Document order in folder mode.** Is alphabetical order of codes enough, or is an explicit order needed in `arbre.md` (for example an `# Ordre des documents` section)?
2. **Abductive mode in the single file.** Are `# Équations`, `# Vérifications` and `# Équipe` sections needed so that an abductive project can travel in a single file?
3. **Non-breaking spaces.** Should `«` and `»` followed or preceded by a non-breaking space, as produced by French word processors, be accepted?
4. **Coding log.** Should the format eventually include a readable form of the coding log, or leave it in `.qda/journal.jsonl`?
5. **Speakers in a questionnaire.** Is a questionnaire respondent a speaker (with characteristics) or only `variables::`? The format allows both; a recommendation should be chosen.
6. **Reserved words.** Should a later major version provide English (or language-neutral) reserved words, and how would files declare them?

---

## 15. History

### Draft 0.2 — 2026-11-26
- Citable reference added: author, affiliation, status, persistent identifier, suggested citation, related document and statement on the use of AI.
- The format is now called **qda.md**. The format marker becomes `format: qda.md 1` (instead of `qda-format: 1`), in the project header and in each document file header.
- English translation added (this document).

### Draft 0.1 — 2026-11-25
- First draft: two packagings, identifiers, project sections, document and paragraph blocks, coding, preservation of the unknown, migration from QDA-md 0.9.1 and adoq QDA 0.3.1.
- Example project checked by script: 8 codes, 4 documents, 17 paragraphs, 27 codings, no orphaned quotations; splitting then joining identical byte for byte.
