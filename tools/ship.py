#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ship —— 履歷這一段的接縫:每張卡用哪份履歷、哪個語言,以及它的可投遞夾。

jobsalvo 不管履歷怎麼寫、怎麼排版。它只認三件事:
  1. 履歷 × 語言:設定的 resume.resumes(在看板的「⚙ 設定」上傳),每份履歷一句 when(什麼樣的缺用它)、
     各語言一個檔(PDF 或 markdown 母稿)。跑準備區時 agent 讀 JD 判這張用哪份履歷、哪個語言,
     寫進卡片的 resume.recommend / resume.lang;使用者在看板上點過的(fb.variant / fb.lang)優先。
  2. 可投遞夾:<resume.ship_dir>/<卡名>-<sha1(網址)前12碼>/,含履歷、個別附件和程式產的合併版,
     ship.json 的 files 列個別檔, merged 列合併版。
  3. Markdown 母稿會以 headless Chrome 排成 PDF;既有 PDF 直接複製。可投遞夾再依序合併 files。
     某張卡可在「📎 這張用自己的檔」上傳,存在 fb[url].custom_file,用它代替該卡履歷。
     也可選多份檔交給同一個 agent,依各檔 skill 修改;等使用者收下或直接上傳 PDF 後,
     才替換可投遞夾中對應的檔案。

