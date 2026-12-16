#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
qdamd-refi — convertisseur aller et retour entre le format qda.md (version 1)
et le standard d'échange REFI-QDA (projet .qdpx, schéma Project.xsd 1.0).

  python qdamd_refi.py projet.qda.md          -> projet.qdpx + projet.qdc (livre de codes)
  python qdamd_refi.py livre.qdc              -> livre.qda.md (arbre de codes seul)
  python qdamd_refi.py dossier-du-projet      -> dossier-du-projet.qdpx
  python qdamd_refi.py projet.qdpx            -> projet.qda.md + projet/ (dossier)

Python 3.8+, bibliothèque standard seulement.
Licence : EUPL-1.2. © 2026 Grégoire Lits, UCLouvain (MiiL).
"""

import argparse
import datetime as _dt
import hashlib
import json
import os
import random
import re
import string
import sys
import unicodedata
import uuid
import zipfile
import xml.etree.ElementTree as ET

VERSION = "0.3.1"
OUTIL = "qdamd-refi"
NS = "urn:QDA-XML:project:1.0"
Q = "{%s}" % NS
NS_QDC = "urn:QDA-XML:codebook:1.0"
QC = "{%s}" % NS_QDC
ET.register_namespace("", NS)

GUID_NS = uuid.UUID("6f1c3b0e-6a4e-5b8a-9d2e-0b9a1d7e4c21")
STRUCTURE = "qdamd/structure.json"

SECTIONS_CONNUES = {
    "Arbre de codes": "arbre",
    "Mémos des codes": "memos",
    "Décisions de consensus": "consensus",
    "Journal de l'arbre de codes": "journal",
}
ORDRE_SECTIONS = ["arbre", "memos", "consensus", "journal"]

RE_CODE = re.compile(r"^(?P<ind>[ \t]*)- (?:(?P<label>.*?)\s+)?#(?P<id>[\w-]+)\s*$")
RE_CHAMP = re.compile(r"^([^\s>#\-][^:]*?)::\s?(.*)$")
RE_ENCADRE = re.compile(r"^> ?\[!([\w-]+)\]([-+]?)(.*)$")
RE_DOC_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
RE_PARA_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")
RE_RGB = re.compile(r"^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{3})$")
RESERVES = {"arbre", "con", "prn", "aux", "nul"} | {"com%d" % i for i in range(1, 10)} | \
           {"lpt%d" % i for i in range(1, 10)}
PROTEGER = set("#>-+*=|`~<[!^%\\")
ESPACES = " \t\r\n\f\v"
BLANCS_EN_PLUS = "\u2060\ufeff"  # comme normSpaces d'adoq QDA : \s, insécables, gluon, BOM
PERDU = "\u25a1"                   # □ : remplace U+FFFD (caractère perdu par le logiciel d'origine)


def est_blanc(ch):
    return ch.isspace() or ch in BLANCS_EN_PLUS


class ErreurConversion(Exception):
    pass


# ---------------------------------------------------------------------------
# Outils communs
# ---------------------------------------------------------------------------

def guid(*parts):
    return str(uuid.uuid5(GUID_NS, "|".join(str(p) for p in parts)))


def maintenant_iso():
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sans_accents(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def slug(s, permis="a-z0-9_-", vide=""):
    s = sans_accents(s).lower()
    s = re.sub(r"[^%s]+" % permis, "-", s)
    s = re.sub(r"-{2,}", "-", s).strip("-._")
    return s or vide


def unique(base, pris, maxlen=64):
    """Rend `base` unique dans `pris` (comparaison sans casse) et l'y ajoute."""
    cand, n = base, 2
    while cand.lower() in pris:
        suf = "-%d" % n
        cand = base[:maxlen - len(suf)] + suf
        n += 1
    pris.add(cand.lower())
    return cand


def proteger_texte(t):
    if not t:
        return t
    if t[0] in PROTEGER or re.match(r"^\d+[.)]", t) or t.startswith("****"):
        return "\\" + t
    return t


def deproteger(t):
    return t[1:] if t.startswith("\\") else t


def valeur_yaml(v):
    v = str(v).replace("\n", " ").strip()
    if ": " in v or v.startswith("#") or '"' in v or v.endswith(":"):
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return v


def lire_yaml_valeur(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] == '"':
        return v[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    if len(v) >= 2 and v[0] == v[-1] == "'":
        return v[1:-1].replace("''", "'")
    return v


def occurrences(texte, citation):
    """Positions des occurrences selon le § 9.2 (reprise un caractère après)."""
    res, i = [], texte.find(citation)
    while i >= 0 and citation:
        res.append(i)
        i = texte.find(citation, i + 1)
    return res


def chemin_libre(chemin):
    """Ne jamais écraser : ajoute (2), (3)… si besoin."""
    if not os.path.exists(chemin):
        return chemin
    base, ext = chemin, ""
    for e in (".qda.md", ".qdpx", ".md"):
        if chemin.endswith(e):
            base, ext = chemin[:-len(e)], e
            break
    n = 2
    while os.path.exists("%s (%d)%s" % (base, n, ext)):
        n += 1
    return "%s (%d)%s" % (base, n, ext)


def ecrire_tout_ou_rien(chemin, donnees):
    tmp = chemin + ".tmp-%d" % os.getpid()
    try:
        with open(tmp, "wb") as f:
            f.write(donnees)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, chemin)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


class Rapport:
    def __init__(self):
        self.bilan, self.alertes, self.notes = [], [], []
        self.sorties_plus = []
        self.conformite = None

    def b(self, s):
        self.bilan.append(s)

    def a(self, s):
        self.alertes.append(s)

    def n(self, s):
        self.notes.append(s)

    def texte(self, titre, entree, sorties):
        L = ["# Rapport de conversion — %s" % titre, "",
             "- outil : %s %s" % (OUTIL, VERSION),
             "- date : %s" % _dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
             "- entrée : `%s`" % entree]
        for s in sorties:
            L.append("- sortie : `%s`" % s)
        L += ["", "## Bilan", ""] + ["- " + s for s in self.bilan]
        L += ["", "## À vérifier", ""] + (["- " + s for s in self.alertes] or ["- rien à signaler"])
        if self.conformite:
            quoi, err, av = self.conformite
            L += ["", "## Conformité au format qda.md 1 (%s)" % quoi, ""]
            L.append("- %d erreur(s), %d avertissement(s)" % (len(err), len(av)))
            for titre_, lst in (("Erreurs", err), ("Avertissements", av)):
                if lst:
                    L += ["", "### " + titre_, ""] + ["- " + x for x in lst[:50]]
                    if len(lst) > 50:
                        L.append("- … et %d autre(s)" % (len(lst) - 50))
        if self.notes:
            L += ["", "## Remarques", ""] + ["- " + s for s in self.notes]
        return "\n".join(L) + "\n"


# ---------------------------------------------------------------------------
# Modèle et lecture du format qda.md
# ---------------------------------------------------------------------------
#
# projet = {header: [lignes brutes], marque: 'spec' (format: qda.md 1) | 'ancienne' (qda-format: 1),
#           sections: [{type, titre, lignes|codes|memos}], docs: [doc]}
# code   = {id, label, champs: [(k, v)], definition: [lignes], libres: [lignes], enfants: [code]}
# doc    = {titre, code, champs: [(k, v)], encadres: [enc], paras: [para]}
# enc    = {type, entete (ligne brute), lignes: [contenu sans '> ']}
# para   = {id, champs: [(k, v)], texte, codages: [cod], encadres: [enc]}
# cod    = {codes, codeur, citation|None, occ, brut} ou {brut, illisible: True}

def lire_entete_yaml(lignes, i0=0):
    if i0 >= len(lignes) or lignes[i0].strip() != "---":
        return None, i0
    for j in range(i0 + 1, len(lignes)):
        if lignes[j].strip() == "---":
            return lignes[i0 + 1:j], j + 1
    return None, i0


def dict_yaml(lignes):
    d = {}
    for l in lignes or []:
        if ":" in l:
            k, v = l.split(":", 1)
            d[k.strip()] = lire_yaml_valeur(v)
    return d


def texte_md(chemin):
    with open(chemin, "rb") as f:
        b = f.read()
    if b.startswith(b"\xef\xbb\xbf"):
        b = b[3:]
    return b.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")


def reunir_dossier(dossier):
    """§ 2.3 : arbre.md + donnees/*.md -> texte du fichier unique."""
    arbre = os.path.join(dossier, "arbre.md")
    if not os.path.isfile(arbre):
        raise ErreurConversion("Le dossier %s ne contient pas d'arbre.md." % dossier)
    tete = texte_md(arbre).rstrip("\n")
    blocs = []
    dd = os.path.join(dossier, "donnees")
    if os.path.isdir(dd):
        noms = sorted((n for n in os.listdir(dd) if n.lower().endswith(".md") and not n.startswith(".")
                       and not n.startswith("extraits_") and not n.startswith("fusion_")),
                      key=lambda n: n.lower())
        for n in noms:
            t = texte_md(os.path.join(dd, n))
            ent, i = lire_entete_yaml(t.split("\n"))
            if ent is None:
                continue
            reste = "\n".join(t.split("\n")[i:]).strip("\n")
            blocs.append(reste)
    return tete + "\n\n# Documents\n\n" + "\n\n".join(blocs) + "\n"


def texte_projet(chemin):
    if os.path.isdir(chemin):
        return reunir_dossier(chemin)
    if os.path.basename(chemin).lower() == "arbre.md":
        return reunir_dossier(os.path.dirname(os.path.abspath(chemin)))
    return texte_md(chemin)


def lire_qdamd(chemin):
    return analyser_qdamd(texte_projet(chemin))


def analyser_qdamd(texte):
    lignes = texte.split("\n")
    ent, i = lire_entete_yaml(lignes)
    if ent is None:
        raise ErreurConversion("Pas d'en-tête YAML : ce fichier n'est pas un projet qda.md.")
    meta = dict_yaml(ent)
    if meta.get("qda-format", "").strip() == "1":
        marque = "ancienne"
    elif meta.get("format", "").strip() == "qda.md 1":
        marque = "spec"
    else:
        raise ErreurConversion(
            "L'en-tête ne déclare pas le format qda.md 1 (« qda-format: 1 » ou « format: qda.md 1 »). "
            "Convertissez d'abord le projet avec adoq QDA ou QDA-md.")
    if not meta.get("id"):
        raise ErreurConversion("L'en-tête du projet n'a pas d'identifiant (id).")
    projet = {"header": ent, "meta": meta, "marque": marque, "preambule": [], "sections": [], "docs": []}
    try:
        idoc = lignes.index("# Documents", i)
    except ValueError:
        idoc = len(lignes)
    partie = lignes[i:idoc]
    # Sections
    cur = None
    for l in partie:
        if l.startswith("# "):
            cur = {"titre": l[2:].strip(), "brut": []}
            projet["sections"].append(cur)
        elif cur is None:
            projet["preambule"].append(l)
        else:
            cur["brut"].append(l)
    projet["preambule"] = rogner(projet["preambule"])
    for s in projet["sections"]:
        s["type"] = SECTIONS_CONNUES.get(s["titre"], "inconnue")
        if s["type"] == "arbre":
            s["codes"], s["libres"] = analyser_arbre(s["brut"])
        elif s["type"] == "memos":
            s["memos"] = analyser_memos(s["brut"])
        else:
            s["lignes"] = rogner(s["brut"])
    if not any(s["type"] == "arbre" for s in projet["sections"]):
        projet["sections"].insert(0, {"type": "arbre", "titre": "Arbre de codes", "codes": [], "libres": []})
    projet["docs"] = analyser_documents(lignes[idoc + 1:])
    return projet


def rogner(lignes):
    a, b = 0, len(lignes)
    while a < b and not lignes[a].strip():
        a += 1
    while b > a and not lignes[b - 1].strip():
        b -= 1
    return [l.rstrip() for l in lignes[a:b]]


