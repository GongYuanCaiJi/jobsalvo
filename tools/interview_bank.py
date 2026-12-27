#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
interview_bank —— 「🎤 面試準備」的資料:題目、哪一場用哪一題(和出處)、每一場什麼時候面。

存在看板資料的 bank(格式見 docs/interview-bank.md),分三層,各放各的東西:
  items   題目。只放題目本身:題面(對方怎麼問)、考點、準備材料、答案、走到哪一站。不寫哪一家、不寫出處。
  links   {卡片 id: {題目 id: {k, src, cite, quote, why, ov?}}}。這場要準備還是被問過、這題從哪來(出處網址、原文怎麼寫)、為什麼這場要準備。
          ov = 這場版:這一場想講得不一樣時,只換這場的那幾欄({b, focus, ask, ref},沒寫的照題目本身),題目不複製。
  共有    題目上 shared=True:每一場面試都自動帶上(不用一場一場勾),追問跟著原題。改一次全部更新;某一場要不同就用這場版。
  rounds  {卡片 id: [{at, how, where, note}]}。這場面試排在什麼時候、怎麼面、在哪。
看板網頁和 tools/iv.py 都只走這裡的 apply(),規則只寫在這一處:不合規則的寫入直接擋下並說要放哪。
網頁送來的都是純文字,這裡轉成看板要的結構:
  題面、考點、準備材料  純文字 → 跳脫後包成 <p>(不收任何 HTML;連結寫 [文字](網址),看板顯示時才變成連結)
  逐字稿                空一行 = 下一段;「## 」開頭的一行 = 小標;小標把逐字稿切成好幾塊(A/B 版、60/90 秒版)
  站                    todo(還沒答)/ first(答過第一輪)/ wip(磨合中)/ ok(定案)
