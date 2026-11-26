#!/usr/bin/env python3
"""Validate qda.md projects and convert between the two packagings.

qda.md format, version 1 (specification draft 0.2).
Standard library only. Python 3.8 or later.

Usage:
    python validate.py check   <project.qda.md | project-folder>
    python validate.py split   <project.qda.md> <output-folder>
    python validate.py join    <project-folder> <output.qda.md>
    python validate.py roundtrip <project.qda.md>

Exit code: 0 if no error was found, 1 otherwise, 2 for a usage error.

SPDX-License-Identifier: EUPL-1.2
Copyright (c) 2026 Grégoire Lits, UCLouvain
"""
import os
import re
import sys
import tempfile

FORMAT_RE = re.compile(r'^qda\.md\s+(\d+)$')
CODE_ID_RE = re.compile(r'^(?=[\w-]*[^\W\d_])[\w-]+$')          # accepted on reading
CODE_ID_STRICT_RE = re.compile(r'^(?=[a-z0-9_-]*[a-z])[a-z0-9][a-z0-9_-]*$')
DOC_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$')
PAR_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$')
PROJECT_ID_RE = re.compile(r'^[a-z0-9_-]{1,64}$')
CODING_RE = re.compile(
    r'^> - (?P<codes>#\S+(?: #\S+)*) @(?P<coder>[a-z0-9][a-z0-9_.-]*) : '
    r'(?:« (?P<quote>.+) »(?: \[(?P<n>[1-9]\d*)\])?'
    r'|\((?P<whole>paragraphe entier|réponse entière)\))\s*$')
TREE_LINE_RE = re.compile(r'^(?P<indent>[ \t]*)- (?P<label>.*?)\s*#(?P<id>\S+)\s*$')
CONSENSUS_RE = re.compile(r'^- écarté :: (\S+) :: (\S+) :: #(\S+)\s*$')
FIELD_RE = re.compile(r'^([^\s:][^:]*?)::\s?(.*)$')
RESERVED_DOCS = {'arbre', 'con', 'prn', 'aux', 'nul'} | \
    {f'com{i}' for i in range(1, 10)} | {f'lpt{i}' for i in range(1, 10)}
PROJECT_SECTIONS = ['# Arbre de codes', '# Mémos des codes',
                    '# Décisions de consensus', "# Journal de l'arbre de codes"]


# --------------------------------------------------------------------------- I/O

def read_text(path):
    with open(path, 'rb') as f:
        raw = f.read()
    if raw.startswith(b'\xef\xbb\xbf'):
        raw = raw[3:]
    return raw.decode('utf-8').replace('\r\n', '\n')


def write_text(path, text):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def split_yaml(text):
    """Return (header dict, header text, body). Header text includes the --- lines."""
    m = re.match(r'---\n(.*?)\n---\n', text, re.S)
    if not m:
        return {}, '', text
    header = {}
    for line in m.group(1).split('\n'):
        key, sep, value = line.partition(':')
        if sep:
            header[key.strip()] = value.strip().strip('"')
    return header, m.group(0), text[m.end():]


def unescape(line):
    return line[1:] if line.startswith('\\') else line


def find_nth(text, quote, n):
    pos = -1
    for _ in range(n):
        pos = text.find(quote, pos + 1)
        if pos < 0:
            return -1
    return pos


# ----------------------------------------------------------------------- report

class Report:
    def __init__(self):
        self.errors, self.warnings = [], []

    def error(self, where, msg):
        self.errors.append(f'ERROR   {where}: {msg}')

    def warn(self, where, msg):
        self.warnings.append(f'warning {where}: {msg}')

    def print(self):
        for line in self.errors + self.warnings:
            print(line)


# ---------------------------------------------------------------------- parsing

def split_single_file(text):
    """Split a single file into (project part, list of document blocks)."""
    lines = text.split('\n')
    try:
        i = lines.index('# Documents')
    except ValueError:
        return text, []
    head = '\n'.join(lines[:i]).rstrip('\n') + '\n'
    rest = '\n'.join(lines[i + 1:])
    blocks = re.split(r'\n(?=## )', '\n' + rest.strip('\n'))
    return head, [b.strip('\n') + '\n' for b in blocks if b.strip()]


def section(text, title):
    m = re.search(r'^' + re.escape(title) + r'\n(.*?)(?=^# |\Z)', text, re.S | re.M)
    return m.group(1) if m else None