def analyser_arbre(brut):
    racine = []
    pile = []  # (indentation, code)
    libres = []
    dernier = None
    for l in brut:
        if not l.strip():
            continue
        lx = l.replace("\t", "  ")
        m = RE_CODE.match(lx)
        if m:
            ind = len(m.group("ind"))
            c = {"id": m.group("id"), "label": (m.group("label") or "").strip(),
                 "champs": [], "definition": [], "libres": [], "enfants": []}
            while pile and pile[-1][0] >= ind:
                pile.pop()
            (pile[-1][1]["enfants"] if pile else racine).append(c)
            pile.append((ind, c))
            dernier = c
            continue
        s = lx.strip()
        if dernier is not None and s.startswith(">"):
            dernier["definition"].append(s[1:][1:] if s[1:2] == " " else s[1:])
        elif dernier is not None and RE_CHAMP.match(s) and not dernier["definition"]:
            k, v = RE_CHAMP.match(s).groups()
            dernier["champs"].append((k.strip(), v.strip()))
        else:
            libres.append(l.rstrip())
    return racine, libres


def analyser_memos(brut):
    memos, cur = [], None
    for l in brut:
        if l.startswith("## "):
            m = re.match(r"^## (?:(.*?)\s+)?#([\w-]+)\s*$", l)
            if m:
                cur = {"id": m.group(2), "label": (m.group(1) or "").strip(), "lignes": []}
                memos.append(cur)
                continue
        if cur is not None:
            cur["lignes"].append(l.rstrip())
    for m in memos:
        m["lignes"] = rogner(m["lignes"])
    return memos


def lire_encadre(lignes, i):
    entete = lignes[i].rstrip()
    m = RE_ENCADRE.match(entete)
    enc = {"type": m.group(1).lower(), "entete": entete, "lignes": []}
    i += 1
    while i < len(lignes) and lignes[i].startswith(">"):
        l = lignes[i].rstrip()
        enc["lignes"].append(l[2:] if l.startswith("> ") else l[1:])
        i += 1
    return enc, i


def analyser_documents(lignes):
    docs = []
    i, n = 0, len(lignes)
    while i < n:
        l = lignes[i]
        if not l.startswith("## "):
            i += 1
            continue
        doc = {"titre": l[3:].strip(), "code": None, "champs": [], "encadres": [], "paras": []}
        docs.append(doc)
        i += 1
        while i < n and lignes[i].strip() and RE_CHAMP.match(lignes[i].strip()):
            k, v = RE_CHAMP.match(lignes[i].strip()).groups()
            if k.strip() == "document" and doc["code"] is None:
                doc["code"] = v.strip()
            else:
                doc["champs"].append((k.strip(), v.strip()))
            i += 1
        # encadrés du document
        while i < n and not lignes[i].startswith("### ") and not lignes[i].startswith("## "):
            if RE_ENCADRE.match(lignes[i]):
                enc, i = lire_encadre(lignes, i)
                doc["encadres"].append(enc)
            else:
                i += 1
        # paragraphes
        while i < n and lignes[i].startswith("### "):
            p = {"id": lignes[i][4:].strip(), "champs": [], "texte": "", "codages": [], "encadres": []}
            doc["paras"].append(p)
            i += 1
            while i < n and lignes[i].strip() and RE_CHAMP.match(lignes[i].strip()) \
                    and not lignes[i].startswith(">"):
                k, v = RE_CHAMP.match(lignes[i].strip()).groups()
                p["champs"].append((k.strip(), v.strip()))
                i += 1
            textes = []
            while i < n and not lignes[i].startswith("#"):
                li = lignes[i]
                if RE_ENCADRE.match(li):
                    enc, i = lire_encadre(lignes, i)
                    if enc["type"] == "codage":
                        p["entete_codage"] = enc["entete"]
                        for c in enc["lignes"]:
                            if c.strip():
                                p["codages"].append(analyser_codage("> " + c))
                    else:
                        p["encadres"].append(enc)
                    continue
                if li.strip() and not p["codages"] and not p["encadres"]:
                    textes.append(li.strip())
                i += 1
            p["texte"] = " ".join(deproteger(t) if k == 0 else t for k, t in enumerate(textes))
    return docs


def analyser_codage(ligne):
    """Lecture tolérante, alignée sur parseCodingLine d'adoq QDA : codeur en majuscules (@OA),
    blancs souples, « » sans espaces intérieures, guillemets droits, casse de (paragraphe entier)."""
    m = re.match(r"^>\s*[-*]\s+(.*)$", ligne)
    if not m:
        return {"brut": ligne, "illisible": True}
    rest = m.group(1).strip()
    codes = []
    while True:
        t = re.match(r"^#([^\s#@]+)\s*", rest)
        if not t:
            break
        codes.append(t.group(1))
        rest = rest[t.end():]
    cm = re.match(r"^@(\S+?)\s*:\s*(.*)$", rest)
    if not codes or not cm:
        return {"brut": ligne, "illisible": True}
    codeur, q = cm.group(1), cm.group(2).strip()
    if re.match(r"^\((paragraphe entier|réponse entière)\)$", q, re.I):
        return {"codes": codes, "codeur": codeur, "citation": None, "occ": 1, "brut": ligne}
    occ = 1
    om = re.search(r"\s*\[([1-9]\d*)\]$", q)
    if om:
        occ = int(om.group(1))
        q = q[:om.start()].strip()
    if len(q) >= 2 and q[0] == "«" and q[-1] == "»":
        cit = re.sub(r"[\s\u00a0\u202f]$", "", re.sub(r"^[\s\u00a0\u202f]", "", q[1:-1]))
    elif len(q) >= 2 and q[0] == q[-1] == '"':
        cit = q[1:-1]
    else:
        return {"brut": ligne, "illisible": True}
    if not cit:
        return {"brut": ligne, "illisible": True}
    return {"codes": codes, "codeur": codeur, "citation": cit, "occ": occ, "brut": ligne}


def iter_codes(codes, parent=None):
    for c in codes:
        yield c, parent
        yield from iter_codes(c["enfants"], c)


def section(projet, type_):
    for s in projet["sections"]:
        if s["type"] == type_:
            return s
    return None


def locuteurs_doc(doc):
    res = {}
    for e in doc["encadres"]:
        if e["type"] == "locuteurs":
            for l in e["lignes"]:
                if l.startswith("- "):
                    parts = [x.strip() for x in l[2:].split("::")]
                    res[parts[0]] = {"role": parts[1] if len(parts) > 1 else "autre",
                                     "carac": parts[2] if len(parts) > 2 else ""}
    return res


def memo_encadre(encadres, type_="memo"):
    for e in encadres:
        if e["type"] == type_:
            return "\n".join("" if l == "" else l for l in e["lignes"]).strip()
    return ""


# ---------------------------------------------------------------------------
# Écriture du format qda.md
# ---------------------------------------------------------------------------

def ecrire_encadre(enc):
    return [enc["entete"]] + [("> " + l) if l else ">" for l in enc["lignes"]]


def ligne_codage(c):
    if c.get("brut") and not c.get("modifie"):
        return c["brut"]
    tags = " ".join("#" + x for x in c["codes"])
    if c["citation"] is None:
        return "> - %s @%s : (paragraphe entier)" % (tags, c["codeur"])
    occ = " [%d]" % c["occ"] if c["occ"] > 1 else ""
    return "> - %s @%s : « %s »%s" % (tags, c["codeur"], c["citation"], occ)


def ecrire_arbre(codes, prof=0):
    L = []
    for c in codes:
        ind = "  " * prof
        L.append("%s- %s #%s" % (ind, c["label"], c["id"]) if c["label"] else "%s- #%s" % (ind, c["id"]))
        for k, v in c["champs"]:
            L.append("%s  %s:: %s" % (ind, k, v))
        for d in c["definition"]:
            L.append(("%s  > %s" % (ind, d)) if d else "%s  >" % ind)
        L.extend(ecrire_arbre(c["enfants"], prof + 1))
    return L


def ecrire_qdamd(projet):
    L = ["---"] + projet["header"] + ["---", ""]
    if projet["preambule"]:
        L += projet["preambule"] + [""]
    for s in projet["sections"]:
        L.append("# " + s["titre"])
        if s["type"] == "arbre":
            corps = ecrire_arbre(s["codes"]) + s.get("libres", [])
            if corps:
                L += [""] + corps
        elif s["type"] == "memos":
            for m in s["memos"]:
                L += ["", ("## %s #%s" % (m["label"], m["id"])) if m["label"] else "## #%s" % m["id"]]
                if m["lignes"]:
                    L += [""] + m["lignes"]
        else:
            if s["lignes"]:
                L += [""] + s["lignes"]
        L.append("")
    L += ["# Documents", ""]
    blocs = []
    for d in projet["docs"]:
        blocs.append("\n".join(ecrire_doc(d)))
    texte = "\n".join(L) + "\n" + "\n\n".join(blocs)
    return texte.rstrip("\n") + "\n"


def ecrire_doc(d):
    elems = [["## " + d["titre"], "document:: " + d["code"]] + ["%s:: %s" % kv for kv in d["champs"]]]
    for e in d["encadres"]:
        elems.append(ecrire_encadre(e))
    for p in d["paras"]:
        elems.append(["### " + p["id"]] + ["%s:: %s" % kv for kv in p["champs"]])
        elems.append([proteger_texte(p["texte"])])
        if p["codages"]:
            elems.append([p.get("entete_codage", "> [!codage]-")] + [ligne_codage(c) for c in p["codages"]])
        for e in p["encadres"]:
            elems.append(ecrire_encadre(e))
    out = []
    for k, e in enumerate(elems):
        if k:
            out.append("")
        out.extend(e)
    return out


def libelle_conforme(nom):
    """§ 6.1 : un libellé peut contenir « # » suivi d'une espace ou d'un nombre seul (« Thème #2 ») ;
    tout autre « # » serait lu comme un identifiant de code et devient « ＃ »."""
    return re.sub(r"#(?!\s|\d+(?:\s|$))", "＃", nom.replace("\n", " ").strip())


def nom_locuteur(n):
    """§ 5.6 : sans « :: », ni « ; », ni retour à la ligne (remplacés par une virgule)."""
    return re.sub(r"\s+", " ", n.replace("::", ",").replace(";", ",")).strip()


def ligne_marque(marque):
    """§ 4.1 : « format: qda.md 1 ». L'ancienne marque (premier brouillon) seulement sur demande."""
    return "qda-format: 1" if marque == "ancienne" else "format: qda.md 1"


def marquer(header, marque):
    out, vu = [], False
    for l in header:
        if l.startswith("qda-format:") or l.startswith("format:"):
            if not vu:
                out.append(ligne_marque(marque))
            vu = True
        else:
            out.append(l)
    return out if vu else [ligne_marque(marque)] + out


def decouper(texte_unique, pid, marque):
    """§ 2.3 : fichier unique -> {chemin relatif: texte}."""
    lignes = texte_unique.split("\n")
    idoc = lignes.index("# Documents")
    arbre = "\n".join(lignes[:idoc]).rstrip("\n") + "\n"
    files = {"arbre.md": arbre}
    reste = lignes[idoc + 1:]
    blocs, cur = [], None
    for l in reste:
        if l.startswith("## "):
            cur = [l]
            blocs.append(cur)
        elif cur is not None:
            cur.append(l)
    tete = ligne_marque(marque)
    vus = set()
    for b in blocs:
        code = None
        for l in b[1:3]:
            if l.startswith("document:: "):
                code = l[len("document:: "):].strip()
        if code is None or code.lower() in vus:
            raise ErreurConversion("Découpage impossible : code de document absent ou en double (%s)." % code)
        vus.add(code.lower())
        corps = "\n".join(b).rstrip("\n")
        files["donnees/%s.md" % code] = "---\n%s\nprojet: %s\n---\n\n%s\n" % (tete, pid, corps)
    return files


# ---------------------------------------------------------------------------
# qda.md -> REFI-QDA
# ---------------------------------------------------------------------------

