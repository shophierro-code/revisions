"""Headless end-to-end run of the Kick-off app (kickoff/).
Usage: python3 -m http.server 8765 (in the repo root), then
       python3 tools/e2e_kickoff.py W H N [screenshot_dir]
Env: FR=1 also opens the French help on every screen that has it; FAKEMIC=0 tests the no-microphone path;
     SHOOT=id1,id2 screenshots these steps. The "scroll" list must stay empty."""
import json, sys, re, base64, gzip, urllib.parse, os
from playwright.sync_api import sync_playwright

BASE = os.environ.get('BASE', 'http://127.0.0.1:8765/kickoff/')
root = os.environ.get('REPO', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
idx = json.load(open(root + '/kickoff/content/index.json'))
steps = {}
for s in idx['sessions']:
    d = json.load(open(root + '/kickoff/content/' + s['file']))
    for p in d['parts']:
        for st in p['steps']:
            steps[st['id']] = st
FR = os.environ.get('FR') == '1'
FAKEMIC = os.environ.get('FAKEMIC', '1') != '0'
SHOOT = set(filter(None, os.environ.get('SHOOT', '').split(',')))
CHROME = '/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None
SAMPLE = 'my name is Alex. I am ten years old. i am in Year 6. My favourite sport is football'


def run(vw, vh, n_sessions, shot_dir=None, label='', wrong_every=4):
    out = {'vp': f'{vw}x{vh}', 'scroll': [], 'minK': 1.0, 'errors': [], 'bilans': [], 'types': {}}
    with sync_playwright() as p:
        args = ['--no-sandbox'] + (['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream'] if FAKEMIC else [])
        br = p.chromium.launch(executable_path=CHROME, headless=True, args=args) if CHROME else p.chromium.launch(headless=True, args=args)
        mobile = vw < 600
        ctx = br.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2, is_mobile=mobile, has_touch=mobile, locale='fr-FR')
        if FAKEMIC:
            ctx.grant_permissions(['microphone'], origin=BASE.split('/kickoff')[0])
        page = ctx.new_page()
        page.on('console', lambda m: out['errors'].append(m.text) if m.type == 'error' and 'fonts.g' not in m.text and 'ERR_' not in m.text else None)
        page.on('pageerror', lambda e: out['errors'].append('PAGEERROR ' + str(e)))
        page.goto(BASE + '?c=WyJhQGV4YW1wbGUuY29tIiwiYkBleGFtcGxlLmNvbSJd')
        page.wait_for_selector('#f-name')
        shot_n = [0]

        def shoot(tag):
            if shot_dir:
                shot_n[0] += 1
                page.screenshot(path=f'{shot_dir}/{label}{shot_n[0]:03d}_{tag}.png')

        def check(tag, sh=False):
            sc = page.evaluate("()=>{const b=document.querySelector('.fit');const i=b&&b.firstElementChild;return {scroll:b?b.classList.contains('scroll'):null,over:b?b.scrollHeight-b.clientHeight:0,k:i?parseFloat(getComputedStyle(i).getPropertyValue('--k')):1}}")
            if sc['scroll']: out['scroll'].append(f"{tag}:+{sc['over']}px")
            out['minK'] = min(out['minK'], sc['k'] or 1)
            if (sc['k'] or 1) < 0.85: out.setdefault('small', []).append(f"{tag}:{sc['k']}")
            if sh: shoot(tag)

        def fr_on(tag, sh):
            fb = page.query_selector('.frb:not(.off):not(.on)')
            if fb:
                fb.click(); page.wait_for_timeout(40); check(tag + '_FR', sh)

        check('setup', True)
        page.fill('#f-name', 'Alex')
        page.click('[data-a="setupSave"]')
        page.wait_for_selector('[data-a="start"]')
        page.wait_for_timeout(300)
        check('home', True)
        qn = 0
        seen = set()
        for sn in range(n_sessions):
            page.click('[data-a="start"]')
            guard = 0; said = set()
            while guard < 500:
                guard += 1
                page.wait_for_timeout(40)
                if page.query_selector('#mailbtn'):
                    break
                fi = page.query_selector('.fitin')
                if not fi:
                    out['errors'].append('no .fitin'); break
                stid = fi.get_attribute('data-step'); typ = fi.get_attribute('data-type')
                first = typ not in seen
                sh = (first and sn == 0) or stid in SHOOT
                out['types'][typ] = out['types'].get(typ, 0) + 1
                check(f's{sn+1}_{stid}', sh)
                st = steps.get(stid, {})
                if typ == 'say' and stid not in said:
                    said.add(stid)
                    if page.query_selector('[data-a="rec"]'):
                        page.click('[data-a="rec"]'); page.wait_for_timeout(700)
                        if page.query_selector('.recb.on'):
                            check(f's{sn+1}_{stid}_rec', sh)
                            page.click('[data-a="rec"]')
                            page.wait_for_timeout(500)
                    if page.query_selector('[data-a="selfrate"]'):
                        page.click('[data-a="selfrate"][data-v="good"]'); page.wait_for_timeout(60)
                        check(f's{sn+1}_{stid}_rated', sh)
                    if FR: fr_on(f's{sn+1}_{stid}', sh)
                    if page.query_selector('[data-a="saydone"]'):
                        check(f's{sn+1}_{stid}_nomic', sh)
                        page.click('[data-a="saydone"]')
                    else:
                        page.click('.bar [data-a="next"]')
                    seen.add(typ); continue
                if typ == 'words' and first:
                    for t in page.query_selector_all('.wt')[:2]: t.click()
                    if FR: fr_on(f's{sn+1}_{stid}', sh)
                if typ == 'read' and first:
                    if page.query_selector('[data-a="gloss"]'):
                        page.click('[data-a="gloss"]'); page.wait_for_timeout(60)
                        page.click('.sh [data-a="gl"][data-v="0"]'); page.wait_for_timeout(60)
                        if sh: shoot('gloss_sheet')
                        page.click('.sh .btn[data-a="closeSheet"]'); page.wait_for_timeout(60)
                    ws = page.query_selector_all('.extract .w')
                    for w in ws[3:]:
                        if len(w.inner_text()) >= 5: w.click(); break
                    page.wait_for_timeout(60)
                    check(f's{sn+1}_{stid}_tapped', sh)
                if typ == 'audio' and first:
                    page.click('[data-a="aplay"]'); page.wait_for_timeout(40)
                    page.click('[data-a="ashow"]'); page.wait_for_timeout(40)
                    check(f's{sn+1}_{stid}_shown', sh)
                if typ in ('intro', 'card') and FR and first:
                    fr_on(f's{sn+1}_{stid}', sh)
                if page.query_selector('.bar [data-a="next"]') and typ not in ('write',):
                    if FR and typ in ('listen', 'mcq', 'spell', 'build', 'follow', 'sort', 'match'): fr_on(f's{sn+1}_{stid}_answered', False)
                    page.click('.bar [data-a="next"]'); seen.add(typ); continue
                if typ in ('listen', 'mcq'):
                    qn += 1
                    ans = st['answer']; n = len(st['options'])
                    pick = ans if qn % wrong_every else (ans + 1) % n
                    page.click(f'[data-a="pick"][data-v="{pick}"]')
                elif typ == 'spell':
                    qn += 1
                    page.fill('#inp', st['answers'][0] if qn % wrong_every else 'xyz')
                    page.click('[data-a="check"]')
                elif typ == 'build':
                    for i in range(len(st['words'])):
                        page.click(f'[data-a="bpick"][data-v="w{i}"]')
                    check(f's{sn+1}_{stid}_built', sh)
                    page.click('[data-a="bcheck"]')
                elif typ == 'follow':
                    for i in st['order']:
                        page.click(f'[data-a="fpick"][data-v="{i}"]')
                    page.click('[data-a="fcheck"]')
                elif typ == 'sort':
                    k = 0
                    while page.query_selector('.sortc') and k < 12:
                        k += 1
                        word = page.inner_text('.sortc b').strip()
                        it = next(x for x in st['items'] if x['t'] == word)
                        b = it['b'] if k != 3 else (it['b'] + 1) % len(st['buckets'])
                        page.click(f'[data-a="sbucket"][data-v="{b}"]'); page.wait_for_timeout(30)
                        if k == 3: check(f's{sn+1}_{stid}_mid', sh)
                elif typ == 'match':
                    for li in range(len(st['pairs'])):
                        page.click(f'[data-a="ml"][data-v="{li}"]')
                        page.click(f'[data-a="mr"][data-v="{li}"]')
                    page.click('[data-a="mcheck"]')
                elif typ == 'write':
                    if page.query_selector('.ta'):
                        page.fill('.ta', SAMPLE)
                        page.click('.stem[data-v="0"]') if sh else None
                        check(f's{sn+1}_{stid}_typed', sh)
                        page.click('[data-a="wcheck"]'); page.wait_for_timeout(40)
                        check(f's{sn+1}_{stid}_auto', sh)
                        if FR: fr_on(f's{sn+1}_{stid}_auto', sh)
                        page.click('[data-a="wsubmit"]'); page.wait_for_timeout(40)
                    page.click('[data-a="wself"][data-v="0"]')
                    check(f's{sn+1}_{stid}_model', sh)
                    if FR: fr_on(f's{sn+1}_{stid}_model', sh)
                    page.click('.bar [data-a="next"]'); seen.add(typ); continue
                elif typ == 'rq':
                    page.click('[data-a="rpick"]')
                else:
                    out['errors'].append(f'stuck on {stid} {typ}'); break
                page.wait_for_timeout(30)
                check(f's{sn+1}_{stid}_answered', sh)
                seen.add(typ)
            check(f's{sn+1}_END', sn == 0)
            href = ''
            for _ in range(50):
                href = page.get_attribute('#mailbtn', 'href') or ''
                if href.startswith('mailto:'): break
                page.wait_for_timeout(100)
            out['bilans'].append(href)
            page.click('.bar [data-a="go"][data-v="home"]')
            page.wait_for_timeout(200)
            check(f'home_after_s{sn+1}', sn == 0)
        for v in ('lex', 'season'):
            page.click(f'.nav [data-v="{v}"]'); page.wait_for_timeout(150); check(v, True)
        page.click('.nav [data-v="lex"]'); page.wait_for_timeout(100)
        out['lex'] = page.evaluate("()=>{const s=JSON.parse(localStorage.getItem('kickoff.v1'));const l=Object.values(s.lex||{});return {words:l.length,hard:l.filter(e=>e.st==='hard').length,pending:l.filter(e=>e.st==='pending').length,withX:l.filter(e=>e.x).length,deck:Object.keys(s.deck).length,sk:s.sk}}")
        for f in ('all', 'hard'):
            if page.query_selector(f'[data-a="lexF"][data-v="{f}"]'):
                page.click(f'[data-a="lexF"][data-v="{f}"]'); page.wait_for_timeout(80); check(f'lex_{f}', True)
        if page.query_selector('.lxr'):
            page.click('.lxr'); page.wait_for_timeout(120); shoot('lex_sheet')
            page.click('.sh [data-a="closeSheet"]'); page.wait_for_timeout(60)
        if page.query_selector('#lxq'):
            page.fill('#lxq', 'sh'); page.wait_for_timeout(120); check('lex_search', True); page.fill('#lxq', ''); page.wait_for_timeout(60)
        if page.query_selector('[data-a="freeReview"]'):
            page.click('[data-a="freeReview"]'); page.wait_for_timeout(120)
            for _ in range(40):
                fi = page.query_selector('.fitin')
                if not fi or page.query_selector('.nav'): break
                check('practice_' + (fi.get_attribute('data-type') or ''))
                if page.query_selector('.bar [data-a="next"]'): page.click('.bar [data-a="next"]')
                elif page.query_selector('[data-a="rpick"]'): page.click('[data-a="rpick"]')
                page.wait_for_timeout(40)
            out['after_practice_view'] = page.evaluate("()=>document.querySelector('.nav button.on')?.dataset.v")
        page.click('.nav [data-v="home"]'); page.wait_for_timeout(100)
        page.click('[data-a="settings"]'); page.wait_for_timeout(100); shoot('settings')
        br.close()
    return out


if __name__ == '__main__':
    vw, vh, n = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    shots = sys.argv[4] if len(sys.argv) > 4 else None
    if shots: os.makedirs(shots, exist_ok=True)
    res = run(vw, vh, n, shots, label=f'{vw}x{vh}_' if shots else '')
    bil = res.pop('bilans')
    print(json.dumps(res, ensure_ascii=False))
    for i, h in enumerate(bil):
        q = urllib.parse.urlparse(h)
        params = urllib.parse.parse_qs(q.query)
        subj = params.get('subject', [''])[0]; body = params.get('body', [''])[0]
        m = re.search(r'KICKOFF-DATA v1\s+([GJ]):([A-Za-z0-9+/=\s]+)', body)
        data = None
        if m:
            raw = base64.b64decode(re.sub(r'\s+', '', m.group(2)))
            data = json.loads(gzip.decompress(raw) if m.group(1) == 'G' else raw)
        print(f'--- BILAN {i+1}: to={q.path} len(url)={len(h)} subject={subj!r}')
        print(body.split('— Pour Claude')[0])
        if data:
            print('DATA keys:', list(data.keys()), '| parts:', list(data['parts'].keys()), '| deck:', len(data['state']['deck']), '| ratings:', data['state']['ratings'])
