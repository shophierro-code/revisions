"""Structural checks for the Kick-off app (kickoff/): run before every push.
Usage: python3 tools/validate_kickoff.py <repo root>"""
import json, sys, os, re, unicodedata

root = sys.argv[1] if len(sys.argv) > 1 else '.'
base = os.path.join(root, 'kickoff', 'content')
idx = json.load(open(os.path.join(base, 'index.json')))
errs, warns = [], []
SK = {'LIS', 'SPE', 'REA', 'WRI'}
TYPES = {'card', 'words', 'listen', 'mcq', 'spell', 'build', 'follow', 'sort', 'match', 'read', 'audio', 'say', 'write'}


def wnorm(t):
    t = unicodedata.normalize('NFD', str(t).lower()); t = ''.join(ch for ch in t if not unicodedata.combining(ch))
    t = t.replace('’', "'"); t = re.sub(r"'s\b", '', t); t = re.sub(r"[^a-z' -]", ' ', t); return re.sub(r'\s+', ' ', t).strip()


def nwords(s):
    return len(str(s).split())


LXW = {}
lexf = os.path.join(base, 'lexicon.json')
if os.path.exists(lexf):
    lx = json.load(open(lexf))
    if not isinstance(lx.get('words'), dict): errs.append('lexicon.json: "words" must be an object')
    else:
        LXW = lx['words']
        for k, w in LXW.items():
            for f in ('en', 'fr', 'x'):
                if not w.get(f): errs.append(f'lexicon.json {k}: missing {f}')
if not idx.get('v'): errs.append('index.json: missing v')

sessions = []
all_words = {}
for s in idx['sessions']:
    d = json.load(open(os.path.join(base, s['file'])))
    sessions.append((s, d))
    for p in d['parts']:
        for w in p.get('words', []):
            if w['id'] in all_words: errs.append('dup word ' + w['id'])
            all_words[w['id']] = w