def check_project(head, where, rep):
    header, _, body = split_yaml(head)
    fmt = header.get('format')
    if fmt is None:
        rep.error(where, 'missing "format: qda.md 1" in the YAML header')
    elif not FORMAT_RE.match(fmt):
        rep.error(where, f'unrecognised format marker "{fmt}"')
    elif FORMAT_RE.match(fmt).group(1) != '1':
        rep.warn(where, f'format version {FORMAT_RE.match(fmt).group(1)} is not version 1')
    pid = header.get('id')
    if not pid:
        rep.error(where, 'missing project "id" in the YAML header')
    elif not PROJECT_ID_RE.match(pid):
        rep.error(where, f'invalid project id "{pid}"')
    if header.get('methode', 'thematique') not in ('thematique', 'abductive'):
        rep.warn(where, f'unknown method "{header.get("methode")}"')

    tree = section(body, '# Arbre de codes')
    codes = {}
    if tree is None:
        rep.error(where, 'missing "# Arbre de codes" section')
    else:
        for line in tree.split('\n'):
            m = TREE_LINE_RE.match(line)
            if not m:
                continue
            cid = m.group('id')
            if not CODE_ID_RE.match(cid) or '/' in cid:
                rep.error(where, f'invalid code identifier "#{cid}"')
            elif not CODE_ID_STRICT_RE.match(cid):
                rep.warn(where, f'code "#{cid}" is accepted but not in the strict written form')
            if cid in codes:
                rep.error(where, f'duplicate code "#{cid}" in the tree')
            codes[cid] = m.group('label')

    memos = section(body, '# Mémos des codes') or ''
    for m in re.finditer(r'^## .*#(\S+)\s*$', memos, re.M):
        if m.group(1) not in codes:
            rep.warn(where, f'memo for "#{m.group(1)}", which is not in the tree')

    consensus = []
    for line in (section(body, '# Décisions de consensus') or '').split('\n'):
        if line.startswith('- '):
            m = CONSENSUS_RE.match(line)
            if m:
                consensus.append(m.groups())
            else:
                rep.error(where, f'unreadable consensus line: {line}')
    return header, codes, consensus


def parse_paragraphs(block):
    """Yield (id, fields, text, coding lines, raw paragraph) for a document block."""
    for raw in re.split(r'\n(?=### )', block)[1:]:
        lines = raw.rstrip('\n').split('\n')
        pid = lines[0][4:].strip()
        i, fields = 1, {}
        while i < len(lines) and lines[i] and FIELD_RE.match(lines[i]):
            k, v = FIELD_RE.match(lines[i]).groups()
            fields[k.strip()] = v.strip()
            i += 1
        while i < len(lines) and not lines[i].strip():
            i += 1
        text_lines = []
        while i < len(lines) and lines[i].strip() and not lines[i].startswith('>'):
            text_lines.append(lines[i])
            i += 1
        codings, current = [], None
        for line in lines[i:]:
            if line.startswith('> [!'):
                current = line
            elif not line.startswith('>'):
                current = None
            elif current and current.startswith('> [!codage]') and line.startswith('> - '):
                codings.append(line)
        yield pid, fields, text_lines, codings


def check_document(block, where, codes, rep, seen_docs, seen_pars, coders, all_pars):
    m = re.search(r'^document:: *(\S+)\s*$', block, re.M)
    if not m:
        rep.error(where, 'missing "document:: <code>" under the document heading')
        return None
    doc = m.group(1)
    where = f'{where} [{doc}]'
    if not DOC_RE.match(doc) or doc.endswith('.'):
        rep.error(where, f'invalid document code "{doc}"')
    if doc.lower() in RESERVED_DOCS:
        rep.error(where, f'document code "{doc}" is reserved')
    if doc.lower() in seen_docs:
        rep.error(where, f'duplicate document code "{doc}" (case ignored)')
    seen_docs.add(doc.lower())

    speakers = set()
    for line in re.findall(r'^> - (.+?) :: ', block, re.M):
        speakers.add(line.strip())

    for pid, fields, text_lines, codings in parse_paragraphs(block):
        pwhere = f'{where} {pid}'
        if not PAR_RE.match(pid):
            rep.error(pwhere, 'invalid paragraph identifier')
        if pid.lower() in seen_pars:
            rep.error(pwhere, 'duplicate paragraph identifier (case ignored)')
        seen_pars.add(pid.lower())
        all_pars.add((doc.lower(), pid.lower()))
        if not text_lines:
            rep.error(pwhere, 'empty paragraph')
            continue
        if len(text_lines) > 1:
            rep.error(pwhere, f'text spans {len(text_lines)} lines (must be a single line)')
        text = unescape(text_lines[0])
        if text != text.strip():
            rep.warn(pwhere, 'leading or trailing spaces in the text')
        spk = fields.get('locuteur')
        if spk and speakers and spk not in speakers:
            rep.warn(pwhere, f'speaker "{spk}" is not listed in the [!locuteurs] callout')
        seen_lines = set()
        for line in codings:
            cm = CODING_RE.match(line)
            if not cm:
                rep.error(pwhere, f'unreadable coding line: {line}')
                continue
            coders.add(cm.group('coder'))
            key = line.strip()
            if key in seen_lines:
                rep.warn(pwhere, f'duplicate coding line: {line}')
            seen_lines.add(key)
            for c in cm.group('codes').split():
                if c[1:] not in codes:
                    rep.warn(pwhere, f'code {c} is not in the tree')
            if cm.group('whole') == 'réponse entière':
                rep.warn(pwhere, '"(réponse entière)" is the legacy form of "(paragraphe entier)"')
            quote = cm.group('quote')
            if quote is not None:
                if quote != quote.strip():
                    rep.error(pwhere, f'quotation starts or ends with a space: « {quote} »')
                n = int(cm.group('n') or 1)
                if find_nth(text, quote, n) < 0:
                    rep.error(pwhere, f'orphaned quotation « {quote} »' + (f' [{n}]' if n > 1 else ''))
    return doc


