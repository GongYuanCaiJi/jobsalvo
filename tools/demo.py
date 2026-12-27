#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
demo —— 產一份全部是假資料的看板:五家虛構公司、各階段都有卡、答案庫與面試題庫也有東西。

兩個用途:
  1. 第一次試用、截圖、寫文件:python3 tools/demo.py /tmp/demo.html,再用
     uv run python tools/board_server.py --state /tmp/demo.html --port 8898 打開。
  2. 看板介面規矩的檢查(board_check)一律跑在這份上面,不跑在使用者的資料上:
     檢查結果不會因為誰的看板剛好是空的、或剛好沒有某種卡而變。
"""
import os, sys, json, datetime, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board_doc as bd
import config as cf

# 職缺頁放在虛構的求職網站(保留給範例用的 .example 網域):示範看板不連到任何真的網站
COMPANIES = [
    ('acme-cloud', 'Acme Cloud', 'board-a', ['Backend Engineer', 'Site Reliability Engineer', 'Data Engineer']),
    ('nimbus-data', 'Nimbus Data', 'board-b', ['Machine Learning Engineer', 'Data Analyst', 'Product Manager']),
    ('orbit-pay', 'Orbit Pay', 'board-c', ['Risk Analyst', 'Platform Engineer', 'Operations Specialist']),
    ('kite-labs', 'Kite Labs', 'board-a', ['Frontend Engineer', 'Software Engineer Intern']),
    ('harbor-health', 'Harbor Health', 'board-b', ['Security Engineer', 'Product Designer', 'Customer Success Manager']),
]


def jobs():
    today = datetime.date.today()
    out, n = [], 0
    for slug, name, board, titles in COMPANIES:
        for t in titles:
            n += 1
            url = f'https://jobs.{board}.example/{slug}/{1000 + n}'
            out.append({
                'id': url, 'target': f'**{t} · {name}**（[{board.title()}]({url})）', 'chan': '直投', 'ammo': '', 'note': '',
                'bk': False, 'dead': False,
                'sum': {'fit': f'{name} 的 {t}:工作內容跟履歷上的經驗相近(示範資料)。',
                        'co': f'{name} 是一家虛構公司,只用來示範。', 'loc': 'Taipei / Remote',
                        'salary': '面議', 'bar': f'{2 + n % 4} 年以上相關經驗;英文可溝通', 'deadline': ''},
                'added': (today - datetime.timedelta(days=n % 9)).isoformat(),
                'posted_at': (today - datetime.timedelta(days=3 + n * 2)).isoformat(),
                'posted_src': board,
                'source_platform': 'board-x.example' if n == 10 else 'board-y.example' if n == 11 else '',
            })
            crowd = {1: 5, 3: '沒有上限', 4: 45, 12: '兩週內 0~5 人'}.get(n)   # 前三種是找缺 agent 交的;最後一種是舊卡的頁面原文
            if crowd:   # 職缺頁公開的應徵人數(示範資料)
                out[-1].update(applicants=crowd, applicants_at=today.isoformat())
            if n > 9:   # 「更多條件」用的分類:前幾張像舊卡,沒有這份
                facets = {'salary_month': 40000 + n * 5000, 'experience': [f'{2 + n % 4}年以上'], 'education': [['大學以上', '不拘'][n % 2]],
                          'location': [['台北市', '新竹市', '台中市'][n % 3]], 'workplace': [['遠端', '混合', '現場'][n % 3]],
                          'employment': [['全職', '約聘'][n % 2]]}
                out[-1].update(facets=facets, facet_sources=dict.fromkeys(facets, 'agent'), facet_cites={
                    k: {'claim': '(示範)', 'raw': f'(示範)這份工作{v[0]}', 'state': '程式核對過', 'marks': []}
                    for k, v in facets.items() if k in ('education', 'location', 'workplace', 'employment')})
            if n == 2:   # 找缺時設了薪資條件、職缺頁沒寫薪資(示範資料)
                out[-1]['terms_unknown'] = ['薪資']
            if n == 1:   # 判斷那一段看出來的幽靈職缺(示範卡片上的標記)
                out[-1]['src'] = {'risk': {'kind': 'ghost', 'why': '刊登已經 120 天,JD 寫「持續招募」(示範資料)'}}
    return out


def marks(js, resumes):
    ids = [j['id'] for j in js]
    resume_id = resumes[0]['id'] if resumes else ''
    fb = {
        ids[0]: {'s': 'like', 'n': '喜歡這種做基礎建設的'},
        ids[1]: {'s': 'grow', 'n': '要補 SRE 經驗,但方向對'},
        ids[2]: {'s': 'meh'},
        ids[3]: {'s': 'dislike', 'n': '太偏研究'},
        ids[4]: {'s': 'like', 'app': 'prep'},
        ids[5]: {'s': 'like', 'app': 'prep'},
        ids[6]: {'s': 'like', 'app': 'ready'},
        ids[7]: {'s': 'grow', 'app': 'ready'},
        ids[8]: {'s': 'like', 'app': 'ship'},
        ids[9]: {'s': 'like', 'app': 'sent', 'ds': 'sent', 'sent_by': 'manual',
                 'sent_at': (datetime.date.today() - datetime.timedelta(days=5)).isoformat(),
                 'oc': 'rej',
                 'oc_at': {'rej': (datetime.date.today() - datetime.timedelta(days=2)).isoformat()},
                 'replies': {'items': [{
                     'id': 'demo-rejection', 'src': 'mail',
                     'date': (datetime.date.today() - datetime.timedelta(days=2)).isoformat(),
                     'subject': 'Application update',
                     'snippet': 'A fictional rejection with a recorded reason.',
                     'link': 'https://mail.example/thread/demo-rejection',
                     'kind': 'reject',
                     'reason': '示範拒絕理由：職務需要的經驗與目前背景不同。',
                 }]}},
        ids[10]: {'s': 'like', 'app': 'sent', 'ds': 'sent', 'sent_by': 'manual',
                  'sent_at': (datetime.date.today() - datetime.timedelta(days=12)).isoformat()},
        '__notes__': [{'id': 'n1', 't': '想多看遠端的缺(示範)'}],
        '__ans__': [{'k': 'nationality', 'q': '國籍', 'v': 'Taiwan', 'zh': '台灣', 'at': '2026-01-01'},
                    {'k': 'notice', 'q': '最快什麼時候可以到職', 'v': 'Within one month of an offer', 'zh': '錄取後一個月內',
                     'at': '2026-01-01'}],
    }
    if resume_id:
        import ship   # 寄出的是哪一份只由 ship.record_sent 寫
        ship.record_sent(fb, ids[9], version=f'zh-{resume_id}')
        ship.record_sent(fb, ids[10], version=f'en-{resume_id}')
    return fb


def bank(js):
    items = []
    for i, (st, raw) in enumerate((('ok', True), ('wip', True), ('todo', True), ('todo', False))):
        items.append({'id': f'q{i}', 't': ['自我介紹', '為什麼想換工作', '講一個你解決過的難題', '你有什麼想問我們的'][i],
                      'cat': ['自我介紹', '職涯方向與動機', '你做過的事', '反問面試官'][i], 'sub': '',
                      'ask': '<p>(示範題目)</p>', 'focus': '', 'lim': 60 if i == 0 else 0,
                      'st': st, 'raw': raw,
                      'b': [['h', '重點'], ['s', ['第一段逐字稿(示範)。', '第二段逐字稿(示範)。']]] if st != 'todo' else [],
                      'picks': []})
    # 追問:掛在「講一個你解決過的難題」底下
    items.append({'id': 'q4', 't': '那個難題你怎麼確認真的修好了', 'cat': '你做過的事', 'sub': '', 'parent': 'q2',
                  'ask': '', 'focus': '', 'lim': 0, 'st': 'todo', 'raw': False, 'b': [], 'picks': []})
    # 第 10 張(已投出、沒錄取)那一場:題目上不記公司,哪一場用哪一題、出處記在 links;什麼時候面記在 rounds
    day = (datetime.date.today() - datetime.timedelta(days=6)).isoformat()
    return {'cps': 4.2, 'cats': ['自我介紹', '職涯方向與動機', '你做過的事', '反問面試官'], 'items': items,
            'links': {js[9]['id']: {
                'q1': {'k': 'asked', 'src': 'me', 'cite': '', 'why': '(示範)一面時被問到'},
                'q2': {'k': 'prep', 'src': 'this', 'cite': '(示範)面試趣 https://interview.example/notes/1', 'quote': '(示範)問我最難的一次專案怎麼收尾', 'why': ''},
                'q4': {'k': 'prep', 'src': 'guess', 'cite': '', 'why': '(示範)難題那題常被追問'},
                'q0': {'k': 'prep', 'src': 'guess', 'cite': '', 'why': '(示範)常見開場題'}}},
            'rounds': {js[9]['id']: [{'at': day + 'T10:00', 'how': '視訊', 'where': 'https://meet.example/demo', 'note': ''}]}}


def extra_jobs(n):
    """效能檢查用:再多 n 張假卡,分散在 40 家虛構公司(看板跟真的在用的一樣大)。"""
    today = datetime.date.today()
    out = []
    for i in range(n):
        co = f'示範公司 {i % 40 + 1:02d}'
        url = f'https://jobs.board-a.example/demo-{i % 40 + 1:02d}/{9000 + i}'
        out.append({'id': url, 'target': f'**示範職缺 {i + 1} · {co}**([Board-A]({url}))', 'chan': '直投', 'ammo': '', 'note': '',
                    'bk': False, 'dead': False,
                    'sum': {'fit': '示範資料', 'co': f'{co} 是虛構公司', 'loc': 'Taipei', 'salary': '面議',
                            'bar': '示範', 'deadline': ''},
                    'added': (today - datetime.timedelta(days=i % 30)).isoformat()})
    return out


def build(path, extra=0):
    read = lambda n: open(os.path.join(cf.BOARD_SRC, n), encoding='utf-8').read()
    js = jobs()
    resumes = [item for item in cf.RESUMES.values() if item.get('enabled', True)]
    for j in js[6:11]:
        if resumes:
            j['resume'] = {'recommend': resumes[0]['id'], 'lang': 'zh', 'pick_why': '示範:這份履歷最符合 JD'}
    marked = marks(js, resumes)
    js = js + extra_jobs(extra)
    # 投遞前驗收跑過、都過關:真的看板在卡進「可以投了」之前一定跑過(沒跑過連待你決定都推不過去)
    import board_status
    status = {'schema_version': board_status.SCHEMA_VERSION, 'at': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), 'issues': []}
    data = {'jobs': js, 'status': status, 'research': [], 'bank': bank(js)}
    doc = bd.assemble(read('board.css'), bd.stat_first(read('header.html'), data), '', data,
                      json.dumps(marked, ensure_ascii=False), read('board.js'))
    bd.write_doc(path, doc)
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('out')
    ap.add_argument('--extra', type=int, default=0, help='再多幾張假卡(效能檢查用)')
    a = ap.parse_args()
    print('示範看板 →', build(a.out, a.extra))


if __name__ == '__main__':
    main()