可投遞夾由 reconcile 建(uv run python tools/reconcile.py)。同內容的檔(履歷、附件、合併版)只在
可投遞夾底下的 .store 存一份,每張卡夾子裡的檔是它的硬連結:沒客製的卡共用同一份,客製版內容不同、自然是自己的。
"""
import os, sys, re, json, glob, shutil, hashlib, time, tempfile, contextlib, functools

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import config as cf
import board_doc as bd
import card_identity
import card_title
import pdf_tools as pdf
import pdf_preview
import markdown_pdf

STAGES = ('ready', 'ship')      # 有可投遞夾的階段
MERGED_FILE = 'merged.pdf'
STORE = '.store'                # 可投遞夾底下:同內容的檔只存一份在這,每張卡夾子裡的檔是它的硬連結


def _safe(name):
    return re.sub(r'[\\/:*?"<>|\s]+', '_', name).strip('_')[:60] or 'job'


PINNED_UNCHECKED = '你指定的履歷已經取消勾選,請重新選一份'
NOT_PICKED = '還沒挑履歷'


def _active_resumes():
    return [rid for rid, item in cf.RESUMES.items() if item.get('enabled', True)]


def _sent_version(f):
    """已投出的卡記下的「實際寄出的那一份」(<語言>-<履歷 ID>);沒記或不是已投出回 None。"""
    if f.get('app') != 'sent' or not f.get('sent_v'):
        return None
    lang, _, resume_id = str(f['sent_v']).partition('-')
    return (resume_id, lang) if resume_id and lang else None


def pick(j, fb):
    """這張卡用哪份履歷、哪個語言。挑履歷的規則只有這一份(看板照這裡的結果畫)。
    回 {resume_id, lang, problem, lang_from, pinned, sent}:
    - 已投出、記了實際寄出的那一份:照記的,之後改設定或按鈕都不改寫已經寄出去的事實
    - 你指定的(卡上的 resume_id / 舊的 variant)優先;被取消勾選就停下來(problem),不偷換
    - 沒指定用 agent 挑的(resume.recommend);挑的被取消勾選一樣停下來;兩個都沒有是「還沒挑履歷」
    - 語言不在清單上改用預設語言(第一個),lang_from 記原本要的那個,看板標出來"""
    f = fb.get(j['id']) or {}
    rz = j.get('resume') if isinstance(j.get('resume'), dict) else {}
    default_lang = cf.LANGS[0] if cf.LANGS else ''
    sent = _sent_version(f)
    if sent:
        return {'resume_id': sent[0], 'lang': sent[1], 'problem': '', 'lang_from': '', 'pinned': True, 'sent': True}
    active = _active_resumes()
    pinned = f.get('resume_id') or f.get('variant') or ''
    recommended = rz.get('recommend') or ''
    if pinned:
        resume_id, problem = (pinned, '') if pinned in active else ('', PINNED_UNCHECKED)
    elif recommended:
        resume_id, problem = (recommended, '') if recommended in active else ('', f'{cf.AGENT} 挑的履歷已經取消勾選,請選一份')
    else:
        resume_id, problem = '', NOT_PICKED
    wanted = f.get('lang') or rz.get('lang') or default_lang
    lang, lang_from = (wanted, '') if wanted in cf.LANGS else (default_lang, wanted)
    return {'resume_id': resume_id, 'lang': lang, 'problem': problem, 'lang_from': lang_from,
            'pinned': bool(pinned), 'sent': False}


def record_sent(fb, url, j=None, version=None, attached=None):
    """標成已投出時記下實際寄出的是哪一份(sent_v = <語言>-<履歷 ID>),連同實際附上的附件 id(sent_att)。只有這裡寫這兩欄;記過就不改。
    version:幫你填表送出前就記下的那一份(送出那幾分鐘他可能換了履歷);沒給就看這張的要寄的檔案(ship.json),
    都沒有才照現在挑的。挑不出來就不記(統計表算「不明」)。
    attached:有憑據的附件 id;沒給就照這張現在會附的。"""
    m = fb.get(url)
    if not isinstance(m, dict) or m.get('sent_v'):
        return None
    if not version:
        info = read_info(folder(url, name=card_title.name(j) if j else None, migrate=False))
        if info.get('lang') and info.get('variant'):
            version = f"{info['lang']}-{info['variant']}"
    if not version and j:
        resume_id, lang = resolve(j, fb)
        version = f'{lang}-{resume_id}' if resume_id and lang else None
    if version:
        m['sent_v'] = version
        lang, _, resume_id = version.partition('-')
        # 實際附上的附件跟履歷版本一起凍結(同一個寫入點)
        m['sent_att'] = attached if attached is not None else [
            str(a.get('id') or '') for a in attachments_for(fb, url, resume_id) if (a.get('files') or {}).get(lang)]
    return version


def resolve(j, fb):
    """回 (resume_id, lang);選不出履歷時 resume_id 是空的(原因看 pick)。"""
    p = pick(j, fb)
    return p['resume_id'], p['lang']


def _digest(path):
    try:
        with open(path, 'rb') as f:
            return hashlib.file_digest(f, 'sha256').hexdigest()
    except OSError:
        return ''


def source_sig(path):
    """原始檔的簽章(跟客製紀錄的 source_sig 同一種算法)。看板每次載入都要算每一份,照大小、修改時間記住。"""
    try:
        st = os.stat(path)
    except (OSError, TypeError):
        return ''
    return _sig_at(path, st.st_mtime_ns, st.st_size)


@functools.lru_cache(maxsize=256)
def _sig_at(path, _mtime_ns, _size):
    return _digest(path)


def item_key(kind, item_id, lang):
    """一筆客製紀錄的 key:每份檔、每個語言各記一筆。換語言不會拿另一個語言的客製版去寄,換回來那一份也還在。"""
    return f'{kind}:{item_id}:{lang}'


def _files_of(kind, item_id):
    """設定裡那一份履歷(kind='resume')或附件的 {語言: 檔}。"""
    if kind == 'resume':
        return (cf.RESUMES.get(item_id) or {}).get('files') or {}
    item = next((a for a in cf.ATTACHMENTS if str(a.get('id') or '') == item_id), None)
    return (item or {}).get('files') or {}


def _custom_entry(fb, url, item_id):
    """這份檔這張卡的客製紀錄(沒有回 {})。擋不擋送出看它的狀態。"""
    docs = (fb.get(url) or {}).get('custom_docs')
    entry = docs.get(item_id) if isinstance(docs, dict) else None
    return entry if isinstance(entry, dict) else {}


def _legacy_entry(fb, url):
    """更早的卡用一個 custom_file 代替挑中的履歷,當成已收下的客製版讀。"""
    rel = (fb.get(url) or {}).get('custom_file')
    if not rel:
        return {}
    rel = str(rel)
    return {'status': 'accepted', 'path': rel, 'name': os.path.basename(rel), 'legacy': True}


def _safe_custom_path(rel):
    if not isinstance(rel, str):
        return None
    rel = rel.replace('\\', '/').lstrip('/')
    if not rel.startswith('custom/') or '..' in rel.split('/'):
        return None
    full = os.path.realpath(os.path.join(cf.HOME, rel))
    home = os.path.realpath(cf.HOME)
    return full if full.startswith(home + os.sep) else None


def _frozen(fb, url):
    """已投出而且記了寄出版本:寄出去的檔不再跟著原稿、設定變(客製版不因原稿改過而判過期)。"""
    m = (fb or {}).get(url) or {}
    return bool(m.get('app') == 'sent' and m.get('sent_v'))


def _stale(entry, source):
    """已收下的客製版是從哪一份原始檔做的(source_sig);原始檔後來換過(或沒了)就對不上,不寄它。"""
    expected = entry.get('source_sig')
    return bool(entry.get('status') == 'accepted' and expected and (not source or source_sig(source) != expected))


def _custom_path(entry, source, frozen=False):
    if entry.get('status') != 'accepted' or not entry.get('path') or (not frozen and _stale(entry, source)):
        return None
    path = _safe_custom_path(entry['path'])
    return path if path and os.path.isfile(path) else None


def _chosen(fb, url, item_id, kind, source):
    """這份檔寄哪一個:收下的客製紀錄 > 舊的「這張用自己的檔」(只有履歷) > 原始檔。回 (路徑, 用的那筆客製紀錄或 None)。"""
    candidates = [_custom_entry(fb, url, item_id)]
    if kind == 'resume':
        candidates.append(_legacy_entry(fb, url))
    for entry in candidates:
        path = _custom_path(entry, source, _frozen(fb, url))
        if path:
            return path, entry
    return source, None


def _document(fb, url, item_id, kind, name, source, source_rel, skill, style):
    entry = _custom_entry(fb, url, item_id) or (_legacy_entry(fb, url) if kind == 'resume' else {})
    path, used = _chosen(fb, url, item_id, kind, source)
    return {
        'id': item_id, 'kind': kind, 'name': name, 'source': source, 'source_rel': source_rel, 'skill': skill,
        'entry': entry,
        'custom_path': _safe_custom_path(entry.get('candidate_path') or entry.get('path')),
        'effective_path': markdown_pdf.sent_file(path),
        'custom': used is not None, 'custom_rel': str(used['path']) if used else '',
        'style_path': style,
        'stale': False if _frozen(fb, url) else _stale(entry, source),
    }


def attachments_for(fb, url, resume_id):
    """這張卡用這份履歷會附哪幾份附件(登記在設定裡的)。已投出的卡只算寄出那一次記下的(sent_att),
    之後新登記、停用、改履歷範圍都不動已經寄出去的事實;這張不寄的(drop_att)照職缺要求排除。"""
    m = (fb.get(url) or {})
    if _frozen(fb, url) and isinstance(m.get('sent_att'), list):
        sent = set(m['sent_att'])
        return [a for a in cf.ATTACHMENTS if str(a.get('id') or '') in sent]
    dropped = m.get('drop_att') or {}    # 這張不寄的附件(職缺要求,原句記在值裡,#449)
    out = []
    for attachment in cf.ATTACHMENTS:
        if not attachment.get('enabled', True) or str(attachment.get('id') or '') in dropped:
            continue
        allowed = attachment.get('resume_ids') or []
        if allowed and resume_id not in allowed:
            continue
        out.append(attachment)
    return out


def documents(j, fb):
    """列出這張卡會附上的履歷與附件，以及它們的客製狀態。選不出履歷就是空的(不猜)。"""
    resume_id, lang = resolve(j, fb)
    url = j['id']
    if not resume_id:
        return []
    out = []
    resume = cf.RESUMES.get(resume_id) or {}
    src = cf.master(resume_id, lang)
    if src or (fb.get(url) or {}).get('custom_file'):
        out.append(_document(fb, url, item_key('resume', resume_id, lang), 'resume',
                             str(resume.get('name') or cf.resume_name(resume_id) or '履歷'), src,
                             (resume.get('files') or {}).get(lang, ''), str(resume.get('skill') or ''),
                             cf.path((resume.get('styles') or {}).get(lang) or '')))
        out[-1].update(item=resume_id, send_name=send_name(resume, lang))
    for attachment in attachments_for(fb, url, resume_id):
        rel = (attachment.get('files') or {}).get(lang)
        if not rel:
            continue
        out.append(_document(fb, url, item_key('attachment', str(attachment.get('id') or ''), lang), 'attachment',
                             str(attachment.get('name') or os.path.basename(rel)), cf.path(rel), rel,
                             str(attachment.get('skill') or ''), cf.path((attachment.get('styles') or {}).get(lang) or '')))
        out[-1].update(item=str(attachment.get('id') or ''), short=str(attachment.get('short') or ''),
                       send_name=send_name(attachment, lang))
    return out


def card_files(j, fb):
    """一張卡的要寄的檔案(給看板):用哪份履歷、哪個語言、附哪幾份、每份寄客製版還是原始檔、
    還沒辦法決定時的原因。每次都用現在的設定算。"""
    p = pick(j, fb)
    docs = documents(j, fb) if p['resume_id'] else []
    return {
        'resume_id': p['resume_id'], 'resume_name': cf.resume_name(p['resume_id']) if p['resume_id'] else '',
        'lang': p['lang'], 'lang_from': p['lang_from'], 'problem': p['problem'], 'sent': p['sent'],
        'choices': [{'id': rid, 'name': cf.resume_name(rid)} for rid in _active_resumes()],
        'langs': list(cf.LANGS),
        'files': [{'id': d['id'], 'kind': d['kind'], 'item': d.get('item', ''), 'name': d['name'],
                   'short': d.get('short', ''), 'custom': d['custom'], 'path': d['custom_rel'], 'stale': d['stale'],
                   # 原始檔有沒有 PDF 預覽(PDF 或 markdown 才有;看板照這個接 /api/source-preview)
                   'preview': bool(d['custom'] or str(d.get('source_rel') or '').lower().endswith(('.pdf', '.md', '.markdown')))}
                  for d in docs],
        'pending': customization_problem(j, fb),
        'stale_ids': stale_records(j, fb),
    }


def stale_records(j, fb):
    """這張卡所有已收下、但原始檔後來換過的客製紀錄(不只現在要寄的那幾份):看板照實講「不寄它」。"""
    docs = (fb.get(j['id']) or {}).get('custom_docs')
    out = []
    for key, entry in (docs.items() if isinstance(docs, dict) else []):
        kind, _, rest = str(key).partition(':')
        item_id, _, lang = rest.partition(':')
        if kind not in ('resume', 'attachment') or not lang or not isinstance(entry, dict):
            continue
        rel = _files_of(kind, item_id).get(lang)
        if rel and _stale(entry, cf.path(rel)):
            out.append(key)
    return out


WAITING = {'review': ' 的客製版等你看，收下或退回後才能送出',
           'rework': ' 的客製版退回重寫中，完成後才能送出',
           'working': ' 正在客製，完成後才能送出'}


def customization_problem(j, fb):
    items = documents(j, fb)
    if not items:
        # 算不出這張會寄哪幾份(跟看板 custCurrent 回 null 一樣):每一筆客製紀錄都算,寧可多擋,不要放行
        docs = (fb.get(j['id']) or {}).get('custom_docs')
        items = [{'name': (e or {}).get('name') or '有一份檔案', 'entry': e}
                 for e in (docs if isinstance(docs, dict) else {}).values() if isinstance(e, dict)]   # 舊資料格式壞了:當成沒有
    for item in items:
        why = WAITING.get((item.get('entry') or {}).get('status'))
        if why:
            return f'{item["name"]}{why}'
    return ''


def path_for(j, root=None):
    root = root or cf.SHIP_DIR
    return os.path.join(root, f'{_safe(card_title.name(j))}-{card_identity.card_id_from_url(j["id"])}')


def _folders(root, suffix):
    return sorted(p for p in glob.glob(os.path.join(root, '*-' + suffix)) if os.path.isdir(p))


def folder(url, root=None, name=None, migrate=True):
    root = root or cf.SHIP_DIR
    hits = _folders(root, card_identity.card_id_from_url(url))
    if hits:
        if name:
            canonical = os.path.join(root, f'{_safe(name)}-{card_identity.card_id_from_url(url)}')
            if canonical in hits:
                return canonical
            if len(hits) == 1 and migrate and not os.path.exists(canonical):
                os.rename(hits[0], canonical)
                return canonical
        return hits[0] if len(hits) == 1 else None
    old = _folders(root, card_identity.legacy_id(url))
    if len(old) != 1:
        return None
    if not migrate:
        return old[0]
    prefix = _safe(name) if name else os.path.basename(old[0]).rsplit('-', 1)[0]
    new = os.path.join(root, f'{prefix}-{card_identity.card_id_from_url(url)}')
    if os.path.exists(new):
        return new if os.path.isdir(new) else None
    os.rename(old[0], new)
    return new


def info(url, root=None):
    """可投遞夾裡的 ship.json;沒有回 {}。"""
    return read_info(folder(url, root=root))


def upload_files(j, fb):
    """填表上傳用的檔:([(檔名, 路徑)] 個別檔, (檔名, 路徑) 合併版)。檔名和檔都照「要寄的檔案」裡建好的那一套,
    網站上顯示的才是送出檔名;夾子還沒建好的照設定列個別檔、沒有合併版。"""
    d = folder(j['id'], name=card_title.name(j), migrate=False)
    s = read_info(d)
    built = [(n, os.path.join(d, n)) for n in s.get('files') or []]
    if not built or not all(os.path.isfile(path) for _name, path in built):
        return [(str(x.get('send_name') or x.get('name')), x.get('effective_path') or '') for x in documents(j, fb)], None
    merged = (s['merged'], os.path.join(d, s['merged'])) if s.get('merged') else None
    return built, merged if merged and os.path.isfile(merged[1]) else None


def read_info(directory):
    if not directory:
        return {}
    try:
        with open(os.path.join(directory, 'ship.json'), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def rename(url, new_title):
    """卡片改名時,可投遞夾跟著改名(夾名前半是卡名)。"""
    d = folder(url)
    if not d:
        return None
    new = os.path.join(cf.SHIP_DIR, f'{_safe(card_title.name(new_title))}-{card_identity.card_id_from_url(url)}')
    if new != d and not os.path.exists(new):
        os.rename(d, new)
        return new
    return d


def sources(j, fb):
    """這張卡的可投遞夾要放哪些檔:(履歷檔, [附件…], 是不是這張自己上傳的)。"""
    docs = documents(j, fb)
    resume = next((item for item in docs if item['kind'] == 'resume'), None)
    src = resume.get('effective_path') if resume else None
    atts = [item['effective_path'] for item in docs if item['kind'] == 'attachment' and item.get('effective_path')]
    # 「這張用自己的檔」= 真的寄客製版;收下的客製版原始檔換過了(改寄原始檔)就不算
    own = bool(resume and resume['custom'])
    return src, atts, own


def source_items(j, fb):
    """Return the ordered effective inputs that feed this card's delivery folder."""
    resume_id, lang = resolve(j, fb)
    own = (fb.get(j['id']) or {}).get('custom_file')
    items = []
    for document in documents(j, fb):
        kind = document['kind']
        # 附件在可投遞夾紀錄裡的 id 不帶語言(客製紀錄的 key 才分語言):照舊寫,已建好的可投遞夾不會因為升級整批重建
        item_id = ('custom' if own else f'resume:{resume_id}:{lang}') if kind == 'resume' else document['id'].rsplit(':', 1)[0]
        path = document.get('effective_path')
        if not path:
            continue
        item = {'id': item_id, 'kind': kind, 'path': path,
                'send_name': '' if own and kind == 'resume' else document.get('send_name') or ''}
        if kind == 'attachment':
            item['name'] = document.get('name') or os.path.basename(path)
        items.append(item)
    return items


