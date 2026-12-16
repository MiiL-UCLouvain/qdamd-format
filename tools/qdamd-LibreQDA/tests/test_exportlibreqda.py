#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tests d'exportlibreQDA, sur une base LibreQDA inventée (aucune donnée réelle).

    python tests/test_exportlibreqda.py

La base de test reproduit la structure d'un export SQLite de LibreQDA :
- un focus group (noms de locuteurs seuls sur une ligne, puis « [mm:ss] texte »),
  avec un émoji avant un passage codé (positions en octets UTF-8) et un passage
  qui s'étend sur plusieurs paragraphes ;
- un entretien (deux locuteurs) ;
- un corpus Iramuteq (lignes « **** *ID_… »), dont le texte a été « typographié »
  par LibreQDA, avec son .txt d'origine ;
- un historique des codes (création, renommage, fusion, suppression).
"""

import html
import io
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import exportlibreQDA as X  # noqa: E402

CODING_RE = re.compile(r'^> - (#\S+(?: #\S+)*) @([a-z0-9][a-z0-9_.-]*) : '
                       r'(?:« (.+) »(?: \[([1-9]\d*)\])?|\((paragraphe entier|réponse entière)\))\s*$')

FG = [
    "Focus group test enregistrement_01.mp3",
    "Léa Martin",
    "[00:05] Bonjour à toutes et à tous, comment vous informez-vous ?",
    "Zoé",
    "[00:20] Moi c'est surtout la radio le matin 📻 dans la voiture.",
    "Tom",
    "[00:41] Je ne fais plus confiance aux journaux, ils sont à la solde des politiques.",
    "Inès",
    "[01:02] Pareil. Trop de mauvaises nouvelles, je décroche.",
    "Léa Martin",
    "[01:30] Et les réseaux sociaux ?",
]
ENT = [
    "Paul",
    "[00:02] Je lis le journal papier le samedi.",
    "Léa Martin",
    "[00:15] Vous leur faites confiance ?",
]
IRA_TXT = ("**** *ID_101 *age_jeune\n"
           "Ils disent \"tout et son contraire\"... c'est fatigant.\n"
           "**** *ID_102 *age_senior\n"
           "J'ai confiance, ils vérifient avant de publier.\n")
# texte tel que LibreQDA l'enregistre : guillemets et apostrophes typographiques, « … »
IRA_LIBRE = ["**** *ID_101 *age_jeune", "Ils disent “tout et son contraire”… c’est fatigant.",
             "**** *ID_102 *age_senior", "J’ai confiance, ils vérifient avant de publier."]


def contents_of(blocks):
    return "\n".join("<p>%s</p>" % html.escape(b) for b in blocks)


def plain(contents):
    return html.unescape(re.sub(r"<[^>]+>", "", contents))


def offsets(text, quote, occ=1, start_from=None, until=None):
    """Positions en octets UTF-8 d'un passage (de quote, ou de start_from à until)."""
    if quote is not None:
        a = -1
        for _ in range(occ):
            a = text.index(quote, a + 1)
        b = a + len(quote)
    else:
        a = text.index(start_from)
        b = text.index(until) + len(until)
    return len(text[:a].encode("utf-8")), len(text[:b].encode("utf-8")), text[a:b]


