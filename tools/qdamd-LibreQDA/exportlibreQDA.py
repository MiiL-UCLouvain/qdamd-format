#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
exportlibreQDA  (version 0.6)

Convertit l'export SQLite d'un projet LibreQDA (.sqlite3) en projet au format
qda.md 1, commun à adoq QDA et à QDA-md : documents, codes et hiérarchie,
passages codés, locuteurs des retranscriptions, identifiants des corpus
Iramuteq, historique des codes.

Le même projet est écrit sous ses deux formes :
- fichier unique : <nom>.qda.md
- dossier       : <nom>/arbre.md + <nom>/donnees/<code du document>.md

Utilisation : glisser-déposer le .sqlite3 (et, pour un corpus Iramuteq, le .txt
d'origine) sur « exportlibreQDA.bat » ou sur ce script ; double-clic ; ou
      python exportlibreQDA.py projet.sqlite3 [corpus.txt] [--intervieweurs "A;B"]
Voir README.md. Aucune dépendance : Python 3.8+, bibliothèque standard.
"""

import argparse
import csv
import html.parser
import io
import os
import re
import sys
import unicodedata
import uuid
import datetime
from collections import Counter, OrderedDict

VERSION = "0.6"
# Marque de format (spécification qda.md 1, § 4.1), lue par adoq QDA 0.5.
# « --marque ancienne » écrit « qda-format: 1 », pour adoq QDA 0.4.x et QDA-md 0.10.
MARKS = {"spec": "format: qda.md 1", "ancienne": "qda-format: 1"}
FORMAT_MARK = MARKS["spec"]
CODEUR_PAR_DEFAUT = "exportlibreqda"

# --------------------------------------------------------------------------
# Règles de lecture et d'écriture du format qda.md 1
# --------------------------------------------------------------------------

# Début de ligne protégé par « \ » (spécification qda.md 1, § 8.3)
ESC_RE = re.compile(r"^([#>\-+*=|`~<\[!^%\\]|\d+[.)])")
# adoq réunit les lignes d'un paragraphe et réduit les blancs (JS \s)
WS_RE = re.compile(r"[\s ﻿]+")


def escape_line(line):
    return "\\" + line if ESC_RE.match(line) else line


def norm_space(s):
    return WS_RE.sub(" ", s).strip()


def slugify(label, taken):
    s = unicodedata.normalize("NFD", label)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "code"
    if len(s) > 40:
        s = s[:40].rsplit("-", 1)[0] or s[:40]
    base, k = s, 2
    while s in taken:
        s = "%s-%d" % (base, k)
        k += 1
    taken.add(s)
    return s


def sort_key(label):
    s = unicodedata.normalize("NFD", label)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"^[\W_]+", "", s).casefold()


def read_text(path):
    with open(path, "rb") as f:
        raw = f.read()
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode("utf-8", "replace")


# --------------------------------------------------------------------------
# Texte d'origine (corpus Iramuteq .txt) : LibreQDA remplace ' par ’, " par “ ”,
# ... par … dans le texte qu'il enregistre. On reprend le texte d'origine et on y
# recale les passages.
# --------------------------------------------------------------------------

def read_iramuteq(path):
    units = OrderedDict()
    cur = None
    for line in read_text(path).replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        m = re.match(r"^\*{4}\s*(.*)$", line)
        if m:
            cur = norm_space(m.group(1))
            units[cur] = []
        elif cur is not None and line.strip():
            units[cur].append(line.strip())
    return OrderedDict((k, norm_space(" ".join(v))) for k, v in units.items())


def is_iramuteq(path):
    try:
        return bool(re.search(r"^\*{4}(\s|$)", read_text(path)[:20000], re.M))
    except Exception:
        return False


def make_remap(old, new):
    """Fonction qui reporte un passage [a, b) de old sur new (alignement caractère par caractère)."""
    import difflib
    sm = difflib.SequenceMatcher(None, old, new, autojunk=False)
    ops = sm.get_opcodes()

    def start(i):
        for tag, i1, i2, j1, j2 in ops:
            if i1 <= i < i2:
                return j1 + (i - i1) if tag == "equal" else j1
        return len(new)

    def end(e):
        for tag, i1, i2, j1, j2 in ops:
            if i1 < e <= i2:
                return j1 + (e - i1) if tag == "equal" else j2
        return 0

    def remap(a, b):
        na, nb = start(a), end(b)
        if a == 0:
            na = 0
        if b >= len(old):
            nb = len(new)
        # ponctuation de fin réécrite par LibreQDA (« … » pour « ... ») : on la garde entière
        while (nb < len(new) and new[nb] in ".…" and nb > 0 and new[nb - 1] in ".…"
               and (b >= len(old) or old[b] not in ".…")):
            nb += 1
        return na, nb

    return remap, sm.ratio()


# --------------------------------------------------------------------------
# Conversion
# --------------------------------------------------------------------------

def occurrence_at(text, quote, start):
    n, pos = 0, -1
    while True:
        pos = text.find(quote, pos + 1)
        if pos < 0 or pos > start:
            break
        n += 1
    return max(n, 1)

# --------------------------------------------------------------------------
# Identifiants et écriture (spécification du format qda.md 1, § 3 à 5)
# --------------------------------------------------------------------------

PARA_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")
DOC_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
RESERVED_DOC = {"arbre", "con", "prn", "aux", "nul"} | {"com%d" % i for i in range(1, 10)} | {"lpt%d" % i for i in range(1, 10)}


def ascii_fold(s):
    s = unicodedata.normalize("NFD", s)
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def project_id(name):
    s = re.sub(r"[^a-z0-9_-]+", "-", ascii_fold(name).lower()).strip("-_") or "projet"
    return "%s-%s" % (s[:50].rstrip("-_"), uuid.uuid4().hex[:6])


def document_code(name):
    s = re.sub(r"[^A-Za-z0-9_.-]+", "-", ascii_fold(name)).strip("-_.")[:64].rstrip(".")
    if not s or not DOC_RE.match(s) or s.lower() in RESERVED_DOC:
        s = "D01"
    return s


def coder_id(name):
    s = re.sub(r"[^a-z0-9_.-]+", "-", ascii_fold(name).lower()).strip("-_.")
    return s if s and re.match(r"^[a-z0-9]", s) else CODEUR_PAR_DEFAUT


def yaml_value(v):
    if ": " in v or v.startswith("#") or '"' in v or v != v.strip():
        return '"%s"' % v.replace("\\", "\\\\").replace('"', '\\"')
    return v


def unique_path(base, ext):
    path, k = base + ext, 2
    while os.path.exists(path):
        path = "%s (%d)%s" % (base, k, ext)
        k += 1
    return path


def write_file(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, path)



# --------------------------------------------------------------------------
# Modèle commun : un projet = des codes + des documents + un journal
# --------------------------------------------------------------------------
# codes : OrderedDict clé -> {label, parent (clé), description, expected, added}
# doc   : {title, code, meta [(clé, valeur)], speakers [(nom, rôle)], memo, paras}
# para  : {pid, fields [(clé, valeur)], text, codings [{codes [clés], quote, occ, hls}]}

def norm_with_map(raw):
    """Texte aux blancs réduits (règle du format) et position de chaque caractère d'origine."""
    norm, pos = [], [None] * len(raw)
    in_ws = False
    for i, ch in enumerate(raw):
        if WS_RE.fullmatch(ch):
            in_ws = True
            continue
        if in_ws and norm:
            norm.append(" ")
        in_ws = False
        pos[i] = len(norm)
        norm.append(ch)
    return "".join(norm), pos


def add_coding(para, keys, a, b, hl):
    """Ajoute un codage du passage [a, b) du texte normalisé ; réunit les codes d'un même passage."""
    text = para["text"]
    while a < b and text[a] == " ":
        a += 1
    while b > a and text[b - 1] == " ":
        b -= 1
    if b <= a:
        return False
    whole = (a == 0 and b == len(text))
    quote = None if whole else text[a:b]
    occ = 1 if whole else occurrence_at(text, quote, a)
    for c in para["codings"]:
        if (c["quote"], c["occ"]) == (quote, occ):
            for k in keys:
                if k not in c["codes"]:
                    c["codes"].append(k)
                c["src"].setdefault(k, set()).add(hl)
            return True
    para["codings"].append({"codes": list(keys), "quote": quote, "occ": occ, "src": {k: {hl} for k in keys}})
    return True


def finalize_tree(codes, rep):
    """Hiérarchie, ordre alphabétique et identifiants des codes."""
    roots, children = [], {k: [] for k in codes}
    for k, c in codes.items():
        par = c["parent"]
        seen, q = {k}, par
        while q is not None:
            if q not in codes or q in seen:
                if q in seen:
                    rep["warnings"].append("Boucle dans la hiérarchie : « %s » placé à la racine." % c["label"])
                par = None
                break
            seen.add(q)
            q = codes[q]["parent"]
        if par is not None:
            children[par].append(k)
        else:
            roots.append(k)

    def walk(keys, depth=0):
        for k in sorted(keys, key=lambda x: sort_key(codes[x]["label"])):
            yield k, depth
            for x in walk(children[k], depth + 1):
                yield x

    ordered = list(walk(roots))
    taken = set()
    for k, _ in ordered:
        codes[k]["id"] = slugify(codes[k]["label"], taken)
    return ordered, roots


def write_project(proj, coder, base, formats, out_path=None):
    codes, docs = proj["codes"], proj["docs"]
    head = ["---", FORMAT_MARK, "id: %s" % proj["id"], "titre: %s" % yaml_value(proj["title"])]
    if proj.get("description"):
        head.append("description: %s" % yaml_value(proj["description"]))
    head += ["methode: thematique", "verrou: non", "---", "", "# Arbre de codes", ""]
    for k, depth in proj["ordered"]:
        c = codes[k]
        ind = "  " * depth
        head.append("%s- %s #%s" % (ind, c["label"], c["id"]))
        if c["description"]:
            for line in c["description"].replace("\r", "").split("\n"):
                head.append(("%s  > %s" % (ind, line)).rstrip())
    head += ["", "# Journal de l'arbre de codes", ""] + proj["journal"]
    arbre_text = "\n".join(head) + "\n"

    blocks = []
    for d in sorted(docs, key=lambda x: x["code"].lower()):
        out = ["## %s" % d["title"], "document:: %s" % d["code"], ""]
        if d["meta"]:
            out.append("> [!meta]- Fiche du document")
            out += ["> %s:: %s" % kv for kv in d["meta"]]
            out.append("")
        if d["speakers"]:
            out.append("> [!locuteurs]- Locuteurs")
            out += ["> - %s :: %s" % s for s in d["speakers"]]
            out.append("")
        if d.get("memo"):
            out.append("> [!memo]- Mémo du document")
            out += [("> " + l).rstrip() if l.strip() else ">" for l in d["memo"].replace("\r", "").split("\n")]
            out.append("")
        for pa in d["paras"]:
            out.append("### %s" % pa["pid"])
            out += ["%s:: %s" % kv for kv in pa["fields"]]
            out += ["", escape_line(pa["text"]), ""]
            if pa["codings"]:
                out.append("> [!codage]-")
                for c in pa["codings"]:
                    tags = " ".join("#" + codes[k]["id"] for k in c["codes"])
                    tail = "(paragraphe entier)" if c["quote"] is None else \
                        "« %s »" % c["quote"] + (" [%d]" % c["occ"] if c["occ"] > 1 else "")
                    out.append("> - %s @%s : %s" % (tags, coder, tail))
                out.append("")
        blocks.append((d["code"], "\n".join(out).rstrip("\n") + "\n"))

    single = dossier = None
    if "fichier" in formats:
        single = out_path or unique_path(base, ".qda.md")
        write_file(single, arbre_text + "\n# Documents\n\n" + "\n".join(b for _, b in blocks))
    if "dossier" in formats:
        dossier = unique_path(base, "")
        os.makedirs(os.path.join(dossier, "donnees"))
        write_file(os.path.join(dossier, "arbre.md"), arbre_text)
        for code, b in blocks:
            write_file(os.path.join(dossier, "donnees", code + ".md"),
                       "---\n%s\nprojet: %s\n---\n\n" % (FORMAT_MARK, proj["id"]) + b)
    return single, dossier


def import_line(coder, what, n_codes, n_lines):
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    return "- %s · @%s · import · %d codes importés de LibreQDA (%s) · %d codage(s)" % (stamp, coder, n_codes, what, n_lines)


# --------------------------------------------------------------------------
# Lecture de l'export SQLite du projet entier
# --------------------------------------------------------------------------
# Tables lues : projects, documents, tags, highlights, highlight_tags, commands.
# La table des comptes (users) n'est jamais lue.
# Les positions des passages (start_offset, end_offset) sont des positions en octets
# UTF-8 dans le texte du document, balises HTML retirées et entités décodées.

BLOCK_TAGS = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "div", "blockquote", "pre", "td", "th", "dt", "dd"}
TIMESTAMP_RE = re.compile(r"^\[\d{1,2}:\d{2}")
GENERIC_SPEAKER_RE = re.compile(r"^(other speaker|speaker [a-z0-9]{1,3}|intervenant\s*\d*|locuteur\s*\d*|inconnu|unknown)$", re.I)