def send_name(entry, lang):
    """設定裡這份履歷/附件這個語言的送出檔名(公司申請頁上看到的);沒填回空字串。"""
    names = entry.get('send_names') if isinstance(entry, dict) else None
    return str((names or {}).get(lang) or '').strip() if isinstance(names, dict) else ''


def _with_ext(name, source):
    """送出檔名沒寫副檔名就接上實際檔案的(.pdf)。"""
    name = str(name or '').strip()
    if not name:
        return ''
    ext = os.path.splitext(source)[1]
    return name if os.path.splitext(name)[1].lower() == ext.lower() else name + ext


def merged_name(info):
    """合併檔的名字:設定 resume.merged_name 的 {resume}(履歷在這個夾裡的檔名,不含副檔名)、{n}(附件數);沒設定叫 merged.pdf。"""
    template = str((cf.C.get('resume') or {}).get('merged_name') or '').strip()
    files = [n for n in info.get('files', []) if isinstance(n, str) and n]
    if not template or not files:
        return MERGED_FILE
    sources = info.get('sources') or {}
    resume = next((n for k, n in sources.items() if k == 'custom' or str(k).startswith('resume:')), files[0])
    return _with_ext(template.replace('{resume}', os.path.splitext(resume)[0]).replace('{n}', str(len(files) - 1)),
                     MERGED_FILE)


