#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""找缺:搜尋 agent 交網址,程式讀每一頁(附截圖),判斷 agent 每一欄引程式讀到的段落;每個值照核對結果標(行為清單 J 段)。
使用者的設定(板上已有、判過不送、一定不要、封鎖公司、條件)由程式拿核對過的值判,不交給 agent(ADR-0013)。"""
from __future__ import annotations

import argparse
import collections
import contextlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))

import board_doc as bd
import card as cards
import config as cf
import delivery_state
import find_terms
from web import listing, seen
from web.brief import FETCH, Brief
from web.marks import joined, say
from web.numbered import Numbered
from web.outside import Real
from web.round import End, end_label, record_unstarted, run as run_round, stops
from web.sheet import Cell, Field, How, Schema, Verdict

STATUS = 'converge_status.json'
ROUND_HISTORY_LIMIT = 20
NO_WORKSPACE = {'id': 0, 'name': ''}        # 找缺的 agent 不用瀏覽器工作區:搜尋用網路搜尋與 page_fetch,判斷只看材料
MODE_LABEL = {'both': '更深＋更廣', 'deep': '更深', 'wide': '更廣', 'dir': '指定方向', 'add': '使用者自己貼的網址'}
PAGE_WHY = {'partial': '頁面太長沒讀完', 'unknown': '頁面讀不到'}
PAGE_FIELDS = (('title', '職稱'), ('company', '公司'), ('posted_at', '刊登日期'),
               ('applicants', '應徵人數(text 寫最多幾人的整數,或「沒有上限」)'), ('status', '招募狀態'))
SUMMARY_FIELDS = (('fit', '為什麼適合你'), ('co', '公司在做什麼'), ('loc', '地點'), ('salary', '薪資'),
                  ('deadline', '截止日(text 寫 YYYY-MM-DD)'), ('bar', '門檻'), ('ammo', '彈藥'))
# 看板「更多條件」用的分類:卡上存的欄 → (交件單的欄, 名字, 引頁上哪一段, 是哪一類);沒有分類選項的,值就是引的那幾個字
FACETS = {'education': ('edu', '學歷', '對學歷的要求', ('不拘', '高中以上', '專科以上', '大學以上', '碩士以上', '博士以上')),
          'workplace': ('mode', '上班方式', '在哪裡上班', ('現場', '混合', '遠端')),
          'employment': ('emp', '聘用型態', '是哪一種工作', ('全職', '兼職', '約聘', '實習')),
          'location': ('area', '地區', '上班地點;text 只寫頁上那個縣市或城市名', ())}
JUDGED_TERM = {'bar': 'exp_years', 'loc': 'location'}  # 引段那一欄 → 程式拿來比條件的判斷欄;薪資另由程式換算(salary_month)
REPOST_HINT = '公司與職稱跟這張舊卡一字不差,程式沒查過是不是同一個缺'

TO_USER = '(使用者會看到:稱呼他用「你」,產業縮寫第一次出現時附中文說明)'

WEBSITE_NOTES = (
    Field('website_notes', How.WORDS, '這輪實際造訪、下次有用的讀頁經驗', many=True, sub=(
        Field('url', How.WORDS, '這輪實際造訪的網址'), Field('note', How.WORDS, '可重用的讀頁經驗'))),
)
SEARCH_SHEET = Schema('find-search', (
    Field('candidates', How.WORDS, '找到的職缺', many=True, sub=(
        Field('url', How.WORDS, '職缺網址'), Field('why', How.WORDS, '為什麼可能符合'),
        Field('via', How.WORDS, '從哪裡找到'), Field('angle', How.WORDS, '從哪個角度找到'))),
    Field('notes', How.WORDS, '這輪的搜尋方向與後續建議'),
    Field('stopped', How.WORDS, '沒做完就停下的話:停在哪、為什麼'),
    *WEBSITE_NOTES,
))
JUDGED_ROW = (
    Field('score', How.NUMBER, '對味分數', one_of=('1', '2', '3', '4', '5')),
    Field('odds', How.NUMBER, '錄取機會:頁上寫的要求(年資、學歷、證照、語言、技能)履歷有多少;5 是幾乎都有,1 是缺關鍵的一項',
          one_of=('1', '2', '3', '4', '5')),
    Field('why', How.WORDS, f'判斷理由{TO_USER}'),
    Field('cat', How.WORDS, '職缺分類(照使用者設定的分類名稱寫)'),
    *(Field(name, How.CITE, f'{label}:引這一頁的段落,text 寫頁上一字不差的字;頁上沒寫就不寫這一欄',
            accept=listing.ON_ITS_PAGE) for name, label in PAGE_FIELDS + SUMMARY_FIELDS),
    Field('salary_amount', How.NUMBER, '薪資下限的金額,照頁上寫的幣別與月薪年薪,不換算(4萬寫 40000);薪資那一欄沒引就不寫'),
    Field('salary_currency', How.WORDS, '那個金額的幣別三碼代號(新台幣 TWD、美元 USD);薪資那一欄沒引就不寫'),
    Field('salary_period', How.ENUM, '那個金額是月薪、年薪,還是其他(時薪、日薪、週薪…);薪資那一欄沒引就不寫', one_of=('月', '年', '其他')),
    Field('exp_years', How.NUMBER, '門檻要求的最少年資數字(不拘寫 0);門檻那一欄沒引就不寫'),
    Field('location', How.ENUM, '地點符不符合使用者條件的地點;地點那一欄沒引就不寫', one_of=('符合', '不符', '看不出')),
    *(Field(name, How.CITE, f'{label}:引頁上講{hint}的段落,text 寫頁上一字不差的字;頁上沒寫就不寫這一欄',
            accept=listing.ON_ITS_PAGE) for name, label, hint, _kinds in FACETS.values()),
    *(Field(name + '_kind', How.ENUM, f'{label}是哪一類;{label}那一欄沒引就不寫', one_of=kinds)
      for name, label, _hint, kinds in FACETS.values() if kinds),
    Field('risk', How.ENUM, '詐騙或幽靈職缺的跡象', one_of=('none', 'ghost', 'scam')),
    Field('risk_why', How.WORDS, f'你判斷有這個跡象的理由{TO_USER}'),
    listing.RISK,
    Field('resume', How.KNOWN, '選的履歷與語言,照材料的選項原樣抄;沒有適合的留空', known='resumes'),
    Field('pick_why', How.WORDS, f'選這份履歷的理由{TO_USER}'),
)


def _judge_sheet(task, *ask):
    return Schema(task, (
        Field('candidates', How.WORDS, '每個職缺一列', many=True, required=True, sub=(
            Field('url', How.KNOWN, '職缺頁網址,照材料原樣抄', known='urls', required=True), *ask, *JUDGED_ROW)),
        Field('stopped', How.WORDS, '沒做完就停下的話:停在哪、為什麼'),
    ))


JUDGE_SHEET = _judge_sheet('find-judge', Field('keep', How.ENUM, '要不要送進看板', one_of=('true', 'false'), required=True))
ADD_SHEET = _judge_sheet('add-judge', Field('single', How.ENUM, '這一頁是不是一個職缺自己的頁;列了好幾個職缺的總表寫「不是」',
                                            one_of=('是', '不是')))       # 使用者自己貼的網址一律成卡(J-16),不問送不送
NOTE_SHEET = Schema('preference-note', (
    Field('note', How.WORDS, '完整新版偏好筆記', required=True),
    Field('cards', How.WORDS, '每張新表態的歸屬,每張恰好一列', many=True, required=True, sub=(
        Field('card', How.KNOWN, '卡片代號', known='cards', required=True),
        Field('hypothesis', How.WORDS, '歸到新版筆記 Agent 假設區的哪一條(照那條的原字寫)'),
        Field('unclear', How.WORDS, '還看不出來的原因'))),
))
NO_TOOLS = '這一步不用工具,只用上面的材料。'


def tmp() -> str:
    return os.environ.get('CONVERGE_TMP') or cf.TMP


def _read_text(path):
    try:
        with open(path, encoding='utf-8') as source:
            return source.read().strip()
    except OSError:
        return ''


def _skill(name):
    """使用者在設定選的 skill 檔;沒選、選的讀不到就用內建的。"""
    import settings_api
    path = settings_api.safe_rel(((cf.C.get('research') or {}).get('skills') or {}).get(name))
    return (path and _read_text(path)) or _read_text(os.path.join(HERE, 'research_skills', cf.RESEARCH_SKILLS[name]['file']))


def _search_skills(mode):
    selected = ('deep', 'wide') if mode == 'both' else (mode,)
    return '\n\n'.join(_skill(name) for name in ('common', *selected))


def _marks(feedback, url):
    import prefs
    state = feedback.get(url) or {}
    words = [prefs.MARK.get(state.get('s'))]
    words += ['加進準備區'] * bool(state.get('app')) + ['已移除'] * bool(state.get('rm'))
    return '、'.join(word for word in words if word) or '未表態', prefs.his_words(state.get('n'))


def _seed_text(seeds):
    return '\n'.join(f"- 指定{'職缺網址' if seed['k'] == 'job' else '公司'}：{seed['v']}"
                     for seed in seeds) or '(目前沒有)'


def _listed(values):
    return '、'.join(values) or '(目前沒有)'


def user_materials(board):
    """搜尋與判斷都要的使用者材料:只放使用者自己寫的、選的(#831)。「一定不要」與條件由程式判(find_terms),不交 agent;
    封鎖名單照交(別的寫法、簡稱由 agent 判),程式另擋一字不差的(J-12)。
    agent 寫的東西(偏好筆記的 Agent 假設、卡片摘要、前幾輪紀錄、網站筆記)只給使用者看,不交給下一個 agent;
    整個看板也不放這裡:每份指示只放它自己要的(#832)。"""
    import prefs
    import settings_api
    feedback, jobs = prefs.load(board)
    return (
        ('履歷原文', settings_api.resume()),
        ('使用者自訂的偏好', prefs.hard_rules()),
        ('使用者封鎖的公司', _listed(str(x) for x in feedback.get('__block__') or () if x)),
        ('使用者說過別再找的方向', _listed(str(x) for x in (feedback.get('__research__') or {}).get('mute') or () if x)),
    ), feedback, jobs


def _marked(feedback, jobs):
    """使用者表過態的卡:卡名、標記、原話;沒表態的卡不列(J-19)。"""
    rows = []
    for job in jobs:
        mark, words = _marks(feedback, job['id'])
        if mark != '未表態' or words:
            rows.append(f"- {cards.name(job)}｜{mark}" + (f'｜原話：「{words}」' if words else ''))
    return '\n'.join(rows) or '(目前沒有)'


def _board_notes(feedback):
    return '\n'.join('- ' + note for note in (str(row.get('t') or '').strip() for row in feedback.get('__notes__') or ()
                                             if isinstance(row, dict)) if note) or '(目前沒有)'


def _board_urls_file(jobs):
    """看板上已有的網址寫成檔(程式讀頁前也會清掉,J-13);指示只給位置,不隨看板長大。"""
    path = os.path.join(cf.RESEARCH, 'board-urls.txt')
    os.makedirs(cf.RESEARCH, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as target:
        target.write(''.join(f'{url}\n' for url in dict.fromkeys(job['id'] for job in jobs)))
    return path


def _ask(ask):
    return (('使用者方向原文', ask['direction'] or '(沒有寫)'),
            ('這輪找法', MODE_LABEL.get(ask['mode'], ask['mode'])),   # 看板預覽判斷那份 prompt 帶 judge
            ('使用者條件', ask['terms']),
            ('使用者指名的搜尋種子', _seed_text(ask['seeds'])))


def ask_of(mode, direction='', seeds=(), terms=None):
    """這一輪使用者選的範圍(J-22);條件沒給或壞掉就用設定裡的。"""
    try:
        given = json.loads(terms) if terms else None
    except ValueError:
        given = None
    if not isinstance(given, dict) or find_terms.problem(given):
        terms = json.dumps((cf.C.get('search') or {}).get('terms') or {}, ensure_ascii=False)
    return {'mode': mode, 'direction': direction, 'seeds': tuple(seeds), 'terms': terms}


def round_terms(ask):
    """這輪條件,程式拿核對過的值比的就是這一份(find_terms.check_judged)。"""
    return find_terms.normalize(json.loads(ask['terms']))


def search_brief(ask, shared, feedback, jobs, minutes=None):
    import website_notes
    return Brief(
        '依使用者的找缺 skill 與條件找可能符合需求的職缺,交回職缺網址。使用者決定要不要保留每張卡。',
        (*_ask(ask), ('使用者的找缺 skill', _search_skills(ask['mode'])), *shared,
         ('使用者表態過的卡', _marked(feedback, jobs)), ('使用者在看板上寫的想法', _board_notes(feedback)),
         ('已在看板上的職缺網址', f'{_board_urls_file(jobs)}(一行一個)'),
         ('使用者寫的網站筆記', json.dumps(website_notes.users_words(), ensure_ascii=False))),
        SEARCH_TOOLS, _search_limits(f'這一步最多 {minutes} 分鐘' if minutes else ''), SEARCH_SHEET, sheet_file=True)


SEARCH_TOOLS = ('網路搜尋:找候選職缺。', FETCH)
IDLE_TURN = 30      # 秒;接著找的回合這麼快就交回沒有新網址,算它沒再找(本地規則,#4)


def _search_limits(time_left):
    return (*((f'{time_left};時間到程式停掉你,收下交件檔裡的候選。',) if time_left else ()),
            '只讀網站,不應徵、不登入、不輸入密碼、不留言或私訊。',
            '網站筆記不記職缺內容、個人資料、登入資訊或推測。')


def more_brief(kept, minutes):
    """同一個搜尋 agent 交件時,使用者給的時間還沒用完:接著同一段對話找(#4);前面交的程式都收下了。"""
    return Brief('同一輪找缺接著找,交回新找到的職缺網址。', (('已收下的候選', f'{kept} 個,不用重交'),),
                 SEARCH_TOOLS, _search_limits(f'使用者給這一步的時間還剩 {minutes} 分鐘'), SEARCH_SHEET, sheet_file=True)


def resume_choices():
    """已勾選且有語言檔的每一份履歷;選項字串就是交件要抄的值。"""
    import prefs
    resumes = prefs.checked_resumes()
    return {f"{item.get('id')}/{lang}": (str(item.get('id')), lang, item) for item in resumes
            for lang in cf.LANGS if prefs.valid_resume_pick(item.get('id'), lang)}


def judge_brief(ask, shared, material, urls, pages, feedback, jobs, sheet=JUDGE_SHEET):
    """每一頁的讀取標記與編號段落各自一塊,段落只屬於那一頁的列(J-04、C-16);職缺頁在前,舊卡與當時表態接著編號(判斷 skill 拿表態當使用者原話)。"""
    blocks = ['\n'.join(text for text in (f'=== {url} ===', *(row['text'] for row in listing.fetched(page)['marks']),
                                          seen.number(material, [page], owner=url)) if text)
              for url, page in zip(urls, pages)]
    old = []
    for job in jobs:
        mark, words = _marks(feedback, job['id'])
        if mark != '未表態' or words:      # 沒表態的舊卡沒有使用者的話可引
            old.append(f"{cards.name(job)}｜{job['id']}｜當時表態：{mark}" + (f'｜原話：「{words}」' if words else ''))
    old_block = material.add(old, 'old') or '(目前沒有)'
    search = cf.C.get('search') or {}
    choices = '\n'.join(f'- {key}:{item.get("name") or item.get("id")};什麼時候用:{item.get("when") or "(沒寫)"}'
                        for key, (_id, _lang, item) in resume_choices().items())
    return Brief(
        '照使用者的判斷 skill 判斷每一個職缺;每一欄都引程式讀到的那一頁的段落。使用者決定要不要保留每張卡。' if sheet is JUDGE_SHEET
        else '這幾個網址是使用者自己貼的,一律進看板,不用判送不送;照使用者的判斷 skill 寫每一張,每一欄都引程式讀到的那一頁的段落。',
        (*_ask(ask), ('使用者的判斷 skill', _skill('judge')), *shared,
         ('使用者設定的要小心字', _listed(str(x) for x in search.get('flag_words') or () if x)),
         ('使用者設定的要小心職稱正規式原文', search.get('flag_title') or '(目前沒有)'),
         ('使用者設定的職缺分類', _listed(str(c.get('name') or '') for c in (cf.C.get('board') or {}).get('categories') or ()
                                    if isinstance(c, dict) and c.get('name'))),
         ('可選的履歷與語言', choices or '(目前沒有已勾選的履歷;resume 留空)'),
         ('交付代號', f'material_id={material.material_id}'),
         ('程式讀到的職缺頁(每頁的段落只能用在那一頁的列)', '\n\n'.join(blocks)),
         ('看板上的舊卡與當時表態', old_block)),
        (NO_TOOLS,),
        ('只引材料裡的段落。', '頁面讀不到、沒有文字或不完整,也照樣交那一列。'),
        sheet)


def note_brief(skill, base, delta):
    return Brief(
        '依使用者選擇的整理偏好筆記 skill,把上次整理後的新表態整理進偏好筆記,給使用者看。',
        (('整理偏好筆記 skill', skill), ('偏好筆記原文', base.rstrip()), ('新表態原文', delta.rstrip())),
        (NO_TOOLS,),
        ('只更新 Agent 假設區;使用者自訂區逐字保留。', '每張新表態都要歸屬;沒列齊時程式不更新筆記,下一輪再整理。'),
        NOTE_SHEET)


def read_urls(browser, urls, review_round):
    """程式讀每個網址並截圖(J-02、J-10);讀頁紀錄與截圖存進這一輪每張卡的證據夾,回 (每一頁, 每張卡指向證據的欄)。"""
    pages, shots = [], {}
    for url in urls:
        directory = tempfile.mkdtemp(prefix='jobsalvo-find-')
        page = seen.fetch(browser, url, os.path.join(directory, 'page.png'))
        record = seen.dump(page)
        row = review_round.page(record, record['why'] or record['status'], shot=record['shot'] or None)
        shots[url] = {key: review_round.rel(row[name]) for key, name in
                      (('page_file', 'file'), ('screenshot_file', 'shot')) if row.get(name)}
        if record.get('shot_why'):
            shots[url]['screenshot_error'] = True
        with contextlib.suppress(OSError):
            os.remove(record['shot'])
        os.rmdir(directory)
        pages.append(page)
    return pages, shots


def _cells(cell):
    """清單格的每一列格子;agent 沒交成清單時是一格,當作沒有列。"""
    return cell if isinstance(cell, list) else []


def _ok(cell):
    return cell.verdict in (Verdict.VERIFIED, Verdict.PARSED)


def rows_by_url(record, urls):
    """每個候選對到恰好一列(J-11、C-16);判斷沒交件、交件單壞掉,每個候選都帶著原因照「沒核對到」進待評估(J-08)。
    回 ({網址: (那一列, 問題)}, 對不上候選的列數)。"""
    issue = (record.sheet.broken or (say('ENDED', end=end_label(record.end))
                                     if record.end is not End.HANDED else None))
    cells = record.sheet.cells.get('candidates')
    if issue or not isinstance(cells, list):
        cell = cells if isinstance(cells, Cell) else None
        cell_marks = cell.marks if cell is not None else ()
        detail = dict(cell_marks[0].params) if cell_marks else {}
        issue = issue or say('SHEET_BROKEN', why=detail.get('why') or detail.get('actual') or '',
                             said=joined(cell.said if cell is not None else None))
        return {url: ({}, issue) for url in urls}, 0
    listed = {}
    good = [row for row in cells if _ok(row['url'])]
    for row in good:
        listed.setdefault(row['url'].said, []).append(row)
    out = {}
    for url in urls:
        found = listed.get(url) or []
        row = found[0] if len(found) == 1 else {}
        if not found:
            problem = say('ROW_UNLISTED')
        elif len(found) > 1:
            problem = say('ROW_TWICE')
        elif 'keep' not in row or _ok(row['keep']):
            problem = None
        elif row['keep'].said is None:
            problem = say('ROW_UNLISTED')
        else:
            detail = dict(row['keep'].marks[0].params) if row['keep'].marks else {}
            problem = say('ROW_FIELD_BAD', field='keep', why=detail.get('why') or detail.get('actual') or '',
                          said=joined(row['keep'].said), actual=detail.get('actual') or '不是可選的值')
        out[url] = (row, problem)
    return out, len(cells) - len(good)


def _field_shots(browser, rows, urls, shots, review_round, *, include_all=False):
    """每個無法核對的欄位附它引用原文的位置;找不到原字時瀏覽器退回整頁截圖。"""
    from web.sheet import quote as sheet_quote
    from web.snap import field_shot_url as capture_field

    out = {url: {} for url in urls}
    for url in urls:
        row, issue = rows[url]
        keep = row.get('keep')
        if (not include_all and not issue and keep is not None and _ok(keep) and keep.said != 'true'):
            continue
        for name, _label in PAGE_FIELDS + SUMMARY_FIELDS:
            cell = row.get(name)
            if cell is not None and _ok(cell):
                continue
            quoted = sheet_quote(cell) if cell is not None else ''
            fallback = (shots.get(url) or {}).get('screenshot_file')
            if not quoted:
                if fallback:
                    out[url][name] = {'file': fallback, 'cropped': False}
                continue
            directory = tempfile.mkdtemp(prefix='jobsalvo-find-field-')
            path = os.path.join(directory, 'field.png')
            try:
                capture = capture_field(browser, url, path, quoted)
            except Exception as error:  # noqa: BLE001 - use the page screenshot captured with the read as fallback
                event = review_round.note('field_shot_failed', card=url, field=name, quote=quoted,
                                          reason=str(error))
                if fallback:
                    out[url][name] = {'file': fallback, 'cropped': False}
            else:
                event = review_round.file('field_shot', path, 'field-' + name, card=url,
                                          field=name, quote=quoted, cropped=capture['cropped'])
                if event.get('file'):
                    out[url][name] = {'file': review_round.rel(event['file']),
                                      'cropped': capture['cropped']}
            finally:
                with contextlib.suppress(OSError):
                    os.remove(path)
                    os.rmdir(directory)
    return out


def _applicants(record):
    """應徵人數只收最多幾人的整數或「沒有上限」;別的寫法算查不到(J-15)。"""
    claim = record['claim'] if record['state'] == cards.VERIFIED else ''
    return int(claim) if re.fullmatch('[0-9]+', claim) else claim if claim == find_terms.NO_CAP else None


def term_values(row, rates):
    """使用者條件拿來比的值:那一欄引段核對過,才收它或它附的判斷;其他的條件查不到(J-07)。
    薪資由程式換成新台幣月薪:agent 交頁上的金額、幣別、月薪或年薪,匯率是今天的(rates)。"""
    records = {name: listing.claim(row.get(name)) for name in ('posted_at', 'applicants', 'salary', *JUDGED_TERM)}
    verified = {name for name, record in records.items() if record['state'] == cards.VERIFIED}
    values = {'posted_at': records['posted_at']['claim']} if 'posted_at' in verified else {}
    applicants = _applicants(records['applicants'])
    values.update({'applicants': applicants} if applicants is not None else {})
    values.update({judged: row[judged].value for cited, judged in JUDGED_TERM.items()
                   if cited in verified and row.get(judged) is not None and _ok(row[judged])})
    amount, currency, period = (row.get(name) for name in ('salary_amount', 'salary_currency', 'salary_period'))
    month = find_terms.twd_month(amount.value, joined(currency.said), period.said, rates) if (
        'salary' in verified and amount is not None and _ok(amount) and period is not None and _ok(period)
        and currency is not None) else None
    values.update({'salary_month': month} if month is not None else {})
    return values


def facets_of(row, rates):
    """看板篩選用的值與每一欄引的原文;引段沒核對過的不收,看板算查不到。不看這輪設了哪些條件,每張都記。"""
    terms, values, cites = term_values(row, rates), {}, {}
    if 'salary_month' in terms:
        values['salary_month'] = terms['salary_month']
    if 'exp_years' in terms:
        values['experience'] = [f"{terms['exp_years']:g}年以上" if terms['exp_years'] else '不拘']
    for key, (name, _label, _hint, kinds) in FACETS.items():
        if row.get(name) is None or row[name].said is None:
            continue
        cites[key] = record = listing.claim(row[name])
        kind = row.get(name + '_kind')
        value = record['claim'] if not kinds else kind.said if kind is not None and _ok(kind) else ''
        if record['state'] == cards.VERIFIED and value:
            values[key] = [value]
    return {**({'facets': values, 'facet_sources': dict.fromkeys(values, 'agent')} if values else {}),
            **({'facet_cites': cites} if cites else {})}


def card_of(url, candidate, page, row, shot, field_shots, run, issue, jobs, terms, rates):
    """一列交件 → 一張卡;沒交的列是空的,每一欄照核對結果標,沒核對到的值不拿來決定(J-04–J-07、J-14、J-15、J-17、J-21)。"""
    import prefs
    fields = {name: listing.claim(row.get(name)) for name, _label in PAGE_FIELDS}
    summary = {name: listing.claim(row.get(name)) for name, _label in SUMMARY_FIELDS}
    for name, field_shot in (field_shots or {}).items():
        claim_row = fields.get(name) or summary.get(name)
        if claim_row is not None and field_shot:
            claim_row['shot'] = field_shot['file']
            claim_row['shot_cropped'] = bool(field_shot.get('cropped'))
    records = {**fields, **summary}
    facts = {name: record['claim'] for name, record in records.items() if record['state'] == cards.VERIFIED}
    claims = [record for name, record in records.items() if row.get(name) is not None and row[name].said is not None]
    applicants = _applicants(fields['applicants'])
    _missed, unknown = find_terms.check_judged(term_values(row, rates), terms)
    verification = listing.fetched(page)
    verification['marks'] += [listing.mark_row(say('TERM_UNCHECKED', term=term)) for term in unknown]
    verification.update(
        state='verified' if (verification['page_status'] == 'ok' and not issue and claims
                             and all(record['state'] == cards.VERIFIED for record in claims)) else 'review',
        fields=fields, summary={'fields': summary}, **shot,
        **({'report_issue': listing.mark_row(issue)} if issue else {}))
    score = row['score'].value if row and _ok(row['score']) else 0
    said = {name: row[name].said if row else None for name in ('why', 'cat', 'risk', 'risk_why', 'pick_why')}
    source = {**run, 'via': candidate['via'], 'angle': candidate.get('angle', ''),
              'why': PAGE_WHY.get(verification['page_status']) or joined(said['why']), 'fit': score,
              'site': seen.host(url), 'verification': verification}
    if row and _ok(row['odds']):
        source['odds'] = row['odds'].value
    if row.get('single') is not None and _ok(row['single']) and row['single'].said == '不是':
        source['not_single'] = True       # agent 說這一頁不是單一職缺:照樣成卡,看板告訴使用者下一步(#710)
    if row and _ok(row['risk']) and said['risk'] != 'none':
        source['risk'] = listing.risk(row, said['risk'], joined(said['risk_why']))
    same = [job.get('id') for job in jobs if facts.get('title') and facts.get('company')
            and job.get('title') == facts['title'] and job.get('company') == facts['company']]
    source.update({'repost_hint': {'cards': same, 'text': REPOST_HINT}} if same else {})
    choice = resume_choices().get(row['resume'].said) if row and row['resume'].verdict is Verdict.VERIFIED else None
    today = time.strftime('%Y-%m-%d')
    deadline = summary['deadline']['claim'] if summary['deadline']['state'] == cards.VERIFIED else ''
    entry = {'id': url, 'target': cards.name(facts.get('title') or url, facts.get('company')),
             'title': facts.get('title', ''), 'company': facts.get('company', ''),
             'cat': joined(said['cat']), 'chan': '官方', 'ammo': '', 'note': str(score), 'bk': False, 'dead': False,
             'added': today, 'src': source,
             'sum': {name: record['claim'] or cards.said(record) for name, record in summary.items()
                     if row.get(name) is not None and row[name].said is not None},
             'resume': {'selection_signature': prefs.resume_selection_signature(),
                        'feedback_signature': prefs.feedback_signature(''),
                        **({'recommend': choice[0], 'lang': choice[1], 'pick_why': joined(said['pick_why'])}
                           if choice else {})}}
    entry.update({'terms_unknown': unknown} if unknown else {})
    entry.update({'deadline': deadline} if cards.iso_day(deadline) == deadline and deadline else {})
    entry.update({'posted_at': facts['posted_at'], 'posted_src': fields['posted_at']['raw']} if 'posted_at' in facts else {})
    entry.update({'status': facts['status']} if 'status' in facts else {})
    entry.update({'applicants': applicants, 'applicants_at': today, 'applicants_log': [[today, applicants]]}
                 if applicants is not None else {})
    entry.update(facets_of(row, rates))
    return entry


TURNED = 'judged-no.jsonl'      # 判過、agent 說不投或判成詐騙的網址:下一輪找到同一張不再讀、不再判(J-13),看板逐張列出(J-24)


def turned_down():
    """以前判過、agent 說不投的網址 → 那一次的紀錄。同一張被不同輪重複找到就重複付一次,而且結論一定一樣(J-13)。"""
    out = {}
    with contextlib.suppress(OSError), open(os.path.join(cf.RESEARCH, TURNED), encoding='utf-8') as source:
        for line in source:
            with contextlib.suppress(ValueError, KeyError, TypeError, AttributeError):   # 寫到一半的那一行:跳過
                row = json.loads(line)
                out[row['url']] = row
    return out


def card_shot(job):
    """看板上那張卡讀頁時拍的截圖(證據夾的 <輪>/<檔名>);舊卡沒有回空的。"""
    return ((job.get('src') or {}).get('verification') or {}).get('screenshot_file') or ''


def turned_add(rows):
    if not rows:
        return
    os.makedirs(cf.RESEARCH, exist_ok=True)
    with open(os.path.join(cf.RESEARCH, TURNED), 'a', encoding='utf-8') as target:
        target.writelines(json.dumps(row, ensure_ascii=False) + '\n' for row in rows)


AGENT_DROPS = ('agent 說不投', '詐騙')   # 照 agent 的判斷丟的;其餘是程式照使用者設定丟的


def dropped(row, entry, feedback, terms, rates):
    """完整交件的一列要不要成卡,回不成卡的原因(None = 成卡)、agent 的話、不符的條件。
    agent 說不投或判成詐騙照它;其餘照使用者的設定,只拿核對過的值比(J-07、J-12、J-13)。"""
    if row['keep'].said != 'true':
        return 'agent 說不投', joined(row['why'].said), []
    if row['risk'].said == 'scam' and entry['src']['verification']['state'] == 'verified':
        return '詐騙', joined(row['risk_why'].said), []
    if find_terms.excluded(entry['title']):
        return '硬排除', '', []
    if entry['company'] and delivery_state.company_blocked(feedback, entry):
        return '封鎖公司', '', []
    missed, _unknown = find_terms.check_judged(term_values(row, rates), terms)
    return ('不符條件' if missed else None), '', missed


def gone(url, rule, why='', target='', shot='', facts=None, missed=()):
    """丟掉的一張,看板逐張列出:原因、截圖、程式核對過的刊登日、人數、換算的月薪、年資、agent 說的地點符不符,讓使用者自己對照(J-24)。"""
    keep = ('posted_at', 'applicants', 'salary_month', 'exp_years', 'location')
    return {'id': url, 'rule': rule, 'why': why, 'target': target, 'shot': shot, **({'missed': list(missed)} if missed else {}),
            **{name: value for name, value in (facts or {}).items() if name in keep}}


def _save(board, entries, history_row):
    added_ids = []

    def update(data, _fb):
        known = {row['id'] for row in data['jobs']}
        added = [entry for entry in entries if entry['id'] not in known]
        data['jobs'].extend(added)
        added_ids.extend(entry['id'] for entry in added)
        history = data.get('research') or []
        data['research'] = history[-(ROUND_HISTORY_LIMIT - 1):] + [dict(history_row, added=list(added_ids))]
    bd.set_data(update, live=board)
    return added_ids


def _save_website_notes(sheet, round_id):
    import website_notes
    website_notes.remember([{'url': joined(row['url']), 'note': joined(row['note'])} for row in sheet.rows('website_notes')],
                           round_id=round_id)


class Run:
    """一輪找缺的時間上限只管「找」那一段;整理偏好、判斷照樣做完(#198 US10、J-18);暫停的時間不計。"""

    def __init__(self, board, browser, minutes):
        import jobrun
        self.board, self.browser = board, browser
        self.started = time.time()
        self.deadline = self.started + minutes * 60 if minutes else None
        self.paused0 = jobrun.current_paused()
        self.rounds = []      # 這一輪派過的每一次 agent(證據夾名):看板「最近幾輪」打得開

    def paused(self):
        import jobrun
        return jobrun.current_paused() - self.paused0

    def unpaused_seconds(self):
        return int(time.time() - self.started - self.paused())

    def left(self, default):
        return default if self.deadline is None else max(0, int(self.deadline + self.paused() - time.time()))

    def searches(self, first):
        """找那一段:agent 交件時時間還剩一分鐘以上,就接著同一段對話再找,直到時間用完(#4);
        沒交件、交件單壞了、他按了停止,或接著找的回合不到 30 秒(不算暫停)就交回沒有新網址(它沒再找,本地規則)就停。
        回每一回合的紀錄,第一回合在前。"""
        import jobrun
        from web.round import continue_with
        rounds, seen_urls = [first], set(_candidate_urls(first))
        while rounds[-1].end is End.HANDED and not rounds[-1].sheet.broken and rounds[-1].session:
            seconds = self.left(0)
            if seconds < 60 or jobrun.finishing(os.path.join(tmp(), STATUS)):
                break
            began = self.unpaused_seconds()
            more = continue_with(rounds[-1], more_brief(len(seen_urls), seconds // 60), self.browser,
                                 timeout_s=seconds, board=self.board)
            rounds.append(more)
            self.rounds.append(more.id)
            new = set(_candidate_urls(more)) - seen_urls
            if not new and self.unpaused_seconds() - began < IDLE_TURN:
                break
            seen_urls |= new
        return rounds

    def agent(self, brief, known, default, materials=(), timed=False):
        """派一個 agent;timed(找那一段)才受時間上限,時間用完就不派。"""
        seconds = self.left(default) if timed else default
        record = run_round('find', brief, self.browser, timeout_s=seconds, board=self.board, workspace=NO_WORKSPACE,
                           known=known, materials=materials) if seconds else record_unstarted(
            brief, 'find', self.board, '找缺的時間到了')
        self.rounds.append(record.id)
        return record


def _candidate_urls(record):
    return [joined(row['url']) for row in record.sheet.rows('candidates') if joined(row['url'])]


def _ended_badly(record):
    """這一回合怎麼沒交出能收的:交件單壞了、沒交代、沒啟動或當掉,照實寫給使用者看。"""
    return (record.sheet.broken.text if record.sheet.broken else
            'agent 沒交代' if record.end is End.NO_SHEET else
            '這一輪沒有啟動' if record.end is End.NOT_STARTED else
            say('ENDED', end=end_label(record.end)).text)


def _kept(record):
    """這一回合收得下的交件:交了件,或時間到時交件檔裡有寫(#198);交件單壞了不收。"""
    return not record.sheet.broken and (record.end is End.HANDED or
                                        (record.end is End.TIMEOUT and bool(record.sheet.rows('candidates'))))


def _update_preference_note(current):
    """整理喜好:每張新表態都歸屬了才更新筆記;使用者自訂區 agent 改不動(J-19)。"""
    import feedback_dump
    import prefs
    delta, listed, journal_lines = feedback_dump.feedback_delta(current.board, cf.PREFERENCE_NOTE)
    if journal_lines <= 0 or not listed:
        return ''
    base = prefs.ensure_note(cf.PREFERENCE_NOTE)
    record = current.agent(note_brief(_skill('note'), base, delta), {'cards': frozenset(listed)}, 4 * 3600)
    note = joined(record.sheet.said('note'))
    agent_part = prefs._note_section(note, prefs.NOTE_AGENT) or ''
    rows = [row for row in _cells(record.sheet.cells.get('cards')) if row['card'].verdict is Verdict.VERIFIED]
    counts = collections.Counter(row['card'].said for row in rows)
    covered = {row['card'].said for row in rows if counts[row['card'].said] == 1
               and (row['unclear'].said or joined(row['hypothesis'].said) and joined(row['hypothesis'].said) in agent_part)}
    if len(covered) < len(listed):
        return f'偏好筆記有 {len(listed) - len(covered)} 張新表態還沒完整歸屬，沒有更新'
    try:
        changed_custom = prefs.apply_agent_note(note, cf.PREFERENCE_NOTE, base=base)
    except ValueError:
        return '偏好筆記沒有更新'
    feedback_dump.save_feedback_checkpoint(journal_lines, cf.PREFERENCE_NOTE)
    return '偏好筆記的使用者自訂區未變；agent 嘗試修改的內容已忽略' if changed_custom else ''


def run(ask, board, browser, limit, minutes):
    """一輪找缺。看板讀不了就照實寫進狀態檔、結束碼 1,不讓這一輪停在「進行中」。"""
    import evidence
    import jobrun
    os.makedirs(tmp(), exist_ok=True)
    started = time.time()
    stamp = time.strftime('%Y-%m-%d %H:%M')

    def status(phase, **values):
        jobrun.write(os.path.join(tmp(), STATUS), dict(values, phase=phase, pid=os.getpid(), mode=ask['mode'],
                                                       direction=ask['direction'], minutes=minutes, t0=started,
                                                       graceful=True))

    try:
        bd.load(board)
    except (bd.BoardError, OSError) as error:
        import evidence
        evidence.Round('find', 'error', board=board).note('program_error', reason=str(error))
        message = '看板讀不到，這一輪沒做'
        status('failed', msg=message, finished_at=time.time())
        print(message)
        return 1

    def finish(entries, judged, notes, messages, gone_rows=(), **values):
        drop = collections.Counter(row['rule'] for row in gone_rows)
        terms_missed = collections.Counter(term for row in gone_rows for term in row.get('missed', ()))
        added = _save(board, entries, {'round': stamp, 'mode': ask['mode'], 'direction': ask['direction'],
                                       'judged': judged, 'dropped': dict(drop), 'gone': list(gone_rows),
                                       'terms_missed': dict(terms_missed),
                                       'notes': notes[:600], 'seeds': list(ask['seeds']), 'rounds': current.rounds,
                                       # 這輪怎麼收尾,看板「最近幾輪」照這個寫;升級前的紀錄沒有這一欄,看板不標
                                       'end': 'timeup' if values.get('timeup') else
                                              'failed' if values.get('phase') == 'failed' else 'finished'})
        if added:
            import prefs
            prefs.refresh_like(board)
        if kept:                    # 筆記只給使用者看,判斷不讀它:卡先進看板,再整理(#845)
            status('agent', step=f'{len(added)} 張已進「新職缺」，正在整理新表態偏好' if added else '整理新表態偏好')
            messages = [*messages, _update_preference_note(current)]
        message = '；'.join(value for value in messages if value)
        print(f'找缺：{message}' if message else '找缺：完成')
        status(values.pop('phase', 'done'), added=len(added), dropped=sum(drop.values()), dropped_by=dict(drop), msg=message,
               finished_at=time.time(), took=current.unpaused_seconds(), notes=notes[:600], **values)
        print(f'這輪新增 {len(added)} 筆職缺(在看板「🆕 待評估」)')

    jobrun.clear_finish(os.path.join(tmp(), STATUS))    # 上一輪按停止留下的收工記號不帶到這一輪
    status('start')
    subprocess.run([sys.executable, os.path.join(HERE, 'feedback_dump.py'), '--live', board])   # 更新他資料夾裡的逐張表態匯出
    shared, feedback, jobs = user_materials(board)
    current = Run(board, browser, minutes)
    status('agent')     # 上限只管這一段;之後逐張判斷的每一步都寫 step,看板不再拿上限當分母(#767)
    first = current.agent(search_brief(ask, shared, feedback, jobs, minutes), {}, 4 * 3600, timed=True)
    rounds = current.searches(first)
    kept = [record for record in rounds if _kept(record)]
    search = kept[-1] if kept else first
    notes = '\n'.join(dict.fromkeys(said for said in (joined(record.sheet.said('notes')) for record in kept or [first])
                                    if said))     # 每一回合各自寫的,照順序接起來
    timeup = rounds[-1].end is End.TIMEOUT      # 最後一回合是時間到停的
    said_stop = [*dict.fromkeys(mark.text for record in rounds for mark in stops(record))]   # 每一回合 agent 說的停下、要本人處理
    if not kept:
        finish([], 0, notes, [*said_stop, _ended_badly(search)], phase='done' if timeup else 'failed', found=0, timeup=timeup)
        return 0 if timeup else 1
    status('agent', step=f"時間到，停止找新的，正在判找到的 {len({u for r in kept for u in _candidate_urls(r)})} 張" if timeup else '程式讀找到的職缺頁')
    for record in kept:
        _save_website_notes(record.sheet, record.id)
    messages = [*said_stop,
                *(_ended_badly(record) for record in rounds
                  if not _kept(record) and (record.end is not End.TIMEOUT or record.sheet.broken))]
    candidates = {}
    for row in (row for record in kept for row in record.sheet.rows('candidates')):
        candidates.setdefault(joined(row['url']), {key: joined(value) for key, value in row.items()})
    candidates.pop('', None)
    have, turned = {job['id']: job for job in jobs}, turned_down()
    gone_rows = [gone(url, '板上已經有', target=have[url].get('target', ''), shot=card_shot(have[url])) if url in have else
                 gone(url, '判過不送', f"{turned[url].get('at', '')} 那輪 {turned[url].get('rule', 'agent 說不投')}:{turned[url].get('why', '')}",
                      turned[url].get('target', ''), turned[url].get('shot', ''))
                 for url in candidates if url in have or url in turned]
    fresh = [url for url in candidates if url not in have and url not in turned]
    urls = fresh[:limit or None]   # 跑幾張:清掉的不算
    if not urls:
        finish([], 0, notes, messages, gone_rows, found=len(candidates), timeup=timeup)
        return 0
    review_round = evidence.Round('find', 'review', urls, board)
    pages, shots = read_urls(browser, urls, review_round)
    status('agent', step='核對 agent 引的職缺頁原文')
    material = Numbered()
    judged = current.agent(judge_brief(ask, shared, material, urls, pages, feedback, jobs),
                           {'urls': frozenset(urls), 'resumes': frozenset(resume_choices())}, 3600, materials=(material,))
    rows, unmatched = rows_by_url(judged, urls)
    field_shots = _field_shots(browser, rows, urls, shots, review_round)
    run_fields = {'round': stamp, 'mode': ask['mode'], 'direction': ask['direction'],
                  'rounds': [review_round.id, judged.id]}      # 程式讀那一頁的、agent 判斷這張的
    terms, rates, entries, rejected = round_terms(ask), browser.exchange_rates(), [], []
    for url, page in zip(urls, pages):
        row, issue = rows[url]
        entry = card_of(url, candidates[url], page, row, shots[url], field_shots[url], run_fields, issue, jobs,
                        terms, rates)
        rule, why, missed = (None, '', []) if issue else dropped(row, entry, feedback, terms, rates)
        if rule is None:
            entries.append(entry)
            continue
        shot = entry['src']['verification'].get('screenshot_file', '')
        gone_rows.append(gone(url, rule, why, entry['target'], shot, term_values(row, rates), missed))
        # agent 說不投的記下來;照使用者設定擋的每輪重算,不記(J-13)
        if rule in AGENT_DROPS and entry['src']['verification']['state'] == 'verified':
            rejected.append({'url': url, 'at': stamp, 'mode': ask['mode'], 'rule': rule, 'why': why[:200],
                             'target': entry['target'], 'shot': shot})
    turned_add(rejected)
    incomplete = sum(issue is not None for _row, issue in rows.values())
    problems = []
    if incomplete:
        problems.append(f'有 {incomplete} 張候選核對不了，已列出'
                        + ('' if judged.end is End.HANDED else '；agent 沒交代'))
    if unmatched:
        problems.append(f'另有 {unmatched} 項沒比到')
    messages[:0] = [*problems, *(mark.text for mark in stops(judged))]
    finish(entries, len(urls) - incomplete, notes, messages, gone_rows, found=len(candidates), over=len(fresh) - len(urls),
           timeup=timeup)
    return 0


def main(argv=None, browser=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--board', default=bd.LIVE)
    parser.add_argument('--mode')
    parser.add_argument('--direction', default='')
    parser.add_argument('--limit', type=int)
    parser.add_argument('--terms')
    parser.add_argument('--minutes', type=int)
    parser.add_argument('--seed-url', action='append', default=[])
    parser.add_argument('--seed-co', action='append', default=[])
    args = parser.parse_args(argv)
    seeds = [{'k': 'job', 'v': value} for value in args.seed_url] + [{'k': 'co', 'v': value} for value in args.seed_co]
    return run(ask_of(args.mode, args.direction, seeds, args.terms), args.board, browser or Real(), args.limit,
               args.minutes)


if __name__ == '__main__':
    raise SystemExit(main())
