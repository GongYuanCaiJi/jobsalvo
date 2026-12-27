#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
prefs —— 使用者的偏好:他寫的偏好筆記、標過的卡和原話、每家公司用哪一份履歷、跟他喜歡過的有多像(排序用的分數)。只挑,不改寫。
"""
import os, re, sys, json, math, collections, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board_doc as bd      # noqa: E402
import config as cf         # noqa: E402
import card                # noqa: E402

MARK = {'like': '喜歡', 'grow': '可努力', 'meh': '還好', 'dislike': '不喜歡'}

NOTE_CUSTOM = '## 使用者自訂'
NOTE_AGENT = '## Agent 假設'


def _note_section(text, heading):
    lines = text.splitlines()
    start = next((i + 1 for i, line in enumerate(lines) if line.strip() == heading), None)
    if start is None:
        return None
    end = next((i for i in range(start, len(lines)) if lines[i].startswith('## ')), len(lines))
    return '\n'.join(lines[start:end]).strip('\n')


def _render_note(custom, agent):
    custom = str(custom or '').strip('\n')
    agent = str(agent or '').strip('\n')
    return f'# 偏好筆記\n\n{NOTE_CUSTOM}\n\n{custom}\n\n{NOTE_AGENT}\n\n{agent}\n'


def _write_note(custom, agent, path=None):
    path = path or cf.PREFERENCE_NOTE
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(_render_note(custom, agent))
    os.replace(tmp, path)


def read_note(path=None):
    """偏好筆記全文;沒有兩個區塊時,回傳的文字補上空的區塊,已有的內容照留。
    只讀:看設定、組 prompt 預覽都會叫,不能順手改他的檔(GET 不做事)。要把檔補齊用 ensure_note。"""
    path = path or cf.PREFERENCE_NOTE
    try:
        with open(path, encoding='utf-8') as f:
            current = f.read()
    except OSError:
        current = ''
    custom = _note_section(current, NOTE_CUSTOM)
    agent = _note_section(current, NOTE_AGENT)
    if custom is not None and agent is not None:
        return current
    return _render_note(custom or '', agent or '')


def ensure_note(path=None):
    """偏好筆記沒有兩個區塊時把檔案補上空的區塊(真的要派 agent 改筆記之前),已有的內容照留。"""
    path = path or cf.PREFERENCE_NOTE
    text = read_note(path)
    try:
        with open(path, encoding='utf-8') as f:
            complete = f.read() == text            # 兩個區塊都在時 read_note 原樣回傳
    except OSError:
        complete = False
    if not complete:
        _write_note(_note_section(text, NOTE_CUSTOM) or '', _note_section(text, NOTE_AGENT) or '', path)
    return text


def note_sections(path=None):
    """偏好筆記的兩個區塊,沒有的回空字串。只讀(read_note)。"""
    text = read_note(path)
    return (_note_section(text, NOTE_CUSTOM) or '', _note_section(text, NOTE_AGENT) or '')





def apply_agent_note(candidate, path=None, base=None):
    """接受 agent 的假設更新,但逐字保留使用者自訂區。回:agent 有沒有動自訂區。
    base:交給 agent 的那一份筆記。整理跟找缺同時跑、可以跑很久,這段時間他在看板上改的以現在的為準:
    自訂區一律留現在的,跟交給它的那份比才知道 agent 有沒有動(以前跟現在的比,他自己加的也算成 agent 改的);
    他在這段時間刪掉(或改寫成自訂)的假設,agent 照舊版原樣寫回來的那幾行不要。"""
    path = path or cf.PREFERENCE_NOTE
    old_custom, old_agent = note_sections(path)
    new_custom = _note_section(candidate, NOTE_CUSTOM)
    new_agent = _note_section(candidate, NOTE_AGENT)
    if new_custom is None or new_agent is None:
        raise ValueError('偏好筆記缺少使用者自訂或 Agent 假設區')
    new_agent = new_agent.rstrip('\n')
    base_custom, base_agent = old_custom, old_agent
    if base is not None:
        base_custom = _note_section(base, NOTE_CUSTOM) or ''
        base_agent = _note_section(base, NOTE_AGENT) or ''
    dropped = {line for line in base_agent.splitlines() if line.strip()} - set(old_agent.splitlines())
    if dropped:
        new_agent = '\n'.join(line for line in new_agent.splitlines() if line not in dropped)
    _write_note(old_custom, new_agent, path)
    return new_custom != base_custom


def save_note_from_ui(custom, agent, path=None):
    """使用者改動過的 agent 假設提升成自訂;沒改的條目仍標成假設。"""
    old_custom, old_agent = note_sections(path)
    old_items = {line for line in old_agent.splitlines() if line.strip()}
    kept, promoted = [], []
    for line in str(agent or '').splitlines():
        if not line.strip():
            continue
        (kept if line in old_items else promoted).append(line)
    custom = str(custom or '').strip('\n')
    if promoted:
        custom = '\n'.join(x for x in (custom, '\n'.join(promoted)) if x)
    _write_note(custom, '\n'.join(kept), path)


def hard_rules():
    """偏好筆記裡使用者自訂的那一區;交給 agent 的只有這一區,Agent 假設只給使用者看(#831)。"""
    custom, _agent = note_sections()
    return custom or '(目前沒有)'


def checked_resumes(resumes=None):
    resumes = cf.RESUMES.values() if resumes is None else resumes
    return [item for item in resumes if item.get('enabled', True)]


def resume_choice_lines(resumes=None):
    items = checked_resumes(resumes)
    if not items:
        return '  (目前沒有已勾選的履歷)'
    lines = []
    for item in items:
        files = item.get('files') or {}
        choices = [f'{lang}: {cf.path(files[lang])}' for lang in cf.LANGS if files.get(lang)]
        when = item.get('when') or '(沒寫什麼時候用)'
        line = f'  {item.get("id")}  {item.get("name") or item.get("id")}: 什麼時候用:{when}'
        lines.append(line + '\n    ' + ('; '.join(choices) if choices else '(沒有語言檔)'))
    return '\n'.join(lines)


def resume_selection_signature(resumes=None):
    items = checked_resumes(resumes)
    snapshot = []
    for item in items:
        files = item.get('files') or {}
        hashes = {}
        for lang in sorted(set(cf.LANGS)):
            ref = files.get(lang)
            digest = None
            if ref:
                try:
                    with open(cf.path(ref), 'rb') as f:
                        digest = hashlib.file_digest(f, 'sha256').hexdigest()
                except OSError:
                    pass
            hashes[lang] = {'configured': bool(ref), 'sha256': digest}
        snapshot.append({
            'id': item.get('id', ''),
            'name': item.get('name', ''),
            'when': item.get('when', ''),
            'files': hashes,
        })
    value = {'languages': sorted(set(cf.LANGS)), 'resumes': snapshot}
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()


def feedback_signature(value):
    return hashlib.sha256(str(value or '').strip().encode('utf-8')).hexdigest()


def valid_resume_pick(resume_id, lang, resumes=None):
    if not isinstance(lang, str) or lang not in cf.LANGS:
        return False
    item = next((r for r in checked_resumes(resumes) if r.get('id') == resume_id), None)
    path = (item.get('files') or {}).get(lang) if item else None
    return bool(path)


# 卡上「原因」那格有些被 agent 接著寫了投遞紀錄(表單怎麼填、送出頁長怎樣),甚至整格都是。
# 那不是他的反應。從紀錄開頭的固定字樣切掉,只留前面他的話;只切不改,切錯頂多少一句。
AGENT_LOG=re.compile(r'送出頁|表單送出|頁面顯示|投的時候|連結欄|之前被標已投遞|20\d\d-\d\d 投的|實際送出的是')

def his_words(note):
    note = (note or '').strip()
    m = AGENT_LOG.search(note)
    return (note[:m.start()] if m else note).rstrip(' 　,，。;；:：\n')


def company_of(j):
    """卡片歸在哪一家:跟看板分組同一條規則(card.company,套設定的公司別名);認不出來回空字串。"""
    board = cf.C.get('board') or {}
    co = card.company(j, board.get('company_alias') or {}, board.get('title_words'))
    return '' if co == card.NO_COMPANY else co


def checked_summary(j):
    """卡片摘要拿去比相似度、排序的那段字:只留程式核對過的值和沒有紀錄的舊卡原字(#569 US11)。"""
    summary = j.get('sum') if isinstance(j.get('sum'), dict) else {}
    recorded = card.claims(j)
    kept = {key: value for key, value in summary.items()
            if (recorded.get(key) or {}).get('state') in (card.VERIFIED, None)}
    return json.dumps(kept, ensure_ascii=False)


def cards(fb, jobs):
    """他表過態的卡:喜歡/可努力/還好/不喜歡,或加進了準備區以後的階段。技術錯誤、移除的不算表態。"""
    out = []
    for j in jobs:
        v = fb.get(j['id'])
        if not isinstance(v, dict) or v.get('rm'):
            continue
        s = v.get('s')
        if s == 'techerr':
            continue
        pos = bool(v.get('app')) or s in ('like', 'grow')
        neg = s in ('meh', 'dislike') and not v.get('app')
        if not (pos or neg):
            continue
        mark = MARK.get(s) or ''
        if v.get('app'):
            mark = (mark + '、' if mark else '') + '加進準備區'
        note = his_words(v.get('n'))
        out.append({'id': j['id'], 'title': card.name(j), 'mark': mark, 'pos': pos, 'note': note})
    return out


def toks(text):
    text = (text or '').lower()
    out = re.findall(r'[a-z][a-z0-9+#.]{1,}', text)
    han = re.findall(r'[一-鿿]+', text)
    for h in han:
        out += [h[i:i + 2] for i in range(len(h) - 1)] or [h]
    return out


class Index:
    """BM25。標準參數(k1=1.5, b=0.75)。"""

    def __init__(self, docs):
        self.docs = [collections.Counter(toks(d)) for d in docs]
        self.len = [sum(c.values()) for c in self.docs]
        self.avg = (sum(self.len) / len(self.len)) if self.len else 1
        df = collections.Counter()
        for c in self.docs:
            df.update(c.keys())
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + .5) / (f + .5)) for t, f in df.items()}

    def score(self, query):
        q = collections.Counter(toks(query))
        res = []
        for c, L in zip(self.docs, self.len):
            s = 0.0
            for t in q:
                f = c.get(t)
                if f:
                    s += self.idf[t] * f * 2.5 / (f + 1.5 * (1 - .75 + .75 * L / self.avg))
            res.append(s)
        return res