def _unique_name(name, taken):
    """name 撞到 taken 裡的就加 -2、-3…"""
    stem, ext = os.path.splitext(name)
    number = 2
    while name in taken:
        name = f'{stem}-{number}{ext}'
        number += 1
    return name


def _share(path, store):
    """path 這個檔改成跟 store 裡同內容那一份共用(硬連結;store 還沒有就由它自己當那一份)。
    內容一個位元都沒變,只是不再各存一份。夾子換新是整夾換掉、沒有人原地改寫夾裡的檔,所以共用不會互相牽連。
    連不了(換磁碟、檔案系統不支援)就維持原樣,還是一份完整的檔。"""
    shared = os.path.join(store, _digest(path))
    with contextlib.suppress(OSError):
        if not os.path.exists(shared):
            os.makedirs(store, exist_ok=True)
            os.link(path, shared)
        elif not os.path.samefile(path, shared):
            swap = os.path.join(store, '.sharing')
            with contextlib.suppress(FileNotFoundError):
                os.remove(swap)
            os.link(shared, swap)
            os.replace(swap, path)


def _write_merged(directory, info, store=None):
    """Add the ordered resume-and-attachments PDF beside the individual package files.
    給了 store:合併好的檔也跟別張卡同內容的共用。"""
    files = [n for n in info.get('files', []) if isinstance(n, str) and n]
    old_merged = info.pop('merged', None)
    wanted = merged_name(info)
    if old_merged and old_merged not in files and wanted == MERGED_FILE:
        name = old_merged
    else:
        name = _unique_name(wanted, files)
    paths = [os.path.join(directory, n) for n in files]
    missing = [n for n, p in zip(files, paths) if not os.path.isfile(p)]
    if missing:
        problems = [f'{n} 不見了' for n in missing]
    elif not paths:
        problems = ['沒有個別 PDF 可供合併']
    else:
        destination = os.path.join(directory, name)
        temporary = destination + '.tmp'
        try:
            pdf.merge(paths, temporary)
            os.replace(temporary, destination)
            if store:
                _share(destination, store)
            info['files'] = files
            info['merged'] = name
            problems = []
        except Exception as e:  # noqa: BLE001 — 合併失敗的原因照實寫進這張卡的問題清單(卡被擋、看板顯示)
            with contextlib.suppress(OSError):   # 暫存檔本來就可能還沒生出來
                os.remove(temporary)
            problems = [f'要寄的檔案合併 PDF 失敗:{e}']
    _write_package_info(directory, info)
    return problems
