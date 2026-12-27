#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""board_words —— 公開鏡像同步前要擋的真實公司、面試地址、聯絡人,由程式從看板列出來(#762)。

CI 沒有看板資料,所以要把清單存成開發 repo 的 Actions 密鑰(存進去之後誰都讀不出來,CI 才用得到)。
.github/workflows/mirror.yml 拿它掃要公開的內容(tools/privacy_scan.py --board-words)。
清單是真實的求職資料,第一次由本人跑下面這行才會送到 GitHub;之後看板多了一家公司,看板服務下一個小時自己更新。
沒跑過就什麼都不送。不想再送:gh secret delete PRIVATE_BOARD_WORDS --repo <開發 repo>。

  JOBSALVO_HOME=<求職資料夾> uv run python tools/board_words.py          # 只印條數,不印內容
"""
import os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import board_doc as bd
import card
import pr_preview

SECRET = 'PRIVATE_BOARD_WORDS'
HAN = r'[\u4e00-\u9fff]'
ADDRESS = re.compile(r'(?:(?![市縣區鄉鎮])' + HAN + r'){1,3}(?:路|街|大道)(?:[一二三四五六七八九十\d]\s*段)?\s*\d+\s*(?:巷|弄|號)')
CONTACT = re.compile(r'(?:窗口|聯絡人|面談人|邀請人)[::]?\s*(?:總經理|經理|主管)?\s*'
                     rf'({HAN}{{1,3}}?(?:小姐|先生|女士|副總|經理|主任)|{HAN}{{3}}|[A-Z][a-z]+ [A-Z][a-z]+)')
PHONE = re.compile(r'(?<!\d)0\d[\d-]{6,}\d')
_sent = None      # 這個行程上次送出的內容:沒變就不再送


def _dictionary():
    try:
        with open('/usr/share/dict/words', encoding='utf-8') as f:
            return {w.strip().lower() for w in f}
    except OSError:
        return set()


def words(data):
    """看板資料 → 要擋的字。拿掉會在程式和文件裡誤中的:一兩個字的簡稱,和本身就是英文單字的名字(Block、Gate)。"""
    found = set()
    for job in data.get('jobs') or []:
        name = card.cited_company(job) or card.company(job)
        if name == card.NO_COMPANY:
            continue
        # 平台常把兩種寫法併成一格(「Example_範例科技」「範例科技 (Example)」):每一種都擋
        found.update(card.company_norm(part) for part in re.split(r'[_|｜()()]', name))
    for rows in ((data.get('bank') or {}).get('rounds') or {}).values():
        for row in rows:
            text = f"{row.get('where') or ''}\n{row.get('note') or ''}"
            for rx in (ADDRESS, CONTACT, PHONE):
                found.update(rx.findall(text))
    english = _dictionary()
    return sorted(w for w in (' '.join(w.split()) for w in found)
                  if (len(w) >= 3 if not w.isascii() else ' ' in w or len(w) >= 5 and w.lower() not in english))


def _gh(*args, **kw):
    p = subprocess.run(['gh', *args, '--repo', pr_preview.REPO], text=True, capture_output=True, timeout=60,
                       env=dict(os.environ, GH_PROMPT_DISABLED='1'), **kw)
    if p.returncode:
        raise RuntimeError((p.stderr or p.stdout).strip()[:200] or f'gh 結束碼 {p.returncode}')
    return p.stdout


def push(board=None, first=False):
    """跟上次送的不一樣才更新密鑰。回送了幾條;不用送(不是開發者、沒變、本人還沒送過第一次)回 None。
    first:本人親手跑的那一次,密鑰還不在也送。送不進去丟 RuntimeError。"""
    global _sent
    if not pr_preview.enabled():
        return None
    found = words(bd.load(board)['data'])
    body = '\n'.join(found)
    if not found or body == _sent:
        return None
    if not first and SECRET not in _gh('secret', 'list', '--json', 'name', '--jq', '.[].name').split():
        return None
    # shortcut: GitHub 一個密鑰上限 48KB(現在約 11KB);滿了 gh 會拒收、看板會回報,到時再分成兩個密鑰
    _gh('secret', 'set', SECRET, input=body)
    _sent = body
    return len(found)


def keep_pushed(board, stop, interval=3600):
    """看板服務的背景工作:起來先送一次,之後每小時看一次。送不進去寫進看板的回報。"""
    import agent_report
    while True:
        try:
            if push(board) is not None:
                agent_report.resolve(None, '清單更新到 GitHub 了', live=board, src='公開鏡像')
        except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as e:
            agent_report.tell('公開鏡像', f'要擋的公司、地址、聯絡人清單沒更新到 GitHub:{e}',
                              need='在終端機跑 gh auth status,看登入的帳號還能不能改開發 repo 的密鑰', live=board)
        if stop.wait(interval):
            return


if __name__ == '__main__':
    n = push(first=True)
    print(f'✅ 更新了 {n} 條' if n else '沒有送:這台電腦登入的 GitHub 帳號不能推送開發 repo,或看板還沒有職缺')