def sub(parent, tag, attrs=None, text=None):
    e = ET.SubElement(parent, Q + tag, {k: str(v) for k, v in (attrs or {}).items() if v is not None})
    if text is not None:
        e.text = text
    return e


def variable_iramuteq(tok):
    tok = tok.lstrip("*")
    if "_" in tok:
        a, b = tok.split("_", 1)
        return a, b
    return tok, "oui"


def vers_qdpx(projet, sortie, opts, rapport):
    pid = projet["meta"]["id"]
    titre = projet["meta"].get("titre") or pid
    quand = maintenant_iso()
    arbre = section(projet, "arbre")
    memos = section(projet, "memos")
    memos_par_id = {m["id"]: m for m in (memos["memos"] if memos else [])}

    # Codes de l'arbre, puis codes utilisés hors arbre
    codes_arbre = {c["id"].lower(): c for c, _ in iter_codes(arbre["codes"])}
    hors_arbre = []
    codeurs = []
    for d in projet["docs"]:
        for p in d["paras"]:
            for c in p["codages"]:
                if c.get("illisible"):
                    continue
                if c["codeur"] not in codeurs:
                    codeurs.append(c["codeur"])
                for x in c["codes"]:
                    if x.lower() not in codes_arbre and x.lower() not in [h.lower() for h in hors_arbre]:
                        hors_arbre.append(x)
    if not codeurs:
        codeurs.append(opts.codeur)
    g_user = {c: guid(pid, "user", c) for c in codeurs}
    g_code = {}
    for c, _ in iter_codes(arbre["codes"]):
        g_code[c["id"].lower()] = guid(pid, "code", c["id"].lower())
    for h in hors_arbre:
        g_code[h.lower()] = guid(pid, "code", h.lower())
    if hors_arbre:
        rapport.a("%d code(s) utilisés hors de l'arbre, ajoutés à la racine du livre de codes : %s"
                  % (len(hors_arbre), ", ".join("#" + h for h in hors_arbre)))

    root = ET.Element(Q + "Project", {
        "name": titre, "origin": "%s %s (qda.md 1)" % (OUTIL, VERSION),
        "creatingUserGUID": g_user[codeurs[0]], "creationDateTime": quand,
        "modifiedDateTime": quand})
    users = sub(root, "Users")
    for c in codeurs:
        sub(users, "User", {"guid": g_user[c], "name": c, "id": c})

    notes = []  # (guid, nom, texte)

    def note(cle, nom, texte):
        g = guid(pid, "note", cle)
        notes.append((g, nom, texte))
        return g

    cb = sub(root, "CodeBook")
    ccodes = sub(cb, "Codes")

    def code_xml(parent, c):
        e = sub(parent, "Code", {"guid": g_code[c["id"].lower()], "name": c["label"] or c["id"],
                                 "isCodable": "false" if dict(c["champs"]).get("codable") == "non" else "true",
                                 "color": dict(c["champs"]).get("couleur") if RE_RGB.match(
                                     dict(c["champs"]).get("couleur", "")) else None})
        if c["definition"]:
            sub(e, "Description", text="\n".join(c["definition"]))
        m = memos_par_id.get(c["id"])
        if m and m["lignes"]:
            g = note("memo-code|" + c["id"].lower(), "Mémo · %s" % (c["label"] or c["id"]),
                     "\n".join(l[1:] if l.startswith("\\#") else l for l in m["lignes"]))
            sub(e, "NoteRef", {"targetGUID": g})
        for enf in c["enfants"]:
            code_xml(e, enf)

    for c in arbre["codes"]:
        code_xml(ccodes, c)
    for h in hors_arbre:
        sub(ccodes, "Code", {"guid": g_code[h.lower()], "name": h, "isCodable": "true"})
    if not len(ccodes):
        cb.remove(ccodes)
        root.remove(cb)

    # Variables
    variables = {}  # nom -> guid

    def var(nom):
        if nom not in variables:
            variables[nom] = guid(pid, "var", nom)
        return variables[nom]

    sources_el = []   # éléments TextSource
    cas_el = []       # (guid, nom, [(var, val)], source guid)
    fichiers = {}     # chemin dans le zip -> texte
    sets = []         # (guid, nom, [source guids], [note guids])
    structure_docs = []
    n_sel = n_cod = n_orph = n_ill = 0

    for d in projet["docs"]:
        mode = opts.unite
        if mode == "auto":
            mode = "paragraphe" if any(k == "variables" for p in d["paras"] for k, _ in p["champs"]) \
                else "document"
        locs = locuteurs_doc(d)
        meta_champs = []
        for e in d["encadres"]:
            if e["type"] == "meta":
                for l in e["lignes"]:
                    m = RE_CHAMP.match(l.strip())
                    if m:
                        meta_champs.append((m.group(1).strip(), m.group(2).strip()))
        meta_champs = d["champs"] + meta_champs
        memo_doc = memo_encadre(d["encadres"])
        sd = {"code": d["code"], "titre": d["titre"], "mode": mode, "champs": d["champs"],
              "encadres": d["encadres"], "paras": []}
        structure_docs.append(sd)

        # Découpage en sources : une pour le document, ou une par paragraphe
        if mode == "document":
            groupes = [(d["titre"], d["paras"])]
        else:
            groupes = [(p["id"], [p]) for p in d["paras"]]
        guids_sources = []
        for gi, (nom, paras) in enumerate(groupes):
            gs = guid(pid, "source", d["code"], gi if mode == "document" else paras[0]["id"])
            guids_sources.append(gs)
            morceaux, pos = [], 0
            src = ET.Element(Q + "TextSource", {
                "guid": gs, "name": nom, "plainTextPath": "internal://%s.txt" % gs,
                "creatingUser": g_user[codeurs[0]], "creationDateTime": quand})
            sels, nref, vvals = [], [], []
            for p in paras:
                loc = dict(p["champs"]).get("locuteur")
                prefixe = "%s: " % loc if (loc and mode == "document" and opts.prefixe_locuteurs) else ""
                if morceaux:
                    morceaux.append("\n")
                    pos += 1
                debut = pos + len(prefixe)
                morceaux.append(prefixe + p["texte"])
                pos += len(prefixe) + len(p["texte"])
                sp = {"id": p["id"], "champs": p["champs"], "encadres": p["encadres"],
                      "entete_codage": p.get("entete_codage"), "source": gs, "debut": debut,
                      "prefixe": len(prefixe), "bruts": []}
                sd["paras"].append(sp)
                # Codages
                for k, c in enumerate(p["codages"]):
                    if c.get("illisible"):
                        n_ill += 1
                        sp["bruts"].append([k, c["brut"]])
                        rapport.a("%s · %s : ligne de codage illisible, gardée seulement dans la structure "
                                  "qda.md du .qdpx : `%s`" % (d["code"], p["id"], c["brut"]))
                        continue
                    if c["citation"] is None:
                        a, b = 0, len(p["texte"])
                        nom_sel = p["texte"][:120]
                    else:
                        occ = occurrences(p["texte"], c["citation"])
                        if len(occ) < c["occ"]:
                            n_orph += 1
                            sp["bruts"].append([k, c["brut"]])
                            rapport.a("%s · %s : citation orpheline non exportée : `%s`"
                                      % (d["code"], p["id"], c["brut"]))
                            continue
                        a = occ[c["occ"] - 1]
                        b = a + len(c["citation"])
                        nom_sel = c["citation"]
                    gsel = guid(pid, "sel", d["code"], p["id"], k)
                    sel = ET.Element(Q + "PlainTextSelection", {
                        "guid": gsel, "name": nom_sel, "startPosition": str(debut + a),
                        "endPosition": str(debut + b), "creatingUser": g_user[c["codeur"]],
                        "creationDateTime": quand})
                    for x in c["codes"]:
                        cod = sub(sel, "Coding", {"guid": guid(gsel, x.lower()),
                                                  "creatingUser": g_user[c["codeur"]],
                                                  "creationDateTime": quand})
                        sub(cod, "CodeRef", {"targetGUID": g_code[x.lower()]})
                        n_cod += 1
                    sels.append(sel)
                    n_sel += 1
                # Mémo de paragraphe : sélection du paragraphe entier, sans codage
                mp = memo_encadre(p["encadres"])
                if mp:
                    gn = note("memo-para|%s|%s" % (d["code"], p["id"]), "Mémo · %s" % p["id"], mp)
                    gsel = guid(pid, "sel-memo", d["code"], p["id"])
                    sel = ET.Element(Q + "PlainTextSelection", {
                        "guid": gsel, "name": "Mémo · %s" % p["id"], "startPosition": str(debut),
                        "endPosition": str(debut + len(p["texte"])), "creationDateTime": quand})
                    sub(sel, "NoteRef", {"targetGUID": gn})
                    sels.append(sel)
                # Variables du paragraphe (sources par paragraphe)
                if mode == "paragraphe":
                    for kk, vv in meta_champs:
                        vvals.append((kk, vv))
                    if loc:
                        vvals.append(("locuteur", loc))
                        for cc in (locs.get(loc, {}).get("carac") or "").split(";"):
                            if ":" in cc:
                                a1, b1 = cc.split(":", 1)
                                vvals.append((a1.strip(), b1.strip()))
                    for tok in dict(p["champs"]).get("variables", "").split():
                        vvals.append(variable_iramuteq(tok))
            texte_source = "".join(morceaux)
            fichiers["sources/%s.txt" % gs] = texte_source
            sd.setdefault("empreintes", {})[gs] = hashlib.sha256(texte_source.encode("utf-8")).hexdigest()
            if mode == "document":
                for kk, vv in meta_champs:
                    vvals.append((kk, vv))
                if d["encadres"] and memo_doc:
                    gn = note("memo-doc|" + d["code"], "Mémo · %s" % d["titre"], memo_doc)
                    nref.append(gn)
            for s in sels:
                src.append(s)
            for gn in nref:
                sub(src, "NoteRef", {"targetGUID": gn})
            vus = set()
            for kk, vv in vvals:
                if not kk or (kk, vv) in vus:
                    continue
                vus.add((kk, vv))
                ve = sub(src, "VariableValue")
                sub(ve, "VariableRef", {"targetGUID": var(kk)})
                sub(ve, "TextValue", text=vv)
            sources_el.append(src)
            if mode == "document":
                for nom_l, info in locs.items():
                    vv_c = [("locuteur", nom_l), ("rôle", info["role"])]
                    for cc in (info.get("carac") or "").split(";"):
                        if ":" in cc:
                            a1, b1 = cc.split(":", 1)
                            vv_c.append((a1.strip(), b1.strip()))
                    cas_el.append((guid(pid, "case", d["code"], nom_l), "%s — %s" % (nom_l, d["titre"]),
                                   vv_c, gs))
        if mode == "paragraphe":
            nn = []
            if memo_doc:
                nn.append(note("memo-doc|" + d["code"], "Mémo · %s" % d["titre"], memo_doc))
            sets.append((guid(pid, "set", d["code"]), d["titre"], guids_sources, nn))
            rapport.n("Document %s : une source par paragraphe (%d), réunies dans l'ensemble « %s »."
                      % (d["code"], len(guids_sources), d["titre"]))
        else:
            rapport.n("Document %s : une source (%d paragraphes)." % (d["code"], len(d["paras"])))

    for _, _, vv_c, _ in cas_el:
        for k, _ in vv_c:
            var(k)
    if variables:
        ve = sub(root, "Variables")
        for nom, g in variables.items():
            sub(ve, "Variable", {"guid": g, "name": nom, "typeOfVariable": "Text"})
    if cas_el:
        ce = sub(root, "Cases")
        for g, nom, vv_c, gs in cas_el:
            c_el = sub(ce, "Case", {"guid": g, "name": nom})
            for k, v in vv_c:
                ve = sub(c_el, "VariableValue")
                sub(ve, "VariableRef", {"targetGUID": var(k)})
                sub(ve, "TextValue", text=v)
            sub(c_el, "SourceRef", {"targetGUID": gs})
    if sources_el:
        se = sub(root, "Sources")
        for s in sources_el:
            se.append(s)
    # Notes du projet : journal, consensus
    g_proj_notes = []
    for typ, nom in (("journal", "Journal de l'arbre de codes"), ("consensus", "Décisions de consensus")):
        s = section(projet, typ)
        if s and s["lignes"]:
            g_proj_notes.append(note("projet|" + typ, nom, "\n".join(s["lignes"])))
    if notes:
        ne = sub(root, "Notes")
        for g, nom, t in notes:
            n_el = sub(ne, "Note", {"guid": g, "name": nom, "creatingUser": g_user[codeurs[0]],
                                    "creationDateTime": quand})
            sub(n_el, "PlainTextContent", text=t)
    if sets:
        st = sub(root, "Sets")
        for g, nom, srcs, nn in sets:
            s_el = sub(st, "Set", {"guid": g, "name": nom})
            for x in srcs:
                sub(s_el, "MemberSource", {"targetGUID": x})
            for x in nn:
                sub(s_el, "MemberNote", {"targetGUID": x})
    desc = projet["meta"].get("description")
    if desc:
        sub(root, "Description", text=desc)
    for g in g_proj_notes:
        sub(root, "NoteRef", {"targetGUID": g})

    if hasattr(ET, "indent"):  # Python 3.9+
        ET.indent(root, space="  ")
    xml = b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="utf-8")
    structure = None
    if opts.structure:
        structure = {
            "outil": OUTIL, "version": VERSION, "format": "qda.md 1", "projet": pid,
            "header": projet["header"], "marque": projet["marque"], "preambule": projet["preambule"],
            "sections": [{"type": s["type"], "titre": s["titre"], "lignes": s.get("lignes"),
                          "libres": s.get("libres"),
                          "ordre": [m["id"] for m in s["memos"]] if s["type"] == "memos" else None}
                         for s in projet["sections"]],
            "codes": {g_code[c["id"].lower()]: {"id": c["id"], "label": c["label"], "champs": c["champs"]}
                      for c, _ in iter_codes(arbre["codes"])},
            "hors_arbre": [g_code[h.lower()] for h in hors_arbre],
            "codeurs": {g: c for c, g in g_user.items()},
            "notes_projet": g_proj_notes,
            "documents": structure_docs,
        }
    tmp = sortie + ".tmp-%d" % os.getpid()
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("project.qde", xml)
            for chemin, t in fichiers.items():
                z.writestr(chemin, t.encode("utf-8"))
            if structure:
                z.writestr(STRUCTURE, json.dumps(structure, ensure_ascii=False, indent=1).encode("utf-8"))
        os.replace(tmp, sortie)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    if opts.qdc:
        cb_el = root.find(Q + "CodeBook")
        if cb_el is None:
            rapport.a("Arbre de codes vide : pas de livre de codes .qdc.")
        else:
            fqdc = chemin_libre(sortie[:-5] + ".qdc" if sortie.endswith(".qdpx") else sortie + ".qdc")
            ecrire_tout_ou_rien(fqdc, livre_qdc(cb_el, "%s %s (qda.md 1)" % (OUTIL, VERSION)))
            rapport.sorties_plus.append(fqdc)
            rapport.n("Livre de codes REFI-QDA (.qdc) : mêmes codes et GUID que le .qdpx ; les mémos des "
                      "codes n'y figurent pas (le format .qdc ne prévoit pas de notes).")
    n_codes = len(g_code)
    rapport.b("%d document(s), %d source(s) REFI, %d paragraphe(s)" % (
        len(projet["docs"]), len(sources_el), sum(len(d["paras"]) for d in projet["docs"])))
    rapport.b("%d code(s), %d codeur(s) : %s" % (n_codes, len(codeurs), ", ".join("@" + c for c in codeurs)))
    rapport.b("%d sélection(s) codées, %d codage(s) REFI (un par code et par sélection)" % (n_sel, n_cod))
    rapport.b("%d variable(s), %d note(s), %d cas (locuteurs)" % (len(variables), len(notes), len(cas_el)))
    if n_orph or n_ill:
        rapport.b("%d citation(s) orpheline(s) et %d ligne(s) illisible(s) non exportées" % (n_orph, n_ill))
        if n_ill and n_ill >= n_sel:
            rapport.alertes.insert(0, "**La plupart des lignes de codage n'ont pas pu être lues : le .qdpx ne contient "
                                      "presque aucun codage.** Voir les lignes ci-dessous.")
    return {"selections": n_sel, "codages": n_cod, "orphelines": n_orph}