# --------------------------------------------------------------------- commands

def load_project(path):
    """Return (project text, list of (label, document block)) for a file or a folder."""
    if os.path.isdir(path):
        head = read_text(os.path.join(path, 'arbre.md'))
        docs = []
        folder = os.path.join(path, 'donnees')
        names = sorted((n for n in os.listdir(folder) if n.endswith('.md')), key=str.lower) \
            if os.path.isdir(folder) else []
        for name in names:
            text = read_text(os.path.join(folder, name))
            _, _, body = split_yaml(text)
            docs.append((f'donnees/{name}', body.strip('\n') + '\n', text, name[:-3]))
        return head, docs
    text = read_text(path)
    head, blocks = split_single_file(text)
    return head, [(os.path.basename(path), b, None, None) for b in blocks]


def cmd_check(path):
    rep = Report()
    try:
        head, docs = load_project(path)
    except FileNotFoundError as e:
        print(f'ERROR   {e}')
        return 1
    where = 'arbre.md' if os.path.isdir(path) else os.path.basename(path)
    header, codes, consensus = check_project(head, where, rep)
    seen_docs, seen_pars, coders, all_pars = set(), set(), set(), set()
    if not docs:
        rep.warn(where, 'no document found')
    for label, block, full, stem in docs:
        if full is not None:
            h, _, _ = split_yaml(full)
            if not FORMAT_RE.match(h.get('format', '')):
                rep.error(label, 'missing or invalid "format: qda.md 1" in the document header')
            if header.get('id') and h.get('projet') and h['projet'] != header['id']:
                rep.error(label, f'belongs to project "{h["projet"]}", not "{header["id"]}"')
        doc = check_document(block, label, codes, rep, seen_docs, seen_pars, coders, all_pars)
        if stem is not None and doc is not None and doc != stem:
            rep.error(label, f'file name does not match document code "{doc}"')
    for d, p, c in consensus:
        if (d.lower(), p.lower()) not in all_pars:
            rep.error(where, f'consensus decision refers to unknown paragraph {d} :: {p}')
    rep.print()
    print(f'\n{len(codes)} codes, {len(docs)} documents, {len(seen_pars)} paragraphs, '
          f'coders: {", ".join(sorted(coders)) or "none"}')
    print(f'{len(rep.errors)} error(s), {len(rep.warnings)} warning(s).')
    return 1 if rep.errors else 0


def split_to_folder(single_path, folder):
    text = read_text(single_path)
    head, blocks = split_single_file(text)
    header, _, _ = split_yaml(head)
    pid = header.get('id', '')
    seen = set()
    outputs = []
    for b in blocks:
        m = re.search(r'^document:: *(\S+)\s*$', b, re.M)
        if not m:
            raise ValueError('a document block has no "document::" line')
        code = m.group(1)
        if code.lower() in seen:
            raise ValueError(f'duplicate document code "{code}" (case ignored): split refused')
        seen.add(code.lower())
        outputs.append((code, f'---\nformat: qda.md 1\nprojet: {pid}\n---\n\n' + b))
    write_text(os.path.join(folder, 'arbre.md'), head)
    for code, content in outputs:
        write_text(os.path.join(folder, 'donnees', code + '.md'), content)
    return len(outputs)


def join_folder(folder):
    head = read_text(os.path.join(folder, 'arbre.md'))
    ddir = os.path.join(folder, 'donnees')
    names = sorted((n for n in os.listdir(ddir) if n.endswith('.md')), key=str.lower)
    blocks = []
    for name in names:
        _, _, body = split_yaml(read_text(os.path.join(ddir, name)))
        blocks.append(body.strip('\n') + '\n')
    return head.rstrip('\n') + '\n\n# Documents\n\n' + '\n'.join(blocks)


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')
        except (AttributeError, ValueError):
            pass
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd, args = argv[1], argv[2:]
    try:
        if cmd == 'check' and len(args) == 1:
            return cmd_check(args[0])
        if cmd == 'split' and len(args) == 2:
            n = split_to_folder(args[0], args[1])
            print(f'{n} document(s) written to {args[1]}')
            return 0
        if cmd == 'join' and len(args) == 2:
            write_text(args[1], join_folder(args[0]))
            print(f'Joined project written to {args[1]}')
            return 0
        if cmd == 'roundtrip' and len(args) == 1:
            with tempfile.TemporaryDirectory() as tmp:
                split_to_folder(args[0], tmp)
                same = join_folder(tmp) == read_text(args[0])
            print('Split then join: identical' if same else
                  'Split then join: DIFFERENT (file is not in canonical form)')
            return 0 if same else 1
    except (ValueError, FileNotFoundError) as e:
        print(f'ERROR   {e}')
        return 1
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
