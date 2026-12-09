import json, sys, re, base64, gzip, urllib.parse, os
from playwright.sync_api import sync_playwright
BASE = os.environ.get('BASE', 'http://127.0.0.1:8765/')
root = os.environ.get('REPO', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
idx = json.load(open(root + '/content/index.json'))
steps = {}
for s in idx['sessions']:
    d = json.load(open(root + '/content/' + s['file']))
    for b in d['blocks']:
        for st in b['steps']:
            steps[st['id']] = st
import os
SHOOT = set(filter(None, os.environ.get('SHOOT', '').split(',')))
SAMPLE = ("The writer uses the verb hurled which suggests that the wind is very violent and aggressive, "
          "as if it is attacking the little station. This makes the reader feel that Mina and the people on the "
          "train are in real danger, and it creates tension.")

def run(vw, vh, n_sessions, shot_dir=None, label='', wrong_every=4):
    out = {'vp': f'{vw}x{vh}', 'scroll': [], 'minK': 1.0, 'errors': [], 'bilans': []}
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox'])
        mobile = vw < 600
        ctx = br.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2, is_mobile=mobile, has_touch=mobile, locale='fr-FR')
        page = ctx.new_page()
        page.on('console', lambda m: out['errors'].append(m.text) if m.type == 'error' and 'fonts.g' not in m.text and 'ERR_' not in m.text else None)
        page.on('pageerror', lambda e: out['errors'].append('PAGEERROR ' + str(e)))
        page.goto(BASE + "?c=WyJhQGV4YW1wbGUuY29tIiwiYkBleGFtcGxlLmNvbSJd#nom=Alex")
        page.wait_for_selector('#f-name')
        if shot_dir: page.screenshot(path=f'{shot_dir}/{label}00_setup.png')
        page.click('[data-a="setupSave"]')
        page.wait_for_selector('[data-a="start"]')
        page.wait_for_timeout(300)
        shot_n = [0]
        def check(tag, shoot=False):
            sc = page.evaluate("()=>{const b=document.querySelector('.fit');const i=b&&b.firstElementChild;return {scroll:b?b.classList.contains('scroll'):null,k:i?parseFloat(getComputedStyle(i).getPropertyValue('--k')):1}}")
            if sc['scroll']: out['scroll'].append(tag)
            out['minK'] = min(out['minK'], sc['k'] or 1)
            if shot_dir and shoot:
                shot_n[0] += 1
                page.screenshot(path=f'{shot_dir}/{label}{shot_n[0]:02d}_{tag}.png')
        check('home', True)
        qn = 0
        shot_types = {'intro', 'card', 'read', 'mcq', 'tf', 'input', 'match', 'order', 'write', 'learn', 'rq', 'end'}
        shot_seen = set()
        for sn in range(n_sessions):
            page.click('[data-a="start"]')
            guard = 0
            while guard < 400:
                guard += 1
                page.wait_for_timeout(40)
                if page.query_selector('#mailbtn'):
                    break
                fi = page.query_selector('.fitin')
                stid = fi.get_attribute('data-step'); typ = fi.get_attribute('data-type')
                first_time = typ not in shot_seen
                check(f's{sn+1}_{stid}', shoot=(first_time and sn == 0) or stid in SHOOT)
                if page.query_selector('.bar [data-a="next"]'):
                    page.click('.bar [data-a="next"]'); continue
                st = steps.get(stid, {})
                if typ in ('mcq', 'tf'):
                    qn += 1
                    if typ == 'tf': correct = 'True' if st['answer'] else 'False'
                    else: correct = st['options'][st['answer']]
                    opts = page.query_selector_all('.opt[data-a="pick"]')
                    target = None
                    for o in opts:
                        txt = o.inner_text().split('\n', 1)[-1].strip()
                        is_ok = txt.replace('“', '"').replace('”', '"') == correct.replace('“', '"').replace('”', '"') or txt == correct
                        if (qn % wrong_every == 0) != is_ok:
                            target = o; break
                    (target or opts[0]).click()
                    page.wait_for_timeout(30)
                    if first_time: shot_seen.add(typ); check(f's{sn+1}_{stid}_answered', shoot=sn == 0)
                elif typ == 'input':
                    page.fill('#inp', st['answers'][0]); page.click('[data-a="check"]')
                    if first_time: shot_seen.add(typ); check(f's{sn+1}_{stid}_answered', shoot=sn == 0)
                elif typ == 'match':
                    for li, pr in enumerate(st['pairs']):
                        page.click(f'[data-a="ml"][data-v="{li}"]')
                        for r in page.query_selector_all('[data-a="mr"]'):
                            if r.inner_text().strip().startswith(pr[1].strip()[:12]):
                                r.click(); break
                    page.click('[data-a="mcheck"]')
                    if first_time: shot_seen.add(typ); check(f's{sn+1}_{stid}_answered', shoot=sn == 0)
                elif typ == 'order':
                    for i in range(len(st['items'])):
                        page.click(f'[data-a="opick"][data-v="{i}"]')
                    page.click('[data-a="ocheck"]')
                    if first_time: shot_seen.add(typ); check(f's{sn+1}_{stid}_answered', shoot=sn == 0)
                elif typ == 'write':
                    page.fill('.ta', SAMPLE)
                    page.click('[data-a="wsubmit"]')
                    page.wait_for_timeout(30)
                    if page.query_selector('[data-a="wsubmit"]'):
                        page.click('[data-a="wsubmit"]')
                    page.click('[data-a="wcheck"][data-v="0"]')
                    if first_time: shot_seen.add(typ); check(f's{sn+1}_{stid}_answered', shoot=sn == 0)
                elif typ == 'rq':
                    page.click('.opt[data-a="rpick"]')
                    if first_time: shot_seen.add(typ); check(f's{sn+1}_{stid}_answered', shoot=sn == 0)
                else:
                    out['errors'].append(f'stuck on {stid} {typ}'); break
                if first_time: shot_seen.add(typ)
            # session end
            check(f's{sn+1}_END', shoot=sn == 0)
            href = ''
            for _ in range(50):
                href = page.get_attribute('#mailbtn', 'href') or ''
                if href.startswith('mailto:'): break
                page.wait_for_timeout(100)
            out['bilans'].append(href)
            page.click('.bar [data-a="go"][data-v="home"]')
            page.wait_for_timeout(200)
            check(f'home_after_s{sn+1}', shoot=(sn == 0))
        for v in ('path', 'cards'):
            page.click(f'.nav [data-v="{v}"]'); page.wait_for_timeout(150); check(v, True)
        br.close()
    return out

if __name__ == '__main__':
    vw, vh, n = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    shots = sys.argv[4] if len(sys.argv) > 4 else None
    res = run(vw, vh, n, shots, label=f'{vw}x{vh}_' if shots else '')
    bil = res.pop('bilans')
    print(json.dumps(res, ensure_ascii=False))
    for i, h in enumerate(bil):
        q = urllib.parse.urlparse(h)
        params = urllib.parse.parse_qs(q.query)
        subj = params.get('subject', [''])[0]; body = params.get('body', [''])[0]
        m = re.search(r'([GJ]):([A-Za-z0-9+/=\s]+)$', body)
        data = None
        if m:
            raw = base64.b64decode(re.sub(r'\s+', '', m.group(2)))
            data = json.loads(gzip.decompress(raw) if m.group(1) == 'G' else raw)
        print(f'--- BILAN {i+1}: to={q.path} len(url)={len(h)} subject={subj!r}')
        print(body.split('— Pour Claude')[0])
        if data:
            print('DATA keys:', list(data.keys()), '| blocks:', list(data['blocks'].keys()), '| deck size:', len(data['state']['deck']), '| xp:', data['state']['xp'])