# ---------------------------------------------------------------------------
# REFI-QDA -> qda.md
# ---------------------------------------------------------------------------

def normaliser(brut):
    """Réduit les blancs (§ 8.3). Renvoie (texte, carte) : carte[i] = position dans le texte
    normalisé du caractère brut i, ou -1 s'il disparaît."""
    out, carte, blanc = [], [], False
    for ch in brut:
        if est_blanc(ch):
            if out and not blanc:
                carte.append(len(out))
                out.append(" ")
            else:
                carte.append(-1)
            blanc = True
        else:
            carte.append(len(out))
            out.append(PERDU if ch == "\ufffd" else ch)
            blanc = False
    if out and out[-1] == " ":
        fin = len(out) - 1
        out.pop()
        carte = [(-1 if x == fin else x) for x in carte]
    return "".join(out), carte


def lire_texte_source(z, chemin, rapport, nom):
    if not chemin:
        return None
    if chemin.startswith("internal://"):
        interne = "sources/" + chemin[len("internal://"):]
        noms = {n.lower(): n for n in z.namelist()}
        n = noms.get(interne.lower()) or noms.get(("Sources/" + chemin[11:]).lower())
        if not n:
            rapport.a("Source « %s » : fichier %s absent du .qdpx." % (nom, interne))
            return None
        b = z.read(n)
    else:
        rapport.a("Source « %s » : texte externe (%s) non repris ; seules les sources internes sont lues."
                  % (nom, chemin))
        return None
    if b.startswith(b"\xef\xbb\xbf"):
        b = b[3:]
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        pass
    # quelques octets invalides dans un texte UTF-8 : on ne remplace que ceux-là
    t = b.decode("utf-8", errors="replace")
    n_bad = t.count("\ufffd") - b.count(b"\xef\xbf\xbd")  # octets invalides (pas les « � » d'origine)
    n_ok = sum(1 for ch in t if ord(ch) > 127) - n_bad          # caractères UTF-8 multi-octets valides
    if n_ok >= 2 * n_bad:
        rapport.a("Source « %s » : %d octet(s) invalide(s) en UTF-8, remplacé(s) par « □ » ; le reste du "
                  "texte est lu en UTF-8." % (nom, n_bad))
        return t
    rapport.a("Source « %s » : texte non UTF-8, lu en Windows-1252." % nom)
    return b.decode("cp1252", errors="replace")


def choisir_fins_de_ligne(texte, selections, origine):
    """Les logiciels ne comptent pas tous \\r\\n de la même façon. On garde la lecture où les
    sélections retombent sur leur nom (souvent leur texte)."""
    if "\r\n" not in texte:
        return texte
    variante = texte.replace("\r\n", "\n")

    def score(t):
        ok = 0
        for s in selections:
            nm = (s.get("name") or "").strip()
            if len(nm) < 4:
                continue
            a, b = int(s.get("startPosition")), int(s.get("endPosition"))
            extrait = " ".join(t[a:b].split())
            if " ".join(nm.split())[:40] in extrait or extrait[:40] in " ".join(nm.split()):
                ok += 1
        return ok
    s1, s2 = score(texte), score(variante)
    if s2 > s1:
        return variante
    if s1 > s2:
        return texte
    return variante if ("ATLAS" in origine or "QualCoder" in origine) else texte


ROLES_INTERVIEWEUR = {"i", "q", "int", "interviewer", "intervieweur", "intervieweuse", "enqueteur",
                      "enqueteuse", "enquetrice", "moderateur", "moderatrice", "animateur", "animatrice",
                      "chercheur", "chercheuse", "interviewer 1", "interviewer 2"}
RE_LOC = re.compile(r"^([A-ZÀ-ÖØ-Þ][\w'’.\-]*(?: [\w'’.\-]+){0,4}?) ?: (?=\S)")


def reperer_locuteurs(paras, rapport, nom, intervieweurs):
    """paras : liste de dicts avec 'texte'. Ajoute 'locuteur' et 'decalage'."""
    compte = {}
    for p in paras:
        m = RE_LOC.match(p["texte"])
        if m:
            compte[m.group(1)] = compte.get(m.group(1), 0) + 1
    noms = {k for k, v in compte.items() if v >= 2}
    couverts = sum(compte[k] for k in noms)
    if len(paras) >= 2 and sum(compte.values()) >= 0.8 * len(paras):
        noms, couverts = set(compte), sum(compte.values())
    if not noms or couverts < 0.5 * len(paras):
        return {}
    roles = {}
    autres = [k for k in noms if slug(k, "a-z0-9 ") not in ROLES_INTERVIEWEUR and k not in intervieweurs]
    for k in noms:
        if k in intervieweurs or slug(k, "a-z0-9 ") in ROLES_INTERVIEWEUR:
            roles[k] = "intervieweur"
        else:
            roles[k] = "participant" if len(autres) >= 3 else "répondant"
    actuel = None
    for p in paras:
        m = RE_LOC.match(p["texte"])
        if m and m.group(1) in noms:
            actuel = m.group(1)
            p["decalage"] = m.end()
            p["texte"] = p["texte"][m.end():]
        if actuel:
            p["locuteur"] = actuel
    rapport.n("« %s » : locuteurs repérés en début de paragraphe (« Nom : texte ») : %s."
              % (nom, ", ".join("%s (%s)" % (k, roles[k]) for k in sorted(noms))))
    return roles