轉回來(給編輯框用)走同一套規則,編輯後再存不會變形。
"""
import re, html, time, os, hashlib

DEFAULT_CATS = ['自我介紹', '你這個人', '職涯方向與動機', '你怎麼做事', '你做過的事', '技術基本功', '待遇與條件', '反問面試官', '其他']
STAGES = ('todo', 'first', 'wip', 'ok')
KINDS = ('prep', 'asked')     # 這場要準備 / 這場被問過
# 出處:這題為什麼會出現在這場。順序就是面試頁上分區的順序(越可靠越前面)
SRCS = {
    'me': '我被問過',          # 我在這場被問到(k 一定是 asked)
    'this': '這家考過',        # 查到別人面這家/這個職缺被問過(cite 要有那一篇的網址、quote 要有原文)
    'other': '別家考過',       # 查到別人面別家同類職缺被問過(同上)
    'guess': '預想的',         # 沒查到出處:從職缺內容推的、常見題
}
HOWS = ('現場', '電話', '視訊', 'AI 錄影', '筆試', '其他')
# 題面只放對方怎麼問。出處、教練筆記、日期放錯地方時擋下來,說該放哪
_ASK_META = re.compile(r'答壞的樣子|實際考過|押中|沒有人回報|Claude|查無|出處|20\d\d-\d\d-\d\d')
_AT = re.compile(r'^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2})?$')


def _plain(h):
    """看板存的 HTML → 編輯框的純文字。連結寫成 [文字](網址),存回去還是純文字,看板顯示時才變成連結。"""
    t = re.sub(r'<a\s[^>]*?href="([^"]*)"[^>]*>(.*?)</a>', r'[\2](\1)', str(h or ''), flags=re.I | re.S)
    t = re.sub(r'<br\s*/?>', '\n', t, flags=re.I)
    t = re.sub(r'</p\s*>', '\n\n', t, flags=re.I)
    return html.unescape(re.sub(r'<[^>]+>', '', t)).strip()


def _para_html(text):
    ps = [p.strip() for p in re.split(r'\n\s*\n', str(text or '')) if p.strip()]
    return ''.join('<p>' + html.escape(p).replace('\n', '<br>') + '</p>' for p in ps)


DIVIDER = '──────'     # 逐字稿裡單獨一行:上面是一句話版本,下面是完整版。看板畫成線,面試備忘照它拆


def script_to_blocks(text):
    """逐字稿純文字 → [['h', 小標 html], ['s', [段落…]], …]。分界在網頁上打 --- 就好,存成 DIVIDER。"""
    text = re.sub(r'^[ \t]*-{3,}[ \t]*$', DIVIDER, str(text or ''), flags=re.M)
    blocks, paras = [], []
    def flush():
        if paras:
            blocks.append(['s', list(paras)]); paras.clear()
    for chunk in re.split(r'\n\s*\n', text.strip()):
        lines = chunk.strip().split('\n')
        rest = []
        for l in lines:
            if l.startswith('## '):
                if rest:
                    paras.append('\n'.join(rest)); rest = []
                flush(); blocks.append(['h', html.escape(l[3:].strip())])
            else:
                rest.append(l)
        if rest and '\n'.join(rest).strip():
            paras.append('\n'.join(rest).strip())
    flush()
    return blocks


def blocks_to_script(blocks):
    out = []
    for b in blocks or []:
        if b and b[0] == 'h':
            out.append('## ' + _plain(b[1]))
        elif b and b[0] == 's':
            out.extend(b[1])
    return '\n\n'.join(out)


def to_form(it):
    """看板裡的一題 → 編輯框的欄位。"""
    st = it.get('st')
    stage = 'ok' if st == 'ok' else 'wip' if st == 'wip' else ('first' if it.get('raw') else 'todo')
    return {'id': it.get('id', ''), 't': it.get('t', ''), 'cat': it.get('cat', ''), 'sub': it.get('sub', ''),
            'ask': _plain(it.get('ask')), 'focus': _plain(it.get('focus')), 'ref': _plain(it.get('ref')),
            'lim': it.get('lim') or 0, 'parent': it.get('parent') or '',
            'stage': stage, 'script': blocks_to_script(it.get('b')), 'rev': it.get('rev') or 0,
            'shared': bool(it.get('shared'))}


def _ask_html(text):
    """題面純文字 → html;寫了出處、日期、教練筆記就擋。"""
    hit = _ASK_META.search(str(text or ''))
    if hit:
        raise ValueError(f'題面只放對方怎麼問;「{hit.group(0)}」這類出處、日期或答題提醒要放考點或這場的出處')
    return _para_html(text)


def from_form(f, old=None):
    """編輯框送來的欄位 → 看板裡的一題(沒動到的欄位照舊,例如子題按鈕 picks)。"""
    it = dict(old or {})
    stage = f.get('stage') if f.get('stage') in STAGES else 'todo'
    it.update({
        'id': (old or {}).get('id') or f.get('id') or 'q' + str(int(time.time() * 1000)),
        't': str(f.get('t') or '').strip()[:300] or '(沒有題目)',
        'cat': str(f.get('cat') or '其他').strip()[:40],
        'sub': str(f.get('sub') or '').strip()[:60],
        'ask': _ask_html(f.get('ask')),
        'focus': _para_html(f.get('focus')),
        'ref': _para_html(f.get('ref')),
        'lim': max(0, min(3600, int(f.get('lim') or 0))),
        'st': {'ok': 'ok', 'wip': 'wip'}.get(stage, 'todo'),
        'raw': stage in ('first', 'wip', 'ok'),
        'b': script_to_blocks(f.get('script')),
        'rev': ((old or {}).get('rev') or 0) + 1,
    })
    if 'shared' in f:
        it['shared'] = bool(f.get('shared'))
    if 'parent' in f:
        it['parent'] = str(f.get('parent') or '').strip()
    if not it.get('parent'):
        it.pop('parent', None)
    if not it.get('shared') or it.get('parent'):
        it.pop('shared', None)                      # 追問跟著原題共有,自己不標
    it.pop('covers', None)
    it.setdefault('picks', [])
    if stage in ('wip', 'ok') and not any(b[0] == 's' for b in it['b']):
        raise ValueError('這題還沒有逐字稿,先寫了才能算磨合中或定案;也可以先選還沒答或答過第一輪')
    return it


OV = ('b', 'focus', 'ask', 'ref')     # 這場版換得掉的欄位


def norm_link(v):
    """一筆關聯的現行樣子 {k, src, cite, quote, why}。舊資料('prep'/'asked' 字串、note)照這裡補齊。"""
    v = {'k': v} if isinstance(v, str) else dict(v or {})
    if 'note' in v:
        v.setdefault('why', v.pop('note'))
    k = v.get('k') if v.get('k') in KINDS else 'prep'
    src = v.get('src') if v.get('src') in SRCS else ('me' if k == 'asked' else 'guess')
    out = {'k': k, 'src': src, 'cite': str(v.get('cite') or '').strip(), 'quote': str(v.get('quote') or '').strip(),
           'why': str(v.get('why') or '').strip()}
    ov = v.get('ov')
    if isinstance(ov, dict) and any(ov.get(key) for key in OV):
        out['ov'] = {key: ov[key] for key in OV if ov.get(key)}
    return out


def check_link(v):
    """一筆關聯合不合規則;不合就 ValueError 說哪裡不對。"""
    if v['k'] not in KINDS:
        raise ValueError('只能是要準備或被問過')
    if v['src'] not in SRCS:
        raise ValueError('出處只能是:' + '、'.join(SRCS.values()))
    if (v['k'] == 'asked') != (v['src'] == 'me'):
        raise ValueError('「被問過」就是「我被問過」;別人被問過的記成要準備,出處選這家考過或別家考過')
    if v['src'] in ('this', 'other'):
        # 出處要點得進那一篇;只有自己被問過(「我 2026-08-28 在…被問過」)沒有網頁可附
        if not re.search(r'https?://', v['cite']) and not v['cite'].startswith('我'):
            raise ValueError('查到的考題要附那一篇的網址(https://…),點了要能直接開那一篇;查不到就選「預想的」')
        if not v['quote']:
            raise ValueError('查到的考題要貼原文:那一篇怎麼寫就貼怎麼寫;付費牆後面看不到的,寫看得到的那一段')
    return v


def norm_round(r):
    r = dict(r or {})
    at = str(r.get('at') or '').strip().replace(' ', 'T')[:16]
    if not _AT.match(at):
        raise ValueError('面試時間寫成 2026-10-23 或 2026-10-23T15:00')
    how = str(r.get('how') or '').strip()
    if how not in HOWS:
        raise ValueError('面試方式只能是:' + '、'.join(HOWS))
    return {'at': at, 'how': how, 'where': str(r.get('where') or '').strip(),
            'note': str(r.get('note') or '').strip()}


def normalize(bank):
    """整份 bank 照現行格式補齊(舊關聯、舊欄位)。讀和寫都先過這一關。"""
    bank = dict(bank or {})
    bank.setdefault('cps', 4.2)
    bank['cats'] = list(bank.get('cats') or DEFAULT_CATS)
    bank['items'] = list(bank.get('items') or [])
    bank['links'] = {job: {q: norm_link(v) for q, v in (qs or {}).items()}
                     for job, qs in (bank.get('links') or {}).items() if qs}
    bank['rounds'] = {job: sorted((dict(r) for r in rs or []), key=lambda r: r.get('at', ''))
                      for job, rs in (bank.get('rounds') or {}).items() if rs}
    return bank


def shared_ids(bank):
    """共有的題:標了共有的原題,加上掛在它們底下的追問(追問跟著原題,不單獨共有)。"""
    items = bank.get('items') or []
    top = {it['id'] for it in items if it.get('shared') and not it.get('parent')}
    return [it['id'] for it in items if it['id'] in top or it.get('parent') in top]


def job_qids(bank, job):
    """這一場要用的題:這場自己勾的,加上共有的。"""
    have = {it['id'] for it in bank.get('items') or []}
    own = [q for q in (bank.get('links') or {}).get(job, {}) if q in have]
    return own + [q for q in shared_ids(bank) if q not in own]


def effective(bank, job, qid):
    """這一場看到的那一題:題目本身,有這場版的話,這場寫了的那幾欄換成這場的。"""
    it = next((x for x in bank.get('items') or [] if x.get('id') == qid), None)
    ov = ((bank.get('links') or {}).get(job) or {}).get(qid, {}).get('ov') if it else None
    if not ov:
        return it
    return dict(it, **{key: ov[key] for key in OV if ov.get(key)}, ov=True)


def variant_rev(it):
    """這場版編輯框裡那幾欄現在的版本(effective 拿到的那一題):這場版或共有版的字改了就不一樣。存這場版要帶打開時的這個。"""
    form = to_form(it)
    return hashlib.sha256('\0'.join(form[k] for k in ('script', 'focus', 'ask', 'ref')).encode()).hexdigest()[:12]


def apply(bank, op, form=None, item_id=None, job=None, kind='prep'):
    """改 bank,回新的 bank;不合規則就 ValueError。
    op='put'    新增或改一題(form = 編輯框欄位)
    op='del'    刪一題(也從每一場拿掉,也拿掉別題對它的「追問」)
    op='stage'  只改走到哪一站(kind = todo/first/wip/ok)
    op='link'   把一題記進某一場(job = 卡片 id):kind='prep'/'asked',form = {src, cite, why};kind=None 從那一場拿掉。
                form 帶 kids:它的追問一起記進去(已經記著的不動);拿掉時追問也一起,寫過出處、理由或這場版的留著
    op='share'  設成共有或取消(kind = True/False);追問不能單獨共有,跟著原題
    op='variant' 這場版:job = 卡片 id,form = {script, focus, ask, ref, rev}(沒寫或跟題目本身一樣的欄位照題目本身;rev = 打開時的 variant_rev);
                kind=None 還原成共有版
    op='restore' 放回刪掉、拿掉、還原掉的:form = 那一次的復原單(slip)
    op='round'  某一場的一輪面試:form = {at, how, where, note, old_at?}(改一輪要帶 old_at;新的一輪跟記過的同一個時間就擋下);kind=None 刪掉 old_at(或 at)那一輪"""
    bank = normalize(bank)
    items, links, rounds = bank['items'], bank['links'], bank['rounds']
    if op == 'del':
        items = [{k: v for k, v in it.items() if (k, v) != ('parent', item_id)} for it in items if it.get('id') != item_id]
        for v in links.values():
            v.pop(item_id, None)
    elif op == 'stage':
        # 只改走到哪一站(看板上點那顆狀態就能改),不碰題目和答案;規則跟編輯框同一套(沒有逐字稿不能算磨合中/定案)
        if kind not in STAGES:
            raise ValueError('不知道是哪一站')
        for i, it in enumerate(items):
            if it.get('id') == item_id:
                if kind in ('wip', 'ok') and not any(b[0] == 's' for b in it.get('b') or []):
                    raise ValueError('這題還沒有逐字稿,先寫了才能算磨合中或定案')
                items[i] = dict(it, st={'ok': 'ok', 'wip': 'wip'}.get(kind, 'todo'), raw=kind != 'todo', rev=(it.get('rev') or 0) + 1)
                break
        else:
            raise ValueError('找不到這一題')
    elif op == 'link':
        if not job:
            raise ValueError('沒說是哪一場面試')
        if not any(it.get('id') == item_id for it in items):
            raise ValueError('找不到這一題')
        kids = [it['id'] for it in items if it.get('parent') == item_id] if (form or {}).get('kids') else []
        if kind is None:
            mine = links.get(job, {})
            mine.pop(item_id, None)
            for q in kids:
                if mine.get(q) == norm_link('prep'):
                    del mine[q]
        elif kind in KINDS:
            old = links.get(job, {}).get(item_id) or {}
            f = dict(form or {})
            src = f.get('src') or ('me' if kind == 'asked' else old.get('src') if old.get('src') in ('this', 'other', 'guess') else 'guess')
            v = {'k': kind, 'src': src,
                 'cite': str(f['cite'] if 'cite' in f else old.get('cite') or '').strip(),
                 'quote': str(f['quote'] if 'quote' in f else old.get('quote') or '').strip(),
                 'why': str(f['why'] if 'why' in f else old.get('why') or '').strip()}
            if old.get('ov'):
                v['ov'] = old['ov']                 # 改出處不能把這場版弄丟
            links.setdefault(job, {})[item_id] = check_link(v)
            for q in kids:
                links[job].setdefault(q, norm_link('prep'))
        else:
            raise ValueError('只能是要準備、被問過或拿掉')
    elif op == 'share':
        for i, it in enumerate(items):
            if it.get('id') == item_id:
                if it.get('parent'):
                    raise ValueError('追問跟著原題,不能單獨設成共有:把它的原題設成共有')
                items[i] = dict(it, shared=True) if kind else {k: v for k, v in it.items() if k != 'shared'}
                break
        else:
            raise ValueError('找不到這一題')
    elif op == 'variant':
        if not job:
            raise ValueError('沒說是哪一場面試')
        base = next((it for it in items if it.get('id') == item_id), None)
        if not base:
            raise ValueError('找不到這一題')
        old = links.get(job, {}).get(item_id)
        if kind is None:
            if old:
                old = {k: v for k, v in old.items() if k != 'ov'}
                if old.get('src') == 'guess' and not (old.get('why') or old.get('cite')):
                    links[job].pop(item_id)         # 只是為了放這場版才有的關聯,版本拿掉就一起消失
                else:
                    links[job][item_id] = old
        else:
            f = dict(form or {})
            if f.get('rev') != variant_rev(effective(bank, job, item_id)):   # 跟 put 一樣:打開之後被改過就擋,不蓋掉
                raise ValueError(f'「{base.get("t")}」這場的內容在你打開之後被改過了(例如用手機),這次沒存。'
                                 '你打的字還在:先複製起來,關掉重新打開再改')
            now, ov = to_form(base), {}
            for key, field, store in (('b', 'script', script_to_blocks), ('focus', 'focus', _para_html),
                                      ('ask', 'ask', _ask_html), ('ref', 'ref', _para_html)):
                text = str(f.get(field) or '').strip()
                if text and text != now[field].strip():
                    ov[key] = store(text)
            if not ov:
                raise ValueError('這場版跟共有版一樣,沒有東西要存;想用共有版就按還原')
            links.setdefault(job, {})[item_id] = norm_link(dict(old or {}, ov=ov))
    elif op == 'restore':
        f = dict(form or {})
        it, ids = f.get('item'), {x.get('id') for x in items}
        if it:
            if it['id'] in ids:
                raise ValueError(f'「{it.get("t")}」已經在題庫裡了')
            top = {x.get('id') for x in items if not x.get('parent')}
            if it.get('parent') not in top:          # 刪掉之後原題也不在了(或變成追問):放回來自己一題
                it = {k: v for k, v in it.items() if k != 'parent'}
            busy = {x.get('parent') for x in items}   # 追問只有一層:刪掉之後另外掛了原題、或自己有了追問的不動
            items = [dict(x, parent=it['id']) if x.get('id') in (f.get('kids') or []) and not x.get('parent')
                     and x.get('id') not in busy and not it.get('parent') else x for x in items]
            items.insert(int(f.get('at') or 0), it)
            ids.add(it['id'])
        for where, qs in (f.get('links') or {}).items():
            for q, v in qs.items():
                v, now = norm_link(v), links.get(where, {}).get(q)
                if q not in ids:
                    raise ValueError('找不到這一題')
                if now not in (None, v, norm_link('prep'), {k: x for k, x in v.items() if k != 'ov'}):
                    raise ValueError('這題在這場後來又改過了,沒有放回去,免得蓋掉新的')
                links.setdefault(where, {})[q] = v
    elif op == 'round':
        if not job:
            raise ValueError('沒說是哪一場面試')
        f = dict(form or {})
        # 改和刪才拿掉原來那一輪(old_at);新記的不拿掉任何一輪
        old_at = str(f.get('old_at') or (f.get('at') if kind is None else '') or '').replace(' ', 'T')[:16]
        keep = [r for r in rounds.get(job, []) if r.get('at') != old_at]
        if kind is not None:
            r = norm_round(f)
            same = next((x for x in keep if x.get('at') == r['at']), None)
            if same and same != r:               # 時間就是一輪的名字:一樣就分不出是哪一輪,存下去前一輪會不見
                raise ValueError(f'{r["at"].replace("T", " ")} 已經記了一輪({same.get("how")}),這次沒存,免得蓋掉它。'
                                 '另外一輪請填上時間(不能跟它一樣);要改原來那一輪,按它旁邊的鉛筆(agent:iv.py round 加 --old-at)')
            keep += [] if same else [r]
        rounds[job] = sorted(keep, key=lambda r: r['at'])
    elif op == 'put':
        f = dict(form or {})
        fid = f.get('id')
        idx = next((i for i, it in enumerate(items) if fid and it.get('id') == fid), None)
        # 樂觀鎖定:改一題要帶讀出來時的 rev;那之後有人存過這題就擋,不整題蓋掉別人的改動
        if idx is not None and str(f.get('rev', '')) != str(items[idx].get('rev') or 0):
            raise ValueError(f'「{items[idx].get("t")}」在你打開之後被改過了,這次沒存。重新打開再改'
                             f'(agent:iv.py get {fid} 拿最新的 json,含 rev)')
        it = from_form(f, items[idx] if idx is not None else None)
        while idx is None and any(x.get('id') == it['id'] for x in items):   # 新題的 id 是現在的毫秒:同一毫秒寫兩題會撞
            it['id'] = 'q' + str(int(it['id'][1:]) + 1)
        if heading_problem(it, idx is not None):
            raise ValueError(heading_problem(it, idx is not None))
        if it.get('parent'):
            pa = next((x for x in items if x.get('id') == it['parent'] and x.get('id') != it['id']), None)
            if not pa:
                raise ValueError('追問要掛在題庫裡另一題底下')
            if pa.get('parent'):
                raise ValueError('追問只有一層:「' + pa.get('t', '') + '」本身是追問,掛到它的原題底下')
            if any(x.get('parent') == it['id'] for x in items):
                raise ValueError('這題底下有追問,不能再當別題的追問')
        if idx is None:
            items.append(it)
        else:
            items[idx] = it
        if it['cat'] not in bank['cats']:
            bank['cats'].insert(max(0, len(bank['cats']) - 1), it['cat'])
    else:
        raise ValueError('不知道要做什麼')
    bank['items'] = items
    bank['links'] = {k: v for k, v in links.items() if v}
    bank['rounds'] = {k: v for k, v in rounds.items() if v}
    return bank


def slip(before, after):
    """復原單:這一次改動從題庫拿掉的整份東西(刪掉的題、它的位置和追問;各場的出處、理由、這場版)。
    原樣送回 apply 的 'restore' 就放得回去。"""
    before, have = normalize(before), {it.get('id') for it in after['items']}
    out = {'links': {job: gone for job, qs in before['links'].items()
                     if (gone := {q: v for q, v in qs.items() if v != after['links'].get(job, {}).get(q)})}}
    for at, it in enumerate(before['items']):
        if it.get('id') not in have:
            out.update(item=it, at=at, kids=[x['id'] for x in before['items'] if x.get('parent') == it.get('id')])
    return out


def heading_problem(it, saved=True):
    """逐字稿的小標只放同一個答案的段落或版本:寫了「追問」就是把另一題塞進來,有 HTML 就是舊資料沒清。"""
    for blk in it.get('b') or []:
        if blk and blk[0] == 'h':
            h = str(blk[1])
            if re.match(r'^[^（(]*追問', _plain(h)):   # 「可能的追問」;「沒 context 版（…不能賭他會追問）」不算
                pa = f'"parent": "{it.get("id")}"' if saved else '"parent" 填這一題存好後的 id(iv.py put 會印出來)'
                return f'「{it.get("t")}」的逐字稿有小標「{_plain(h)}」:那段拿掉,追問一題一題另寫,題目 json 帶 {pa}'
            if re.search(r'<[a-z/][^>]*>', h):
                return f'「{it.get("t")}」的小標「{_plain(h)}」裡有 HTML,打開編輯再存一次就會清掉'
    return ''


def problems(bank):
    """整份 bank 不合規則的地方(給 board_check 和 iv.py check 用)。回 [說明…]。"""
    bank = bank if isinstance(bank, dict) else {}
    out, ids = [], {it.get('id') for it in bank.get('items') or []}
    for it in bank.get('items') or []:
        hit = _ASK_META.search(_plain(it.get('ask')))
        if hit:
            out.append(f'「{it.get("t")}」的題面有「{hit.group(0)}」,要搬到考點或這場的出處')
        if it.get('covers'):
            out.append(f'「{it.get("t")}」還有舊的 covers 欄位')
        if heading_problem(it):
            out.append(heading_problem(it))
        if it.get('parent') and it['parent'] not in ids:
            out.append(f'「{it.get("t")}」追問的那一題不在題庫裡')
    for job, qs in (bank.get('links') or {}).items():
        for q, v in (qs or {}).items():
            if q not in ids:
                out.append(f'{job} 掛了一題不在題庫裡的 {q}')
                continue
            if not isinstance(v, dict) or 'src' not in v:
                out.append(f'{job} 的 {q} 沒有記出處')
                continue
            try:
                check_link(norm_link(v))
            except ValueError as e:
                out.append(f'{job} 的 {q}:{e}')
    for job, rs in (bank.get('rounds') or {}).items():
        for r in rs or []:
            try:
                norm_round(r)
            except ValueError as e:
                out.append(f'{job} 的面試時間:{e}')
    return out


def kids_line(items, qid):
    """原題的站只算它自己的答案;追問各自有站。回「追問 N 題,M 題還沒定案」,沒有追問回空字串。"""
    ks = [it for it in items if it.get('parent') == qid]
    if not ks:
        return ''
    todo = sum(1 for it in ks if to_form(it)['stage'] != 'ok')
    return f'追問 {len(ks)} 題,' + (f'{todo} 題還沒定案' if todo else '都定案')


def export_markdown(bank):
    """Readable, one-way export of the canonical board bank."""
    bank = normalize(bank if isinstance(bank, dict) else {})
    cats = bank['cats']
    items = list(bank['items'])
    rank = {name: index for index, name in enumerate(cats)}
    items.sort(key=lambda item: (rank.get(item.get('cat'), len(rank)), str(item.get('t') or '').casefold(),
                                 str(item.get('id') or '')))
    stages = {'todo': '還沒答', 'first': '答過第一輪', 'wip': '磨合中', 'ok': '定案'}
    lines = ['# 面試題庫', '', '題庫資料以看板的 bank 為準；此檔是唯讀匯出，不會反向匯入。',
             '', '## 題目']
    for item in items:
        form = to_form(item)
        lines.extend(['', f'### {form["t"]}', '', f'- ID：{form["id"]}',
                      f'- 分類：{form["cat"]}', f'- 子題：{form["sub"] or "無"}',
                      f'- 狀態：{stages.get(form["stage"], form["stage"])}'
                      + (f'(只算這一題;{kl})' if (kl := kids_line(bank['items'], form['id'])) else ''),
                      f'- 預計秒數：{form["lim"] or "未設定"}', '', '#### 題面',
                      form['ask'] or '（空白）', '', '#### 考點', form['focus'] or '（空白）',
                      '', '#### 準備材料', form['ref'] or '（空白）',
                      '', '#### 回答草稿', form['script'] or '（空白）'])
    return '\n'.join(lines).rstrip() + '\n'


def export_file(bank, home):
    """Atomically refresh the Markdown export, preserving mtime when content is unchanged."""
    path = os.path.join(home, 'interview-bank.md')
    content = export_markdown(bank)
    if os.path.exists(path):
        with open(path, encoding='utf-8') as source:
            if source.read() == content:
                return path
    os.makedirs(home, exist_ok=True)
    temporary = path + '.tmp'
    with open(temporary, 'w', encoding='utf-8') as target:
        target.write(content)
    os.replace(temporary, path)
    return path


def selftest():
    """規則的最小檢查:擋得住該擋的、存得進該存的。board_check 每次都跑。"""
    b = apply({}, 'put', {'t': '自我介紹', 'cat': '自我介紹', 'script': '我是誰'})
    q = b['items'][0]['id']
    for bad in ({'k': 'asked', 'src': 'this', 'cite': 'https://x', 'quote': 'x'}, {'k': 'prep', 'src': 'other'},
                {'k': 'prep', 'src': 'this', 'cite': '面試趣 2026-06-21 那篇', 'quote': 'x'},      # 沒網址點不進去
                {'k': 'prep', 'src': 'this', 'cite': 'https://x'}):                                # 沒原文
        try:
            check_link(dict({'cite': '', 'quote': '', 'why': ''}, **bad)); raise SystemExit('沒擋到 ' + str(bad))
        except ValueError:
            pass
    try:
        apply(b, 'put', {'t': 'x', 'ask': '2026-08-28 實際考過'}); raise SystemExit('題面沒擋')
    except ValueError:
        pass
    assert apply(b, 'link', None, q, 'K')['links']['K'][q]['src'] == 'guess'   # 從題庫勾題:沒給出處就是預想的
    b = apply(b, 'link', {'src': 'this', 'cite': 'https://x', 'quote': '怎麼評估一個模型的好壞'}, q, 'J')
    assert b['links']['J'][q] == {'k': 'prep', 'src': 'this', 'cite': 'https://x', 'quote': '怎麼評估一個模型的好壞', 'why': ''}
    check_link(norm_link({'src': 'other', 'cite': '我 2026-08-28 在別家的錄影面試被問過', 'quote': '你的優勢是什麼'}))   # 自己被問過沒有網頁
    b = apply(b, 'link', None, q, 'J', 'asked')
    assert b['links']['J'][q]['src'] == 'me'
    b = apply(b, 'round', {'at': '2026-10-23 15:00', 'how': '現場', 'where': '月球市'}, None, 'J')
    b = apply(b, 'round', {'at': '2026-10-21T14:30', 'how': '電話'}, None, 'J')
    assert [r['at'] for r in b['rounds']['J']] == ['2026-10-21T14:30', '2026-10-23T15:00']
    b = apply(b, 'round', {'old_at': '2026-10-21T14:30'}, None, 'J', None)
    assert len(b['rounds']['J']) == 1
    assert norm_link('asked') == {'k': 'asked', 'src': 'me', 'cite': '', 'quote': '', 'why': ''}
    kid = 'kid'
    b = apply(b, 'put', {'id': kid, 't': '追問', 'parent': q})
    get = lambda bank, i: to_form(next(x for x in bank['items'] if x['id'] == i))
    for bad in ({'t': '追問的追問', 'parent': kid}, dict(get(b, q), parent=kid)):
        try:
            apply(b, 'put', bad); raise SystemExit('追問超過一層沒擋 ' + str(bad))
        except ValueError:
            pass
    try:
        apply(b, 'put', {'t': 'x', 'script': '答案\n\n## 可能的追問\n\n問?答'}); raise SystemExit('追問寫進逐字稿沒擋')
    except ValueError:
        pass
    seen = get(b, q)                                   # 兩邊同時打開同一題
    b = apply(b, 'put', dict(seen, script='A 改的'))
    try:
        apply(b, 'put', dict(seen, script='B 改的')); raise SystemExit('B 拿舊的版本存,蓋掉了 A')
    except ValueError:
        pass
    b = apply(b, 'stage', None, q, None, 'first')
    try:
        apply(b, 'put', dict(get(b, q), rev=0)); raise SystemExit('改站之後拿舊版本存沒擋')
    except ValueError:
        pass
    b = apply(b, 'put', dict(get(b, q), script='B 重新打開再改'))
    assert get(b, q)['script'] == 'B 重新打開再改'
    assert problems({'items': [{'id': 'h', 't': 'h', 'b': [['h', '<h6>優點</h6>']]}]}), '小標的 HTML 沒抓到'
    assert not problems(b), problems(b)
    # 共有:設了每一場都有,追問跟著原題;這場版只換這場,還原就回來
    b = apply(b, 'link', None, q, 'K')
    b = apply(b, 'share', None, q, None, True)
    assert job_qids(b, 'Z') == [q, kid] and shared_ids(b) == [q, kid]
    try:
        apply(b, 'share', None, kid, None, True); raise SystemExit('追問單獨共有沒擋')
    except ValueError:
        pass
    seen = lambda job: variant_rev(effective(b, job, q))
    b = apply(b, 'variant', {'script': '這場講法', 'focus': '這場考點', 'rev': seen('Z')}, q, 'Z')
    assert blocks_to_script(effective(b, 'Z', q)['b']) == '這場講法' and effective(b, 'Z', q)['ov']
    assert blocks_to_script(effective(b, 'J', q)['b']) == 'B 重新打開再改' and 'ov' not in effective(b, 'J', q)
    b = apply(b, 'link', {'why': '改出處'}, q, 'Z')
    assert b['links']['Z'][q]['ov'], '改出處把這場版弄丟了'
    b = apply(b, 'variant', None, q, 'Z', None)
    assert 'ov' not in effective(b, 'Z', q) and b['links']['Z'][q]['why'] == '改出處'   # 有出處的關聯留著
    b = apply(b, 'variant', {'script': '只有這場版', 'rev': seen('Y')}, q, 'Y')
    b = apply(b, 'variant', None, q, 'Y', None)
    assert 'Y' not in b['links']                                                          # 只為放這場版才有的關聯一起消失
    b = apply(b, 'share', None, q, None, False)
    assert shared_ids(b) == [] and not problems(b), problems(b)


if __name__ == '__main__':
    selftest()
    print('ok')