class BlockParser(html.parser.HTMLParser):
    """Texte du document (pour les positions) et blocs (paragraphes, titres)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.n = [], 0
        self.blocks = []   # {tag, chars: [(index global ou None, caractère)]}
        self.cur = None

    def handle_starttag(self, tag, attrs):
        if tag in BLOCK_TAGS:
            self.cur = {"tag": tag, "chars": []}
            self.blocks.append(self.cur)
        elif tag == "br" and self.cur is not None:
            self.cur["chars"].append((None, " "))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag in BLOCK_TAGS:
            self.cur = None

    def handle_data(self, data):
        if self.cur is not None:
            self.cur["chars"].extend((self.n + i, ch) for i, ch in enumerate(data))
        self.parts.append(data)
        self.n += len(data)


def is_speaker_line(text, next_text, tag):
    if not text or len(text) > 60 or len(text.split()) > 5:
        return False
    if re.search(r"\d", text) or text[-1] in ".?!:;,…»\")" or text.startswith("["):
        return False
    if not text[0].isalpha():
        return False
    return bool(TIMESTAMP_RE.match(next_text or "")) or tag in ("h1", "h2", "h3", "h4", "h5", "h6")


def sqlite_connect(path):
    import pathlib
    import sqlite3
    if not os.path.isfile(path):
        raise SystemExit("Fichier introuvable : %s" % path)
    with open(path, "rb") as f:
        if f.read(16) != b"SQLite format 3\x00":
            raise SystemExit("%s n'est pas une base SQLite (export « SQLite » de LibreQDA attendu)." % os.path.basename(path))
    return sqlite3.connect(pathlib.Path(os.path.abspath(path)).as_uri() + "?mode=ro", uri=True)


def utc_to_local(s):
    try:
        d = datetime.datetime.strptime(s.split(".")[0], "%Y-%m-%d %H:%M:%S")
        return d.replace(tzinfo=datetime.timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M")
    except Exception:
        return s[:16]


IRA_LINE_RE = re.compile(r"^(?:\*{4}\s*)?(\*[^\s*]\S*)(?:\s+\*[^\s*]\S*)*$")


def merge_blocks(group):
    """Réunit des blocs consécutifs (lignes d'une même réponse Iramuteq) en un seul."""
    if len(group) == 1:
        return group[0]
    text, gmap = "", {}
    for b in group:
        off = len(text) + (1 if text else 0)
        text = (text + " " + b["text"]) if text else b["text"]
        for g, pnorm in b["gmap"].items():
            gmap[g] = pnorm + off
    return {"tag": group[0]["tag"], "text": text, "gmap": gmap,
            "start": min(b["start"] for b in group), "end": max(b["end"] for b in group)}


def read_sqlite_project(path, ask_interviewers, find_txt, rep):
    import bisect
    con = sqlite_connect(path)
    q = lambda sql, *a: con.execute(sql, a).fetchall()
    projects = q("select id, name, description from projects order by id")
    if not projects:
        raise SystemExit("Aucun projet dans %s." % os.path.basename(path))
    if len(projects) > 1:
        rep["warnings"].append("%d projets dans la base : seul le premier (« %s ») est converti." % (len(projects), projects[0][1]))
    pid, pname, pdesc = projects[0]

    # codes
    codes = OrderedDict()
    for tid, tpath, tdesc, tparent in q("select id, path, description, parent_id from tags where project_id=? order by id", pid):
        codes[tid] = {"label": norm_space(tpath) or "code %d" % tid, "parent": tparent,
                      "description": (tdesc or "").strip(), "expected": 0}
    for tid, n in q("select ht.tag_id, count(distinct ht.highlight_id) from highlight_tags ht join tags t on t.id=ht.tag_id "
                    "where t.project_id=? group by ht.tag_id", pid):
        codes[tid]["expected"] = n
    tags_of = {}
    for hid, tid in q("select highlight_id, tag_id from highlight_tags"):
        if tid in codes:
            tags_of.setdefault(hid, []).append(tid)

    docs = []
    stats = {"split": 0, "speaker_only": 0, "trimmed": 0, "highlights": 0, "text_mismatch": [], "iramuteq": []}
    all_speakers = Counter()
    for did, dname, ddesc, dfile, contents in q("select id, name, description, filename, contents from documents "
                                                "where project_id=? order by id", pid):
        bp = BlockParser()
        bp.feed(contents)
        bp.close()
        full = "".join(bp.parts)
        if full != html.unescape(re.sub(r"<[^>]+>", "", contents)):
            stats["text_mismatch"].append(dname)
        cum = [0]
        for ch in full:
            cum.append(cum[-1] + len(ch.encode("utf-8")))

        def char_at(b):
            return bisect.bisect_left(cum, b)

        # blocs : texte normalisé et correspondance index global -> position normalisée
        blocks = []
        for b in bp.blocks:
            raw = "".join(ch for _, ch in b["chars"])
            text, pos = norm_with_map(raw)
            if not text:
                continue
            gmap = {g: pos[i] for i, (g, _) in enumerate(b["chars"]) if g is not None and pos[i] is not None}
            gl = [g for g, _ in b["chars"] if g is not None]
            blocks.append({"tag": b["tag"], "text": text, "gmap": gmap,
                           "start": gl[0] if gl else -1, "end": gl[-1] + 1 if gl else -1})
        for b in blocks:
            b["ira"] = [t for t in b["text"].split() if t.strip("*")] if IRA_LINE_RE.match(b["text"]) else None
            b["speaker"] = None
        iramuteq = sum(1 for b in blocks if b["ira"]) >= 2
        speakers, paras = OrderedDict(), []
        doc_title = norm_space(dname) or "Document %d" % did

        if iramuteq:
            # corpus Iramuteq : une ligne « **** *ID_… » (ou « *ID_… ») ouvre chaque réponse
            txt_path = find_txt(dname, dfile)
            original = read_iramuteq(txt_path) if txt_path else {}
            by_first = {}
            for k in original:
                if k.split():
                    by_first.setdefault(k.split()[0], k)
            groups, cur_vars, cur = [], None, []
            for b in blocks:
                if b["ira"]:
                    if cur:
                        groups.append((cur_vars, cur))
                    cur_vars, cur = b["ira"], []
                    b["marker"] = True
                else:
                    cur.append(b)
            if cur:
                groups.append((cur_vars, cur))
            missing, changed, n_realigned = [], [], 0
            text_blocks = []
            for vars_, group in groups:
                m = merge_blocks(group)
                m["speaker"], m["ira"] = None, None
                for b in group:
                    b["merged_into"] = m
                key = " ".join(vars_) if vars_ else None
                new = None
                if vars_ and original:
                    k2 = key if key in original else by_first.get(vars_[0])
                    if k2:
                        new, vars_ = original[k2], k2.split()
                    else:
                        missing.append(vars_[0])
                m["remap"] = None
                text = m["text"]
                if new is not None and new != text:
                    m["remap"], ratio = make_remap(text, new)
                    if ratio < 0.9:
                        changed.append((vars_[0], round(ratio, 2)))
                    text = new
                    n_realigned += 1
                m["para"] = {"pid": None, "vars": vars_ or [], "fields": [], "text": text, "codings": []}
                paras.append(m["para"])
                text_blocks.append(m)
            stats["iramuteq"].append((doc_title, len(paras), os.path.basename(txt_path) if txt_path else None, n_realigned))
            if missing:
                rep["warnings"].append("%s : %d réponse(s) absente(s) du .txt d'origine, texte de LibreQDA gardé (%s)."
                                       % (doc_title, len(missing), ", ".join(missing[:10]) + ("…" if len(missing) > 10 else "")))
            for lab, r in changed:
                rep["warnings"].append("%s : texte de %s assez différent entre LibreQDA et le .txt (ressemblance %s), vérifiez ses codages."
                                       % (doc_title, lab, r))
            kind = "IRA"
        else:
            # retranscription : nom du locuteur seul sur une ligne, puis « [mm:ss] texte »
            for i, b in enumerate(blocks):
                nxt = blocks[i + 1]["text"] if i + 1 < len(blocks) else ""
                b["speaker"] = re.sub(r"::|;", ",", b["text"]) if is_speaker_line(b["text"], nxt, b["tag"]) else None
            cur = None
            for b in blocks:
                if b["speaker"]:
                    cur = b["speaker"]
                    speakers.setdefault(cur, 0)
                    continue
                if cur:
                    speakers[cur] += 1
                b["remap"] = None
                b["para"] = {"pid": None, "fields": [("locuteur", cur)] if cur else [], "text": b["text"], "codings": []}
                paras.append(b["para"])
            real = [s for s in speakers if not GENERIC_SPEAKER_RE.match(s)]
            kind = "FG" if len(real) >= 3 else "E" if real else "D"
            for s in speakers:
                all_speakers[s] += 1
            text_blocks = blocks

        # passages
        for hid, sb, eb in q("select id, start_offset, end_offset from highlights where document_id=? order by start_offset, id", did):
            keys = tags_of.get(hid, [])
            if not keys:
                continue
            stats["highlights"] += 1
            cs, ce = char_at(sb), char_at(eb)
            coded, on_speaker = 0, False
            for b in text_blocks:
                if b["end"] <= cs or b["start"] >= ce:
                    continue
                inside = [b["gmap"][g] for g in range(max(cs, b["start"]), min(ce, b["end"])) if g in b["gmap"]]
                if not inside:
                    continue
                if b["speaker"]:
                    on_speaker = True
                    continue
                a, z = min(inside), max(inside) + 1
                if b.get("remap"):
                    a, z = b["remap"](a, z)
                if add_coding(b["para"], keys, a, z, hid):
                    coded += 1
            if coded == 0:
                stats["speaker_only"] += 1
            elif coded > 1:
                stats["split"] += 1
            if coded and on_speaker:
                stats["trimmed"] += 1
        docs.append({"title": doc_title, "kind": kind, "file": dfile, "name": dname,
                     "speakers_raw": list(speakers), "memo": (ddesc or "").strip(), "paras": paras,
                     "meta": [("source", dfile or dname), ("contexte", "codage importé de LibreQDA (%s)" % os.path.basename(path))]})

    # codes des documents : FG1… (3 locuteurs ou plus), E1… (1 ou 2), D1… (sans locuteur),
    # corpus Iramuteq : code tiré du nom du corpus (corpus_confiance)
    counters, used_codes = Counter(), set()
    for d in docs:
        if d["kind"] == "IRA":
            code = document_code(re.sub(r"\.(txt|docx?|odt|rtf|pdf)$", "", d["name"] or "", flags=re.I))
            base_code, k = code, 2
            while code.lower() in used_codes:
                code = "%s-%d" % (base_code, k)
                k += 1
        else:
            counters[d["kind"]] += 1
            code = "%s%d" % (d["kind"], counters[d["kind"]])
            while code.lower() in used_codes:
                counters[d["kind"]] += 1
                code = "%s%d" % (d["kind"], counters[d["kind"]])
        used_codes.add(code.lower())
        d["code"] = code
    used_pids, renamed = set(), []
    for d in docs:
        width = max(3, len(str(len(d["paras"]))))
        for i, pa in enumerate(d["paras"], 1):
            if d["kind"] == "IRA":
                first = pa["vars"][0].lstrip("*") if pa["vars"] else ""
                parid = first if first and PARA_RE.match(first) and first.lower() not in used_pids else ""
                if not parid:
                    cand = "%s-%s" % (d["code"], first) if first and PARA_RE.match("%s-%s" % (d["code"], first)) else "%s-%0*d" % (d["code"], width, i)
                    n, base_c = 2, cand
                    while cand.lower() in used_pids:
                        cand = "%s-%d" % (base_c, n)
                        n += 1
                    renamed.append((first or "(sans identifiant)", cand))
                    parid = cand
                others = [v for v in pa["vars"][1:] if v.startswith("*")]
                if others:
                    pa["fields"] = [("variables", " ".join(others))]
            else:
                parid = "%s-%0*d" % (d["code"], width, i)
            used_pids.add(parid.lower())
            pa["pid"] = parid
    if renamed:
        rep["warnings"].append("%d identifiant(s) de réponse absent(s), non conforme(s) ou en double, remplacé(s) : %s."
                               % (len(renamed), ", ".join("%s → %s" % x for x in renamed[:10]) + ("…" if len(renamed) > 10 else "")))

    # rôles
    interviewers = {s.casefold() for s in ask_interviewers(all_speakers)}
    for d in docs:
        default = "participant" if d["kind"] == "FG" else "répondant"
        d["speakers"] = [(s, "intervieweur" if s.casefold() in interviewers else
                          "autre" if GENERIC_SPEAKER_RE.match(s) else default) for s in d["speakers_raw"]]

    proj = {"title": norm_space(pname) or "Projet LibreQDA", "id": project_id(pname or "projet"),
            "description": norm_space(pdesc or ""), "codes": codes, "docs": docs, "journal": []}
    proj["_commands"] = q("select date, payload from commands where project_id=? order by id", pid)
    con.close()

    rep["highlights"] = stats["highlights"]
    rep["what"] = os.path.basename(path)
    rep["control_ref"] = "de la base LibreQDA"
    rep["info"] = ["Export LibreQDA (SQLite) : `%s`, projet « %s »" % (os.path.basename(path), proj["title"])]
    if all_speakers:
        rep["info"].append("Intervieweur·euses : %s" % (", ".join(sorted(s for s in all_speakers if s.casefold() in interviewers)) or "aucun·e désigné·e"))
    for title, n, txt, nr in stats["iramuteq"]:
        rep["info"].append("Corpus Iramuteq « %s » : %d réponses ; texte %s" % (
            title, n, "repris de `%s` (%d réponse(s) recalée(s))" % (txt, nr) if txt else
            "de LibreQDA (pas de .txt d'origine : apostrophes et guillemets éventuellement typographiques)"))
    rep["sections"] = []
    rows = ["`%s` · %s · %d paragraphes · %d locuteurs · %d lignes de codage"
            % (d["code"], d["title"], len(d["paras"]), len(d["speakers"]), sum(len(p["codings"]) for p in d["paras"])) for d in docs]
    rep["sections"].append(("Documents", "Code attribué à chaque document : FG (3 locuteurs ou plus), E (1 ou 2), "
                            "D (sans locuteur repéré) ; un corpus Iramuteq garde le nom du corpus.", rows))
    rep["sections"].append(("Passages", "", [
        "Passages LibreQDA : %d" % stats["highlights"],
        "Passages qui couvraient plusieurs paragraphes, écrits en une ligne de codage par paragraphe : %d" % stats["split"],
        "Passages dont une ligne de nom de locuteur a été retirée : %d" % stats["trimmed"],
        "Passages non repris (limités à une ligne de nom de locuteur ou d'identifiant) : %d" % stats["speaker_only"]]))
    if stats["text_mismatch"]:
        rep["warnings"].append("Texte reconstitué différent du texte attendu pour : %s. Vérifiez les citations de ces documents."
                               % ", ".join(stats["text_mismatch"]))
    return proj


def journal_from_commands(proj, coder):
    """Opérations sur les codes enregistrées par LibreQDA (table commands)."""
    import json
    codes = proj["codes"]
    state = {}
    lines = []
    last_parent_change = {}
    events = []
    for date, payload in proj.get("_commands", []):
        try:
            j = json.loads(payload)
        except ValueError:
            continue
        events.append((date, j))
    prev = {}
    for i, (date, j) in enumerate(events):
        if j.get("type") == "tag_add":
            tid = j.get("tag_id")
            if tid in prev and j.get("tag_parent") != prev[tid]:
                last_parent_change[tid] = i
            prev[tid] = j.get("tag_parent")

    def ref(tid, label):
        return "« %s » (#%s)" % (label, codes[tid]["id"]) if tid in codes else "« %s »" % label

    def label_of(tid):
        if tid in state:
            return state[tid]["path"]
        if tid in codes:
            return codes[tid]["label"]
        return None

    for i, (date, j) in enumerate(events):
        t, d = j.get("type"), utc_to_local(date)
        if t == "tag_add":
            tid, path = j.get("tag_id"), norm_space(j.get("tag_path") or "")
            par, desc = j.get("tag_parent"), (j.get("description") or "").strip()
            if tid not in state:
                pl = label_of(par) if par is not None else None
                lines.append((d, "création", ref(tid, path) + (" sous « %s »" % pl if pl else "")))
            else:
                old = state[tid]
                if path != old["path"]:
                    lines.append((d, "renommage", "« %s » renommé en %s" % (old["path"], ref(tid, path))))
                if par != old["parent"]:
                    if par is None:
                        where = " à la racine"
                    else:
                        pl = label_of(par)
                        if not pl and last_parent_change.get(tid) == i and tid in codes and codes[tid]["parent"] in codes:
                            pl = codes[codes[tid]["parent"]]["label"]
                        where = " sous « %s »" % pl if pl else ""
                    lines.append((d, "déplacement", ref(tid, path) + " déplacé" + where))
                if desc != old["desc"]:
                    lines.append((d, "définition", ref(tid, path) + " : définition modifiée"))
            state[tid] = {"path": path, "parent": par, "desc": desc}
        elif t == "tag_delete":
            lab = label_of(j.get("tag_id"))
            lines.append((d, "suppression", "« %s »" % lab if lab else "un code (nom inconnu)"))
        elif t == "tag_merge":
            src, dst = label_of(j.get("src_tag_id")), label_of(j.get("dest_tag_id"))
            lines.append((d, "fusion", "%s fusionné dans %s" % ("« %s »" % src if src else "un code",
                                                                 ref(j["dest_tag_id"], dst) if dst else "un autre code")))
    return ["- %s · @%s · %s · %s" % (d, coder, op, desc) for d, op, desc in lines]


# --------------------------------------------------------------------------
# Conversion et rapport
# --------------------------------------------------------------------------

def convert(source, coder, formats=("fichier", "dossier"), out_path=None,
            ask_interviewers=lambda speakers: [], find_txt=lambda name, filename: None, history=True):
    rep = {"warnings": []}
    proj = read_sqlite_project(source, ask_interviewers, find_txt, rep)
    codes = proj["codes"]
    proj["ordered"], roots = finalize_tree(codes, rep)
    n_lines = sum(len(p["codings"]) for d in proj["docs"] for p in d["paras"])
    if history:
        proj["journal"] = journal_from_commands(proj, coder)
    proj["journal"].append(import_line(coder, rep["what"], len(codes), n_lines))

    base = os.path.splitext(source)[0]
    if base.lower().endswith(".txt"):
        base = base[:-4]
    single, dossier = write_project(proj, coder, base, formats, out_path)

    # contrôle : nombre de passages par code
    applied = {k: set() for k in codes}
    for d in proj["docs"]:
        for p in d["paras"]:
            for c in p["codings"]:
                for k, hls in c["src"].items():
                    applied[k] |= hls
    diffs = [(codes[k]["label"], c["expected"], len(applied[k])) for k, c in codes.items()
             if c.get("expected") is not None and c["expected"] != len(applied[k])]

    lines = ["# Rapport de conversion LibreQDA → qda.md 1", "",
             "- Convertisseur : exportlibreQDA %s" % VERSION] + ["- " + x for x in rep["info"]] + [
             "- Format : qda.md 1 (marque d'en-tête `%s`), projet `%s`" % (FORMAT_MARK, proj["id"]),
             "- Fichier unique : `%s`" % (os.path.basename(single) if single else "non produit"),
             "- Dossier : `%s`" % ("%s/ (arbre.md + donnees/%s)" % (os.path.basename(dossier), ", ".join(d["code"] + ".md" for d in proj["docs"])) if dossier else "non produit"),
             "- Codeur : @%s" % coder, "",
             "## Bilan", "",
             "- Documents : %d" % len(proj["docs"]),
             "- Paragraphes : %d, dont %d codés" % (sum(len(d["paras"]) for d in proj["docs"]),
                                                     sum(1 for d in proj["docs"] for p in d["paras"] if p["codings"])),
             "- Passages codés dans LibreQDA : %d" % rep["highlights"],
             "- Lignes de codage écrites : %d" % n_lines,
             "- Codes dans l'arbre : %d (%d à la racine)" % (len(codes), len(roots)),
             "- Opérations sur les codes reprises dans le journal de l'arbre : %d" % (len(proj["journal"]) - 1), ""]
    if rep["warnings"]:
        lines += ["## Avertissements", ""] + ["- " + w for w in rep["warnings"]] + [""]
    lines += ["## Contrôle : nombre de passages par code", ""]
    if not rep.get("control_ref"):
        lines += ["Pas de livre de codes : contrôle impossible.", ""]
    elif not diffs:
        lines += ["Pour chaque code, le nombre de passages convertis est égal à celui %s." % rep["control_ref"], ""]
    else:
        lines += ["Ces codes n'ont pas le même nombre de passages que celui %s :" % rep["control_ref"], "",
                  "| Code | LibreQDA | Converti |", "|---|---:|---:|"]
        lines += ["| %s | %d | %d |" % (n.replace("|", "\\|"), a, b) for n, a, b in sorted(diffs, key=lambda t: sort_key(t[0]))] + [""]
    for title, intro, items in rep["sections"]:
        lines += ["## %s" % title, ""] + ([intro, ""] if intro else []) + ["- " + x for x in items] + [""]
    rep_path = (re.sub(r"\.qda\.md$", "", single) if single else dossier) + ".rapport-conversion.md"
    write_file(rep_path, "\n".join(lines).rstrip("\n") + "\n")
    return {"single": single, "dossier": dossier, "rapport": rep_path, "docs": proj["docs"], "lines": n_lines,
            "highlights": rep["highlights"], "codes": len(codes), "diffs": len(diffs), "warnings": rep["warnings"]}


# --------------------------------------------------------------------------
# Lancement (glisser-déposer, double-clic, ligne de commande)
# --------------------------------------------------------------------------

SQLITE_EXT = (".sqlite3", ".sqlite", ".db")


def ask_files():
    try:
        import tkinter
        from tkinter import filedialog
        root = tkinter.Tk()
    except Exception:
        print("La fenêtre de choix du fichier n'est pas disponible (module tkinter absent ou pas d'écran).")
        print("Donnez le fichier en argument : exportlibreQDA.sh projet.sqlite3")
        print("Sous Linux, la fenêtre demande le paquet python3-tk (Debian, Ubuntu) ou python-tk.")
        return []
    root.withdraw()
    h = filedialog.askopenfilename(title="Export SQLite du projet LibreQDA (.sqlite3)",
                                   filetypes=[("Base LibreQDA", "*.sqlite3 *.sqlite *.db"), ("Tous les fichiers", "*.*")])
    root.destroy()
    return [h] if h else []


def txt_finder(dropped, folder):
    """Trouve le corpus Iramuteq d'origine (.txt) d'un document : déposé, ou dans le dossier de la base."""
    dropped = [os.path.abspath(f) for f in dropped]

    def find(name, filename):
        wanted = {os.path.basename(x).casefold() for x in (name or "", filename or "") if x}
        for f in dropped:
            if os.path.basename(f).casefold() in wanted:
                return f
        if len(dropped) == 1:
            return dropped[0]
        for f in sorted(os.listdir(folder)):
            full = os.path.join(folder, f)
            if f.casefold() in wanted and f.lower().endswith(".txt") and is_iramuteq(full):
                return full
        return None
    return find


def interviewer_prompt(names_arg, interactive):
    """Renvoie la fonction qui choisit les intervieweur·euses parmi les locuteurs repérés."""
    def choose(speakers):
        if names_arg is not None:
            return [x.strip() for x in names_arg.split(";") if x.strip()]
        if not interactive or not speakers:
            return []
        names = sorted(speakers, key=lambda s: (-speakers[s], sort_key(s)))
        print()
        print("Locuteurs repérés (nombre de documents où ils apparaissent) :")
        for i, s in enumerate(names, 1):
            print("  %3d. %s (%d)" % (i, s, speakers[s]))
        print()
        try:
            ans = input("Numéros des intervieweur·euses, séparés par des virgules (Entrée : aucun·e) : ")
        except EOFError:
            return []
        out = []
        for x in re.split(r"[,; ]+", ans.strip()):
            if x.isdigit() and 1 <= int(x) <= len(names):
                out.append(names[int(x) - 1])
        if out:
            print("Intervieweur·euses : " + ", ".join(out))
        return out
    return choose


def main(argv=None):
    ap = argparse.ArgumentParser(description="Convertit l'export SQLite d'un projet LibreQDA en projet au format qda.md 1.")
    ap.add_argument("fichiers", nargs="*", help="base .sqlite3 du projet, et éventuellement le ou les corpus Iramuteq d'origine (.txt)")
    ap.add_argument("--format", choices=["les-deux", "fichier", "dossier"], default="les-deux",
                    help="fichier unique .qda.md, dossier arbre.md + donnees/, ou les deux (défaut)")
    ap.add_argument("--codeur", default=CODEUR_PAR_DEFAUT, help="nom du codeur (défaut : %(default)s)")
    ap.add_argument("--intervieweurs", help="noms des intervieweur·euses, séparés par « ; » (sinon, question posée)")
    ap.add_argument("--sans-historique", action="store_true",
                    help="ne pas reprendre l'historique des codes dans le journal de l'arbre")
    ap.add_argument("--texte-libreqda", action="store_true",
                    help="corpus Iramuteq : garder le texte enregistré par LibreQDA même si le .txt d'origine est disponible")
    ap.add_argument("--marque", choices=["spec", "ancienne"], default="spec",
                    help="marque d'en-tête : « format: qda.md 1 » (défaut, adoq QDA 0.5) "
                         "ou « qda-format: 1 » (adoq QDA 0.4, QDA-md 0.10)")
    ap.add_argument("--sortie", help="fichier .qda.md à écrire")
    ap.add_argument("--sans-pause", action="store_true", help="ne poser aucune question et ne pas attendre Entrée")
    ap.add_argument("--version", action="version", version="exportlibreQDA " + VERSION)
    a = ap.parse_args(argv)
    global FORMAT_MARK
    FORMAT_MARK = MARKS[a.marque]

    files = a.fichiers or ask_files()
    dbs = [f for f in files if f.lower().endswith(SQLITE_EXT)]
    txts = [f for f in files if f.lower().endswith(".txt")]
    others = [f for f in files if f not in dbs and f not in txts]
    code = 0
    try:
        if others and any(f.lower().endswith((".html", ".htm", ".csv")) for f in others):
            raise SystemExit("Depuis la version 0.5, le convertisseur lit seulement l'export SQLite du projet (.sqlite3). "
                             "Dans LibreQDA, exportez le projet entier en SQLite.")
        if len(dbs) != 1:
            raise SystemExit("Déposez UN export SQLite de projet LibreQDA (.sqlite3), "
                             "avec éventuellement le corpus Iramuteq d'origine (.txt).")
        coder = coder_id(a.codeur)
        if coder != a.codeur:
            print("Codeur écrit @%s : le format qda.md n'admet que minuscules, chiffres, « . », « _ » et « - »." % coder)
        fm = ("fichier", "dossier") if a.format == "les-deux" else (a.format,)
        src = os.path.abspath(dbs[0])
        finder = (lambda n, f: None) if a.texte_libreqda else txt_finder(txts, os.path.dirname(src))
        r = convert(src, coder, fm, a.sortie, history=not a.sans_historique, find_txt=finder,
                    ask_interviewers=interviewer_prompt(a.intervieweurs, not a.sans_pause and sys.stdin.isatty()))
        print()
        print("LibreQDA → qda.md 1  (exportlibreQDA %s)" % VERSION)
        print("  %d document(s), %d paragraphes, %d passages LibreQDA, %d lignes de codage, %d codes"
              % (len(r["docs"]), sum(len(d["paras"]) for d in r["docs"]), r["highlights"], r["lines"], r["codes"]))
        for d in r["docs"]:
            print("    %-18s %s" % (d["code"], d["title"]))
        if r["diffs"]:
            print("  ATTENTION : %d code(s) n'ont pas le même nombre de passages que dans LibreQDA (voir le rapport)" % r["diffs"])
        for w in r["warnings"]:
            print("  ATTENTION : " + w)
        print()
        if r["single"]:
            print("Fichier unique : %s" % r["single"])
            print("                 (s'ouvre dans adoq QDA ; QDA-md : « Ouvrir un projet adoq QDA (.qda.md)… »)")
        if r["dossier"]:
            print("Dossier        : %s" % r["dossier"])
            print("                 (arbre.md + donnees%s ; s'ouvre dans QDA-md)" % os.sep)
        print("Rapport        : %s" % r["rapport"])
    except SystemExit as e:
        print("\nErreur : %s" % e)
        code = 1
    except Exception as e:
        import traceback
        traceback.print_exc()
        print("\nErreur inattendue : %s" % e)
        code = 2
    if not a.sans_pause:
        try:
            input("\nAppuyez sur Entrée pour fermer cette fenêtre.")
        except EOFError:
            pass
    return code


if __name__ == "__main__":
    sys.exit(main())