def depuis_qdpx(chemin, opts, rapport):
    try:
        z = zipfile.ZipFile(chemin)
    except zipfile.BadZipFile:
        raise ErreurConversion("%s n'est pas un fichier .qdpx (archive zip) valide." % chemin)
    noms = {n.lower(): n for n in z.namelist()}
    qde = noms.get("project.qde") or next((n for l, n in noms.items() if l.endswith(".qde")), None)
    if not qde:
        raise ErreurConversion("Le .qdpx ne contient pas de project.qde.")
    try:
        root = ET.fromstring(z.read(qde))
    except ET.ParseError as e:
        raise ErreurConversion("project.qde illisible : %s" % e)
    if not root.tag.startswith("{urn:QDA-XML:project:"):
        raise ErreurConversion("project.qde n'est pas un projet REFI-QDA (espace de noms %s)." % root.tag)
    ns = root.tag[1:].split("}")[0]
    q = "{%s}" % ns

    def kids(e, tag):
        return [] if e is None else e.findall(q + tag)

    def one(e, tag):
        return None if e is None else e.find(q + tag)

    def txt(e, tag):
        x = one(e, tag)
        return (x.text or "").strip() if x is not None and x.text else ""

    structure = None
    if STRUCTURE in z.namelist() and opts.structure:
        try:
            structure = json.loads(z.read(STRUCTURE).decode("utf-8"))
            rapport.n("Structure qda.md trouvée dans le .qdpx (export %s %s) : identifiants, locuteurs, "
                      "fiches et sections du projet repris." % (structure.get("outil"),
                                                                  structure.get("version")))
        except Exception:
            structure = None
    origine = root.get("origin") or ""
    nom_projet = root.get("name") or os.path.splitext(os.path.basename(chemin))[0]

    # --- Notes
    notes = {}
    for n_el in kids(one(root, "Notes"), "Note"):
        t = txt(n_el, "PlainTextContent")
        if not t and n_el.get("plainTextPath"):
            t = (lire_texte_source(z, n_el.get("plainTextPath"), rapport, n_el.get("name") or "note") or "")
        notes[n_el.get("guid", "").lower()] = {"nom": n_el.get("name") or "Note",
                                               "texte": t.replace("\r\n", "\n").strip(), "utilisee": False}

    def textes_notes(e):
        res = []
        for r in kids(e, "NoteRef"):
            nn = notes.get((r.get("targetGUID") or "").lower())
            if nn:
                nn["utilisee"] = True
                if nn["texte"]:
                    res.append(nn["texte"])
        return res

    # --- Codeurs
    s_codeurs = (structure or {}).get("codeurs", {})
    codeurs, pris = {}, set()
    for u in kids(one(root, "Users"), "User"):
        g = u.get("guid", "").lower()
        if g in {k.lower() for k in s_codeurs}:
            c = {k.lower(): v for k, v in s_codeurs.items()}[g]
        else:
            c = slug(u.get("name") or u.get("id") or "", "a-z0-9_.-") or slug(u.get("id") or "", "a-z0-9_.-")
            c = re.sub(r"^[^a-z0-9]+", "", c) or "refi"
            c = unique(c, pris)
        pris.add(c.lower())
        codeurs[g] = c
    defaut = slug(opts.codeur, "a-z0-9_.-") or "refi"

    def codeur_de(*gs):
        for g in gs:
            if g and g.lower() in codeurs:
                return codeurs[g.lower()]
            if g:
                c = unique("utilisateur-%d" % (len(codeurs) + 1), pris)
                codeurs[g.lower()] = c
                rapport.a("Codeur %s absent de la liste des utilisateurs : signé @%s." % (g, c))
                return c
        return defaut

    # --- Codes
    s_codes = {k.lower(): v for k, v in (structure or {}).get("codes", {}).items()}
    code_par_guid, ids_pris = {}, set()
    memos_codes = {}
    n_renommes = []

    def lire_code(e):
        g = e.get("guid", "").lower()
        nom = (e.get("name") or "").replace("\n", " ").strip()
        sc = s_codes.get(g)
        champs = []
        if sc:
            cid = sc["id"]
            ids_pris.add(cid.lower())
            champs = [tuple(x) for x in sc["champs"]]
        else:
            base = slug(nom) or "code"
            if not re.search(r"[a-z]", base):
                base = "code-" + base
            cid = unique(base[:60], ids_pris)
            if e.get("color"):
                champs.append(("couleur", e.get("color")))
            if e.get("isCodable") == "false":
                champs.append(("codable", "non"))
        label = libelle_conforme(nom) if nom else cid
        if label != nom and nom:
            n_renommes.append(nom)
        desc = txt(e, "Description").replace("\r\n", "\n")
        c = {"id": cid, "label": label, "champs": champs,
             "definition": [l.strip() for l in desc.split("\n") if l.strip()] if desc else [],
             "libres": [], "enfants": []}
        code_par_guid[g] = c
        tn = textes_notes(e)
        if tn:
            memos_codes[cid] = {"id": cid, "label": label, "lignes": "\n\n".join(tn).split("\n")}
        c["enfants"] = [lire_code(x) for x in kids(e, "Code")]
        return c

    racine_codes = [lire_code(x) for x in kids(one(one(root, "CodeBook"), "Codes"), "Code")]
    for g in (structure or {}).get("hors_arbre", []):  # codes « hors arbre » d'origine
        c = code_par_guid.get(g.lower())
        if c and c in racine_codes:
            racine_codes.remove(c)
    if n_renommes:
        rapport.n("%d libellé(s) de code contenant « # » : remplacé par « ＃ » pour ne pas être lu comme "
                  "un identifiant." % len(n_renommes))

    # --- Variables
    var_nom = {v.get("guid", "").lower(): v.get("name") or "variable"
               for v in kids(one(root, "Variables"), "Variable")}

    def valeurs(e):
        res = []
        for vv in kids(e, "VariableValue"):
            r = one(vv, "VariableRef")
            nom = var_nom.get((r.get("targetGUID") if r is not None else "").lower(), "variable")
            val = ""
            for t in ("TextValue", "BooleanValue", "IntegerValue", "FloatValue", "DateValue", "DateTimeValue"):
                x = one(vv, t)
                if x is not None and x.text is not None:
                    val = x.text.strip()
                    if t == "BooleanValue":
                        val = "oui" if val.lower() in ("true", "1") else "non"
                    break
            res.append((nom.replace("::", ":").replace("\n", " ").strip(), " ".join(val.split())))
        return res

    # --- Sources
    sources = []  # dicts
    s_el = one(root, "Sources")
    for se in (list(s_el) if s_el is not None else []):
        tag = se.tag.split("}")[1]
        if tag == "TextSource":
            t_el = se
        elif tag == "PDFSource" and one(se, "Representation") is not None:
            t_el = one(se, "Representation")
            rapport.n("« %s » : PDF lu par sa représentation en texte." % (se.get("name") or ""))
        else:
            rapport.a("Source « %s » (%s) non reprise : seuls les textes sont convertis."
                      % (se.get("name") or "?", tag))
            continue
        nom = se.get("name") or t_el.get("name") or "Document"
        contenu = one(t_el, "PlainTextContent")
        if contenu is not None and contenu.text:
            texte = contenu.text
        else:
            texte = lire_texte_source(z, t_el.get("plainTextPath"), rapport, nom)
        if texte is None:
            if t_el.get("richTextPath"):
                rapport.a("« %s » : seul un .docx est fourni (pas de texte brut) ; source non reprise." % nom)
            continue
        sels = kids(t_el, "PlainTextSelection")
        texte = choisir_fins_de_ligne(texte, sels, origine)
        if "\ufffd" in texte:
            rapport.a("« %s » : %d caractère(s) perdu(s) par le logiciel d'origine (« � », souvent des symboles "
                      "ou des puces d'un PDF), remplacé(s) par « □ ». Sans cela, adoq QDA relirait tout le projet "
                      "en Windows-1252." % (nom, texte.count("\ufffd")))
        sources.append({"el": se, "t_el": t_el, "guid": se.get("guid", "").lower(), "nom": nom,
                        "texte": texte, "sels": sels,
                        "valeurs": valeurs(se) or valeurs(t_el),
                        "notes": textes_notes(se) + (textes_notes(t_el) if t_el is not se else []),
                        "desc": txt(se, "Description")})
    src_par_guid = {s["guid"]: s for s in sources}

    # --- Ensembles (Sets) et cas
    ensembles = []
    for st in kids(one(root, "Sets"), "Set"):
        membres = [(m.get("targetGUID") or "").lower() for m in kids(st, "MemberSource")]
        ensembles.append({"nom": st.get("name") or "Ensemble", "guid": st.get("guid", "").lower(),
                          "sources": [m for m in membres if m in src_par_guid],
                          "codes": [(m.get("targetGUID") or "").lower() for m in kids(st, "MemberCode")],
                          "notes": textes_notes(st) + [notes[(m.get("targetGUID") or "").lower()]["texte"]
                                                       for m in kids(st, "MemberNote")
                                                       if (m.get("targetGUID") or "").lower() in notes],
                          "el": st})
        for m in kids(st, "MemberNote"):
            nn = notes.get((m.get("targetGUID") or "").lower())
            if nn:
                nn["utilisee"] = True
    cas = []
    for ce in kids(one(root, "Cases"), "Case"):
        cas.append({"nom": ce.get("name") or "Cas", "valeurs": valeurs(ce),
                    "sources": [(r.get("targetGUID") or "").lower() for r in kids(ce, "SourceRef")]})

    # --- Regroupement en documents
    s_docs = (structure or {}).get("documents", [])
    groupes = []      # (titre, [sources], info structure ou None, notes)
    utilisees = set()
    for sd in s_docs:
        gs = list(sd.get("empreintes", {}).keys())
        if not gs or not all(g.lower() in src_par_guid for g in gs):
            continue
        ok = all(hashlib.sha256(src_par_guid[g.lower()]["texte"].encode("utf-8")).hexdigest() == h
                 for g, h in sd["empreintes"].items())
        if not ok:
            rapport.a("Document %s : le texte a changé depuis l'export ; sa structure qda.md n'est pas "
                      "reprise (paragraphes redécoupés)." % sd["code"])
            continue
        groupes.append((sd["titre"], [src_par_guid[g.lower()] for g in gs], sd, []))
        utilisees.update(g.lower() for g in gs)
    regroupes = set()
    if opts.ensembles or opts.ensembles_auto:
        for e in ensembles:
            membres = [src_par_guid[g] for g in e["sources"] if g not in utilisees]
            courts = all(not re.search(r"[\r\n]", m["texte"].strip()) for m in membres)
            if len(membres) >= 2 and (opts.ensembles or courts):
                regroupes.add(e["guid"])
                groupes.append((e["nom"], membres, None, e["notes"]))
                utilisees.update(s["guid"] for s in membres)
                rapport.n("Ensemble « %s » : %d sources réunies en un document (une source = un paragraphe)."
                          % (e["nom"], len(membres)))
    for s in sources:
        if s["guid"] not in utilisees:
            groupes.append((s["nom"], [s], None, []))
    ordre = {s["guid"]: k for k, s in enumerate(sources)}
    groupes.sort(key=lambda g: min(ordre[s["guid"]] for s in g[1]) if not g[2] else -1)
    if s_docs:
        # documents de la structure dans l'ordre d'origine, en tête
        rang = {sd["code"]: k for k, sd in enumerate(s_docs)}
        groupes.sort(key=lambda g: (0, rang[g[2]["code"]]) if g[2] else (1, 0))

    codes_docs = set(d["code"].lower() for _, _, d, _ in groupes if d)
    ids_paras = set()
    for _, _, d, _ in groupes:
        if d:
            ids_paras.update(p["id"].lower() for p in d["paras"])
    docs = []
    n_lignes = n_coupes = n_hors = n_entiers_source = 0
    num = {"E": 0, "FG": 0, "D": 0}

    for titre, srcs, sd, notes_groupe in groupes:
        # 1. paragraphes : (source, debut brut, fin brut, texte normalisé, carte)
        paras = []
        if sd:
            for sp in sd["paras"]:
                s = src_par_guid[sp["source"].lower()]
                # le texte du paragraphe va de debut jusqu'à la fin de ligne
                fin = s["texte"].find("\n", sp["debut"])
                fin = len(s["texte"]) if fin < 0 else fin
                paras.append({"src": s, "a": sp["debut"], "b": fin,
                              "texte": s["texte"][sp["debut"]:fin], "carte": None, "decalage": 0,
                              "sp": sp})
        else:
            regrouper = len(srcs) > 1
            for s in srcs:
                t = s["texte"]
                if regrouper:
                    morceaux = [(0, len(t))]
                else:
                    morceaux, a = [], 0
                    for m in re.finditer(r"\r\n|\n|\r| | ", t):
                        morceaux.append((a, m.start()))
                        a = m.end()
                    morceaux.append((a, len(t)))
                for a, b in morceaux:
                    norm, carte = normaliser(t[a:b])
                    if norm:
                        paras.append({"src": s, "a": a, "b": b, "texte": norm, "carte": carte,
                                      "decalage": 0, "sp": None,
                                      "valeurs": s["valeurs"] if regrouper else [],
                                      "nom_src": s["nom"] if regrouper else None})
        if not paras:
            rapport.a("« %s » : texte vide, document non repris." % titre)
            continue
        communes = []
        if not sd and len(srcs) > 1:
            ens = [set(s["valeurs"]) for s in srcs]
            communes = [kv for kv in srcs[0]["valeurs"] if all(kv in e for e in ens)]
            for p in paras:
                vals = [kv for kv in p.get("valeurs", []) if kv not in communes]
                loc = [v for k, v in vals if k == "locuteur"]
                if loc:
                    p["locuteur"] = loc[0]
                p["valeurs"] = [kv for kv in vals if kv[0] != "locuteur"]
        # 2. locuteurs
        roles = {}
        if not sd and opts.locuteurs and len(srcs) == 1:
            roles = reperer_locuteurs(paras, rapport, titre, set(opts.intervieweurs))
        cas_loc, carac = [], {}
        if not sd and len(srcs) == 1:
            for c in cas:
                v = dict(c["valeurs"])
                if srcs[0]["guid"] in c["sources"] and v.get("locuteur"):
                    n_ = nom_locuteur(v["locuteur"])
                    cas_loc.append(c)
                    r_ = v.get("rôle") or v.get("role") or roles.get(n_) or "autre"
                    roles[n_] = r_ if r_ in ("intervieweur", "répondant", "participant", "autre") else "autre"
                    carac[n_] = " ; ".join("%s: %s" % (k.replace(";", ",").replace(":", ","), x.replace(";", ","))
                                           for k, x in c["valeurs"] if k not in ("locuteur", "rôle", "role"))
        # 3. code et identifiants
        if sd:
            code = sd["code"]
        else:
            if opts.codes_documents == "nom":
                base = re.sub(r"\.(txt|docx?|pdf|rtf|odt)$", "", titre, flags=re.I)
                base = re.sub(r"[^A-Za-z0-9_.-]+", "-", sans_accents(base)).strip("-.")[:64].rstrip(".")
                if not base or not RE_DOC_ID.match(base) or base.lower() in RESERVES:
                    base = "D01"
                code = unique(base, codes_docs)
            else:
                nloc = len([k for k, r in roles.items() if r != "intervieweur"])
                pre = "FG" if nloc >= 3 else ("E" if roles else "D")
                while True:
                    num[pre] += 1
                    code = "%s%02d" % (pre, num[pre])
                    if code.lower() not in codes_docs:
                        codes_docs.add(code.lower())
                        break
        doc = {"titre": titre.replace("\n", " ").strip() or code, "code": code, "champs": [],
               "encadres": [], "paras": []}
        if sd:
            doc["champs"] = [tuple(x) for x in sd["champs"]]
            doc["encadres"] = sd["encadres"]
        else:
            meta = []
            vals = srcs[0]["valeurs"] if len(srcs) == 1 else communes
            for k, v in vals:
                meta.append("%s:: %s" % (k, v))
            for c in cas:
                if c in cas_loc:
                    continue
                if any(s["guid"] in c["sources"] for s in srcs) and len(srcs) == 1:
                    meta.append("cas:: %s" % c["nom"].replace("::", ":"))
                    for k, v in c["valeurs"]:
                        meta.append("%s:: %s" % (k, v))
            if not any(m.startswith("source:: ") for m in meta):
                meta.append("source:: %s" % " ".join(srcs[0]["nom"].split()) if len(srcs) == 1 else
                            "source:: ensemble REFI-QDA « %s »" % titre)
            meta.append("contexte:: importé depuis REFI-QDA (%s)" % (origine or "logiciel inconnu"))
            doc["encadres"].append({"type": "meta", "entete": "> [!meta]- Fiche du document", "lignes": meta})
            if roles:
                ordre_l = [nom_locuteur(dict(c["valeurs"])["locuteur"]) for c in cas_loc]
                ordre_l += sorted((k for k in roles if k not in ordre_l),
                                  key=lambda k: (roles[k] != "intervieweur", k))
                doc["encadres"].append({"type": "locuteurs", "entete": "> [!locuteurs]- Locuteurs",
                                        "lignes": [("- %s :: %s :: %s" % (k, roles[k], carac[k])) if carac.get(k)
                                                   else "- %s :: %s" % (k, roles[k]) for k in ordre_l]})
            memo = [x for x in ([srcs[0]["desc"]] if len(srcs) == 1 else []) +
                    (srcs[0]["notes"] if len(srcs) == 1 else []) + notes_groupe if x]
            if memo:
                ml = []
                for k, x in enumerate(memo):
                    if k:
                        ml.append("")
                    ml.extend(l.rstrip() for l in x.replace("\r\n", "\n").split("\n"))
                doc["encadres"].append({"type": "memo", "entete": "> [!memo]- Mémo du document", "lignes": ml})
        # 4. paragraphes du modèle
        nn = 0
        for p in paras:
            if p["sp"]:
                sp = p["sp"]
                mp = {"id": sp["id"], "champs": [tuple(x) for x in sp["champs"]], "texte": p["texte"],
                      "codages": [], "encadres": sp["encadres"], "bruts": sp.get("bruts", [])}
                if sp.get("entete_codage"):
                    mp["entete_codage"] = sp["entete_codage"]
            else:
                nn += 1
                pid_ = None
                if p.get("nom_src"):
                    cand = p["nom_src"].strip()
                    if RE_PARA_ID.match(cand) and cand.lower() not in ids_paras:
                        pid_ = cand
                    elif RE_PARA_ID.match("%s-%s" % (code, cand)) and \
                            ("%s-%s" % (code, cand)).lower() not in ids_paras:
                        pid_ = "%s-%s" % (code, cand)
                        rapport.n("Paragraphe « %s » : identifiant déjà pris, préfixé par le code du document "
                                  "(%s, § 5.3)." % (cand, pid_))
                if not pid_:
                    pid_ = "%s-%03d" % (code, nn)
                    while pid_.lower() in ids_paras:
                        pid_ += "a"
                ids_paras.add(pid_.lower())
                champs = []
                if p.get("locuteur"):
                    champs.append(("locuteur", nom_locuteur(p["locuteur"])))
                if p.get("valeurs"):
                    toks = []
                    for k, v in p["valeurs"]:
                        k2 = re.sub(r"[^\w-]+", "-", k.strip()).strip("-") or "var"
                        v2 = re.sub(r"[^\w-]+", "-", v.strip()).strip("-") or "nr"
                        toks.append("*%s_%s" % (k2, v2))
                    champs.append(("variables", " ".join(toks)))
                mp = {"id": pid_, "champs": champs, "texte": p["texte"], "codages": [], "encadres": [],
                      "bruts": []}
            p["mp"] = mp
            doc["paras"].append(mp)
        # § 8.2 : un locuteur de paragraphe absent de l'encadré y est ajouté avec le rôle « autre »
        if not sd:
            noms_p = []
            for mp in doc["paras"]:
                n_ = dict(mp["champs"]).get("locuteur")
                if n_ and n_ not in noms_p:
                    noms_p.append(n_)
            enc = next((e for e in doc["encadres"] if e["type"] == "locuteurs"), None)
            deja = {l[2:].split(" :: ")[0] for l in enc["lignes"]} if enc else set()
            manquants = [n_ for n_ in noms_p if n_ not in deja]
            if manquants:
                if enc is None:
                    enc = {"type": "locuteurs", "entete": "> [!locuteurs]- Locuteurs", "lignes": []}
                    pos_m = 1 if doc["encadres"] and doc["encadres"][0]["type"] == "meta" else 0
                    doc["encadres"].insert(pos_m, enc)
                enc["lignes"] += ["- %s :: autre" % n_ for n_ in manquants]
        # 5. codages
        par_source = {}
        for p in paras:
            par_source.setdefault(p["src"]["guid"], []).append(p)
        memos_para = {}
        for s in srcs:
            # codages sur la source entière
            for cod in kids(s["t_el"], "Coding") + (kids(s["el"], "Coding") if s["el"] is not s["t_el"] else []):
                cr = one(cod, "CodeRef")
                c = code_par_guid.get((cr.get("targetGUID") if cr is not None else "").lower())
                if not c:
                    continue
                n_entiers_source += 1
                for p in par_source.get(s["guid"], []):
                    ajouter_codage(p["mp"], [c["id"]], codeur_de(cod.get("creatingUser")), None, 1)
                    n_lignes += 1
            for sel in s["sels"]:
                try:
                    a, b = int(sel.get("startPosition")), int(sel.get("endPosition"))
                except (TypeError, ValueError):
                    continue
                if b < a:
                    a, b = b, a
                par_codeur = {}
                for cod in kids(sel, "Coding"):
                    cr = one(cod, "CodeRef")
                    c = code_par_guid.get((cr.get("targetGUID") if cr is not None else "").lower())
                    if not c:
                        rapport.a("Codage vers un code inconnu (%s) ignoré." % (cr.get("targetGUID") if cr is not None else "?"))
                        continue
                    cd = codeur_de(cod.get("creatingUser"), sel.get("creatingUser"))
                    par_codeur.setdefault(cd, [])
                    if c["id"] not in par_codeur[cd]:
                        par_codeur[cd].append(c["id"])
                memo_sel = textes_notes(sel)
                touches = []
                for p in par_source.get(s["guid"], []):
                    seg = segment_dans(p, a, b)
                    if seg:
                        touches.append((p, seg))
                if not touches:
                    if par_codeur:
                        n_hors += 1
                        rapport.a("« %s » : sélection %d–%d hors du texte des paragraphes (par exemple sur "
                                  "un nom de locuteur), non reprise." % (titre, a, b))
                    continue
                if len(touches) > 1 and par_codeur:
                    n_coupes += 1
                for p, (x, y) in touches:
                    t = p["mp"]["texte"]
                    if x == 0 and y == len(t):
                        cit, occ = None, 1
                    else:
                        cit = t[x:y]
                        occ = occurrences(t, cit).index(x) + 1
                    for cd, ids in par_codeur.items():
                        ajouter_codage(p["mp"], ids, cd, cit, occ)
                        n_lignes += 1
                if memo_sel and not (sd and touches[0][0]["sp"]):
                    p0, (x, y) = touches[0]
                    t = p0["mp"]["texte"]
                    entete = "" if (x == 0 and y == len(t)) or not par_codeur else "« %s » : " % t[x:y]
                    memos_para.setdefault(id(p0["mp"]), (p0["mp"], []))[1].append(
                        entete + " ".join("\n".join(memo_sel).split("\n")))
        for mp, lst in memos_para.values():
            lignes = []
            for k, x in enumerate(lst):
                if k:
                    lignes.append("")
                lignes.append(x)
            mp["encadres"].append({"type": "memo", "entete": "> [!memo]-", "lignes": lignes})
        # lignes non exportées gardées dans la structure (orphelines, illisibles)
        for mp in doc["paras"]:
            for k, brut in sorted(mp.pop("bruts", []), key=lambda x: x[0]):
                c = analyser_codage(brut)
                mp["codages"].insert(min(k, len(mp["codages"])), c)
        docs.append(doc)

    # --- Projet
    if structure:
        header = structure["header"]
        marque = opts.marque
        header = marquer(header, marque)
        pid = dict_yaml(header).get("id")
    else:
        marque = opts.marque
        pid = (slug(nom_projet)[:50] or "projet") + "-" + "".join(
            random.choice(string.ascii_lowercase + string.digits) for _ in range(6))
        header = [ligne_marque(marque), "id: " + pid,
                  "titre: " + valeur_yaml(nom_projet), "methode: thematique", "verrou: non"]
        desc = txt(root, "Description")
        if desc:
            header.append("description: " + valeur_yaml(" ".join(desc.split())))

    sections = []
    if structure:
        for s in structure["sections"]:
            if s["type"] == "arbre":
                sections.append({"type": "arbre", "titre": s["titre"], "codes": racine_codes,
                                 "libres": s.get("libres") or []})
            elif s["type"] == "memos":
                ordre_m = s.get("ordre") or []
                for m in memos_codes.values():
                    m["lignes"] = [("\\" + l) if l.startswith("#") else l.rstrip() for l in m["lignes"]]
                lst = [memos_codes.pop(i) for i in ordre_m if i in memos_codes] + list(memos_codes.values())
                memos_codes = {}
                sections.append({"type": "memos", "titre": s["titre"], "memos": lst})
            else:
                sections.append({"type": s["type"], "titre": s["titre"], "lignes": s.get("lignes") or []})
        if memos_codes:
            sections.insert(1, {"type": "memos", "titre": "Mémos des codes", "memos": list(memos_codes.values())})
        projet_notes = {g.lower() for g in structure.get("notes_projet", [])}
        for g in projet_notes:
            if g in notes:
                notes[g]["utilisee"] = True
    else:
        sections.append({"type": "arbre", "titre": "Arbre de codes", "codes": racine_codes, "libres": []})
        if memos_codes:
            ordre_ids = [c["id"] for c, _ in iter_codes(racine_codes)]
            for m in memos_codes.values():
                m["lignes"] = [("\\" + l) if l.startswith("#") else l.rstrip() for l in m["lignes"]]
            lst = sorted(memos_codes.values(), key=lambda m: ordre_ids.index(m["id"]) if m["id"] in ordre_ids else 1e9)
            sections.append({"type": "memos", "titre": "Mémos des codes", "memos": lst})
        n_total = sum(len(p["codages"]) for d in docs for p in d["paras"])
        quand = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
        sections.append({"type": "journal", "titre": "Journal de l'arbre de codes", "lignes": [
            "- %s · @%s · import · projet REFI-QDA « %s » (%s), %d code(s) · %d codage(s)"
            % (quand, defaut, nom_projet.replace("·", "-"), origine or "logiciel inconnu",
               len(code_par_guid), n_total)]})
    # codes utilisés absents (codes du livre jamais rencontrés : rien à faire)
    # notes non rattachées, ensembles et cas : sections libres (conservées par les logiciels)
    proj_notes = []
    if not structure:
        for r in kids(root, "NoteRef"):
            nn = notes.get((r.get("targetGUID") or "").lower())
            if not nn:
                continue
            nn["utilisee"] = True
            lignes_n = [l for l in nn["texte"].split("\n") if l.strip()]
            if nn["nom"] in ("Journal de l'arbre de codes", "Décisions de consensus") and \
                    all(l.startswith("- ") for l in lignes_n):
                typ = "journal" if nn["nom"].startswith("Journal") else "consensus"
                sct = next((x for x in sections if x["type"] == typ), None)
                if sct is None:
                    sct = {"type": typ, "titre": nn["nom"], "lignes": []}
                    pos_ = next((k for k, x in enumerate(sections) if x["type"] == "journal"), len(sections))
                    sections.insert(pos_, sct)
                sct["lignes"] = lignes_n + sct["lignes"]
            elif nn["texte"]:
                proj_notes.append(nn["texte"])
    libres = [n for n in notes.values() if not n["utilisee"] and n["texte"]]
    if libres or proj_notes:
        L = []
        for t in proj_notes:
            L += ["## Note du projet", ""] + [("\\" + l) if l.startswith("#") else l for l in t.split("\n")] + [""]
        for n_ in libres:
            L += ["## " + n_["nom"].replace("\n", " "), ""] + \
                 [("\\" + l) if l.startswith("#") else l for l in n_["texte"].split("\n")] + [""]
        sections.append({"type": "inconnue", "titre": "Notes du projet", "lignes": rogner(L)})
        rapport.n("%d note(s) non rattachée(s) à un code, un document ou un passage : section « # Notes du "
                  "projet »." % (len(libres) + len(proj_notes)))
    restants = [e for e in ensembles if e["guid"] not in regroupes]
    if not structure and restants:
        L = []
        for e in restants:
            membres = [src_par_guid[g]["nom"] for g in e["sources"]]
            L.append("- %s :: %s" % (e["nom"], " ; ".join(membres)))
        sections.append({"type": "inconnue", "titre": "Ensembles REFI-QDA", "lignes": L})
        rapport.n("%d ensemble(s) (Sets) listé(s) dans la section « # Ensembles REFI-QDA ». Avec "
                  "--ensembles-en-documents, un ensemble de sources devient un document." % len(restants))
    if cas:
        rapport.n("%d cas (Cases) : leurs variables sont ajoutées à la fiche des documents qu'ils citent "
                  "(champ cas::)." % len(cas))
    for tag in ("Links", "Graphs"):
        if one(root, tag) is not None and len(one(root, tag)):
            rapport.a("%s présents dans le projet REFI-QDA : non repris (pas d'équivalent dans qda.md)." % tag)

    if not structure:
        docs.sort(key=lambda d: d["code"].lower())  # forme canonique (§ 2.3)
    projet = {"header": header, "meta": dict_yaml(header), "marque": marque,
              "preambule": (structure or {}).get("preambule") or [], "sections": sections, "docs": docs}
    n_cod = sum(len(p["codages"]) for d in docs for p in d["paras"])
    rapport.b("Projet REFI-QDA « %s »%s" % (nom_projet, (" (logiciel : %s)" % origine) if origine else ""))
    rapport.b("%d document(s), %d paragraphe(s), %d code(s), %d ligne(s) de codage, %d codeur(s)" % (
        len(docs), sum(len(d["paras"]) for d in docs), len(code_par_guid), n_cod, len(set(codeurs.values())) or 1))
    if n_coupes:
        rapport.n("%d sélection(s) sur plusieurs paragraphes : une ligne de codage par paragraphe, avec les "
                  "mêmes codes (le format demande qu'une citation tienne dans un paragraphe)." % n_coupes)
    if n_entiers_source:
        rapport.a("%d codage(s) portaient sur une source entière : écrits « (paragraphe entier) » sur chacun "
                  "de ses paragraphes." % n_entiers_source)
    if n_hors:
        rapport.b("%d sélection(s) non reprises (hors texte)" % n_hors)
    z.close()
    return projet