def build_default(j, fb):
    """把所選履歷和相容附件原樣複製進可投遞夾。回 (夾, 問題清單)。"""
    resume_id, lang = resolve(j, fb)
    waiting = customization_problem(j, fb)
    if waiting:
        return folder(j['id'], name=card_title.name(j)), [waiting]
    src, atts, own = sources(j, fb)
    d = folder(j['id'], name=card_title.name(j))
    if not resume_id:
        return d, ['沒有已勾選的履歷可供這張卡使用']
    if not own and not cf.RESUMES.get(resume_id):
        return d, [f'設定裡沒有履歷 {resume_id!r}']
    if not src or not os.path.isfile(src):
        return d, ['這張自己上傳的檔不見了' if own else f'履歷「{cf.resume_name(resume_id)}」沒有 {lang} 的檔']
    d = d or path_for(j)
    # 另外建好整份再換上(#308):以前先把資料夾刪空、再一份份複製,這之間去拿檔的(agent 上傳、看板預覽)拿到缺檔的一份。
    # 暫存的資料夾名稱以 . 開頭,找投遞夾(folder 的 *-卡號)看不到它
    os.makedirs(os.path.dirname(d), exist_ok=True)
    stage = tempfile.mkdtemp(prefix='.building-', dir=os.path.dirname(d))
    try:
        return _fill_package(j, fb, resume_id, lang, own, stage, d)
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def _swap_dirs(a, b):
    """兩個資料夾一次對調(macOS renamex_np 的 RENAME_SWAP):換的那一刻沒有「不在」的空檔。做不到回 False。"""
    if sys.platform != 'darwin':
        return False
    try:
        import ctypes
        libc = ctypes.CDLL(None, use_errno=True)
        return libc.renamex_np(os.fsencode(a), os.fsencode(b), 0x2) == 0
    except (AttributeError, OSError):
        return False


def _put_in_place(stage, d):
    """建好的 stage 換成投遞夾 d。換完 stage 是舊的那一份。"""
    if not os.path.isdir(d):
        os.rename(stage, d)
        return
    if _swap_dirs(stage, d):
        return
    old = stage + '.old'
    os.rename(d, old)
    os.rename(stage, d)
    os.rename(old, stage)                    # 舊的那一份放回 stage,由呼叫的一起清掉


def _fill_package(j, fb, resume_id, lang, own, stage, d):
    """把要寄的檔複製進 stage、寫 ship.json、合併 PDF,再整份換上成投遞夾 d。回 (d, 問題清單)。"""
    bad = []
    files = []
    source_map = {}
    store = os.path.join(os.path.dirname(d), STORE)
    items = source_items(j, fb)
    for item in items:
        p = item['path']
        if not os.path.isfile(p):
            bad.append(f'附件不見了:{p}')
            continue
        name = _unique_name(_with_ext(item.get('send_name'), p) or os.path.basename(p), files + [MERGED_FILE])
        destination = os.path.join(stage, name)
        shutil.copy2(p, destination)
        _share(destination, store)
        files.append(name)
        source_map[item['id']] = name
    info = {'variant': resume_id, 'lang': lang, 'files': files, 'custom': own, 'sources': source_map}
    _write_package_info(stage, info)
    if not bad:
        bad.extend(_write_merged(stage, info, store))
    _put_in_place(stage, d)
    return d, bad


def _write_package_info(directory, info):
    path = os.path.join(directory, 'ship.json')
    temporary = path + '.tmp'
    with open(temporary, 'w', encoding='utf-8') as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    os.replace(temporary, path)