def field_lines(label, values, pad=''):
    """交給 agent 的材料一欄一段:欄名一行,每一項自己一行,項目裡換行的續行再縮排;字裡的標點不會被讀成分隔。"""
    out = [f'{pad}- {label}:']
    for value in values:
        first, *rest = str(value).split('\n')
        out += [f'{pad}  - {first}'] + [f'{pad}    {line}' for line in rest]
    return out


def like_scores(fb, jobs):
    """每張職缺「像他喜歡過的程度 − 像他不喜歡過的程度」,換成 0-100 的百分位。不用 agent,算一次不到一秒。
    比的是職稱(去掉公司名)加卡片摘要裡核對過的值(checked_summary)。看板「最可能喜歡」那個排法,沒被判斷過的缺照這個排。"""
    byid = {j['id']: j for j in jobs}
    cs = cards(fb, jobs)

    def text(j):
        return _role_text(card.name(j), company_of(j)) + ' ' + checked_summary(j)[:800]
    P = [text(byid[c['id']]) for c in cs if c['pos'] and c['id'] in byid]
    N = [text(byid[c['id']]) for c in cs if not c['pos'] and c['id'] in byid]
    if not P or not N:
        return {}
    ip, inn = Index(P), Index(N)
    raw = {}
    for j in jobs:
        q = text(j)
        raw[j['id']] = sum(sorted(ip.score(q), reverse=True)[:3]) - sum(sorted(inn.score(q), reverse=True)[:3])
    order = sorted(raw, key=lambda k: raw[k])
    return {k: round(100 * i / max(1, len(order) - 1)) for i, k in enumerate(order)}


def _role_text(title, company):
    t = title or ''
    for w in re.split(r'[\s_·・/()（）\-]+', company or ''):
        if len(w) >= 2:
            t = re.sub(re.escape(w), ' ', t, flags=re.I)
    return t


def refresh_like(live=None):
    """把 like_scores 寫進看板資料(j.like)。找缺每輪收尾、reconcile 都會跑。"""
    def mut(data, fb):
        sc = like_scores(fb, data['jobs'])
        for j in data['jobs']:
            if j['id'] in sc:
                j['like'] = sc[j['id']]
    bd.set_data(mut, live=live or bd.LIVE)


def load(live=None):
    p = bd.load(live or bd.LIVE)
    return json.loads(p['fb']), p['data']['jobs']