def build_base(folder):
    db = os.path.join(folder, "projet test.sqlite3")
    c = sqlite3.connect(db)
    c.executescript("""
    create table projects(id integer primary key, name text, description text, created text);
    create table users(login text, hashed_password text, email text, session_token text);
    create table documents(id integer primary key, project_id int, name text, description text,
                           filename text, contents text, created text, text_direction text);
    create table tags(id integer primary key, project_id int, path text, description text,
                      color text, parent_id int);
    create table highlights(id integer primary key, document_id int, start_offset int,
                            end_offset int, snippet text);
    create table highlight_tags(highlight_id int, tag_id int);
    create table commands(id integer primary key, date text, user_login text, project_id int,
                          document_id int, payload text);
    """)
    c.execute("insert into users values ('secret', 'hash', 'secret@example.org', 'jeton')")
    c.execute("insert into projects values (1, 'Projet test', 'Base inventée pour les tests', null)")
    tags = [(1, "Défiance envers les médias", "Doute sur les médias.", None),
            (2, "Dépendance politique", "", 1),
            (3, "Pratiques d'information", "", None),
            (4, "Radio", "", 3),
            (5, "Presse écrite", "", 3),
            (6, "Fatigue informationnelle", "", None)]
    for t in tags:
        c.execute("insert into tags values (?, 1, ?, ?, '#888888', ?)", t)
    docs = [(1, "Focus group test.docx", FG), (2, "Entretien Paul.docx", ENT), (3, "corpus_test.txt", IRA_LIBRE)]
    expected = []  # (document, citations attendues, codes)
    hid = 0
    for did, name, blocks in docs:
        ct = contents_of(blocks)
        c.execute("insert into documents values (?, 1, ?, '', ?, ?, null, 'LEFT_TO_RIGHT')", (did, name, name, ct))
        text = plain(ct)
        if did == 1:
            marks = [((None, None, "radio le matin 📻 dans la voiture"), [4]),
                     (("la radio", 1, None), [4]),  # même passage plus court, autre ligne
                     (("à la solde des politiques", 1, None), [1, 2]),
                     (("à la solde des politiques", 1, None), [6]),  # même passage, autre code : réuni
                     ((None, ("Trop de mauvaises", "Et les réseaux sociaux ?"), None), [6]),  # 3 paragraphes
                     (("Inès", 1, None), [6])]  # seulement un nom de locuteur : non repris
        elif did == 2:
            marks = [(("Je lis le journal papier le samedi.", 1, None), [5])]
        else:
            marks = [(("tout et son contraire”… c’est fatigant", 1, None), [6]),
                     (("J’ai confiance, ils vérifient avant de publier.", 1, None), [5])]
        for spec, codes in marks:
            hid += 1
            if spec[0] is None and spec[1] is None:
                a, b, s = offsets(text, spec[2])
            elif spec[0] is None:
                a, b, s = offsets(text, None, start_from=spec[1][0], until=spec[1][1])
            else:
                a, b, s = offsets(text, spec[0], spec[1])
            c.execute("insert into highlights values (?, ?, ?, ?, ?)", (hid, did, a, b, html.escape(s)))
            for t in codes:
                c.execute("insert into highlight_tags values (?, ?)", (hid, t))
            expected.append((did, s, codes))
    hist = [("2026-03-01 09:00:00.0", {"type": "tag_add", "tag_id": 1, "tag_path": "Défiance", "tag_parent": None, "description": ""}),
            ("2026-03-01 09:01:00.0", {"type": "tag_add", "tag_id": 1, "tag_path": "Défiance envers les médias", "tag_parent": None, "description": "Doute sur les médias."}),
            ("2026-03-01 09:02:00.0", {"type": "tag_add", "tag_id": 2, "tag_path": "Dépendance politique", "tag_parent": 1, "description": ""}),
            ("2026-03-01 09:03:00.0", {"type": "tag_add", "tag_id": 9, "tag_path": "Lassitude", "tag_parent": None, "description": ""}),
            ("2026-03-01 09:04:00.0", {"type": "tag_add", "tag_id": 6, "tag_path": "Fatigue informationnelle", "tag_parent": None, "description": ""}),
            ("2026-03-01 09:05:00.0", {"type": "tag_merge", "src_tag_id": 9, "dest_tag_id": 6}),
            ("2026-03-01 09:06:00.0", {"type": "tag_add", "tag_id": 8, "tag_path": "Brouillon", "tag_parent": None, "description": ""}),
            ("2026-03-01 09:07:00.0", {"type": "tag_delete", "tag_id": 8})]
    for i, (d, p) in enumerate(hist, 1):
        c.execute("insert into commands values (?, ?, 'secret', 1, null, ?)", (i, d, json.dumps(p)))
    c.commit()
    c.close()
    with open(os.path.join(folder, "corpus_test.txt"), "w", encoding="utf-8") as f:
        f.write(IRA_TXT)
    return db, expected