def _package_source_map(directory, j, fb, info):
    selected = source_items(j, fb)
    files = [name for name in info.get('files') or [] if isinstance(name, str)]
    source_map = info.get('sources') if isinstance(info.get('sources'), dict) else {}
    source_map = {str(k): v for k, v in source_map.items()
                  if v in files and os.path.isfile(os.path.join(directory, v))}
    unused = [name for name in files if name not in source_map.values()]
    unused_pdfs = [name for name in unused if name.lower().endswith('.pdf')]
    for item in selected:
        if item['id'] in source_map:
            continue
        base = os.path.basename(item['path'])
        candidates = [base, os.path.splitext(base)[0] + '.pdf']
        match = next((name for name in unused_pdfs if name in candidates), None)
        if match:
            source_map[item['id']] = match
            unused_pdfs.remove(match)
    remaining = [item for item in selected if item['id'] not in source_map]
    if len(remaining) == len(unused_pdfs):
        for item, name in zip(remaining, unused_pdfs):
            source_map[item['id']] = name
    else:
        resumes = [item for item in remaining if item['kind'] == 'resume']
        if len(resumes) == len(unused_pdfs):
            for item, name in zip(resumes, unused_pdfs):
                source_map[item['id']] = name
    return selected, source_map


def _apply_previews_to_board(board, job_url, variant_key, selected, previews):
    if not board:
        return

    def mutate(data, _fb):
        job = next((item for item in data.get('jobs') or [] if item.get('id') == job_url), None)
        if not job:
            return
        resume = job.setdefault('resume', {})
        variants = resume.setdefault('variants', {})
        variant = variants.setdefault(variant_key, {})
        resume_source = next((item for item in selected if item['kind'] == 'resume'), None)
        resume_preview = previews.get(resume_source['id']) if resume_source else None
        variant.pop('html', None)
        if resume_preview:
            variant['pages'] = [pdf_preview.url(resume_preview)]
        else:
            variant.pop('pages', None)

        old_attachments = variant.get('attachments')
        old_attachments = old_attachments if isinstance(old_attachments, list) else []
        attachments = []
        for index, item in enumerate(x for x in selected if x['kind'] == 'attachment'):
            old = old_attachments[index] if index < len(old_attachments) else None
            display = dict(old) if isinstance(old, dict) else {'name': old} if isinstance(old, str) else {}
            display.setdefault('name', item.get('name') or os.path.basename(item['path']))
            preview = previews.get(item['id'])
            if preview:
                display['preview'] = pdf_preview.url(preview)
            else:
                display.pop('preview', None)
            attachments.append(display)
        if attachments or old_attachments:
            variant['attachments'] = attachments

    bd.set_data(mutate, live=board)


def _record_package_previews(directory, j, fb, board=None):
    info = read_info(directory)
    if not isinstance(info, dict) or not info.get('files'):
        return
    selected, source_map = _package_source_map(directory, j, fb, info)
    previews = {}
    for item in selected:
        name = source_map.get(item['id'])
        path = os.path.join(directory, name) if name else ''
        if path and os.path.isfile(path):
            key = pdf_preview.generate(path)
            if key:
                previews[item['id']] = key
    info['sources'] = source_map
    info['previews'] = previews
    _write_package_info(directory, info)
    resume_id, lang = resolve(j, fb)
    variant_key = f'{lang}-{resume_id}' if resume_id else f'{lang}-custom'
    _apply_previews_to_board(board, j['id'], variant_key, selected, previews)


def _state_path():
    return os.path.join(cf.HOME, 'ship-build-status.json')


def _build_states():
    try:
        with open(_state_path(), encoding='utf-8') as f:
            value = json.load(f)
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def _set_build_state(url, ok, message=''):
    states = _build_states()
    states[url] = {'ok': bool(ok), 'message': message, 'at': time.time()}
    os.makedirs(cf.HOME, exist_ok=True)
    tmp = _state_path() + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(states, f, ensure_ascii=False, indent=2)
    os.replace(tmp, _state_path())


def _sync_report(url, message, board):
    import agent_report
    if message and not any(r.get('enabled', True) for r in cf.RESUMES.values()):
        # 設定裡一份履歷都還沒有:設定頁「開始前」清單第一項就是它,不要每張卡各報一次同一件事
        return None
    if message:
        return agent_report.report(agent_report.FROM_SHIP, '要寄的檔案這一輪沒做成', need=message, job=url, live=board)
    return agent_report.resolve(url, '要寄的檔案重做好了,驗收通過', live=board, src=agent_report.FROM_SHIP)


def chosen_not_built(j, fb):
    """卡上選的履歷、語言跟可投遞夾裡建好的不是同一份(他剛換、還沒重建):回那一句,一樣就回 None。
    夾子還沒建的不算(那是別的問題,check 會講)。"""
    d = folder(j['id'], name=card_title.name(j), migrate=False)
    s = read_info(d) if d else {}
    if not s.get('files'):
        return None
    resume_id, lang = resolve(j, fb)
    if (s.get('variant'), s.get('lang')) != (resume_id, lang):
        return (f'看板選的是履歷「{cf.resume_name(resume_id)}」/{lang},要寄的檔案裡是 '
                f'履歷「{cf.resume_name(s.get("variant"))}」/{s.get("lang")}')
    if isinstance(s.get('sources'), dict) and set(s['sources']) != {x['id'] for x in source_items(j, fb)}:
        return '這張要寄的檔(哪幾份)變了,要寄的檔案還是之前那一套'
    return None