def livre_qdc(cb_el, origine):
    """CodeBook du projet (espace de noms project) -> fichier .qdc (espace de noms codebook)."""
    def copie(src, parent):
        e = ET.SubElement(parent, QC + "Code", {k: v for k, v in src.attrib.items()})
        d = src.find(Q + "Description")
        if d is not None:
            ET.SubElement(e, QC + "Description").text = d.text
        for enf in src.findall(Q + "Code"):
            copie(enf, e)
    root = ET.Element(QC + "CodeBook", {"origin": origine})
    codes = ET.SubElement(root, QC + "Codes")
    for c in cb_el.find(Q + "Codes").findall(Q + "Code"):
        copie(c, codes)
    if hasattr(ET, "indent"):
        ET.indent(root, space="  ")
    xml = ET.tostring(root, encoding="utf-8").decode("utf-8")
    m = re.search(r'xmlns:(\w+)="%s"' % re.escape(NS_QDC), xml)
    if m:  # espace de noms par défaut, comme dans les exemples de la norme
        xml = xml.replace(m.group(0), 'xmlns="%s"' % NS_QDC)
        xml = re.sub(r"(</?)%s:" % m.group(1), r"\1", xml)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n' + xml).encode("utf-8")


def depuis_qdc(chemin, opts, rapport):
    """Livre de codes REFI-QDA (.qdc) -> projet qda.md avec l'arbre seul."""
    try:
        with open(chemin, "rb") as f:
            root = ET.fromstring(f.read())
    except ET.ParseError as e:
        raise ErreurConversion("Livre de codes illisible : %s" % e)
    if not root.tag.startswith("{urn:QDA-XML:codebook:"):
        raise ErreurConversion("%s n'est pas un livre de codes REFI-QDA (.qdc)." % chemin)
    qq = root.tag.split("}")[0] + "}"
    pris = set()

    def lire(e):
        nom = (e.get("name") or "").replace("\n", " ").strip()
        base = slug(nom) or "code"
        if not re.search(r"[a-z]", base):
            base = "code-" + base
        champs = []
        if e.get("color"):
            champs.append(("couleur", e.get("color")))
        if e.get("isCodable") == "false":
            champs.append(("codable", "non"))
        d = e.find(qq + "Description")
        desc = (d.text or "").replace("\r\n", "\n") if d is not None and d.text else ""
        return {"id": unique(base[:60], pris), "label": libelle_conforme(nom) or base, "champs": champs,
                "definition": [l.strip() for l in desc.split("\n") if l.strip()], "libres": [],
                "enfants": [lire(x) for x in e.findall(qq + "Code")]}
    cs = root.find(qq + "Codes")
    codes = [lire(x) for x in (cs.findall(qq + "Code") if cs is not None else [])]
    n = sum(1 for _ in iter_codes(codes))
    nom = os.path.splitext(os.path.basename(chemin))[0]
    pid = (slug(nom)[:50] or "projet") + "-" + "".join(
        random.choice(string.ascii_lowercase + string.digits) for _ in range(6))
    quand = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    origine = root.get("origin") or "logiciel inconnu"
    header = [ligne_marque(opts.marque), "id: " + pid,
              "titre: " + valeur_yaml(nom), "methode: thematique", "verrou: non"]
    sets = root.find(qq + "Sets")
    if sets is not None and len(sets):
        rapport.n("%d ensemble(s) de codes du .qdc non repris (pas d'équivalent dans qda.md)." % len(sets))
    rapport.b("Livre de codes REFI-QDA (%s) : %d code(s), aucun document" % (origine, n))
    return {"header": header, "meta": dict_yaml(header), "marque": opts.marque, "preambule": [], "docs": [],
            "sections": [{"type": "arbre", "titre": "Arbre de codes", "codes": codes, "libres": []},
                         {"type": "journal", "titre": "Journal de l'arbre de codes", "lignes": [
                             "- %s · @%s · import · livre de codes REFI-QDA « %s » (%s), %d code(s)"
                             % (quand, slug(opts.codeur, "a-z0-9_.-") or "refi", nom.replace("·", "-"), origine, n)]}]}


