# .qda.md — an open format for coded qualitative data

**.qda.md** is a plain-text Markdown format for qualitative coding projects: texts, code tree, codings, memos, consensus decisions and the history of the coding frame. The same file is readable by people in any text editor, editable in [Obsidian](https://obsidian.md), and parsable by software without ambiguity.

- **No black box**: every coding is a readable line, signed by its coder and anchored to an exact quotation.
- **Durable**: UTF-8 text, self-describing, independent of any software.
- **Two packagings**: one `.qda.md` file, or a folder with `arbre.md` and one file per document. Splitting and joining are lossless.

```markdown
### E01-004
locuteur:: Marie

Franchement, j'ai l'impression qu'ils sont à la solde des politiques.

> [!codage]-
> - #defiance-medias #dependance-politique @gl : « à la solde des politiques »
```

Status: **version 1, draft 0.2** (November 2026). The format may still change before 1.0. Reserved words are in French in version 1.

## Contents

| Folder | Contents |
|---|---|
| `spec/` | Specification, in French (`fr/`, reference text) and English (`en/`) |
| `examples/` | Fictional example project, as a single file and as a folder |
| `tools/` | Validation script (quotations, identifiers, split/join round trip) |
| `paper/` | Working paper (LaTeX sources, French and English) |

## Software

- **adoq QDA**: single-file HTML app for teaching qualitative coding.
- **QDA-md**: research version with a local server (abductive coding, saturation, team work).

Both are being aligned with this specification.

## Citation

Lits, G. (2026). *Specification of the qda.md format* (version 1, draft 0.2). UCLouvain, Media Innovation and Intelligibility Lab. DOI: to be assigned.

Lits, G. (2026). *qda.md: An open, readable and durable format for coded qualitative data* (Working paper, version 1). UCLouvain, Media Innovation and Intelligibility Lab. DOI: to be assigned.

See also [`CITATION.cff`](CITATION.cff).

## Licence

Specification, examples and tools: [EUPL-1.2](LICENSE).
Working paper: [CC BY 4.0](paper/LICENSE).

Copyright © 2026 Grégoire Lits, UCLouvain.