def _package_problems(j, fb, migrate=True):
    d = folder(j['id'], name=card_title.name(j), migrate=migrate)
    if not d:
        return ['要寄的檔案還沒做好']
    s = read_info(d)
    if not s.get('files'):
        return ['要寄的檔案資料夾裡沒有 ship.json 或沒有檔案']
    bad = [x for x in [chosen_not_built(j, fb)] if x]
    for n in s['files']:
        if not os.path.isfile(os.path.join(d, n)):
            bad.append(f'{n} 不見了')
    merged = s.get('merged')
    if not isinstance(merged, str) or not merged:
        bad.append('要寄的檔案裡沒有合併版')
    elif merged in s['files']:
        bad.append('合併版不能列為個別上傳檔')
    elif not os.path.isfile(os.path.join(d, merged)):
        bad.append(f'{merged} 不見了')
    return bad


def check(j, fb, migrate=True):
    """投遞前把關;必須有本模組最近一次成功建置的紀錄。"""
    # 客製檔還在等你看/重寫/客製中:這張刻意在等,原因就寫這個(建置那邊不動它,見 reconcile_packages)
    waiting = customization_problem(j, fb)
    if waiting:
        return [waiting]
    state = _build_states().get(j['id'])
    if state is None:
        return ['要寄的檔案還沒做好、還沒驗收']
    if not state.get('ok'):
        return [state.get('message') or '要寄的檔案這一輪沒做成']
    return _package_problems(j, fb, migrate=migrate)


def _inputs_hash(paths, extra=''):
    h = hashlib.sha256(extra.encode())
    for path in sorted(paths):
        h.update(path.encode())
        if os.path.isfile(path):
            with open(path, 'rb') as f:
                for chunk in iter(lambda: f.read(65536), b''):
                    h.update(chunk)
        else:
            h.update(b'\0MISSING')
    return h.hexdigest()


def _finish_build(j, message, board):
    try:
        _sync_report(j['id'], message, board)
    except Exception as e:  # noqa: BLE001 — 回報更新失敗照實併進建置狀態訊息(看板顯示)
        message = f'{message + "; " if message else ""}📣 回報更新失敗:{e}'
        _set_build_state(j['id'], False, message)
        return message
    _set_build_state(j['id'], not message, message or '')
    return message


def _busy(fb):
    """agent 正在用「要寄的檔案」的卡:正在填或改、正在送出,和幫你填表那一輪點名的那幾張(送出前的附件核對時還是你已確認)。"""
    import delivery_core as ds
    import jobrun
    out = {u for u, m in fb.items() if isinstance(m, dict) and ds.state(m) in ds.WORKING}
    st = jobrun.read(os.path.join(os.environ.get('APPLY_TMP') or cf.TMP, 'apply_status.json'), ('fill.py', 'job_fake.py'))
    return out | jobrun.named(st) if st.get('running') else out


def reconcile_packages(man, force, check_only, board, timings=False):
    """建置、驗收與記錄可投遞夾；呼叫端只負責重建其他衍生物。"""
    import delivery_core as ds
    parsed = bd.load(board)
    fb = json.loads(parsed['fb'])
    jobs = [j for j in parsed['data']['jobs'] if ds.app_of(fb.get(j['id'])) in STAGES
            # dead 是程式判的「頁面打不開」;他在「出錯了」按了放回原處(live_ok)就是說沒壞,照常建(頁面真的活著時 board_status 會清 dead)
            and not (j.get('dead') and not (fb.get(j['id']) or {}).get('live_ok'))]
    did, failed = False, []
    elapsed = {'比對': 0.0, '建置': 0.0, '檢查': 0.0, '預覽': 0.0, '回報': 0.0}
    busy = _busy(fb)
    for j in jobs:
        if j['id'] in busy:
            # agent 正拿著這張的可投遞夾填表或送出(#308):這一輪不換,記號不前進,它做完下一輪再建
            continue
        if customization_problem(j, fb):
            # 客製檔在等你看/重寫/客製中是刻意的等待,不是建置壞了:夾子保持原樣、不報失敗,
            # 投遞前把關(check)照樣擋這張。以前算進 failed,整輪結束碼 1,所有卡的自動推進都停住。
            continue
        started = time.perf_counter()
        variant, lang = resolve(j, fb)
        src, attachments, _own = sources(j, fb)
        # 送出檔名、合併檔名改了也要重建(公司頁上看到的名字跟著變);都沒設定時跟以前同一個記號,不會整批重建
        names = [d.get('send_name') or '' for d in documents(j, fb)] + [str((cf.C.get('resume') or {}).get('merged_name') or '')]
        wanted = _inputs_hash([src or ''] + attachments, f'{variant}/{lang}' + ('|' + '|'.join(names) if any(names) else ''))
        key = 'ship:' + card_identity.card_id_from_url(j['id'])
        current = not check(j, fb, migrate=not check_only)
        elapsed['比對'] += time.perf_counter() - started
        if not force and man.get(key) == wanted and current:
            continue
        did = True
        if check_only:
            print(f'  要寄的檔案過時:{card_title.name(j)[:40]}')
            continue
        _set_build_state(j['id'], False, '要寄的檔案這一輪還沒做完')
        started = time.perf_counter()
        try:
            directory, problems = build_default(j, fb)
        except Exception as e:  # noqa: BLE001 — 一張卡建不成照實寫進它的問題清單,不擋其他卡
            directory, problems = None, [f'要寄的檔案沒做成:{e}']
        elapsed['建置'] += time.perf_counter() - started
        started = time.perf_counter()
        if not problems and directory:
            problems = _package_problems(j, fb)
        elapsed['檢查'] += time.perf_counter() - started
        started = time.perf_counter()
        if not problems and directory:
            try:
                _record_package_previews(directory, j, fb, board)
            except Exception as e:  # noqa: BLE001 — 預覽建不成照實寫進這張卡的問題清單
                problems = [f'PDF 預覽建置失敗:{e}']
        elapsed['預覽'] += time.perf_counter() - started
        started = time.perf_counter()
        message = _finish_build(j, '；'.join(problems), board)
        elapsed['回報'] += time.perf_counter() - started
        if message:
            failed.append(f'{card_title.name(j)[:30]}:{message}')
            print(f'  ⚠ {failed[-1]}')
        elif directory:
            man[key] = wanted
            print(f'  ✓ 要寄的檔案:{os.path.basename(directory)}')
    if timings:
        print('  計時:套件 ' + '、'.join(f'{name} {seconds:.1f}s' for name, seconds in elapsed.items()))
    return did, failed


