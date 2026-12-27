#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
jobrun —— 看板上那幾顆「跑」的按鈕(跑準備區、找新職缺)共用的進度格式。

每一支長時間的工作把進度寫成一個 JSON 檔,看板伺服器讀它回報給頁面,人或 agent 也不用一直問「好了沒」。
  phase:start → 各自的步驟 → done;沒東西可跑是 nothing,出錯是 failed。
  跑的中間一定帶 pid,讀的人才分得出「還在跑」跟「死在半路」(讀出來是 died)。
"""
import os, sys, json, time, subprocess, contextlib

END = ('', 'done', 'nothing', 'failed', 'incomplete', 'died', 'stopped')
# 用 agent 的瀏覽器的工作:一次只跑一個(電腦資源)。後台擋人(board_server.start_run)、自動流程排工(autopilot)都照這一份
BROWSER_JOBS = ('apply', 'replies', 'sync')


_CURRENT: list = []   # 這個行程這一輪寫的進度檔:等 agent 時照它扣掉暫停的時間(agent_run.wait_done)


def write(path, d):
    _CURRENT[:] = [path]
    try:
        d = dict(d); d['at'] = time.time()
        with open(path + '.tmp', 'w', encoding='utf-8') as o:
            json.dump(d, o, ensure_ascii=False)
        os.replace(path + '.tmp', path)
    except (OSError, TypeError, ValueError) as e:   # 寫不進去、內容轉不成 JSON:不擋工作本身
        # 印進這一輪的紀錄(看板「看紀錄」),不然看板上的進度停在上一格沒人知道
        print(f'⚠ 進度寫不進 {path}:{getattr(e, "strerror", None) or e}', file=sys.stderr)


def is_ours(pid, names):
    """這個 pid 現在是不是我們的行程。只問「活著嗎」不夠:pid 會被系統回收給別的程式,
    重開機之後更是一定。只看活著就去殺,殺到的是不相干的行程;只看活著就當成還在跑,
    看板上的按鈕會永遠按不下去。"""
    try:
        cmd = subprocess.run(['ps', '-o', 'command=', '-p', str(int(pid))],
                             capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError, ValueError):   # ps 跑不了、逾時、pid 不是數字:當成不是我們的
        return False
    return any(n in cmd for n in names)


def read(path, names):
    try:
        with open(path, encoding='utf-8') as f:
            st = json.load(f)
    except (OSError, ValueError):   # 還沒跑過(或寫到一半):當成沒在跑
        return {'phase': '', 'running': False}
    if st.get('phase') not in END and not is_ours(st.get('pid') or 0, names):
        # 讀檔和查行程之間它可能剛寫完結果就結束:再讀一次,還不是結束狀態才是半路被殺或當掉
        try:
            with open(path, encoding='utf-8') as f:
                st = json.load(f)
        except (OSError, ValueError):
            pass
        if st.get('phase') not in END:
            st['phase'] = 'died'
    st['running'] = st.get('phase') not in END
    st['paused'] = st['running'] and os.path.exists(path + '.paused')
    st['finishing'] = st['running'] and finishing(path)
    return st


def cards(urls):
    """進度檔寫這一輪點名做哪幾張:只有一張寫 url,好幾張多寫 urls,整批(沒點名)url 是空的。"""
    return {'url': '', 'urls': list(urls)} if len(urls) > 1 else {'url': urls[0] if urls else ''}


def named(st):
    """那一輪點名的卡(cards 寫的);整批跑的不知道是哪幾張,回空的。"""
    return set(st.get('urls') or [st.get('url')]) - {'', None}


def whole_round(st):
    """最近一次整輪的結果:單查一張的那一份帶著它(round),每天那一輪要不要再試只看它(#391)。"""
    if st.get('url'):
        return st.get('round') or {}
    return {k: st[k] for k in ('phase', 't0', 'finished_at') if st.get(k)}


def one_card(st, url):
    """單查一張寫進度時多帶的兩格:哪一張、最近一次整輪的結果(st 是寫之前的那一份)。整輪的不帶。"""
    return {'url': url, 'round': whole_round(st)} if url else {}


def finishing(path):
    """他按了停止、這一輪正在收工:跑的那一支看到這個就別再派新的 agent,把做完的收下就結束。"""
    return os.path.exists(path + '.finish')


def paused_seconds(path):
    """這一輪到現在一共暫停了幾秒(找缺時間上限不算暫停的時間)。"""
    try:
        with open(path + '.pausedsum', encoding='utf-8') as f:
            total = float(f.read().strip() or 0)
    except (OSError, ValueError):
        total = 0.0
    with contextlib.suppress(OSError):   # 沒有暫停記號 = 現在沒停著,不用加
        total += max(0.0, time.time() - os.path.getmtime(path + '.paused'))   # 現在還停著
    return total


def current_paused():
    """這個行程這一輪(最近寫的那一份進度檔)到現在一共暫停了幾秒;還沒寫過進度就是 0。"""
    return paused_seconds(_CURRENT[0]) if _CURRENT else 0.0


def clear_finish(path):
    with contextlib.suppress(OSError):   # 沒有收工記號是正常的(沒按過停止)
        os.remove(path + '.finish')


def tree(pid):
    """這個行程跟它底下所有的子孫(agent 的 codex、codex 開的外掛程式…)。"""
    try:
        out = subprocess.run(['ps', '-A', '-o', 'pid=,ppid='], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):   # ps 跑不了:只收它自己
        return [pid]
    kids = {}
    for line in out.splitlines():
        try:
            a, b = (int(x) for x in line.split())
        except ValueError:
            continue
        kids.setdefault(b, []).append(a)
    got, todo = [], [int(pid)]
    while todo:
        x = todo.pop()
        got.append(x)
        todo += kids.get(x, [])
    return got


def control(path, names, action, hold=None):
    """看板上的「⏸ 暫停」「▶ 繼續」「⏹ 停止」。回 (做了沒, 一句話)。
    暫停是把整串行程凍住(SIGSTOP),agent 停在原地、開著的頁面不動,按繼續從停下的地方接著做;
    停止:會收工的流程(狀態帶 graceful)第一次按只停掉正在跑的 agent,主程式看到收工記號就把已經做完的收下、
    正常結束;收工中再按一次,或流程不會收工,才整串收掉(做到一半的留著,卡上沒記到的下次再按一次)。"""
    import signal
    st = read(path, names)
    if not st.get('running'):
        return False, '現在沒有在跑'
    pids = tree(st.get('pid') or 0)
    mark = path + '.paused'

    def unpause():
        if not os.path.exists(mark):
            return
        total = paused_seconds(path)      # 含這一段還停著的時間,記起來再清掉暫停記號
        try:
            with open(path + '.pausedsum', 'w', encoding='utf-8') as f:
                f.write(str(total))
            os.remove(mark)
        except OSError:
            pass

    def send(sig, order):
        for p in order:
            with contextlib.suppress(OSError):   # 已經結束了
                os.kill(p, sig)
    if action == 'pause':
        # hold:凍住的那一下手上拿著看板的鎖(board_server 給 live_lock)。以前直接凍,剛好凍在它寫看板的半路上,
        # 鎖就一直在它手上:暫停多久,他在看板上的每一次存檔就卡多久。先拿到鎖,它就不可能凍在鎖裡。
        from contextlib import nullcontext
        with (hold or nullcontext()):
            send(signal.SIGSTOP, pids)              # 先凍住上面的,它才不會在中間再開新的子行程
        open(mark, 'w').close()
        return True, '暫停了'
    if action == 'resume':
        # 先記好暫停了多久、清掉暫停記號,再解凍:解凍的那一刻時限(agent_run.wait_done)就要看到這一段,
        # 不然剛醒來那一下會照沒扣暫停的時間算,當場判逾時
        unpause()
        send(signal.SIGCONT, list(reversed(pids)))
        return True, '繼續跑了'
    if action == 'stop' and st.get('graceful') and not finishing(path):
        open(path + '.finish', 'w').close()
        unpause()
        send(signal.SIGCONT, pids)                  # 凍住的先解凍,收工要它動
        send(signal.SIGTERM, pids[1:])              # 只停底下的 agent,主程式留著收工
        return True, '收工中:已經做完的會收下'
    if action == 'stop':
        clear_finish(path)
        unpause()
        send(signal.SIGCONT, pids)                  # 凍住的行程收不到結束訊號,先解凍
        send(signal.SIGTERM, pids)
        write(path, dict({k: v for k, v in st.items() if k not in ('running', 'paused', 'at')},
                         phase='stopped', msg='你按了停止', finished_at=time.time()))
        return True, '停掉了'
    return False, '不知道要做什麼'