def parse_project(text):
    """Lecture minimale d'un fichier unique qda.md 1 : en-tête, codes, documents, paragraphes."""
    lines = text.split("\n")
    end = lines.index("---", 1)
    head = dict(l.split(": ", 1) for l in lines[1:end])
    codes, docs, doc, para, in_cod = {}, [], None, None, False
    for i, l in enumerate(lines[end + 1:], end + 1):
        m = re.match(r"^( *)- (.*) #(\S+)$", l)
        if m and doc is None:
            codes[m.group(3)] = m.group(2)
        elif l.startswith("## "):
            doc = {"title": l[3:], "code": lines[i + 1][len("document:: "):], "paras": [], "block": []}
            docs.append(doc)
            para = None
        elif l.startswith("### "):
            para = {"id": l[4:], "fields": {}, "codings": [], "text": None}
            doc["paras"].append(para)
            in_cod = False
        elif doc is not None and l.startswith("> - ") and para is not None and in_cod:
            m = CODING_RE.match(l)
            assert m, "ligne de codage illisible : " + l
            para["codings"].append((m.group(1).replace("#", "").split(), m.group(2), m.group(3), int(m.group(4) or 1)))
        elif l == "> [!codage]-":
            in_cod = True
        elif para is not None and "::" in l and para["text"] is None and not l.startswith(">"):
            k, v = l.split(":: ", 1)
            para["fields"][k] = v
        elif para is not None and l and para["text"] is None and not l.startswith(">"):
            para["text"] = l[1:] if l.startswith("\\") else l
        if doc is not None and l.startswith("> - ") and para is None:
            doc["block"].append(l)
    return head, codes, docs