part_ids, step_ids = set(), set()
nsteps = 0
for s, d in sessions:
    if d.get('id') != s['id'] or d.get('n') != s['n']: errs.append(f"{s['file']}: id/n differ from index.json")
    ip = [(p['id'], p['kind'], p['title'], p['titleFr'], p['min'], p['skills']) for p in s['parts']]
    fp = [(p['id'], p['kind'], p['title'], p['titleFr'], p['minutes'], p['skills']) for p in d['parts']]
    if ip != fp: errs.append(f"{s['id']}: index.json parts summary does not match the file")
    if len(d['parts']) != 2: warns.append(f"{s['id']}: {len(d['parts'])} parts (2 expected)")
    for p in d['parts']:
        pid = p['id']
        if pid in part_ids: errs.append('dup part ' + pid)
        part_ids.add(pid)
        for k in ('kind', 'title', 'titleFr', 'minutes', 'skills', 'goals', 'goalsFr', 'words', 'steps'):
            if k not in p: errs.append(f'{pid} missing {k}')
        if p.get('kind') not in ('warmup', 'main'): errs.append(f'{pid}: kind must be warmup or main')
        if not set(p.get('skills', [])) <= SK: errs.append(f'{pid}: unknown skill in {p.get("skills")}')
        if len(p.get('goals', [])) != len(p.get('goalsFr', [])): errs.append(f'{pid}: goals/goalsFr length differ')
        wids = set()
        for w in p.get('words', []):
            if not w['id'].startswith(pid + ':w'): errs.append(f"word id {w['id']} must start with {pid}:w")
            for f in ('en', 'pic', 'fr', 'x', 'e'):
                if not w.get(f): errs.append(f"word {w['id']} missing {f}")
            wids.add(w['id'])
        gloss_ids = set()
        tx = p.get('text')
        if tx:
            for f in ('title', 'body'):
                if not tx.get(f): errs.append(f'{pid} text missing {f}')
            if nwords(tx.get('body', '')) > 130: warns.append(f'{pid}: text has {nwords(tx["body"])} words (keep it short for a beginner)')
            for g in tx.get('gloss', []):
                if not isinstance(g, dict) or not g.get('w') or not g.get('fr'): errs.append(f'{pid} gloss item must be {{w, fr, x}} or {{w, fr, k}}: {g}'); continue
                if g.get('k'):
                    if g['k'] not in all_words: errs.append(f"{pid} gloss {g['w']}: unknown word id {g['k']}")
                elif not g.get('x'): errs.append(f"{pid} gloss {g['w']}: needs x (French explanation) or k (word id)")
                else: gloss_ids.add('w:' + wnorm(g['w']))
                if not re.search(r'\b' + re.escape(g['w']) + r'\b', tx.get('body', ''), re.I): warns.append(f"{pid} gloss {g['w']!r} not found in the text")
        au = p.get('audio')
        if au and (not au.get('title') or not au.get('script')): errs.append(f'{pid} audio needs title and script')
        for st in p.get('steps', []):
            sid = st.get('id'); t = st.get('type'); nsteps += 1
            if not sid: errs.append(f'{pid}: step without id'); continue
            if sid in step_ids: errs.append('dup step ' + sid)
            step_ids.add(sid)
            if t not in TYPES: errs.append(f'{sid}: unknown type {t}'); continue
            if st.get('skill') and st['skill'] not in SK: errs.append(f'{sid}: unknown skill {st["skill"]}')
            if st.get('ref') == 'text' and not tx: errs.append(f'{sid}: ref text but the part has no text')
            if st.get('ref') == 'audio' and not au: errs.append(f'{sid}: ref audio but the part has no audio')
            for lid in st.get('lex', []):
                if lid in all_words or lid in gloss_ids or (lid.startswith('w:') and lid[2:] in LXW): continue
                errs.append(f'{sid} lex: unknown entry {lid}')
            if t in ('listen', 'mcq', 'spell', 'build', 'follow', 'sort', 'match'):
                for k in ('explain', 'explainFr'):
                    if not st.get(k): errs.append(f'{sid} missing {k}')
                if st.get('q') and not st.get('qFr'): errs.append(f'{sid}: q without qFr')
            if t == 'card':
                for k in ('title', 'titleFr', 'en', 'fr'):
                    if not st.get(k): errs.append(f'{sid} missing {k}')
                if len(st.get('ex', [])) > 4: errs.append(f'{sid}: more than 4 examples')
                if nwords(st.get('en', '')) > 60: warns.append(f'{sid}: card text has {nwords(st["en"])} words')
            elif t == 'words':
                ids = st.get('ids', [])
                if not ids or len(ids) > 6: errs.append(f'{sid}: 1 to 6 word ids')
                for i in ids:
                    if i not in wids: errs.append(f'{sid}: word {i} is not a word of {pid}')
            elif t in ('listen', 'mcq'):
                opts = st.get('options', [])
                if not 2 <= len(opts) <= 4: errs.append(f'{sid}: 2 to 4 options')
                labels = [o if isinstance(o, str) else o.get('t') for o in opts]
                if len(set(labels)) != len(labels): errs.append(f'{sid}: duplicate options')
                for o in opts:
                    if not isinstance(o, str) and (not o.get('t') or not o.get('pic')): errs.append(f'{sid}: picture option needs t and pic')
                    if nwords(o if isinstance(o, str) else o.get('t', '')) > 14: warns.append(f'{sid}: long option')
                if not isinstance(st.get('answer'), int) or not 0 <= st['answer'] < len(opts): errs.append(f'{sid}: bad answer index')
                if t == 'listen' and not st.get('say'): errs.append(f'{sid}: listen needs say')
                if t == 'mcq':
                    if not st.get('q') or not st.get('qFr'): errs.append(f'{sid}: mcq needs q and qFr')
                    if 'sentence' in st and '___' not in st['sentence']: errs.append(f'{sid}: sentence needs ___')
            elif t == 'spell':
                if not st.get('say') or not st.get('answers'): errs.append(f'{sid}: spell needs say and answers')
                elif st['say'].lower() not in [a.lower() for a in st['answers']]: warns.append(f'{sid}: say is not one of the answers')
            elif t == 'build':
                ws = st.get('words', [])
                if len(ws) < 2: errs.append(f'{sid}: build needs words')
                if any(x in ws for x in st.get('extra', [])): errs.append(f'{sid}: an extra word is also in words')
            elif t == 'follow':
                items = st.get('items', []); order = st.get('order', [])
                if not 2 <= len(items) <= 6: errs.append(f'{sid}: 2 to 6 items')
                for it in items:
                    if not it.get('t') or not it.get('pic'): errs.append(f'{sid}: item needs t and pic')
                if len(order) < 2 or len(set(order)) != len(order) or any(not 0 <= i < len(items) for i in order): errs.append(f'{sid}: bad order')
                if not st.get('ref') and not st.get('say'): errs.append(f'{sid}: follow needs say (or ref audio)')
                if st.get('say'):
                    for i in order:
                        if items[i]['t'].split()[-1].lower() not in st['say'].lower(): warns.append(f"{sid}: {items[i]['t']!r} not named in say")
            elif t == 'sort':
                bk = st.get('buckets', []); items = st.get('items', [])
                if not 2 <= len(bk) <= 3: errs.append(f'{sid}: 2 or 3 buckets')
                if not 4 <= len(items) <= 8: errs.append(f'{sid}: 4 to 8 items')
                for it in items:
                    if not it.get('t') or not isinstance(it.get('b'), int) or not 0 <= it['b'] < len(bk): errs.append(f'{sid}: bad item {it}')
                if not st.get('q') or not st.get('qFr'): errs.append(f'{sid}: sort needs q and qFr')
            elif t == 'match':
                pairs = st.get('pairs', [])
                if not 2 <= len(pairs) <= 4: errs.append(f'{sid}: 2 to 4 pairs')
                rs = [x[1] for x in pairs]
                if len(set(rs)) != len(rs): errs.append(f'{sid}: duplicate right side')
            elif t == 'read':
                if not tx: errs.append(f'{sid}: read but the part has no text')
            elif t == 'audio':
                if not au: errs.append(f'{sid}: audio but the part has no audio')
            elif t == 'say':
                if not st.get('model') and not st.get('stems'): errs.append(f'{sid}: say needs model or stems')
                if st.get('model') and not st.get('modelFr'): errs.append(f'{sid}: model without modelFr')
            elif t == 'write':
                for k in ('q', 'qFr', 'model', 'modelFr', 'checks', 'checksFr', 'sentences', 'minWords'):
                    if k not in st: errs.append(f'{sid} missing {k}')
                if len(st.get('checks', [])) != len(st.get('checksFr', [])): errs.append(f'{sid}: checks/checksFr length differ')
                for x in st.get('stems', []):
                    if not x.endswith('…') or x.count('…') != 1: errs.append(f'{sid}: stem {x!r} must end with … (and contain only that one)')
print('sessions', len(sessions), 'parts', len(part_ids), 'steps', nsteps, 'words', len(all_words), 'lexicon words', len(LXW))
for w in warns: print('warning:', w)
print('\n'.join(errs) if errs else 'OK: no structural error')
sys.exit(1 if errs else 0)