RE_CODAGE_STRICT = re.compile(  # § 9.2, forme écrite
    r"^> - (#\S+(?: #\S+)*) @([a-z0-9][a-z0-9_.-]*) : "
    r"(?:« (.+) »(?: \[([1-9]\d*)\])?|\((paragraphe entier|réponse entière)\))\s*$")
RE_CODE_LU = re.compile(r"^(?=[\w-]*[^\W\d_])[\w-]+$")
RE_CODE_ECRIT = re.compile(r"^(?=[a-z0-9_-]*[a-z])[a-z0-9][a-z0-9_-]*$")
RE_PROJET_ID = re.compile(r"^[a-z0-9_-]{1,64}$")


def controler(texte):
    """Contrôle d'un projet qda.md au regard de la spécification (version 1, brouillon 0.2), sur le modèle
    du validateur officiel (tools/validate.py). Renvoie (erreurs, avertissements)."""
    err, av = [], []
    try:
        p = analyser_qdamd(texte)
    except ErreurConversion as e:
        return [str(e)], []
    if p["marque"] == "ancienne":
        av.append("En-tête « qda-format: 1 » (premier brouillon) au lieu de « format: qda.md 1 » (§ 4.1).")
    if not RE_PROJET_ID.match(p["meta"].get("id", "")):
        err.append("Identifiant de projet non conforme : « %s » (§ 5.1)." % p["meta"].get("id", ""))
    arbre = section(p, "arbre")
    ids = {}
    for c, _ in iter_codes(arbre["codes"]):
        if "/" in c["id"] or not RE_CODE_LU.match(c["id"]):
            err.append("Identifiant de code non conforme : #%s (§ 5.4)." % c["id"])
        elif not RE_CODE_ECRIT.match(c["id"]):
            av.append("Code #%s : accepté à la lecture, mais pas sous la forme écrite (§ 5.4)." % c["id"])
        if c["id"] in ids:
            err.append("Code #%s en double dans l'arbre." % c["id"])
        ids[c["id"]] = c
    vus_d, vus_p = set(), set()
    codeurs_nc = {}
    for d in p["docs"]:
        code = d["code"] or ""
        if not code:
            err.append("Document « %s » sans ligne « document:: » (§ 7.1)." % d["titre"])
        elif not RE_DOC_ID.match(code) or code.endswith(".") or code.lower() in RESERVES:
            err.append("Code de document non conforme ou réservé : %s (§ 5.2)." % code)
        if code.lower() in vus_d:
            err.append("Code de document en double (sans tenir compte de la casse) : %s (§ 5.2)." % code)
        vus_d.add(code.lower())
        locs = set(locuteurs_doc(d))
        for pa in d["paras"]:
            ou = "%s · %s" % (code, pa["id"])
            if not RE_PARA_ID.match(pa["id"]):
                err.append("%s : identifiant de paragraphe non conforme (§ 5.3)." % ou)
            if pa["id"].lower() in vus_p:
                err.append("%s : identifiant de paragraphe en double dans le projet (§ 5.3)." % ou)
            vus_p.add(pa["id"].lower())
            if not pa["texte"].strip():
                err.append("%s : paragraphe vide (§ 8.3)." % ou)
                continue
            loc = dict(pa["champs"]).get("locuteur")
            if loc and loc not in locs:
                av.append("%s : locuteur « %s » absent de l'encadré [!locuteurs] (§ 8.2)." % (ou, loc))
            vues = set()
            for c in pa["codages"]:
                if c.get("illisible"):
                    err.append("%s : ligne de codage illisible : %s" % (ou, c["brut"]))
                    continue
                if not RE_CODAGE_STRICT.match(c["brut"]):
                    if not re.match(r"^[a-z0-9][a-z0-9_.-]*$", c["codeur"]):
                        codeurs_nc[c["codeur"]] = codeurs_nc.get(c["codeur"], 0) + 1
                    else:
                        av.append("%s : ligne lue, mais pas sous la forme écrite (§ 9.2) : %s" % (ou, c["brut"]))
                if c["brut"].strip() in vues:
                    av.append("%s : ligne de codage en double : %s" % (ou, c["brut"]))
                vues.add(c["brut"].strip())
                for x in c["codes"]:
                    if x not in ids:
                        av.append("%s : code #%s hors de l'arbre." % (ou, x))
                if c["citation"] is not None:
                    if c["citation"] != c["citation"].strip():
                        err.append("%s : citation qui commence ou finit par une espace (§ 9.2)." % ou)
                    if len(occurrences(pa["texte"], c["citation"])) < c["occ"]:
                        err.append("%s : citation orpheline « %s »." % (ou, c["citation"][:80]))
                elif re.search(r"\(réponse entière\)", c["brut"], re.I):
                    av.append("%s : « (réponse entière) », ancienne forme de « (paragraphe entier) » (§ 9.2)." % ou)
    for k, n in codeurs_nc.items():
        av.append("Codeur @%s : lu, mais le § 5.5 demande des minuscules (@%s) ; %d ligne(s)."
                  % (k, k.lower(), n))
    return err, av