class TestExportLibreQDA(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.db, self.expected = build_base(self.dir)

    def tearDown(self):
        shutil.rmtree(self.dir)

    def run_main(self, *args):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = X.main([self.db, "--sans-pause", "--intervieweurs", "Léa Martin"] + list(args))
        self.assertEqual(code, 0, buf.getvalue())
        base = os.path.splitext(self.db)[0]
        with open(base + ".qda.md", encoding="utf-8") as f:
            single = f.read()
        with open(base + ".rapport-conversion.md", encoding="utf-8") as f:
            report = f.read()
        return base, single, report, buf.getvalue()

    def test_projet_complet(self):
        base, single, report, out = self.run_main()
        head, codes, docs = parse_project(single)
        self.assertEqual(head.get("format"), "qda.md 1")
        self.assertRegex(head["id"], r"^[a-z0-9_-]{1,64}$")
        self.assertEqual([d["code"] for d in docs], ["corpus_test", "E1", "FG1"])
        # seul écart : le passage posé sur le seul nom « Inès », non repris et signalé
        self.assertIn("| Fatigue informationnelle | 4 | 3 |", report)
        rows = [l for l in report.split("\n") if l.startswith("| ") and not l.startswith("| Code ")]
        self.assertEqual(rows, ["| Fatigue informationnelle | 4 | 3 |"])
        self.assertNotIn("Avertissements", report)
        self.assertNotIn("secret", single + report)  # le compte LibreQDA n'est jamais repris

        fg = {d["code"]: d for d in docs}["FG1"]
        self.assertIn("> - Léa Martin :: intervieweur", single)
        self.assertIn("> - Zoé :: participant", single)
        self.assertIn("> - Paul :: répondant", single)
        texts = [p["text"] for p in fg["paras"]]
        self.assertNotIn("Zoé", texts)  # lignes de nom retirées du texte
        self.assertTrue(all(re.match(r"^FG1-\d{3}$", p["id"]) for p in fg["paras"]))
        self.assertEqual(fg["paras"][1]["fields"].get("locuteur"), "Léa Martin")
        self.assertIn("\\[00:05] Bonjour", single)  # protection du « [ »

        # citations : toutes retrouvées, émoji compris
        n = 0
        for d in docs:
            for p in d["paras"]:
                for cds, coder, q, occ in p["codings"]:
                    n += 1
                    self.assertEqual(coder, "exportlibreqda")
                    self.assertTrue(set(cds) <= set(codes), cds)
                    if q is not None:
                        self.assertEqual(q, q.strip())
                        pos = -1
                        for _ in range(occ):
                            pos = p["text"].find(q, pos + 1)
                        self.assertGreaterEqual(pos, 0, q)
        self.assertIn("« radio le matin 📻 dans la voiture »", single)
        # même passage, deux codes : une seule ligne
        self.assertRegex(single, r"> - #defiance-envers-les-medias #dependance-politique #fatigue-informationnelle "
                                 r"@exportlibreqda : « à la solde des politiques »")
        # passage sur trois paragraphes : une ligne par paragraphe ; nom « Léa Martin » retiré
        self.assertIn("« Trop de mauvaises nouvelles, je décroche. »", single)
        self.assertIn("@exportlibreqda : (paragraphe entier)", single)
        self.assertIn("Passages non repris (limités à une ligne de nom de locuteur ou d'identifiant) : 1", report)

        # corpus Iramuteq : identifiants, variables, texte du .txt, citations recalées
        ira = {d["code"]: d for d in docs}["corpus_test"]
        self.assertEqual([p["id"] for p in ira["paras"]], ["ID_101", "ID_102"])
        self.assertEqual(ira["paras"][0]["fields"].get("variables"), "*age_jeune")
        self.assertEqual(ira["paras"][0]["text"], 'Ils disent "tout et son contraire"... c\'est fatigant.')
        self.assertIn('« tout et son contraire"... c\'est fatigant »', single)
        self.assertIn("> - #presse-ecrite @exportlibreqda : (paragraphe entier)", single)

        # journal de l'arbre repris de l'historique
        for op in ("· création · « Défiance »", "· renommage · « Défiance » renommé en « Défiance envers les médias »",
                   "· fusion · « Lassitude » fusionné dans « Fatigue informationnelle » (#fatigue-informationnelle)",
                   "· suppression · « Brouillon »", "· import ·"):
            self.assertIn(op, single)

    def test_fichier_unique_et_dossier(self):
        base, single, report, out = self.run_main()
        with open(os.path.join(base, "arbre.md"), encoding="utf-8") as f:
            arbre = f.read()
        files = sorted(os.listdir(os.path.join(base, "donnees")), key=str.lower)
        self.assertEqual(files, ["corpus_test.md", "E1.md", "FG1.md"])
        blocks = []
        for name in files:
            with open(os.path.join(base, "donnees", name), encoding="utf-8") as f:
                t = f.read()
            self.assertTrue(t.startswith("---\nformat: qda.md 1\nprojet: "))
            blocks.append(t.split("---\n", 2)[2].lstrip("\n"))
        # réunir le dossier redonne le fichier unique à l'octet près (spécification, § 2.3)
        self.assertEqual(arbre + "\n# Documents\n\n" + "\n".join(blocks), single)
        self.assertTrue(single.endswith("\n") and not single.endswith("\n\n"))

    def test_marque_ancienne(self):
        base, single, report, out = self.run_main("--marque", "ancienne")
        self.assertTrue(single.startswith("---\nqda-format: 1\n"))
        with open(os.path.join(base, "donnees", "E1.md"), encoding="utf-8") as f:
            self.assertTrue(f.read().startswith("---\nqda-format: 1\nprojet: "))

    def test_texte_libreqda(self):
        base, single, report, out = self.run_main("--texte-libreqda")
        self.assertIn("Ils disent “tout et son contraire”… c’est fatigant.", single)

    def test_refus_html(self):
        page = os.path.join(self.dir, "export.html")
        with open(page, "w") as f:
            f.write("<html></html>")
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = X.main([page, "--sans-pause"])
        self.assertEqual(code, 1)
        self.assertIn("export SQLite", buf.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