def share_files():
    """所有卡的夾子(含已投出的)裡還沒共用的檔(只有一個連結)換成共用;已共用的(連結數 > 1)不重算。
    內容照舊,已投出那張當時寄出去的紀錄也一樣。"""
    store = os.path.join(cf.SHIP_DIR, STORE)
    for folder in sorted(glob.glob(os.path.join(cf.SHIP_DIR, '*'))):    # 開頭是 . 的(.store、暫存夾)不在內
        if not os.path.isdir(folder):
            continue
        for entry in os.scandir(folder):
            if entry.is_file(follow_symlinks=False) and entry.name != 'ship.json' and entry.stat().st_nlink == 1:
                _share(entry.path, store)


def clean_orphans(check_only, board):
    """清除不再對應準備/投遞卡的可重生套件；無法唯一對帳者只報不刪。"""
    root = cf.SHIP_DIR
    if not os.path.isdir(root):
        return [], []
    parsed = bd.load(board)
    fb = json.loads(parsed['fb'])
    by_id, by_legacy = {}, {}
    for job in parsed['data']['jobs']:
        url = str(job.get('id') or '')
        if not url:
            continue
        by_id.setdefault(card_identity.card_id_from_url(url), []).append(job)
        by_legacy.setdefault(card_identity.legacy_id(url), []).append(job)
        folder(url, name=card_title.name(job), migrate=not check_only)
    cleaned, unknown = [], []
    root_real = os.path.realpath(root)
    for entry in sorted(os.listdir(root)):
        full = os.path.join(root, entry)
        if not os.path.isdir(full):
            continue
        if entry == STORE:
            # 沒有任何一張卡的夾子還連著的(只剩這裡一個連結)是用不到的舊內容。不是卡的夾子,不報來歷不明
            if not check_only:
                for n in os.listdir(full):
                    if os.stat(os.path.join(full, n)).st_nlink == 1:
                        os.remove(os.path.join(full, n))
            continue
        if entry.startswith('.building-'):
            # 重建到一半當掉留下的暫存夾(build_default 另外建好再換上用的),是這裡建的:清掉,不報來歷不明
            if not check_only:
                shutil.rmtree(full, ignore_errors=True)
            continue
        suffix = entry.rsplit('-', 1)[-1]
        jobs = by_id.get(suffix) or by_legacy.get(suffix) or []
        if not jobs:
            unknown.append(entry)
            continue
        active = any((fb.get(job['id']) or {}).get('app') in STAGES + ('sent',) for job in jobs)
        if active or len(jobs) > 1:
            continue
        if not os.path.realpath(full).startswith(root_real + os.sep):
            continue
        if not check_only:
            shutil.rmtree(full)
        cleaned.append(entry)
    return cleaned, unknown


def take_unmet(fb, url: str, job: dict, unmet: list[dict]) -> list[str]:
    """把已核對的職缺要求交給可投遞附件的自動客製流程。"""
    import uuid
    known = info(url) or {}
    by_name = {name: sid for sid, name in (known.get('sources') or {}).items()}
    docs = {doc['id']: doc for doc in documents(job, fb)}

    def doc_id(source_id):
        return next((item for item in docs if item == source_id or item.rsplit(':', 1)[0] == source_id), None)

    card_data = fb.setdefault(url, {})
    queued = []
    for item in unmet:
        source_id = by_name.get(str(item.get('file') or ''))
        if not source_id:
            continue
        quote, why = str(item.get('quote') or ''), str(item.get('why') or '')
        if item.get('act') == 'drop' and source_id.startswith('attachment:'):
            card_data.setdefault('drop_att', {})[source_id.split(':', 1)[1]] = quote
            continue
        target = 'resume' if source_id == 'custom' else doc_id(source_id)
        target = next((key for key, doc in docs.items() if doc['kind'] == 'resume'), None) if target == 'resume' else target
        if not target:
            continue
        entry = card_data.setdefault('custom_docs', {}).setdefault(
            target, {'id': target, 'kind': docs[target]['kind'], 'name': docs[target]['name']})
        entry.setdefault('feedbacks', []).append({
            'id': uuid.uuid4().hex[:12], 'at': __import__('datetime').datetime.now().isoformat(timespec='microseconds'), 'auto': 'unmet',
            'text': f'這家職缺要求:「{quote}」' + (f'({why})' if why else '')
                    + '。只改為了符合這句要求必要的地方,其他一個字都不動。',
        })
        entry['status'], entry['auto'] = 'queued', True
        queued.append(target)
    return list(dict.fromkeys(queued))