def section_conformite(rapport, texte, quoi):
    err, av = controler(texte)
    rapport.conformite = (quoi, err, av)
    return err, av


def segment_dans(p, a, b):
    """Intersection de la sélection brute [a, b) avec le paragraphe p, en positions dans son texte final."""
    lo, hi = max(a, p["a"]), min(b, p["b"])
    if hi <= lo:
        return None
    if p["carte"] is None:  # paragraphe exact (structure qda.md)
        x, y = lo - p["a"], hi - p["a"]
    else:
        brut = p["src"]["texte"]
        idx = [i for i in range(lo, hi) if not est_blanc(brut[i]) and p["carte"][i - p["a"]] >= 0]
        if not idx:
            return None
        x = p["carte"][idx[0] - p["a"]]
        y = p["carte"][idx[-1] - p["a"]] + 1
        x -= p["decalage"]
        y -= p["decalage"]
        if y <= 0:
            return None
        x = max(x, 0)
    t = p["texte"]
    while x < y and t[x] == " ":
        x += 1
    while y > x and t[y - 1] == " ":
        y -= 1
    return (x, y) if y > x else None


def ajouter_codage(mp, ids, codeur, citation, occ):
    for c in mp["codages"]:
        if not c.get("illisible") and c["codeur"] == codeur and c["citation"] == citation and c["occ"] == occ:
            for i in ids:
                if i not in c["codes"]:
                    c["codes"].append(i)
            return
    mp["codages"].append({"codes": list(ids), "codeur": codeur, "citation": citation, "occ": occ})


# ---------------------------------------------------------------------------
# Programme principal
# ---------------------------------------------------------------------------

def ecrire_projet(projet, base, opts, rapport):
    texte = ecrire_qdamd(projet)
    err, _ = section_conformite(rapport, texte, "projet produit")
    if err:
        rapport.alertes.insert(0, "**Le projet produit n'est pas entièrement conforme à la spécification** "
                                  "(%d erreur(s), voir la section Conformité)." % len(err))
    sorties = []
    pid = projet["meta"].get("id")
    if opts.format in ("fichier", "les-deux"):
        f = chemin_libre(base + ".qda.md")
        ecrire_tout_ou_rien(f, texte.encode("utf-8"))
        sorties.append(f)
    if opts.format in ("dossier", "les-deux"):
        d = base
        if os.path.exists(d):
            n = 2
            while os.path.exists("%s (%d)" % (base, n)):
                n += 1
            d = "%s (%d)" % (base, n)
        for rel, t in decouper(texte, pid, projet["marque"]).items():
            p = os.path.join(d, *rel.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            ecrire_tout_ou_rien(p, t.encode("utf-8"))
        sorties.append(d + os.sep)
    return sorties


def convertir(entree, opts):
    rapport = Rapport()
    entree = os.path.abspath(entree)
    if not os.path.exists(entree):
        raise ErreurConversion("Fichier introuvable : %s" % entree)
    if entree.lower().endswith(".qdc"):
        projet = depuis_qdc(entree, opts, rapport)
        base = opts.sortie or os.path.splitext(entree)[0]
        if base.endswith(".qda.md"):
            base = base[:-7]
        sorties = ecrire_projet(projet, base, opts, rapport)
        titre = "livre de codes REFI-QDA → qda.md"
    elif entree.lower().endswith(".qdpx"):
        projet = depuis_qdpx(entree, opts, rapport)
        base = opts.sortie or os.path.splitext(entree)[0]
        if base.endswith(".qda.md"):
            base = base[:-7]
        sorties = ecrire_projet(projet, base, opts, rapport)
        titre = "REFI-QDA → qda.md"
    else:
        texte = texte_projet(entree)
        projet = analyser_qdamd(texte)
        err, av = section_conformite(rapport, texte, "projet d'entrée")
        if err or av:
            rapport.n("Projet d'entrée : %d écart(s) bloquant(s) et %d avertissement(s) au regard de la "
                      "spécification, voir la section Conformité. Le convertisseur lit les variantes "
                      "tolérées (§ 1.5) ; il n'exporte pas les citations orphelines ni les lignes illisibles."
                      % (len(err), len(av)))
        if os.path.isdir(entree):
            base = entree.rstrip("/\\")
        elif os.path.basename(entree).lower() == "arbre.md":
            base = os.path.dirname(entree)
        else:
            base = entree[:-7] if entree.endswith(".qda.md") else os.path.splitext(entree)[0]
        sortie = chemin_libre(opts.sortie or base + ".qdpx")
        vers_qdpx(projet, sortie, opts, rapport)
        sorties = [sortie] + rapport.sorties_plus
        titre = "qda.md → REFI-QDA"
    rap = chemin_libre(os.path.splitext(sorties[0].rstrip("/\\"))[0].replace(".qda", "") + ".rapport-refi.md")
    ecrire_tout_ou_rien(rap, rapport.texte(titre, entree, sorties).encode("utf-8"))
    return sorties, rap, rapport


def options(argv=None):
    ap = argparse.ArgumentParser(
        prog="qdamd_refi",
        description="Convertit un projet qda.md (version 1) en projet REFI-QDA (.qdpx), et inversement.")
    ap.add_argument("entrees", nargs="*", help="projet .qda.md, dossier (arbre.md + donnees/), .qdpx ou .qdc")
    ap.add_argument("--sortie", help="chemin de sortie (sans extension pour un .qdpx en entrée)")
    ap.add_argument("--unite", choices=["auto", "document", "paragraphe"], default="auto",
                    help="vers .qdpx : une source REFI par document, ou par paragraphe ; auto = par paragraphe "
                         "pour les documents à variables Iramuteq (défaut : auto)")
    ap.add_argument("--sans-prefixe-locuteurs", dest="prefixe_locuteurs", action="store_false",
                    help="vers .qdpx : ne pas écrire « Nom: » devant chaque prise de parole")
    ap.add_argument("--sans-qdc", dest="qdc", action="store_false",
                    help="vers .qdpx : ne pas écrire le livre de codes .qdc à côté")
    ap.add_argument("--sans-structure", dest="structure", action="store_false",
                    help="vers .qdpx : ne pas joindre qdamd/structure.json ; depuis .qdpx : l'ignorer")
    ap.add_argument("--format", choices=["fichier", "dossier", "les-deux"], default="les-deux",
                    help="depuis .qdpx : fichier unique, dossier, ou les deux (défaut)")
    ap.add_argument("--marque", choices=["spec", "ancienne", "app"], default="spec",
                    help="vers qda.md : en-tête « format: qda.md 1 » (spécification, défaut) ou « qda-format: 1 » "
                         "(ancienne marque, pour adoq QDA 0.4 et QDA-md 0.10)")
    ap.add_argument("--codeur", default="refi", help="codeur des codages sans auteur (défaut : refi)")
    ap.add_argument("--sans-locuteurs", dest="locuteurs", action="store_false",
                    help="depuis .qdpx : ne pas repérer les « Nom : » en début de paragraphe")
    ap.add_argument("--intervieweurs", default="", help="depuis .qdpx : noms des intervieweur·euses, séparés par ;")
    ap.add_argument("--codes-documents", choices=["numero", "nom"], default="numero",
                    help="depuis .qdpx : codes E01/FG01/D01 (défaut) ou tirés du nom de la source")
    ap.add_argument("--ensembles-en-documents", dest="ensembles", action="store_true",
                    help="depuis .qdpx : tout ensemble (Set) de sources devient un document, une source = un "
                         "paragraphe (par défaut, seulement les ensembles de sources d'un seul paragraphe)")
    ap.add_argument("--sans-ensembles", dest="ensembles_auto", action="store_false",
                    help="depuis .qdpx : ne pas réunir automatiquement un ensemble de sources d'un seul paragraphe")
    ap.add_argument("--sans-pause", action="store_true", help="ne pas attendre Entrée à la fin")
    ap.add_argument("--version", action="version", version="%s %s" % (OUTIL, VERSION))
    o = ap.parse_args(argv)
    if o.marque == "app":
        o.marque = "ancienne"
    o.intervieweurs = [x.strip() for x in o.intervieweurs.split(";") if x.strip()]
    return o


def choisir_fichiers():
    try:
        import tkinter
        from tkinter import filedialog
        r = tkinter.Tk()
        r.withdraw()
        f = filedialog.askopenfilenames(
            title="Projet à convertir (.qda.md, arbre.md, .qdpx ou .qdc)",
            filetypes=[("Projets qda.md ou REFI-QDA", "*.md *.qdpx *.qdc"), ("Tous les fichiers", "*.*")])
        r.destroy()
        return list(f)
    except Exception:
        return []


def main(argv=None):
    opts = options(argv)
    entrees = opts.entrees or choisir_fichiers()
    code = 0
    if not entrees:
        print("Aucun fichier. Glissez un projet .qda.md, un arbre.md, un .qdpx ou un .qdc sur le lanceur.")
        code = 1
    for e in entrees:
        try:
            sorties, rap, rapport = convertir(e, opts)
            print("\n✔ %s" % e)
            for s in sorties:
                print("  → %s" % s)
            print("  rapport : %s" % rap)
            for b in rapport.bilan:
                print("  · " + b)
            if rapport.alertes:
                print("  %d point(s) à vérifier, voir le rapport." % len(rapport.alertes))
        except ErreurConversion as ex:
            print("\n✘ %s\n  %s" % (e, ex))
            code = 2
    if not opts.sans_pause and (not opts.entrees or sys.stdin.isatty()) and os.name == "nt":
        try:
            input("\nAppuyez sur Entrée pour fermer…")
        except EOFError:
            pass
    return code


if __name__ == "__main__":
    sys.exit(main())
