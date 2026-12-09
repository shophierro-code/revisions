import json, sys, os, re
root = sys.argv[1]
idx = json.load(open(os.path.join(root, 'content/index.json')))
ar = json.load(open(os.path.join(root, 'content/arabic.json')))
errs = []; ids = set(); cids = set(); stepids = set()
import unicodedata
def wnorm(t):
    t = unicodedata.normalize('NFD', str(t).lower()); t = ''.join(ch for ch in t if not unicodedata.combining(ch))
    t = t.replace('\u2019', "'"); t = re.sub(r"'s\b", '', t); t = re.sub(r"[^a-z' -]", ' ', t); return re.sub(r'\s+', ' ', t).strip()
lexf = os.path.join(root, 'content/lexicon.json')
LXW = {}
if os.path.exists(lexf):
    lx = json.load(open(lexf))
    if not isinstance(lx.get('words'), dict): errs.append('lexicon.json: "words" must be an object')
    else:
        LXW = lx['words']
        for k, w in LXW.items():
            for f in ('en', 'fr', 'x'):
                if not w.get(f): errs.append(f'lexicon.json {k}: missing {f}')
all_cards = set()
for s0 in idx['sessions']:
    for b0 in json.load(open(os.path.join(root, 'content', s0['file'])))['blocks']:
        all_cards.update(c['id'] for c in b0.get('cards', []))
pending_lex = []
for s in idx['sessions']:
    f = os.path.join(root, 'content', s['file'])
    d = json.load(open(f))
    assert d['id'] == s['id'], f
    bl_idx = [b['id'] for b in s['blocks']]
    bl = [b['id'] for b in d['blocks']]
    if bl_idx != bl: errs.append(f"{s['id']}: index blocks {bl_idx} != file {bl}")
    for b in d['blocks']:
        if b['id'] in ids: errs.append('dup block ' + b['id'])
        ids.add(b['id'])
        for k in ('subject', 'title', 'titleFr', 'minutes', 'goalsFr', 'steps', 'cards'):
            if k not in b: errs.append(f"{b['id']} missing {k}")
        has_text = 'text' in b
        gloss_ids = set()
        if has_text:
            for g in b['text'].get('gloss', []):
                if not isinstance(g, dict) or not g.get('w') or not g.get('fr'): errs.append(f"{b['id']} gloss item must be {{w, fr, x or k}}: {g}"); continue
                if g.get('k'):
                    if g['k'] not in all_cards: errs.append(f"{b['id']} gloss {g['w']}: unknown card {g['k']}")
                elif not g.get('x'): errs.append(f"{b['id']} gloss {g['w']}: needs x (French explanation) or k (card id)")
                else: gloss_ids.add('w:' + wnorm(g['w']))
        for st in b['steps']:
            sid = st.get('id'); t = st.get('type')
            if not sid: errs.append(f"{b['id']} step without id"); continue
            if sid in stepids: errs.append('dup step ' + sid)
            stepids.add(sid)
            if st.get('ref') == 'text' and not has_text: errs.append(f'{sid} ref text but block has no text')
            for lid in st.get('lex', []):
                if lid in all_cards or lid in gloss_ids or (lid.startswith('w:') and lid[2:] in LXW): continue
                errs.append(f'{sid} lex: unknown entry {lid}')
            if t == 'read' and not has_text: errs.append(f'{sid} read but no text')
            if t == 'card':
                for k in ('title', 'en', 'fr'):
                    if k not in st: errs.append(f'{sid} missing {k}')
                if ('points' in st) != ('pointsFr' in st): errs.append(f'{sid} points/pointsFr mismatch')
                if 'points' in st and len(st['points']) != len(st['pointsFr']): errs.append(f'{sid} points len mismatch')
            elif t == 'mcq':
                if not (0 <= st['answer'] < len(st['options'])): errs.append(f'{sid} bad answer')
                if len(set(st['options'])) != len(st['options']): errs.append(f'{sid} dup options')
                for k in ('q', 'qFr', 'explain', 'explainFr'):
                    if k not in st: errs.append(f'{sid} missing {k}')
            elif t == 'tf':
                if not isinstance(st['answer'], bool): errs.append(f'{sid} tf answer not bool')
            elif t == 'input':
                if not st.get('answers'): errs.append(f'{sid} no answers')
            elif t == 'match':
                if len(st['pairs']) > 4: errs.append(f'{sid} >4 pairs')
                rs = [p[1] for p in st['pairs']]
                if len(set(rs)) != len(rs): errs.append(f'{sid} dup right')
            elif t == 'order':
                if len(set(st['items'])) != len(st['items']): errs.append(f'{sid} dup items')
            elif t == 'write':
                for k in ('q', 'qFr', 'model', 'modelFr', 'checks', 'minWords'):
                    if k not in st: errs.append(f'{sid} missing {k}')
            elif t == 'read':
                pass
            else:
                errs.append(f'{sid} unknown type {t}')
        for c in b['cards']:
            if c['id'] in cids: errs.append('dup card ' + c['id'])
            cids.add(c['id'])
            if not c['id'].startswith(b['id'] + ':'): errs.append('card prefix ' + c['id'])
            for f in ('x', 'e'):
                if not c.get(f): errs.append(f"card {c['id']} missing {f} ({'French explanation' if f == 'x' else 'English example'})")
aids = [w['id'] for w in ar['words']]
if len(set(aids)) != len(aids): errs.append('dup arabic id')
print('sessions', len(idx['sessions']), 'blocks', len(ids), 'steps', len(stepids), 'cards', len(cids), 'arabic', len(aids), 'lexicon words', len(LXW))
print('\n'.join(errs) if errs else 'OK: no structural error')
