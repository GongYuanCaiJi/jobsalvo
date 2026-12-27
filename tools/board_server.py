#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
board_server —— 本機看板 server。狀態就是同一份 board HTML 檔(單一真相):
手機看、手機存、agent 的產線(cut_tailor、find、fill…)都讀寫這一個檔。

  GET  /            → 服務現行看板(送出前注入設定裡的類別、標籤、可用履歷與附件及各自有哪些語言的檔與預覽、agent 名字)
  POST /api/save    → {cmds: [指令…]}:看板的指令(write_fb),回存好的那幾份、每一道的復原單、新的下一步
  GET  /api/state   → 回傳目前 data-fb(給 agent/loop 讀狀態用)
  GET  /api/rev     → 小包:標記版本、職缺資料版本、背景建包中、兩個「跑」的進度(頁面輪詢用)
  GET 只讀不做事:_foreign 只對 POST/PUT/DELETE 擋別的網站,別的網站一個連結就能讓你送出 GET。
  會做事的(比對原稿並重建、用 agent 的瀏覽器截圖、當場問遠端有沒有新版)一律 POST:
  /api/source-sync、/api/live/shot、/api/update/check。
  POST /api/run/prep      → 跑準備區(cut_tailor)
  POST /api/run/research  → 找新職缺 {mode: deep|wide|dir, text: 指定方向}(find)
                            這些只有使用者按得到;看板副本上跑假的,見 job_fake.py

用法:python3 tools/board_server.py [--port 8899] [--state <board html>] [--host <ip>]
預設綁本機 IPv4 127.0.0.1 和 IPv6 ::1(本機瀏覽器走 http://localhost:<port>),再加 Tailscale IP
(自己的 tailnet 裝置才連得到,手機走這條)。抓不到 Tailscale IP 就只剩 localhost;沒有 IPv6 時略過 ::1。
絕不綁 0.0.0.0:那會連同 Wi-Fi/LAN 的陌生人都能讀到你的履歷和求職資料。
"""
import sys,os,re,json,argparse,threading,subprocess,shutil,time,signal,html,contextlib,copy,datetime,traceback
import errno
import ipaddress
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer as _HTTPServer
import socketserver


class ThreadingHTTPServer(_HTTPServer):
    """內建的 HTTPServer 綁好埠之後會用 IP 反查電腦名稱(socket.getfqdn),那台 Mac 的 DNS/mDNS 怪一點就卡很久,
    看板一直起不來、也沒有錯誤訊息(乾淨的 Mac 上實際卡住過)。看板只開在指定的 IP 上,用不到那個名稱:跳過。"""
    def server_bind(self):
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


class IPv6ThreadingHTTPServer(ThreadingHTTPServer):
    address_family = socket.AF_INET6
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,HERE)
import board_doc as bd
import config as cf
from doctor import tailscale_ip  # noqa: E402
import card
import jobrun
REPO=cf.HOME

LOCK=threading.Lock()
_SAVE_ORDER: dict={}  # 同一分頁的每欄存檔序號；離頁 keepalive 可能比舊自動存先到。
STATE=None  # board html 檔路徑
RUNNING_VERSION=''
_UPDATE_CONDITION=threading.Condition()
_UPDATE_IN_PROGRESS=False
_BUILD_AFTER_UPDATE=False
_RESTART_AFTER_UPDATE=False  # 更新成功就重開,不管改到的是程式、套件清單還是別的檔
AUTO_UPDATE_INTERVAL=3600


def code_version(root=None):
    """Content version for the running service, covering server and browser code."""
    root = os.path.abspath(root or os.path.dirname(HERE))
    digest = _hl.sha256()
    for base in ('tools', 'board'):
        directory = os.path.join(root, base)
        if not os.path.isdir(directory):
            continue
        for current, dirs, files in os.walk(directory):
            dirs[:] = sorted(d for d in dirs if d != '__pycache__')
            for name in sorted(files):
                path = os.path.join(current, name)
                if name.endswith(('.pyc', '.pyo')):
                    continue
                rel = os.path.relpath(path, root).replace(os.sep, '/')
                digest.update(rel.encode('utf-8') + b'\0')
                try:
                    with open(path, 'rb') as source:
                        for chunk in iter(lambda: source.read(65536), b''):
                            digest.update(chunk)
                except OSError:
                    digest.update(b'MISSING')
    return digest.hexdigest()[:16]


def _watch(servers, version, launchd, interval=10):
    """看板什麼時候讓位(停掉伺服器,main 的收尾照常跑):launchd 起的,程式更新了(launchd 用新程式重起);
    不是 launchd 起的(安裝指令在背景起的,沒有終端機可以按 Ctrl-C),這個資料夾裝好開機自動啟動了
    (不管是設定頁按的還是終端機裝的):讓出埠給 launchd 起的那個(它每 30 秒重試一次)。
    確認了、還排著等送出的只在記憶體(QUEUED):有的話先等它送出去。"""
    import install_service
    while True:
        time.sleep(interval)
        with _UPDATE_CONDITION:   # 更新途中不判斷:快轉後才失敗退回的話,中途看到的新版不算
            if _UPDATE_IN_PROGRESS or QUEUED:
                continue
            restart=(launchd and (_RESTART_AFTER_UPDATE or code_version()!=version)) or (
                not launchd and os.path.exists(install_service.plist_path()))
        if restart:
            break
    for server in servers:
        threading.Thread(target=server.shutdown, daemon=True).start()

def _drop_own_pidfile():
    """安裝指令記下的 pid(<資料夾>/.jobsalvo-server.pid)是這一個看板的話,結束時清掉:
    反安裝照它停看板,不能留一個之後會被別的程式拿去用的 pid。"""
    pidfile=os.path.join(cf.HOME,'.jobsalvo-server.pid')
    with contextlib.suppress(OSError):   # 沒有這個檔:不是安裝指令起的
        with open(pidfile,encoding='utf-8') as f: mine=f.read().strip()==str(os.getpid())
        if mine: os.remove(pidfile)

import gzip as _gz, hashlib as _hl
_GZ: dict={}
def _gzip(b):
    k=_hl.md5(b).digest()
    z=_GZ.get(k)
    if z is None:
        z=_gz.compress(b,6)
        if len(_GZ)>16: _GZ.clear()   # 只留最近幾份,檔案一改內容就換
        _GZ[k]=z
    return z

def snap_of(doc,parts):
    """bd.load_doc 讀到的一份看板:原文、parts、fb(標記 dict)、rev / data_sig(標記、職缺資料的版本,/api/rev 給頁面比)。"""
    i3,i4,i5=doc.find(bd.M3),doc.find(bd.M4),doc.find(bd.M5)
    return {'doc':doc,'parts':parts,'fb':json.loads(parts['fb'] or '{}'),
            'rev':_hl.md5(doc[i4:i5].encode('utf-8')).hexdigest()[:12],
            'data_sig':_hl.md5(doc[i3:i4].encode('utf-8')).hexdigest()[:12]}

# 看板檔十幾 MB,每個請求、每次存檔以前都整份重讀重拆(存一次檔拆四遍)。改成整個程序只留一份,
# 檔案換過(誰寫的都一樣:這支、reconcile、agent 呼叫的小工具)才重拆。寫檔一律原子換名(bd.write_doc),換過 inode 就不同;
# 被繞過正常寫入改過的,狀態變更時間(ctime,改不回去)一定會變,重讀時照樣對指紋丟 bd.Tampered。
_SNAP_LOCK=threading.Lock()
_SNAP={'key':None,'snap':None}
def snapshot():
    """現行看板拆好的那一份(snap_of)。共用的:拿到的 parts、fb 只能讀,要改走 bd.rewrite / bd.set_fb。"""
    st=os.stat(STATE); key=(STATE,st.st_ino,st.st_mtime_ns,st.st_ctime_ns,st.st_size)
    with _SNAP_LOCK:
        if _SNAP['key']!=key:
            _SNAP['snap']=snap_of(*bd.load_doc(STATE)); _SNAP['key']=key
        return _SNAP['snap']

def page_cfg():
    """頁面要知道、但屬於設定不屬於資料的東西。每次送出時從設定現讀,不存進看板檔。"""
    import agent_report, autopilot, card, resume_langs
    C = cf.C
    # 每張卡寄哪幾份、有沒有預覽、客製版還用不用,後台算好放在 ship_files(ship_files_of),頁面不自己判斷;
    # 這裡只給名字(統計表、設定頁摘要用)
    resume_rows = [{'id': item['id'], 'name': item.get('name') or item['id'], 'when': item.get('when', '')}
                   for item in C['resume'].get('resumes', []) if item.get('enabled', True)]
    preview_of = None
    if not is_real():
        with contextlib.suppress(ValueError):   # 預覽看板:正式那邊交來的「這是哪個 PR」(pr_preview.py)
            preview_of = json.loads(os.environ.get('JOBSALVO_PREVIEW') or 'null')
    return {'agent': cf.AGENT, 'langs': cf.LANGS,
            'pr_previews': is_real(),   # 正式看板在背景問一次能不能預覽(能推送開發 repo 才有),不拖慢開頁
            'preview_of': preview_of,
            'resumes': resume_rows,
            'lang_behind': resume_langs.all_behind(),
            'categories': C['board']['categories'], 'tags': C['board']['tags'],
            'company_alias': {str(k).lower(): v for k, v in (C['board'].get('company_alias') or {}).items()},
            'title_words': card.title_words(C['board'].get('title_words')),
            'risk_days': C['board'].get('risk_days', 180),
            'risk_days_configured': 'risk_days' in ((cf.user_settings().get('board') or {})),
            'read_lang': C['resume'].get('read_lang') or 'zh',
            'flow': autopilot.flow(),
            'find_minutes': (C.get('search') or {}).get('find_minutes') or 0,
            'find_terms': (C.get('search') or {}).get('terms') or {},
            # 查應徵進度沒跑成當天自動再試幾次、隔多久(autopilot 照這組跑,看板照這組寫);回報來源怎麼叫、去哪一頁
            'reply_retry': {'max': autopilot.REPLY_RETRY_MAX, 'gap': autopilot.REPLY_RETRY_GAP},
            'inbox_from': agent_report.FROM}

def ship_files_of(jobs, fb, only=None):
    """每張卡的要寄的檔案(ship.card_files):頁面載入、輪詢、按了按鈕問的都是這一份,看板不自己挑。
    一張卡算不出來(舊資料格式壞了)只影響那一張,整頁照常。"""
    import ship
    out = {}
    for j in jobs or []:
        if not isinstance(j, dict) or not j.get('id') or (only is not None and j['id'] != only):
            continue
        try:
            out[j['id']] = ship.card_files(j, fb)
        except Exception as e:  # noqa: BLE001 — 算不出來的原因照實放進這張卡的 problem,看板卡上顯示
            out[j['id']] = {'resume_id': '', 'lang': '', 'problem': f'這張卡的要寄的檔案算不出來:{str(e)[:120]}',
                            'files': [], 'choices': [], 'langs': list(cf.LANGS), 'pending': '', 'stale_ids': []}
    return out


def next_steps(snap, only=None):
    """每張卡的下一步(next_step.of),加上常用答案的(__ans__,next_step.answers):頁面載入、輪詢、存檔回來的都是這一份,
    看板照它畫。snap:snapshot 拆好的看板。only:只要這幾張(存檔回來只算動到的那幾張;停著的頁上限照樣數整份看板)。
    設定跟自動流程同一份(autopilot.flow)。"""
    import autopilot, next_step
    fb=snap['fb']; data=snap['parts']['data']
    out=next_step.of(fb,data.get('jobs') or [],data.get('status'),flow=autopilot.flow(),real=is_real(),
                     build=build_state(),only=only)
    for u,entry in list(QUEUED.items()):    # 確認了、排在後台等著送的:看板寫「幾秒後開始送出」,不給「▶ 送出」
        due=entry[0]
        if isinstance(out.get(u),dict) and due>time.time():
            out[u].setdefault('view',{})['due']=round(due-time.time(),1)
    out['__ans__']=next_step.answers(fb)     # 常用答案的:哪幾條按刪除是清掉(還沒送出的表單在用)、等不等你
    import agent_report
    out['__inbox__']={'todo':[it.get('id') for it in agent_report.todo(fb)]}   # 回報裡要你處理的(缺證據的不算)
    return out


# 履歷預覽(建置步驟寫的 j.resume.variants[<語言>-<履歷>].html / pages)只有點「📄」才看得到,
# 卻佔了職缺資料的一大半(真實資料 101 張卡、1.6 MB)。送頁面時抽掉,留一個記號,點開才抓 /api/resume。
LAZY_VARIANT_KEYS=('html','pages')


def lean_jobs(jobs):
    """送給頁面的職缺:履歷預覽的大欄位換成記號(html_lazy / pages_n)。不改原本的 list。"""
    def lean_preview(value):
        value=dict(value)
        if value.get('html'): value['html_lazy']=1
        pages=value.get('pages')
        if isinstance(pages,list) and pages: value['pages_n']=len(pages)
        for k in LAZY_VARIANT_KEYS: value.pop(k,None)
        return value

    out=[]
    for j in jobs or []:
        rz=j.get('resume') if isinstance(j,dict) else None
        if not isinstance(rz,dict):
            out.append(j); continue
        vs=rz.get('variants')
        top=any(k in rz for k in LAZY_VARIANT_KEYS)
        nested=isinstance(vs,dict) and any(isinstance(v,dict) and any(k in v for k in LAZY_VARIANT_KEYS)
                                               for v in vs.values())
        if not top and not nested:
            out.append(j); continue
        lean=lean_preview(rz) if top else dict(rz)
        if isinstance(vs,dict):
            lean['variants']={key:lean_preview(v) if isinstance(v,dict) else v for key,v in vs.items()}
        j=dict(j); j['resume']=lean; out.append(j)
    return out


def page_jobs(jobs):
    """送給頁面的職缺:履歷預覽抽掉(lean_jobs),帶上後台算的卡名、公司名、來源平台(card.label_jobs),看板不自己算。"""
    board=cf.C.get('board') or {}
    return card.label_jobs(lean_jobs(jobs),board.get('company_alias'),board.get('title_words'))


def serve_doc(snap, build_n=0):
    """送出去的那份(snap:snap_of / snapshot 拆好的看板):注入設定(cfg),並把履歷預覽抽掉,
    點開那份履歷時才另外抓。檔案本身不動,只有這條 HTTP 回應不同。
    直接開檔(file://)的人拿到的是完整的檔,照舊看得到。
    build_n:讀檔之前記下的建包次數,跟這份內容一起組成頁面手上的版本(sig)。"""
    try:
        d=snap['parts']
        data=dict(d['data']); data['cfg']=page_cfg(); data['server_version']=RUNNING_VERSION or code_version()
        # 這一份是哪一版(跟 /api/rev 同一種算法):頁面載入後第一次輪詢對得上,就不再把剛送來的大包抓一次(#606)
        data['sig']={'rev':snap['rev']+registry_mark(),'gen':'%s.%d'%(snap['data_sig'],build_n)}
        import zhconv
        if zhconv.simplified(data['cfg'].get('read_lang')):
            data['cfg']['zh_tables']=zhconv.page_tables()   # 簡體:字典跟著頁面走,頁面自己把畫面上的字轉掉
        data.pop('masters',None)   # 沒有退回點、還沒轉掉的舊預覽圖不送
        data['ship_files']=ship_files_of(data.get('jobs'),snap['fb'])
        data['next']=next_steps(snap)   # 每張卡的下一步:看板照它畫按鈕能不能按、為什麼不能
        data['jobs']=page_jobs(data.get('jobs'))
        # 頁面程式用程式碼裡現在的那份。看板檔裡存的外殼要等下一次重建材料才會換新:
        # 以前按「更新」、伺服器也重啟了,畫面卻一直是上次重建時的舊版(連「⬆ 更新」鈕都沒有)。
        shell=current_shell()
        if shell:
            css,js,hdr=shell
            return bd.assemble(css,bd.stat_first(hdr,d['data']),d['tail'],data,d['fb'],js)
        return bd.assemble(d['sty'],d['thdr'],d['tail'],data,d['fb'],d['app'])
    except Exception as e:  # noqa: BLE001 — 組不出來照樣送原檔(直接開檔也是這份),並把原因寫進看板的回報
        import agent_report
        agent_report.report('看板',f'看板頁面沒辦法照現在的程式組好,先給你存檔裡的那一份(按鈕可能少了或是舊的):'
                                  f'{type(e).__name__}: {str(e)[:120]}',need='重新整理看板;一直出現就重開看板伺服器',live=STATE)
        return snap['doc']

_SHELL={'key':None,'parts':None}
def current_shell():
    """程式碼裡現在的看板外殼(board.css/js、header.html),檔案沒變就用記著的那份;不像外殼就回 None(照舊用看板檔裡的)。"""
    import apply_shell as ash
    try:
        key=tuple(os.stat(p).st_mtime_ns for p in (ash.CSS,ash.JS,ash.HDR))
    except OSError:
        return None
    if _SHELL['key']!=key:
        _SHELL.update(key=key,parts=ash.current())
    return _SHELL['parts']

# rev(標記)與 gen(職缺資料)從檔案內容算,不是這支自己數。
# 會寫這個檔的不只這支:cut_tailor 收尾把卡推到「待你決定」、reconcile 裝新的職缺資料、
# find 進新缺,全部直接寫檔。只數 /api/save 的話,開著的頁面會一直停在舊的,
# 在舊的上面一改還會被版本檢查擋下來。所以誰寫的都一樣:內容變了,數字就變。
def content_sig():
    """(標記版本, 職缺資料版本):檔案沒換過就是上次那份(snapshot),輪詢本身不讀檔。
    標記版本也帶上平台履歷登記表的版本:每張卡的下一步(同步前後的證據)也照登記表算,它單獨變了頁面也要重拿下一步。"""
    s=snapshot()
    return s['rev']+registry_mark(),s['data_sig']

def registry_mark():
    import profile_sync
    st=profile_sync.stamp()
    return '.'+_hl.md5(repr(st).encode('utf-8')).hexdigest()[:8] if st else ''

def cur_gen():
    """職缺資料的版本。背景 reconcile 跑完也要換(可投遞包生好了,頁面該重拿),
    就算板子上的資料剛好沒變,所以後面接著建包次數。"""
    with _BUILD_LOCK: n=_build_state['gen']
    return '%s.%d'%(content_sig()[1],n)


def _record_sent_version(fb, url, jobs):
    """看板送來的事件把卡帶到已送出(我已在外部送出、其實送出了):記下實際寄出的是哪一份
    (ship.record_sent;看板不自己寫,記過的不改)。"""
    import ship
    job=next((j for j in jobs if isinstance(j,dict) and j.get('id')==url),None)
    try:
        ship.record_sent(fb,url,job)
    except Exception as e:  # noqa: BLE001 — 記不下來照實寫進看板的回報(卡照樣算已送出),不擋他按的那一下
        bd.apply_report(fb,'看板',f'記不下寄出的是哪一份:{str(e)[:120]}',
                        need='這張照樣算已送出;要留紀錄就到要寄的檔案那個資料夾看寄出的那一份',job=url,info=True)

def _manual_sent_problem(job, fb):
    """他按「我已在外部送出」(任何階段都能按):要記寄出的是哪一份履歷、哪個語言,他一定知道,所以還沒挑就擋下來請他挑。"""
    import ship
    if job and not ship.resolve(job,fb)[0]:
        return '先在卡上挑一份履歷和語言,再按「我已在外部送出」(要記寄出的是哪一份)'
    return None

def write_fb(cmds, out=None, client_id=None, save_seq=None):
    """看板送來的一串指令(#407 R8):照 apply_cmds 套在磁碟上「現在」那一份。單寫者鎖。回不收的那幾道。
    out:收這一包動到的那幾份存好的樣子(cards)和每一道的復原單(undo,跟 cmds 對齊;不收的是 None)。"""
    cmds=[c if isinstance(c,dict) else {} for c in cmds or []]
    got={}
    with LOCK:
        order=_SAVE_ORDER.get(client_id,{}) if client_id else {}
        if client_id:
            # 同分頁同欄只接受較新的 set；舊包中的其他欄與事件仍照常處理。
            cmds=[dict(c,set={f:v for f,v in c['set'].items()
                              if order.get((str(c.get('u') or ''),f),0)<save_seq})
                  if isinstance(c.get('set'),dict) else c for c in cmds]
        bd.rewrite(lambda d: got.update(zip(('rejected','undo','cards'),apply_cmds(d,cmds))),STATE,by='看板')
        got['save_order']=str(time.monotonic_ns())
        if client_id:
            rejected={x['i'] for x in got['rejected']}
            for i,c in enumerate(cmds):
                if i not in rejected and isinstance(c.get('set'),dict):
                    for f in c['set']: order[(str(c.get('u') or ''),f)]=save_seq
            _SAVE_ORDER[client_id]=order
    for c,slip in zip(cmds,got['undo']):
        if slip is not None and c.get('ev')=='confirm':
            approved=(got['cards'].get(c['u']) or {}).get('approve') or {}
            queue_send(c['u'],approved.get('at'),approved.get('id'))
    note_saved()
    # 有卡片排著要收的工作區才去收(收的那一支自己會整份重讀看板);任務自己開的(帶 pid)等那一輪跑完收(start_run)。
    # 副本不收:副本上排的是真的那一塊工作區
    if is_real() and any(not x.get('pid') for x in snapshot()['fb'].get('__browser_cleanup__') or []):
        import chrome_door
        chrome_door.close_if_idle(STATE)
    if out is not None:
        out.update(cards=got['cards'],undo=got['undo'],save_order=got['save_order'])
    return got['rejected']


def apply_cmds(d, cmds):
    """一串指令套在一份看板(d:{fb, data})上,只算不寫檔。指令只有三種:
    {u, ev?, data?, set?}(事件照狀態表和這張卡的下一步收或擋;set 只改送來的那幾欄,delivery_state.put)、
    {u, back, expect}(復原單送回來,delivery_state.restore)、{refill|redo: 答案鍵}(答案改了、清掉:
    哪幾張表單要重打、哪幾張確認作廢,照整份看板算,form_record)。兩個分頁各改各的欄不會互相蓋掉。
    不收的那一道整道不做(它動到的都放回)。回 (不收的 [{i, u, ev, msg}], 每一道的復原單, 動到的那幾份現在的樣子)。"""
    import delivery_state as ds, next_step, form_record
    cur=d['fb']
    jobs={j.get('id'):j for j in d['data'].get('jobs') or [] if isinstance(j,dict)}
    rejected,undo,touched=[],[None]*len(cmds),set()
    for i,c in enumerate(cmds):
        u=str(c.get('u') or ''); ev=str(c.get('ev') or '')
        before=copy.deepcopy(cur)   # ponytail: 每道指令拷一份整個看板;看板一包只有幾道,大了再改成只拷動到的那幾份
        try:
            if 'refill' in c or 'redo' in c:
                k=str(c.get('refill') if 'refill' in c else c.get('redo'))
                (form_record.changed if 'refill' in c else form_record.redo)(cur,k)
            elif not u or (ev and u.startswith('__')):
                raise ValueError('沒有指定是哪一張')
            elif 'back' in c:
                left=ds.restore(cur,c)
                if left and len(left)==len(c.get('back') or {}):
                    raise ValueError('這張已經被別處改過了,不能復原')
                # 狀態那幾欄沒有整份放回按之前:其他欄照一般改法放回,忙的卡一樣不准換檔、離開流程
                if not (set(c.get('back') or {})&set(ds.STATE_FIELDS)) or set(left)&set(ds.STATE_FIELDS):
                    why=next_step.refuse_save(before.get(u),cur.get(u)) if not u.startswith('__') else None
                    if why: raise ValueError(why)
            else:
                if ev:
                    _event(cur,u,ev,c.get('data') if isinstance(c.get('data'),dict) else {},jobs,
                           d['data'].get('status'))
                sets=c.get('set') if isinstance(c.get('set'),dict) else {}
                if sets and not u.startswith('__'):
                    sets=ds.settable(cur.get(u),sets)
                    new=copy.deepcopy(cur); ds.put(new,u,sets)
                    # 沒帶事件、直接改:忙的卡也不准跟著改換檔或離開流程(#341,繞過畫面一樣擋)
                    why=next_step.refuse_save(cur.get(u),new.get(u))
                    if why: raise ValueError(why)
                if sets and (u.startswith('__') or u in cur or u in jobs):
                    ds.put(cur,u,sets)
            if u and not u.startswith('__'):
                _after_card(cur,before,u,jobs.get(u),ev,restoring='back' in c)
        except _Refused as x:
            rejected.append({'i':i,'u':u,'ev':ev,'msg':str(x)[:200]})   # 擋下來但卡上記了原因(確認前頁面變了)
            touched.add(u)
            continue
        except (ValueError,TypeError,KeyError) as x:
            cur.clear(); cur.update(before)
            rejected.append({'i':i,'u':u,'ev':ev or ('undo' if 'back' in c else 'set'),'msg':str(x)[:200]})
            touched.add(u)      # 看板照它現在的樣子畫回來
            continue
        undo[i]=ds.slips(before,cur)
        touched|={x['u'] for x in undo[i]}|({u} if u else set())
    return rejected,undo,{k:copy.deepcopy(cur.get(k)) for k in touched if k}


class _Refused(ValueError):
    """不收,但卡上已經記了原因(確認前頁面變了):卡不放回。"""


def _event(cur, u, ev, data, jobs, status):
    """看板送來的一個事件:收不收照這張卡的下一步(#341,擋的原因就是卡上灰掉的按鈕寫的那一句),收了照狀態表改。"""
    import delivery_state as ds, next_step
    why=next_step.refuse(cur,u,ev,status) or (_manual_sent_problem(jobs.get(u),cur) if ev=='sent_manual' else None)
    if why:
        raise ValueError(why)
    if ev=='confirm':
        # 確認時記下的答案由後台當下算(#340 user story 9),時間也是後台的:頁面送來的快照、手機的時鐘都不算數
        import form_record
        if 'seen' in data and data['seen']!=((cur.get(u) or {}).get('apply') or {}).get('at'):   # 還開著的舊版分頁沒帶,照舊收
            raise ValueError('這張在你打開之後重新填過,先看過現在的頁面再確認送出')
        data={'approve':form_record.approval(cur,u,_now())}
    if ev=='not_sent':
        data=dict(data,issues=[ds.GONE])   # 頁已經不在的話卡上寫這一句(看板不抄)
    if ev=='actually_sent' and 'evidence' not in data:
        # 他查到其實送出了:證據就是 agent 當時那一份(狀態表這一格先清掉它,所以先抄)
        data=dict(data,evidence=dict(((cur.get(u) or {}).get('apply') or {}).get('submit_fail') or {},you_sent=data.get('at')))
    ds.fire(cur,u,ev,**data)
    # 這張之前還開著、跟送出有關的回報已經有答案了,一起收掉(#316)
    import agent_report
    if ev=='not_sent':
        import progress
        progress.unsure_settled(cur,u,'你確認沒送出')
    elif ev in ('actually_sent','sent_manual'):
        agent_report.apply_resolve(cur,u,'你確認其實送出了' if ev=='actually_sent' else '你標了已在外部送出')


def _after_card(cur, before, u, job, ev, *, restoring=False):
    """一道指令動到一張卡之後,後台自己補的事:到已送出記寄出的是哪一份;沒帶事件卻換了履歷、語言、
    自己的檔,要寄的檔案真的變了就送「換檔」(填好的頁上傳的是舊檔,#341)。"""
    import delivery_state as ds
    old,m=before.get(u) if isinstance(before.get(u),dict) else {},cur.get(u)
    if not isinstance(m,dict):
        old_apply=old.get('apply')
        ds.queue_workspace(cur,old_apply.get('workspace') if isinstance(old_apply,dict) else None,'card_removed')
        return
    if not restoring and ds.state(m)=='sent' and (ds.state(old)!='sent' or ev=='resent'):
        _record_sent_version(cur,u,[job] if job else [])   # 補寄(resent)先把舊的收進歷史,這裡重記這一包
    stated=not ds.same({k:old.get(k) for k in ds.STATE_FIELDS},{k:m.get(k) for k in ds.STATE_FIELDS})
    if job and not ev and not stated and any(old.get(f)!=m.get(f) for f in ds.SWAP_FIELDS):
        if _doc_sig(job,before)!=_doc_sig(job,cur):
            ds.try_fire(cur,u,'files_changed',why=_swap_why(old,m))


def _now():
    return datetime.datetime.now().isoformat(timespec='seconds')


# 確認送出之後 8 秒才叫 agent 送(Gmail 的「復原傳送」):排在後台,分頁關掉照樣送;
# 時間到時這張已經不是同一次確認(按了復原、取消確認、退回、換檔、移除)就不送
SEND_AFTER=8
QUEUED: dict={}   # 卡 → (幾點送(time.time()),確認編號)
SERVING=[False]   # 只有真的在服務的伺服器(main)排送出;單元測試直接呼叫 write_fb 不留計時器


def queue_send(u, at, approval_id, after=SEND_AFTER):
    if not SERVING[0]:
        return
    QUEUED[u]=(time.time()+after,approval_id)
    t=threading.Timer(after,_timer_up,(u,at,approval_id))
    t.daemon=True
    t.start()


def _timer_up(u, at, approval_id):
    """計時器到點。開始送出之後才從 QUEUED 拿掉:先拿掉的話,看板會趁這個空檔重開,這次送出就不見了。"""
    queued=QUEUED.get(u)
    try:
        _send_confirmed(u,at,approval_id)
    except Exception as e:  # noqa: BLE001 — 背景計時器的最外層:沒送成一定要讓他知道
        traceback.print_exc()
        import agent_report
        agent_report.tell(agent_report.FROM_APPLY,f'確認送出了,開始送出時程式出錯:{type(e).__name__}: {str(e)[:120]}',
                          need='卡上還是「你已確認」的話,按「▶ 送出」再送一次',job=u,live=STATE)
    finally:
        if queued is not None and queued[1]==approval_id and QUEUED.get(u) is queued:   # 重排的、新的一次確認不動
            QUEUED.pop(u,None)


def tell_unsent():
    """看板起來時:上次關掉前確認了、還沒開始送就中斷的(強制關掉、當機、重開機),每一次確認寫一則回報叫他自己按「▶ 送出」。
    程式不補送:中斷了多久、他還想不想送都不知道。確認之後已經講過送不出去的(收掉的也算)不再講。"""
    import agent_report, delivery_state as ds
    try:
        fb,run=snapshot()['fb'],run_status('apply')
        sending=run.get('running') and run.get('stage')=='submit'   # 送出那一輪是另一個行程,看板重開它照跑
        src=(agent_report.FROM_APPLY,agent_report.FROM[agent_report.FROM_APPLY][0])   # 有的回報存的是畫面上的叫法
        for u,m in fb.items():
            if not isinstance(m,dict) or ds.state(m)!='confirmed' or sending and u in (jobrun.named(run) or [u]):
                continue
            since=str((m.get('approve') or {}).get('at') or '')
            if any(x.get('job')==u and x.get('from') in src and str(x.get('at') or '')>=since for x in fb.get(bd.KEY) or []):
                continue
            agent_report.report(agent_report.FROM_APPLY,'你確認送出了,還沒開始送看板就重開,這張沒有送出去',
                                need='還要送的話,在卡上按「▶ 送出」',job=u,live=STATE)
    except Exception as e:  # noqa: BLE001 — 看板檔讀不了也要起得來(頁面會講原因)
        print(f'⚠ 沒辦法查有沒有確認了沒送出的卡:{type(e).__name__}: {str(e)[:120]}')


def _send_confirmed(u, at, approval_id):
    """時間到:還是同一次確認才送。另一輪代投、查應徵進度正在用 agent 的瀏覽器,就等它跑完再送(全自動,不叫他再按);
    其他原因送不出去(沒有 ego、確認後答案又改了…),照實寫進看板的回報,卡停在你已確認、給「▶ 送出」。"""
    import delivery_state as ds
    m=snapshot()['fb'].get(u) or {}
    if (ds.state(m)!='confirmed' or (m.get('approve') or {}).get('at')!=at
            or (m.get('approve') or {}).get('id')!=approval_id):
        return
    code,st=start_run('apply',{'stage':'submit','url':u},approval_id=approval_id)
    if code==409 and (st.get('running') or st.get('other') or st.get('updating')):
        queue_send(u,at,approval_id,SEND_RETRY)
    elif code!=200:
        import agent_report
        agent_report.report(agent_report.FROM_APPLY,f'確認送出了,8 秒後卻沒送出去:{str(st.get("msg") or code)[:160]}',
                            need='處理好之後在卡上按「▶ 送出」',job=u,live=STATE)


SEND_RETRY=15   # 另一輪正在用 agent 的瀏覽器:每 15 秒再看一次


def _swap_why(old, new):
    """換檔的原因(卡上「上傳的是舊檔」那一句):換了哪一份履歷、哪個語言、自己的檔。"""
    if new.get('custom_file')!=old.get('custom_file'):
        return '換成你自己的檔' if new.get('custom_file') else '改回原始檔'
    if new.get('resume_id')!=old.get('resume_id') and new.get('resume_id'):
        return f'履歷換成「{cf.resume_name(new["resume_id"]) or new["resume_id"]}」'
    if new.get('lang')!=old.get('lang') and new.get('lang'):
        import form_record
        return f'語言換成「{form_record.lang_words(new["lang"])[0]}」'
    return '要寄的檔案換過了'


def _doc_sig(job, fb):
    """這張卡現在要寄的是哪幾份(哪一份、實際寄的檔):換檔前後比一次。算不出來也是一種樣子,照樣比得出有沒有變。"""
    import ship
    try:
        return [(x.get('id'),x.get('effective_path')) for x in ship.documents(job,fb)]
    except Exception as e:  # noqa: BLE001 — 舊資料格式壞了:記成錯誤樣子,前後照樣比
        return 'err:'+type(e).__name__


_EXPORTED: dict={}
def note_saved():
    """Refresh the one-way bank export and queue a local data-folder commit."""
    try:
        import interview_bank as ib
        import folder_history
        snap = snapshot()
        if _EXPORTED.get('data') != (STATE, snap['data_sig']):   # 題庫在職缺資料裡:資料沒變(只存了標記)就不用重匯出
            ib.export_file(snap['parts']['data'].get('bank') or {}, cf.HOME)
            _EXPORTED['data'] = (STATE, snap['data_sig'])
        folder_history.note_saved(cf.HOME)
    except Exception as exc:  # noqa: BLE001 — 存檔已經寫進去了;版本紀錄沒排上照實寫進看板的回報
        import agent_report
        msg=f'資料夾版本紀錄沒排上,這次的修改沒有存成一版:{str(exc)[:120]}'
        print('⚠ '+msg)
        agent_report.report('看板',msg,need='看板上的資料已經存好,只是沒存成一版;下次存檔會再試',live=STATE,info=True)


_SHEETS={'running':False,'again':False}
_SHEETS_LOCK=threading.Lock()
def prerender_sheets():
    """題庫一存,就在背景把每一場面試的備忘先排好(iv_sheet.render 內容沒變就不重排):按「預覽、匯出面試備忘」直接拿排好的那份。
    同時只跑一輪,跑的時候又存了就跑完再補一輪。只在現行看板做(副本、測試沒有要給人看的備忘,也不該叫瀏覽器)。"""
    if not is_real(): return
    with _SHEETS_LOCK:
        if _SHEETS['running']:
            _SHEETS['again']=True; return
        _SHEETS['running']=True
    def run():
        import iv_sheet
        while True:
            with _SHEETS_LOCK: _SHEETS['again']=False
            try:
                snap=snapshot(); data=snap['parts']['data']
                for u in iv_sheet.interviews(data,snap['fb']):
                    try: iv_sheet.render(data,u,cf.HOME)
                    except Exception as e:  # noqa: BLE001 — 預排失敗不擋別場:按預覽時會再排一次,失敗原因在那裡照實回報
                        print(f'預排面試備忘失敗({u}):{e}',file=sys.stderr)
            except Exception as e:  # noqa: BLE001 — 看板讀不到就這輪不預排:按預覽時會再排一次,失敗原因在那裡照實回報
                print(f'預排面試備忘失敗:{e}',file=sys.stderr)
            with _SHEETS_LOCK:
                if not _SHEETS['again']:
                    _SHEETS['running']=False; return
    threading.Thread(target=run,daemon=True).start()

_PACKS: dict={}   # 編號 → 合好的 PDF:POST /api/iv/pack 排的,GET /api/iv/pack/<編號> 只送這些
_PACKS_LOCK=threading.Lock()
PACKS_KEPT=8   # ponytail: 只留最近排的 8 份(每份幾 MB),同時開著更多份預覽,最舊那份的連結才會 404

_BUILD_LOCK=threading.Lock()
# gen:每跑完一次 reconcile +1,給頁面判斷「卡片資料該重拿了」;done:最近那一輪有沒有跑完;
# tried、built:最近一輪、最近跑完的那一輪幾點開始的(自動流程照這個判斷卡進待你決定之後驗收跑過了沒)
_build_state={'running':False,'again':False,'gen':0,'done':True,'tried':0.0,'built':0.0}

def build_state():
    with _BUILD_LOCK: return {k:_build_state[k] for k in ('running','tried','built')}

def trigger_build():
    """有卡片被標成 ready/ship 就在背景跑一次 reconcile,把那張的可投遞包生出來。
    single-flight:同時只有一個 reconcile;跑的期間又有人標,就記著、跑完再補一次。
    這樣卡片一進『待你決定』之後的階段,可投遞夾自己生,不用等誰手動建。
    reconcile 冪等且看雜湊:附件/看板沒變的階段全跳過,實際只會跑到可投遞包那一步。

    只有真正的看板才建:reconcile 動的是他的 board-live.html 和可投遞包,不是沙箱那一份副本。
    以前在沙箱(shot.py、board_check、board_sandbox 起的副本)上存一次「可投遞」相關的改動,
    背景就真的跑一輪 reconcile,CPU 被吃滿,頁面一直輪詢等一個跟這份副本無關的建置。"""
    if os.path.abspath(STATE)!=os.path.abspath(bd.LIVE): return
    global _BUILD_AFTER_UPDATE
    with _UPDATE_CONDITION:
        if _UPDATE_IN_PROGRESS:
            _BUILD_AFTER_UPDATE=True
            return
        with _BUILD_LOCK:
            if _build_state['running']:
                _build_state['again']=True; return
            _build_state['running']=True
    def _run():
        try:
            import reconcile
            while True:
                started=time.time()
                with _BUILD_LOCK: _build_state['tried']=started
                result=subprocess.run([sys.executable,os.path.join(HERE,'reconcile.py')],cwd=REPO,
                                      stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                # 只有幾張卡的要寄的檔案沒建成也算跑完:驗收結果已寫進看板,那幾張各自被擋。
                # 以前一張卡建不成,輪數就不前進,所有卡的自動推進都停住
                done=result.returncode in (0,reconcile.PACKAGE_PROBLEMS)
                with _BUILD_LOCK:
                    _build_state['done']=done
                    if done:
                        _build_state['gen']+=1
                        _build_state['built']=started
                    if not _build_state['again']:
                        _build_state['running']=False
                        if done and PILOT: PILOT.kick()  # 驗收跑完才可能推進
                        return
                    _build_state['again']=False
        except Exception as e:  # noqa: BLE001 — 背景執行緒最外層:建置沒跑起來照實寫進看板的回報,不然頁面只看到建置停了
            import agent_report
            try:
                agent_report.report('看板',f'背景準備要寄的檔案沒跑起來:{type(e).__name__}: {str(e)[:120]}',
                                    need='標了可投遞的卡這次沒有生出要寄的檔案;再存一次或重開看板會再做',live=STATE,info=True)
            finally:
                with _BUILD_LOCK: _build_state['running']=False
    threading.Thread(target=_run,daemon=True).start()


def trigger_source_sync():
    """Opening the live board, or coming back to its tab, is a synchronization point, not a background watch.
    他改完母稿切回看板那一下就在背景開始建;以前要等他按「讓 agent 填表」才在按鈕裡同步建,一卡五分鐘。"""
    if not STATE or not bd.LIVE:
        return
    if os.path.abspath(STATE or '') != os.path.abspath(bd.LIVE or ''):
        return
    try:
        import reconcile, source_sync
        if source_sync.stale(reconcile.MANIFEST, board=STATE):
            trigger_build()
    except Exception:  # noqa: BLE001 — 打開看板順手的預先建置;按下要跑的那一刻會再檢查一次來源,出錯在那裡照實回報
        return


# 來源檔一直同步失敗(排版要的 Chrome 不見了、原稿壞了)時,自動流程每分鐘都會走到來源檢查。
# 同一批來源檔剛失敗過,就直接回上次的原因,不再同步重跑一整輪 reconcile(排版、連結全部再來一次)。
# 他改了來源檔(大小或修改時間變了)馬上再試;沒改的話隔 SOURCE_RETRY 秒再試一次(可能是環境修好了)。
# 失敗的原因 reconcile 已經寫進 📣 回報(同一句只記一則),這裡不再另外報。
SOURCE_RETRY=600
_source_fail: dict={}

def _source_key():
    import source_sync
    out=[]
    for e in source_sync.files(STATE):
        for p in (e.get('path'),e.get('style_path')):
            if not p: continue
            try: st=os.stat(p); out.append((p,st.st_mtime_ns,st.st_size))
            except OSError: out.append((p,None,None))
    return repr(sorted(out,key=repr))

def _source_preflight():
    """Synchronize changed configured files before an agent uses them."""
    if not STATE or not bd.LIVE:
        return ''
    if os.path.abspath(STATE or '') != os.path.abspath(bd.LIVE or ''):
        return ''
    import reconcile, source_sync
    def built():   # 建置只有一個入口(trigger_build):在跑就等它跑完,回最近那一輪有沒有跑完
        while True:
            with _BUILD_LOCK:
                if not _build_state['running']: return _build_state['done']
            time.sleep(1)
    built()
    if not source_sync.stale(reconcile.MANIFEST, board=STATE):
        _source_fail.clear()
        return ''
    key=_source_key()
    last=dict(_source_fail)   # 另一條執行緒可能同時清掉它
    if last.get('key')==key and time.time()-last.get('t',0)<SOURCE_RETRY:
        return last['msg']
    trigger_build()
    if not built():                  # 只有幾張卡的要寄的檔案沒建成也算跑完(trigger_build 那裡判):那幾張各自擋、各自回報
        msg='來源檔更新失敗，請先查看「整理要寄的檔案」回報。'
        _source_fail.update(key=key,t=time.time(),
            msg=msg+f'({time.strftime("%H:%M",time.localtime(time.time()))} 試過;改了來源檔會馬上再試,沒改的話 {SOURCE_RETRY//60} 分鐘後再試)')
        return msg
    _source_fail.clear()
    return ''

# ---- 看板上的「跑」:跑準備區、找新職缺 ----
# 看板本身就是這台電腦上的伺服器,按鈕直接叫 cut_tailor / find / fill / progress,跟背景建可投遞夾
# (trigger_build)同一個道理。發動的還是他:按鈕只有他按得到(agent 被擋)。
# 進度格式兩支共用(jobrun),伺服器只負責啟動、單飛、把進度交給頁面。
RUNS={
 'prep':    {'script':'cut_tailor.py','env':'CUT_TAILOR_TMP','status':'cut_tailor_status.json','dir':'.prep'},
 'customize':{'script':'customize.py','env':'CUSTOMIZE_TMP','status':'customize_status.json','dir':'.customize'},
 'research':{'script':'find.py',      'env':'CONVERGE_TMP',  'status':'converge_status.json',  'dir':'.research'},
 # 代投:填表單(fill)、修改(fix)、送出(submit)共用一個 kind,單飛一起算:三段都是 agent 在他的 Chrome 裡操作,
 # 一次一隻,不會兩隻同時動他的瀏覽器。
 'apply':   {'script':'fill.py',       'env':'APPLY_TMP',     'status':'apply_status.json',     'dir':'.apply'},
 # 查回音(已投遞那一頁的「📬 查回音」):agent 在自己的 Chrome 查回音與各平台應徵紀錄,程式照證據改狀態。
 'replies': {'script':'progress.py',   'env':'REPLY_TMP',     'status':'reply_status.json',     'dir':'.replies'},
 # 貼網址加入(add_job):agent 讀職缺頁並寫卡片摘要,加進新職缺;頁面上看不到職缺的不加,結果放在貼網址那一格底下。
 'add':     {'script':'add_job.py',    'env':'ADD_TMP',       'status':'add_status.json',       'dir':'.add'},
 # 「⚙ 設定 → 分類」讓 agent 建議類別與標籤(suggest_cats),建議寫在 suggest.json,套用要使用者按。
 'suggest': {'script':'suggest_cats.py','env':'SUGGEST_TMP',  'status':'suggest_status.json',   'dir':'.suggest'},
 'sync':    {'script':'sync.py',         'env':'SYNC_TMP',     'status':'sync_status.json',      'dir':'.sync'},
}
MODES=('deep','wide','dir')
_PROC: dict={}
_RUN_LOCK=threading.Lock()
_PV_CACHE: dict={}           # 「會送出去的 prompt」:同一份材料組過就記著(見 do_GET_prompt)
_PV_LOCK=threading.Lock()

def pv_sig():
    """記住的那份什麼時候該作廢。prompt 是「組它的程式」加「他的材料」一起算出來的,
    兩邊任何一邊變了都要重算。只看看板版本(gen)不夠:改了 fill.py 裡的 prompt,
    看板 gen 沒變,他打開看到的還是舊的那份——看起來像真的,其實不是真的會送出去的東西。
    """
    t=0.0
    try:
        for e in os.scandir(HERE):
            if e.name.endswith('.py'):
                t=max(t,e.stat().st_mtime)
    except OSError: pass
    for folder in (os.path.join(HERE, 'research_skills'), os.path.join(cf.HOME, 'custom', 'skills')):
        try:
            for e in os.scandir(folder):
                if e.is_file(): t=max(t,e.stat().st_mtime)
        except OSError: pass  # 沒有自訂 skill 資料夾時,仍可用產品預設。
    for f in (cf.PREFS, cf.PREFERENCE_NOTE, os.path.join(cf.HOME,'resume.md'),
              cf.APPLY_RULES, os.path.join(cf.HOME,cf.NAME)):
        with contextlib.suppress(OSError):   # 還沒建的檔不算
            t=max(t,os.path.getmtime(f))
    return round(t,3)

def is_real():
    return bd.is_live(STATE)

def first_run(state):
    """第一次在這個資料夾起看板:把設定、空看板、範本建好,不用另外跑 init。
    建好要重讀設定:這份資料夾自己的暫存和 agent Chrome 連線檔寫在剛建的設定裡,不重讀的話
    這個行程一直用全機共用的預設,設定頁一存就把共用的寫回設定檔。"""
    if os.path.exists(state):return
    if state!=os.path.abspath(cf.LIVE): sys.exit('找不到狀態檔:'+state)
    import init
    init.scaffold(cf.HOME)
    cf.reload(cf.HOME)

def migrate_marks(state):
    """伺服器起來時收尾,寫回檔案(記進流水帳):伺服器的填表、送出、自動流程讀的都是檔案。
    卡停在正在填、正在送出,那一輪卻已經不在跑(伺服器重開前被停掉、當掉):照狀態表收尾(delivery_core.settle)。
    產生它的規則改了、造成它的 bug 修掉了的 agent 回報和還沒確認的答案:清掉(stale.sweep,GLOSSARY「過時」)。
    證據夾之前填的卡,「要寄的檔案」裡的填表截圖搬進證據夾(evidence.old_shots)。
    舊版塞在看板檔裡的原始履歷預覽大圖(masters)拿掉:頁面不再用它,每次存檔卻要整份寫回(預覽改在設定頁「你的履歷」)。"""
    import copy, delivery_core, evidence, stale
    try:
        doc0=bd.load(state)
    except bd.Tampered:   # 被繞過改過的不照它轉換;伺服器照樣起來,頁面講原因(423),放行後下次重開再轉
        return
    fb0=json.loads(doc0['fb'])
    previews='masters' in doc0['data']
    probe=copy.deepcopy(fb0)
    stuck=delivery_core.settle(probe,delivery_core.on_card(run_status('apply')))
    before=stale.boundaries()
    outdated=stale.sweep(probe,before)
    shots=evidence.old_shots(fb0)
    if not stuck and not outdated and not shots and not previews:
        return
    def mut(parts):
        fb=parts['fb']
        st=run_status('apply')
        delivery_core.settle(fb,delivery_core.on_card(st),delivery_core.cut_by(st),state)
        stale.sweep(fb,before)
        evidence.adopt_old_shots(fb,kept)
        parts['data'].pop('masters',None)
    # 回不了頭:一律走 folder_history.convert,先留退回點(存一版或備份看板檔),沒有退回點就不轉
    import folder_history
    why='、'.join(w for w,need in (('沒跑完的填表收尾',stuck),('過時的回報與答案',outdated),
                                   ('舊的填表截圖',shots),('舊的履歷預覽圖',previews)) if need)+'轉換'
    kept=evidence.keep_old_shots(shots,state)   # 先複製進證據夾,卡上才改指過去
    done=folder_history.convert(cf.HOME,[state],why,lambda: bd.rewrite(mut, state, 'board_server'))
    if not done['done']:
        print(f'⚠ {why}沒有做:沒有退回點({done["reason"]})')


def _apply_has(st,u):
    """正在跑的那一輪是不是正拿著這一張的頁:點名的,或整批跑到它了(卡是正在填、正在送出)。"""
    import delivery_state
    return u in jobrun.named(st) or delivery_state.state(snapshot()['fb'].get(u)) in delivery_state.WORKING

def sent_files():
    """已經填過、還在等的卡,現在要寄的檔案(哪一份、檔案內容的指紋):換檔之前先記,換完再比。"""
    import delivery_state, ship
    s=snapshot(); doc=s['parts']; fb=s['fb']; out={}
    for j in doc['data'].get('jobs') or []:
        if delivery_state.state(fb.get(j.get('id'))) not in delivery_state.FILES_MATTER: continue   # 換檔才有意義的狀態
        try:
            docs=ship.documents(j,fb)
        except Exception as e:  # noqa: BLE001 — 算不出來記成錯誤指紋:換檔前後照樣比得出有沒有變,變了卡上會標檔案換了
            docs=[{'id':'?','effective_path':'err:'+type(e).__name__}]
        # 送出檔名也算:公司申請頁上看到的名字變了,填好的那一頁就是舊的
        out[j['id']]=[(d.get('id'),d.get('effective_path'),
                       ship._digest(d['effective_path']) if d.get('effective_path') and os.path.isfile(d['effective_path']) else None,
                       d.get('send_name') or '')
                      for d in docs]+[('merged_name',str((cf.C.get('resume') or {}).get('merged_name') or ''))]
    return out

def files_changed(before,why):
    """換檔之後(改原始履歷、設定裡刪語言或改附件…):要寄的檔案真的變了的那幾張才送「換檔」事件(狀態表修正 6、16)。"""
    import delivery_state
    after=sent_files()
    changed=[u for u,v in before.items() if u in after and after[u]!=v]
    if changed:
        bd.set_fb(lambda fb: [delivery_state.try_fire(fb,u,'files_changed',why=why) for u in changed],
                  live=STATE, by='board_server')
    return changed


def page_gone(u):
    """👀 截不到那一頁時:那張卡的工作區或頁已經不在 ego 裡,就把它改標成「頁面不見了,要重填」
    (自動流程每分鐘也會做同一件事)。ego 一時連不上這種不確定的情況不動。
    副本不看(sweep_gone 自己認)。"""
    import chrome_door
    try:
        return bool(chrome_door.sweep_gone(STATE,only=u,by='board_server'))   # 在看板鎖內照現在的看板算(#308)
    except Exception:  # noqa: BLE001 — 判斷不了就當頁面還在:👀 回「接不上,等一下再按」,自動流程每分鐘會再掃一次
        return False


def agent_swapped(u, why):
    """👀 找不到開這一頁的那一家(停用、移除、卡上沒記):送「填這張的 agent 接不回來」事件,卡上改成頁面不見了、寫原因、要重填。
    副本不動(跟 page_gone 一樣):副本的卡不是真的 agent 填的。
    卡上記不下來(看板檔寫不進去、被改過)回原因,👀 照實告訴他;記下了回空字串。"""
    import delivery_state
    if not is_real():
        return ''
    try:
        bd.set_fb(lambda d: delivery_state.try_fire(d,u,'page_lost',issues=[why]),
                  live=STATE, by='board_server')
    except (OSError,ValueError,RuntimeError) as e:   # 寫檔失敗、看板讀不懂、看板被改過(bd.Tampered)
        return str(e)[:120] or type(e).__name__
    return ''


def _run_then_stop(argv,timeout):
    """跑一支子程序,回結束碼;時間到先請它結束(SIGTERM),等一下還不走才強制,回 None。
    apply_tab 收到 SIGTERM 會照常跑 finally:把那一頁交接、宣告這一輪結束。以前 subprocess.run 的逾時直接強制結束,
    那一頁接在死掉的程序上,外掛跟 agent 的 Chrome 斷線,等他核對的頁接不回來。"""
    p=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        return p.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        p.terminate()
        try: p.wait(timeout=20)
        except subprocess.TimeoutExpired: p.kill(); p.wait()
        return None


def run_sp(kind):
    """進度狀態放哪。真的看板用設定的 tmp;副本各自放在自己旁邊,不會蓋到真的那一份。"""
    return cf.TMP if is_real() else os.path.join(os.path.dirname(STATE),RUNS[kind]['dir'])

def run_env(kind,args):
    """任務指令的環境:進度檔放哪;找缺、建議分類帶著他的履歷文字。"""
    sp=run_sp(kind); os.makedirs(sp,exist_ok=True)
    env=dict(os.environ); env[RUNS[kind]['env']]=sp
    if kind in ('research', 'suggest'): env['JOBSALVO_RESUME_TEXT']=args['resume_text']
    return env

def run_argv(kind,args):
    """只有真的看板才跑真的。副本(沙箱、測試、board_check)跑 job_fake:真的那兩支會派 agent、
    寫 repo 裡的檔、改現行看板,副本上按一下就動到真的東西。"""
    # 他在看板上選的「跑幾張」(limit)、在卡片 ⋯ 按的「只跑這張」(url):每一種都照樣傳下去
    lim=(['--limit',str(args['limit'])] if args.get('limit') else [])
    one=args.get('url') or ''
    if kind=='add':
        argv=[sys.executable,os.path.join(HERE,'add_job.py' if is_real() else 'job_fake.py'),'--board',STATE]
        if not is_real(): argv+=['--kind','add']
        for u in args.get('urls') or []: argv+=['--url',u]
        return argv
    if kind=='suggest':
        return [sys.executable,os.path.join(HERE,'suggest_cats.py' if is_real() else 'job_fake.py'),'--board',STATE]+(
            [] if is_real() else ['--kind','suggest'])
    if kind=='sync':
        argv=[sys.executable,os.path.join(HERE,'sync.py' if is_real() else 'job_fake.py'),'--board',STATE]+(
            [] if is_real() else ['--kind','sync'])
        if is_real() and args.get('action')=='restore':
            payload={key:args[key] for key in ('platform','lang','variant','version','change_ids')}
            argv+=['--restore-json',json.dumps(payload,ensure_ascii=False)]
        elif is_real() and all(args.get(key) for key in ('platform','lang','variant')):
            for key in ('platform','lang','variant'):
                argv+=['--'+key,str(args[key])]
        return argv
    if kind=='customize':
        argv=[sys.executable,os.path.join(HERE,'customize.py' if is_real() else 'job_fake.py'),'--board',STATE]
        if not is_real(): argv+=['--kind','customize']
        argv+=['--url',args['url']]
        for item in args.get('items') or []: argv+=['--item',item]
        return argv
    if not is_real():
        return [sys.executable,os.path.join(HERE,'job_fake.py'),'--kind',kind,'--board',STATE,
                '--mode',args.get('mode',''),'--direction',args.get('text',''),
                '--stage',args.get('stage',''),*(x for u in args.get('urls') or [args.get('url','')] for x in ('--url',u))]+lim+(
                ['--minutes',str(args['minutes'])] if args.get('minutes') else [])   # 「跑幾張」「幾分鐘」副本也照著跑
    if kind=='replies':
        return [sys.executable,os.path.join(HERE,'progress.py'),'--board',STATE]+lim+(['--url',one] if one else [])
    if kind=='apply':
        return [sys.executable,os.path.join(HERE,'fill.py'),'--stage',args['stage'],'--board',STATE]+(
            [x for u in args.get('urls') or [args.get('url')] if u for x in ('--url',u)])+(['--note',args['note']] if args.get('note') else [])+(
            ['--approval-ids',json.dumps(args['approval_ids'],ensure_ascii=False,separators=(',',':'))]
            if args.get('approval_ids') is not None else [])+lim
    if kind=='prep':
        several=args.get('urls') or ([one] if one else [])
        return [sys.executable,os.path.join(HERE,'cut_tailor.py'),'--board',STATE]+lim+(
            ['--jids',','.join(card.card_id_from_url(u) for u in several)] if several else [])
    argv=[sys.executable,os.path.join(HERE,'find.py'),'--mode',args['mode']]+lim+(
        ['--direction',args['text']] if args['mode']=='dir' else [])
    # 他在卡片/公司列上點的種子:走的還是更深,只是範圍由他指定(find 那邊統一處理)
    for x in (args.get('seeds') or []):
        argv+=(['--seed-co',x['v']] if x.get('k')=='co' else ['--seed-url',x['v']])
    if args.get('minutes'): argv+=['--minutes',str(args['minutes'])]
    if args.get('terms'): argv+=['--terms',json.dumps(args['terms'],ensure_ascii=False)]
    return argv

def run_status(kind):
    p=_PROC.get(kind)
    if p is not None and p.poll() is not None:
        _PROC[kind]=None     # 收掉結束的子行程;不收的話它變殭屍,pid 查起來永遠「還活著」
    if kind=='prep':
        import cut_tailor as ct     # 準備區另外算「agent 寫到第幾張」
        st=ct.progress(run_sp(kind))
    else:
        st=jobrun.read(os.path.join(run_sp(kind),RUNS[kind]['status']),(RUNS[kind]['script'],'job_fake.py'))
    return {k:st[k] for k in ('phase','running','paused','n','done','msg','missing','ready','skipped','techerr','added',
                               'mode','which','direction','step','t0','finished_at','stage','results','url','urls','rounds',
                               'graceful','finishing','pending','round','found','dropped','timeup','minutes','unadded','took','notes','dropped_by','over')
            if st.get(k) is not None}


def _update_busy_reason():
    for kind in RUNS:
        if run_status(kind).get('running'):
            return '看板工作正在跑，等工作結束後再更新'
    if QUEUED:
        return '有確認好的應徵正等著送出，等送出後再更新'
    with _BUILD_LOCK:
        if _build_state['running']:
            return '看板背景重建正在跑，等重建結束後再更新'
    return ''


def _auto_update_status_path():
    return os.path.join(cf.TMP, 'auto-update.json')


def _read_auto_update_status():
    try:
        with open(_auto_update_status_path(), encoding='utf-8') as source:
            value=json.load(source)
        if not isinstance(value,dict): return {}
        # 舊格式曾把「查過但沒有新版」記成上次更新。保留真正的舊版成功紀錄;
        # 其他舊結果移到失敗欄,不能冒充上次成功更新時間與版本。
        if value.get('at') and value.get('msg') == '已經是最新版本': return {}
        if value.get('at') and value.get('msg') and 'failure' not in value and not value.get('msg','').startswith('更新到 '):
            return {'failure':{'at':value['at'],'msg':value['msg']}}
        return value
    except (OSError,ValueError):
        return {}


def _write_auto_update_status(value):
    path=_auto_update_status_path()
    try:
        os.makedirs(os.path.dirname(path),exist_ok=True)
        temp=path+'.tmp'
        with open(temp,'w',encoding='utf-8') as output:
            json.dump(value,output,ensure_ascii=False)
        os.replace(temp,path)
    except OSError:
        pass


def _deferred_build_path():
    return os.path.join(cf.TMP, 'deferred-build-after-update')


def _resume_deferred_build():
    """新程式啟動後補跑更新期間延後的背景重建。"""
    path=_deferred_build_path()
    if not os.path.isfile(path): return
    trigger_build()
    with contextlib.suppress(OSError): os.remove(path)


def _record_auto_update(result, updated=False, cwd=None):
    if result.get('ok') and updated:
        import update
        _write_auto_update_status({'at':time.time(),'version':result.get('version') or update.current(cwd),
                                   'msg':result.get('msg',''),'failure':None})
    elif not result.get('ok'):
        status=_read_auto_update_status()
        status['failure']={'at':time.time(),'msg':result.get('msg','更新失敗')}
        _write_auto_update_status(status)


def update_status(cwd=None,force=False):
    """設定頁讀到的遠端版本、更新限制和上次自動更新結果。副本不碰遠端。"""
    if not is_real():
        return {'current':'','latest':'','new':False,'blocked':'副本不檢查更新',
                'auto':False,'auto_status':{}}
    import update
    result=update.check(cwd or update.APP,force=force)
    result.update(auto=bool((cf.C.get('updates') or {}).get('auto',True)),
                  launchd=os.environ.get('JOBSALVO_LAUNCHD')=='1',
                  auto_status=_read_auto_update_status())
    busy=_update_busy_reason()
    if busy:
        result['busy']=busy
    with _UPDATE_CONDITION:
        if _UPDATE_IN_PROGRESS:
            result['busy']='正在更新'
    if not result['launchd']:
        result['automatic_blocked']='打開開機自動啟動才會自動更新'
    return result


def _perform_update(automatic=False,cwd=None):
    """在工作與背景重建都停止時，獨占程式資料夾完成檢查及換版。"""
    global _UPDATE_IN_PROGRESS,_BUILD_AFTER_UPDATE,_RESTART_AFTER_UPDATE
    import update
    cwd=cwd or update.APP
    if automatic and (not is_real() or os.environ.get('JOBSALVO_LAUNCHD')!='1' or
                      not (cf.C.get('updates') or {}).get('auto',True)):
        return {'ok':False,'skipped':True,'msg':'自動更新目前不適用'}
    with _UPDATE_CONDITION:
        if _UPDATE_IN_PROGRESS:
            return {'ok':False,'skipped':True,'msg':'正在更新'}
        why=_update_busy_reason()
        if why:
            return {'ok':False,'skipped':True,'msg':why}
        _UPDATE_IN_PROGRESS=True
    applied=False
    try:
        if automatic:
            checked=update.check(cwd,force=True)
            if checked.get('blocked'):
                result={'ok':False,'msg':checked['blocked']}
            elif checked.get('latest') is None:
                result={'ok':False,'msg':'連不到程式的來源，查不到最新版；等網路恢復，下一小時會自己再試'}
            elif not checked.get('new'):
                result={'ok':True,'new':False,'version':checked.get('current'),'msg':'已經是最新版本'}
            else:
                result=update.apply(cwd)
                applied=bool(result.get('ok'))
        else:
            result=update.apply(cwd)
            applied=bool(result.get('ok'))
        _record_auto_update(result,updated=applied,cwd=cwd)
        return result
    except Exception as error:  # noqa: BLE001 — 更新失敗要留在舊版並讓服務繼續回應
        result={'ok':False,'msg':f'更新失敗:{type(error).__name__}: {str(error)[:160]}'}
        _record_auto_update(result,cwd=cwd)
        return result
    finally:
        with _UPDATE_CONDITION:
            if applied:
                _RESTART_AFTER_UPDATE=True
            _UPDATE_IN_PROGRESS=False
            deferred=_BUILD_AFTER_UPDATE
            _BUILD_AFTER_UPDATE=False
            _UPDATE_CONDITION.notify_all()
        if deferred:
            if applied and os.environ.get('JOBSALVO_LAUNCHD')=='1':
                path=_deferred_build_path()
                try:
                    os.makedirs(os.path.dirname(path),exist_ok=True)
                    with open(path,'w',encoding='utf-8') as marker: marker.write('pending')
                except OSError:
                    # 重啟前已完成更新;若無法寫標記,至少在目前服務開始重建。
                    trigger_build()
            else:
                trigger_build()


def _automatic_update_loop(stop_event=None,interval=None,cwd=None):
    """伺服器自己的每小時檢查，不依賴任何頁面開著。"""
    stop_event=stop_event or threading.Event()
    interval=AUTO_UPDATE_INTERVAL if interval is None else interval
    while not stop_event.wait(interval):
        _perform_update(automatic=True,cwd=cwd)

def control_run(kind,act):
    """⏸ 暫停 / ▶ 繼續 / ⏹ 停止 正在跑的那一輪(見 jobrun.control)。回 (HTTP 狀態碼, 現在的進度)。"""
    if act not in ('pause','resume','stop'): return 400,{'msg':'不知道要暫停、繼續還是停止'}
    with _RUN_LOCK:
        if act=='pause' and kind=='apply' and run_status(kind).get('stage')=='submit':
            # 凍在按下送出的半路:他查不到送出去沒有;解凍時早就過了時限(#308)。要停就按 ⏹,卡會變成送出結果不明
            return 409,dict(run_status(kind),msg='正在送出時不能暫停;要停就按 ⏹ 停止(會記成送出結果不明,要你去查)')
        ok,msg=jobrun.control(os.path.join(run_sp(kind),RUNS[kind]['status']),(RUNS[kind]['script'],'job_fake.py'),act,
                              hold=bd.live_lock(STATE) if STATE else None)
        st=run_status(kind)
        if ok and act=='stop' and kind=='apply' and STATE and not st.get('running'):
            import delivery_core
            delivery_core.settle_board(STATE,lambda:st)     # 誰停的、停在哪張當場記:進度檔下一輪就蓋掉(#326)
    return (200 if ok else 409),dict(st,msg=msg) if not ok else st

_APPROVAL_UNSET=object()


def start_run(kind,args,approval_id=_APPROVAL_UNSET):
    """單飛:同一種正在跑就不再開第二個。cut_tailor 一啟動會先殺掉上一個 worker,
    按兩下等於把跑到一半的 agent 砍掉重來;找缺兩輪同時跑,兩隻 agent 會撈同一批。
    回 (HTTP 狀態碼, 內容)。"""
    import time
    with _UPDATE_CONDITION:
        if _UPDATE_IN_PROGRESS:
            return 409, {'updating':True,'msg':'正在更新，等更新結束再開始工作'}
    if kind in ('prep', 'customize', 'apply'):
        problem = _source_preflight()
        if problem:
            return 409, {'msg':problem}
    if kind=='sync':
        action=args.get('action')
        if action not in (None,'restore'):
            return 400,{'msg':'不知道要做什麼'}
        if action=='restore':
            if not is_real():
                return 409,{'msg':'恢復平台履歷只可從現行看板執行'}
            platform,lang,variant,version=(str(args.get(key) or '')
                                          for key in ('platform','lang','variant','version'))
            change_ids=args.get('change_ids')
            if not all((platform,lang,variant,version)):
                return 400,{'msg':'恢復清單缺少履歷或版本'}
            args={'action':'restore','platform':platform,'lang':lang,'variant':variant,
                  'version':version,'change_ids':change_ids}
        else:
            selector=tuple(str(args.get(key) or '').strip() for key in ('platform','lang','variant'))
            if any(selector) and not all(selector):
                return 400,{'msg':'指定單份同步時要提供平台、語言和履歷版本'}
            if all(selector):
                args={'platform':selector[0],'lang':selector[1],'variant':selector[2]}
    try: limit=max(0,min(500,int(args.get('limit') or 0)))
    except (TypeError,ValueError): limit=0
    one=str(args.get('url') or '')
    several=[one] if one else [str(u) for u in args.get('urls') or []] if kind in ('prep','apply') else []     # 只做這幾張(自動流程點名的)
    if several and kind in ('prep','replies'):
        fb0=snapshot()['fb']
        if kind=='prep' and any((fb0.get(u) or {}).get('app')!='prep' for u in several): return 400,{'msg':'這張不在「準備履歷」那一階'}
        if kind=='replies':
            import progress   # 查應徵進度查哪幾張只有一份規則:已投出的,加上送出結果不明的
            if one not in progress.to_check(fb0): return 400,{'msg':'這張不在已投出,也不是送出結果不明'}
    if kind in ('research', 'suggest'):
        pasted = str(args.get('resume_text') or '').strip()[:100000]
        if kind == 'research':
            mode=args.get('mode'); text=re.sub(r'\s+',' ',str(args.get('text') or '')).strip()[:300]
            if mode not in MODES and mode!='seed': return 400,{'msg':'不知道要用哪一種找法'}
            if mode=='dir' and not text: return 400,{'msg':'要先寫往哪個方向挖'}
            seeds=[]
            for x in (args.get('seeds') or [])[:20]:
                k=(x or {}).get('k'); v=re.sub(r'\s+',' ',str((x or {}).get('v') or '')).strip()[:300]
                if k in ('co','job') and v: seeds.append({'k':k,'v':v})
            if mode=='seed' or seeds:
                if not seeds: return 400,{'msg':'還沒有指名要找的東西'}
                mode='deep'
        import settings_api as sa
        if pasted:
            try:
                sa.remember_pasted_resume(pasted)
            except OSError:
                return 500, {'msg':'履歷文字暫存失敗，請檢查資料夾權限後重試。'}
            resume_text = pasted
        else:
            resume_text, resume_problem = sa.resume_material()
            if not resume_text:
                if resume_problem.startswith('請先'):
                    return 400, {'msg':resume_problem}
                return 422, {'paste_resume':True, 'msg':resume_problem}
        if kind == 'research':
            # 看板那一格的值跟著請求來(填完馬上按,存設定的請求可能還沒到);沒帶或不合理才讀設定
            minutes=args.get('minutes')
            if minutes is None or sa.find_minutes_problem(minutes):
                minutes=(cf.C.get('search') or {}).get('find_minutes') or 0
            # 條件也跟著請求來(同上);壞的或沒帶就讀設定
            import find_terms
            terms=args.get('terms')
            if not isinstance(terms,dict) or find_terms.problem(terms):
                terms=(cf.C.get('search') or {}).get('terms') or {}
            args={'mode':mode,'text':text,'seeds':seeds,'limit':limit,'minutes':minutes,'terms':terms,'resume_text':resume_text}
        else:
            args={'resume_text':resume_text}
    if kind=='customize':
        url=str(args.get('url') or '')
        selected=args.get('items')
        if not url or not isinstance(selected,list) or not selected:
            return 400,{'msg':'先選一張卡和至少一份檔案'}
        s=snapshot(); data=s['parts']; fb=s['fb']
        job=next((j for j in data['data'].get('jobs',[]) if j.get('id')==url),None)
        state=fb.get(url) or {}
        if not job or state.get('app') not in ('ready','ship'):
            return 400,{'msg':'只有待你決定或可以投了的卡可以客製'}
        import customize as cu, ship
        available={x['id']:x for x in ship.documents(job,fb)}
        items=list(dict.fromkeys(str(x) for x in selected if isinstance(x,str)))[:100]
        if not items or any(item not in available for item in items):
            return 400,{'msg':'客製清單已過時，請重新打開卡片再選'}
        for item_id in items:
            _skill,_err=cu._read_skill(available[item_id])
            if _err:return 400,{'msg':_err}
            if is_real():
                page_source,_err=cu._page_limit_source(url,available[item_id])
                if _err:return 409,{'msg':_err}
                try:
                    if not cu.sa.pdf_pages(page_source):
                        return 409,{'msg':f'{available[item_id]["name"]} 的頁數基準 PDF 沒有可讀取的頁面'}
                except Exception as e:  # noqa: BLE001 — 讀不了照實回給看板(409 訊息)
                    return 409,{'msg':f'{available[item_id]["name"]} 的頁數基準 PDF 讀取失敗:{str(e)[:120]}'}
        args={'url':url,'items':items}
    if kind=='apply':
        # 送出只對他核准過、核准後答案沒變的卡(判斷跟 fill、看板按鈕同一支 form_record.approval_problem)。
        # 最後一關一定是人:這裡先擋一次,fill 啟動時再擋一次。
        import form_record as fr
        stage=args.get('stage'); url=str(args.get('url') or '')
        has_dispatched_id=approval_id is not _APPROVAL_UNSET
        dispatched_approval_id=approval_id
        note=re.sub(r'\s+',' ',str(args.get('note') or '')).strip()[:500]
        if stage not in ('fill','fix','submit'): return 400,{'msg':'不知道要填表、修改還是送出'}
        s=snapshot(); doc=s['parts']; fb=s['fb']; status=doc['data'].get('status')
        if stage=='submit':
            import delivery_state as ds
            urls=[url] if url else [u for u,m in fb.items() if ds.app_of(m)=='ship']
            ok=[u for u in urls if fr.approval_problem(fb,u,status) is None]
            if not ok: return 400,{'msg':fr.approval_problem(fb,url,status) if url else '沒有核准有效的卡'}
            # 固定派出這一輪時的確認編號。沒編號的舊確認以 None 傳遞，仍可正常送出。
            approval_ids={u: (dispatched_approval_id if url and has_dispatched_id
                              else (fb.get(u,{}).get('approve') or {}).get('id')) for u in ok}
        if stage=='fix':
            # 修改是叫回填這張的那一隻 agent 在原本那一頁上改:一次一張,那段對話要在
            m=fb.get(url) or {}
            import delivery_state
            if not url or not ((m.get('apply') or {}).get('session')): return 400,{'msg':'這張沒有 agent 填過的紀錄,先讓 agent 填表單'}
            if not delivery_state.allowed(m,'fix_start'):
                return 400,{'msg':'這張「'+delivery_state.label(delivery_state.state(m))+'」,不能叫 agent 在原頁改'}
            import form_record
            if not note and not form_record.to_translate(fb,url) and not any(x.get('refill') for x in (m.get('form') or {}).get('f',[])):
                return 400,{'msg':'寫一下要 agent 改什麼'}
        if several and not url and stage!='fill': return 400,{'msg':'一次點名好幾張只能填表'}
        args={'stage':stage,'note':note,'limit':0 if several else limit,**jobrun.cards(several)}
        if stage=='submit': args['approval_ids']=approval_ids
    if kind in ('prep','replies'):
        args={'limit':0 if one or several else limit,'url':one,'urls':several}
    if kind=='add':
        import add_job
        urls=[u for u in re.split(r'\s+',str(args.get('text') or '')) if re.match(r'https?://',u)]
        if len(urls)>30: return 400,{'msg':f'一次最多貼 30 個網址,這次有 {len(urls)} 個,一個都還沒加;分幾次貼'}
        if not urls and not add_job.waiting(): return 400,{'msg':'貼一個以上的職缺網址(http 開頭)'}   # 沒貼網址:接著寫上次沒寫完的
        args={'urls':urls}
    if kind in ('apply', 'replies', 'sync') and is_real():
        import chrome_door
        if not chrome_door.configured():
            ego = chrome_door.settings_status()['ego']
            return 409, {'needs_browser':True,
                         'msg':f'這個動作需要 agent 的瀏覽器(ego):{ego["reason"]}。到「⚙ 設定 → 🤖 Agent 與瀏覽器」按「檢查 ego」看怎麼補。'}
    with _UPDATE_CONDITION:
        if _UPDATE_IN_PROGRESS:
            return 409, {'updating':True,'msg':'正在更新，等更新結束再開始工作'}
        with _RUN_LOCK:
            st=run_status(kind)
            if st.get('running'): return 409,st
            # 用 agent 瀏覽器的工作一次只跑一個(jobrun.BROWSER_JOBS)
            other=kind in jobrun.BROWSER_JOBS and next((k for k in jobrun.BROWSER_JOBS if k!=kind and run_status(k).get('running')),None)
            if other:
                return 409,{'other':True,'msg':{'replies':'查應徵進度','apply':'幫你填表','sync':'全部同步'}[other]+'正在用 agent 的瀏覽器,等它跑完再按'}
            env=run_env(kind,args); sp=run_sp(kind)
            whole=jobrun.one_card(st,args.get('url')) if kind=='replies' else {}   # 單查一張不蓋掉每天那一輪的結果
            with open(os.path.join(sp,kind+'_launch.out'),'w') as log:
                p=subprocess.Popen(run_argv(kind,args),cwd=REPO,env=env,stdout=log,stderr=subprocess.STDOUT,
                                   start_new_session=True)
            _PROC[kind]=p
            # 先落啟動證據再開等待執行緒;跟 Popen 同在 _RUN_LOCK 裡,重開後 run_status 仍看得到這次派工。
            jobrun.write(os.path.join(sp,RUNS[kind]['status']),
                         {'phase':'start','pid':p.pid,'t0':time.time(),'mode':args.get('mode',''),
                          'direction':args.get('text',''),'stage':args.get('stage',''),'url':args.get('url',''),
                          **({'urls':args['urls']} if args.get('urls') else {}),**whole})
            if PILOT:   # 這一輪跑完,自動流程接著看下一步(不另開輪詢)
                threading.Thread(target=lambda: (p.wait(), PILOT.kick(), _collect_workspaces()),daemon=True).start()
            return 200,run_status(kind)


def _collect_workspaces():
    """同步、查應徵進度跑完(做完、停掉、當掉都算):收它開的工作區。看板起來時也收一次,補上次關掉之前沒收到的(#440)。"""
    import chrome_door
    try:
        if is_real() and snapshot()['fb'].get('__browser_cleanup__'):
            chrome_door.close_if_idle(STATE)
    except (OSError, bd.BoardError) as e:
        print(f'⚠ 這次沒收 agent 的工作區,下一輪跑完再收:{e}')


# ---- 流程自動往下跑(tools/autopilot.py):替他按「跑準備區／可投遞／讓 agent 填表／查回音」,不會替他送出 ----
PILOT=None
def start_pilot():
    global PILOT
    import autopilot, agent_report
    PILOT=autopilot.Pilot(STATE,start_run,run_status,build_state,is_real,
                          report=lambda *x,**k: agent_report.report(*x,live=STATE,**k),build=trigger_build)
    PILOT.start()


MAX_BODY=100*1024*1024   # 上傳檔案另有 20 MB 的上限(settings_api.put_file),這裡只擋離譜的

class H(BaseHTTPRequestHandler):
    def _send(self,code,body,ctype='text/html; charset=utf-8'):
        b=body.encode('utf-8') if isinstance(body,str) else body
        # 文字一律壓縮再送,這是每個網頁伺服器預設就會做的事,這裡以前沒做。
        # 首頁 1969KB → 397KB、職缺資料 1743KB → 314KB;他在手機上走 Tailscale,差五倍。
        gz=(len(b)>1024 and 'gzip' in (self.headers.get('Accept-Encoding') or '')
            and (ctype.startswith('text/') or 'json' in ctype))
        if gz: b=_gzip(b)
        self.send_response(code); self.send_header('Content-Type',ctype)
        if gz:
            self.send_header('Content-Encoding','gzip')
            self.send_header('Vary','Accept-Encoding')
        # 一律不准快取。這頁 5MB,手機瀏覽器會存下來重複用,他就在舊材料上做決定:
        # 看到的履歷是上一版、階段數字對不上、以為管線沒跑。這種錯不會報錯,只會誤導。
        self.send_header('Cache-Control','no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma','no-cache')
        if 'svg' in ctype: self.send_header('Content-Security-Policy',"script-src 'none'")   # 圖檔直接打開時,裡面夾的程式不准在看板網址下跑
        self.send_header('X-Frame-Options','SAMEORIGIN')   # 別的網站不能把看板藏在透明框裡騙他按「確認送出」
        self.send_header('Content-Length',str(len(b))); self.end_headers()
        try:
            self.wfile.write(b)
        except (BrokenPipeError, ConnectionResetError):
            # 這一頁 6MB。手機捲到一半關分頁、或還沒收完就重整,連線就斷在這裡。
            # 伺服器沒有掛(ThreadingHTTPServer 每個請求一條執行緒,只有這條結束),
            # 但預設會把整段 traceback 印進日誌,看起來就像當機,真正的問題反而被埋掉。
            self.close_connection=True
    def _tampered(self, e):
        """看板檔讀不了(bd.BoardError:不是看板、或被繞過正常寫入改過):不照它送頁面、不存檔,講清楚發生什麼事。"""
        msg=str(e)
        if self.command=='GET' and self.path in ('/','/index.html'):
            page=('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
                  '<title>jobsalvo</title><p style="font:16px/1.6 system-ui;max-width:40em;margin:2em auto;padding:0 16px">'
                  +html.escape(msg)+'</p>')
            return self._send(423,page)
        self._json(423,{'ok':False,'err':'tampered','msg':msg})
    def send_response(self,*a,**k):
        self._replied=True
        super().send_response(*a,**k)
    def _answer(self,act):
        """出錯也要回話:不接的話這條執行緒直接結束、連線斷掉,畫面只剩「Failed to fetch」,看不出是哪裡錯(#894)。
        GET 回純文字不回 JSON:輪詢讀到讀不懂的字就當這次沒拿到,不會把錯誤訊息當成看板資料。"""
        self._replied=False
        try: act()
        except bd.BoardError as e: self._tampered(e)
        except Exception as e:  # noqa: BLE001 — 每個請求的最外層:原因印進紀錄、回給畫面
            self.close_connection=True
            if self._replied and isinstance(e,ConnectionError): return   # 還沒收完就關掉分頁
            traceback.print_exc()
            if self._replied: return
            msg=f'看板程式出錯,這一步沒有做完:{type(e).__name__}: {str(e)[:160]}'
            if self.command=='GET': self._send(500,msg,'text/plain; charset=utf-8')
            else: self._json(500,{'ok':False,'msg':msg})
    def do_GET(self): self._answer(self._do_GET)
    def do_POST(self): self._answer(self._do_POST)
    def do_PUT(self): self._answer(self._do_PUT)
    def do_DELETE(self): self._answer(self._do_DELETE)
    def _do_GET(self):
        if self._foreign(False): return
        if self.path in ('/','/index.html'):
            # 先記建包次數再讀檔:中間剛好建完的話,頁面拿到的是舊次數,第一次輪詢就會去重拿
            with _BUILD_LOCK: build_n=_build_state['gen']
            self._send(200,serve_doc(snapshot(),build_n))
        elif self.path=='/api/health':
            self._json(200,{'ok':True,'app':'jobsalvo','version':RUNNING_VERSION or code_version()})
        elif self.path=='/api/state':
            self._send(200,snapshot()['parts']['fb'],'application/json; charset=utf-8')
        elif self.path.startswith('/api/customize/files?'):
            import customize as cu
            try:self._json(200,{'ok':True,'files':cu.list_files(self._q('u'),board=STATE)})
            except Exception as e:self._json(400,{'ok':False,'msg':str(e)[:200]})  # noqa: BLE001 — 原因照實回給看板
        elif self.path.startswith('/api/customize/diff?'):
            import customize as cu
            try:self._json(200,dict({'ok':True},**cu.diff_for(self._q('u'),self._q('item'),board=STATE)))
            except Exception as e:self._json(400,{'ok':False,'msg':str(e)[:200]})  # noqa: BLE001 — 原因照實回給看板
        elif self.path.startswith('/api/resume?'):
            u=self._q('u'); v=self._q('v'); d=snapshot()['parts']
            j=next((x for x in d['data'].get('jobs',[]) if x.get('id')==u),None)
            if j is None: self._json(404,{'ok':False,'msg':'找不到這張卡(可能剛被移除或重建),重新整理看板再試'})
            else:
                rz=j.get('resume') or {}; rz=rz if isinstance(rz,dict) else {}
                variants=rz.get('variants') or {}
                source=rz if v=='__top__' else (variants.get(v) if isinstance(variants,dict) else None)
                preview={k:source[k] for k in LAZY_VARIANT_KEYS if k in source} if isinstance(source,dict) else {}
                if not preview: self._json(404,{'ok':False,'msg':'找不到這份履歷預覽:到設定頁「你的履歷」重新上傳這一份'})
                else: self._json(200,preview)
        elif self.path=='/api/ship-files' or self.path.startswith('/api/ship-files?'):
            self.do_GET_ship_files()
        elif self.path=='/api/jobs':
            self.do_GET_jobs()
        elif self.path=='/api/next':
            self._json(200,next_steps(snapshot()))
        elif self.path.startswith('/api/live?'):
            # 截圖會用 agent 的瀏覽器、接不回來還會改卡,改成 POST /api/live/shot(別的網站一個連結就能觸發 GET)
            self._send(409,'這個分頁的程式是舊版,請重新整理看板再看','text/plain; charset=utf-8')
        elif self.path.startswith('/api/iv/fig?'):
            # 題庫逐字稿裡的圖(![說明](fig:檔名)):放在資料夾的 figures/,只收單層檔名、只給圖檔
            from urllib.parse import urlparse, parse_qs
            name=(parse_qs(urlparse(self.path).query).get('f') or [''])[0]
            types={'.svg':'image/svg+xml','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg'}
            f=os.path.join(cf.HOME,'figures',name)
            if re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*',name) and os.path.splitext(name)[1].lower() in types and os.path.isfile(f):
                with open(f,'rb') as fh: self._send(200,fh.read(),types[os.path.splitext(name)[1].lower()])
            else: self._send(404,'沒有這張圖','text/plain; charset=utf-8')
        elif self.path=='/api/turned-down':
            # 判過、agent 說不投或判成詐騙的網址(J-13 之後找到也不再讀):看板逐張列出,讓他檢查有沒有丟錯(J-24)
            import find
            rows=sorted(find.turned_down().values(),key=lambda row:str(row.get('at') or ''),reverse=True)
            self._json(200,{'ok':True,'rows':rows})
        elif self.path.startswith('/api/evidence?'):
            # 要他確認或處理的事附的那張截圖(程式自己截的,在那張卡的證據夾,#315)。只收「<輪>/<檔名>」、只給圖檔
            from urllib.parse import urlparse, parse_qs
            import evidence
            q=parse_qs(urlparse(self.path).query); u=(q.get('u') or [''])[0]; rel=(q.get('f') or [''])[0]
            f=evidence.path(u,rel,STATE) if u and rel.lower().endswith(('.png','.jpg','.jpeg')) else None
            if f:
                with open(f,'rb') as fh: self._send(200,fh.read(),'image/jpeg' if f.lower().endswith(('.jpg','.jpeg')) else 'image/png')
            else: self._send(404,'沒有截圖','text/plain; charset=utf-8')
        elif self.path.startswith('/api/evidence-folder?'):
            self.do_GET_evidence_folder()
        elif self.path.startswith('/api/evidence-file?'):
            import mimetypes
            import evidence
            folder = evidence.round_dir(self._q('c'), self._q('r'), STATE)
            name = self._q('f')
            path = os.path.join(folder or '', name)
            try:
                if (not folder or not evidence.FILE.fullmatch(name)
                        or os.path.commonpath((folder, os.path.realpath(path))) != folder
                        or os.path.islink(path) or not os.path.isfile(path)):
                    return self._send(404,'沒有這份證據','text/plain; charset=utf-8')
                with open(path, 'rb') as f:
                    body = f.read()
            except (OSError, ValueError):
                return self._send(404,'沒有這份證據','text/plain; charset=utf-8')
            ctype = mimetypes.guess_type(name)[0] or 'application/octet-stream'
            if ctype.startswith('text/') or name.lower().endswith(('.json', '.jsonl', '.log')):
                ctype = 'text/plain; charset=utf-8'
            self._send(200,body,ctype)
        elif self.path.split('?',1)[0]=='/api/rev':   # 舊分頁還會帶 ?sync=1:照樣只回版本,同步改由頁面 POST /api/source-sync
            # 輪詢只拿這一個小包:版本(標記變了沒)、gen(看板資料重建過沒)、building。
            # 以前頁面每 20 秒抓一次 /api/jobs 只為了讀裡面的 gen,那一包 1.26MB,
            # 等於他手機上每分鐘白流 3.8MB、還要解析同樣大小的 JSON。
            with _BUILD_LOCK: building=_build_state['running']
            self._json(200,{'rev':content_sig()[0],'gen':cur_gen(),'building':building,
                                        'server_version':RUNNING_VERSION or code_version(),
                                        'prep':run_status('prep'),'research':run_status('research'),
                                        'customize':run_status('customize'),
                                        'apply':run_status('apply'),'replies':run_status('replies'),
                                       'add':run_status('add'),'suggest':run_status('suggest'),
                                       'sync':run_status('sync')})
        elif self.path.startswith('/api/prompt'):
            self.do_GET_prompt()
        elif self.path in ('/api/pr-previews','/api/pr-previews?status=1'):
            import pr_preview
            if not (is_real() and pr_preview.enabled()):
                return self._json(404,{'ok':False,'msg':'沒有這個功能'})
            if self.path.endswith('status=1'):
                return self._json(200,{'ok':True,'states':pr_preview.states()})
            try: return self._json(200,{'ok':True,'prs':pr_preview.list_prs()})
            except (RuntimeError,OSError,ValueError,subprocess.TimeoutExpired) as e:
                return self._json(502,{'ok':False,'msg':str(e)[:300]})
        elif self.path.split('?',1)[0]=='/api/update':   # 舊分頁的 ?now=1 也只拿記著的答案;當場問遠端改 POST /api/update/check
            return self._json(200,update_status())
        elif self.path.startswith('/api/settings/website_notes'):
            import website_notes
            self._json(200, {'notes': website_notes.all_notes()})
        elif self.path=='/api/settings':
            import settings_api as sa
            d=sa.get(STATE)
            try:
                # 安檢門核對過的那一份(suggest_cats.checked);agent 交的 suggest.json 不直接給看
                with open(os.path.join(run_sp('suggest'),'suggestion.json'),encoding='utf-8') as f: d['suggest']=json.load(f)
            except (OSError,ValueError): d['suggest']=None
            self._json(200,d)
        elif self.path.startswith('/api/bank/form?'):
            import interview_bank as ib
            bank=snapshot()['parts']['data'].get('bank') or {}
            # job 有帶就給那一場看到的版本(有這場版就是這場版),表單才改得到這場的字
            it=ib.effective(ib.normalize(bank),self._q('job'),self._q('id')) if self._q('job') else next(
                (x for x in bank.get('items') or [] if x.get('id')==self._q('id')),None)
            form=ib.to_form(it) if it else None
            if form and self._q('job'): form['rev']=ib.variant_rev(it)   # 存這場版比的是這場看到的字,不是題目本身的 rev
            self._json(200 if it else 404,{'ok':bool(it),'form':form,
                                          'cats':bank.get('cats') or ib.DEFAULT_CATS})
        elif self.path.startswith('/api/log?'):
            import settings_api as sa
            k=self._q('kind')
            self._send(200,sa.tail_log(k,run_sp(k)) if k in RUNS else '(沒有這一種)','text/plain; charset=utf-8')
        elif self.path.startswith('/api/file?'):
            import settings_api as sa
            f=sa.safe_rel(self._q('path'))
            if f and os.path.isfile(f):
                import mimetypes
                with open(f,'rb') as fh: self._send(200,fh.read(),mimetypes.guess_type(f)[0] or 'application/octet-stream')
            else: self._send(404,'not found','text/plain; charset=utf-8')
        elif self.path.startswith('/api/iv/pack/'):
            key=self.path[len('/api/iv/pack/'):].split('?',1)[0]
            with _PACKS_LOCK: pdf=_PACKS.get(key)
            if pdf: self._send(200,pdf,'application/pdf')
            else: self._send(404,'這份已經換新了,回看板再按一次「預覽、匯出面試資料」','text/plain; charset=utf-8')
        elif self.path.startswith('/api/iv/pack?'):
            # 排版改成 POST /api/iv/pack(會寫進 面試備忘/、開瀏覽器;別的網站一個連結就能觸發 GET)
            self._send(409,'這個分頁的程式是舊版,請重新整理看板再看','text/plain; charset=utf-8')
        elif self.path.startswith('/api/preview/'):
            import pdf_preview
            from urllib.parse import urlparse
            key=urlparse(self.path).path[len('/api/preview/'):]
            key=key[:-4] if key.endswith('.png') else ''
            data=pdf_preview.read(key)
            if data: self._send(200,data,'image/png')
            else: self._send(404,'沒有 PDF 預覽','text/plain; charset=utf-8')
        elif self.path.startswith('/api/source-preview?'):
            import pdf_preview, reconcile, source_sync
            kind=self._q('kind'); item_id=self._q('id'); lang=self._q('lang')
            key=source_sync.source_preview_hash(kind,item_id,lang,reconcile.MANIFEST)
            data=pdf_preview.read(key) if key else None
            if data: self._send(200,data,'image/png')
            else: self._send(404,'這份來源目前沒有 PDF 預覽','text/plain; charset=utf-8')
        else:
            self._send(404,'not found','text/plain; charset=utf-8')
    # ---- ⚙ 設定、上傳、卡片自己的檔:使用者只碰網頁就能做完所有設定 ----
    def _q(self,k):
        from urllib.parse import urlparse, parse_qs
        return (parse_qs(urlparse(self.path).query).get(k) or [''])[0]
    def _json(self,code,obj):
        self._send(code,json.dumps(obj,ensure_ascii=False),'application/json; charset=utf-8')
    def _bad_length(self):
        """Content-Length 不是正常的大小就先回絕(回 True):負數會一直等下去,太大會把記憶體吃光。"""
        size=self.headers.get('Content-Length') or '0'
        if not re.fullmatch(r'[0-9]+',size):
            self._json(400,{'ok':False,'msg':'看板送來的資料大小不對,重新整理看板再試一次'}); return True
        if int(size)>MAX_BODY:
            self._json(413,{'ok':False,'msg':'送來的資料太大'}); return True
        return False
    def _body(self):
        """送來的內容,整份收到才算數。半路斷線只收到一部分就回 400、回 None:照存會用半個檔蓋掉好的那一份。"""
        n=int(self.headers.get('Content-Length','0') or 0)
        data=self.rfile.read(n) if n else b''
        if len(data)==n: return data
        self.close_connection=True
        self._json(400,{'ok':False,'msg':'只收到一部分就斷線了,什麼都沒有存,原本的還在;再送一次'})
    def _json_body(self):
        """看板送來的 JSON 物件。讀不懂(編碼、JSON 壞掉、不是物件)就先回 400,回 None。"""
        raw=self._body()
        if raw is None: return None
        try:
            body=json.loads(raw.decode('utf-8') or '{}')
        except ValueError:   # JSON 或編碼壞掉(UnicodeDecodeError 也是 ValueError)
            body=None
        if not isinstance(body,dict):
            self._json(400,{'ok':False,'msg':'看板送來的資料格式不對,重新整理看板再試一次'})
            return None
        return body
    _TAILNET = ipaddress.ip_network('100.64.0.0/10')      # Tailscale 發的位址都在這一段

    def _host_ok(self, host):
        """這個 Host(或 Origin 的主機)是不是這個伺服器自己:綁的位址、本機名稱,
        綁在 Tailscale 位址時也認 MagicDNS 名稱(*.ts.net)。"""
        ip, port = self.server.server_address[:2]
        host = (host or '').strip().lower()
        ok = {f'{ip}:{port}'}
        if ip in ('127.0.0.1', '::1'):
            ok |= {f'127.0.0.1:{port}', f'localhost:{port}', f'[::1]:{port}'}
        return host in ok or (ipaddress.ip_address(ip) in H._TAILNET and host.endswith(f'.ts.net:{port}'))

    def _foreign(self, write):
        """別的網站冒用看板就擋掉(回 True)。
        看板會派有完整權限的 agent:你開著看板時逛到的網站,可以直接對 127.0.0.1 送 POST(簡單請求不用先問),
        也可以用 DNS rebinding 把自己的網域指到 127.0.0.1 讀資料。
        ① Host 一定要是這個伺服器自己(擋 rebinding,讀寫都擋);
        ② 會改東西的請求:瀏覽器標了跨站(Sec-Fetch-Site)或 Origin 不是自己就擋;
        ③ 兩個都沒有的不是看板頁面送的(瀏覽器送出一定帶),也擋:派出去的 agent 改卡片只走它的小工具,
        那裡才核對交件和引段(#531)。擋的是順手打 API,擋不了存心偽造標頭的程式。讀的不擋。"""
        why = ''
        if not self._host_ok(self.headers.get('Host')):
            why = '不認得的主機名稱(可能是別的網站冒用)'
        elif write:
            site = (self.headers.get('Sec-Fetch-Site') or '').lower()
            origin = self.headers.get('Origin')
            if site and site not in ('same-origin', 'none'):
                why = '別的網站送來的請求'
            elif origin and not (origin.lower().startswith('http://')
                                 and self._host_ok(origin.split('://', 1)[1].split('/', 1)[0])):
                why = '別的網站送來的請求'
            elif not origin and not site:
                why = '不是從看板頁面送來的,不收;agent 改卡片用它的小工具'
        if why:
            self._json(403, {'ok': False, 'err': 'foreign', 'msg': why})
            return True
        return False

    def _do_PUT(self):
        """上傳檔案:body 就是檔案本身(不用 multipart)。/api/file?path=resume/x.pdf 存進資料夾;
        /api/card-file?u=<職缺網址>&name=<檔名> 是「📎 這張用自己的檔」,存進 custom/ 並記在那張卡上。"""
        if self._foreign(True) or self._bad_length(): return
        import settings_api as sa
        data=self._body()
        if data is None: return
        if self.path.startswith('/api/file?'):
            before=sent_files()
            rel,err=sa.put_file(self._q('path'),data)
            if not rel: return self._json(400,{'ok':False,'msg':err})
            note_saved()
            files_changed(before,'「'+os.path.basename(rel)+'」的原始檔換過了')
            trigger_build()
            return self._json(200,{'ok':True,'path':rel})
        if self.path.startswith('/api/card-file?'):
            u=self._q('u'); name=os.path.basename(self._q('name') or 'resume.pdf')
            if not u: return self._json(400,{'ok':False,'msg':'沒有指定是哪一張'})
            item_id=self._q('item')
            if item_id:
                import customize as cu
                rel,err=cu.upload_custom(u,item_id,name,data,board=STATE)
                if not rel:return self._json(400,{'ok':False,'msg':err})
                note_saved()
                trigger_build()
                return self._json(200,{'ok':True,'path':rel})
            rel,err=sa.put_file(f'custom/{card.card_id_from_url(u)}/{name}',data)
            if not rel: return self._json(400,{'ok':False,'msg':err})
            import customize as cu
            def own_file(_data,fb):
                fb.setdefault(u,{})['custom_file']=rel
                return cu.swap_files(fb,u,'這張換成你自己的檔了')
            ok,why=cu._in_lock(STATE,own_file)
            if not ok: return self._json(409,{'ok':False,'msg':why})
            trigger_build()
            return self._json(200,{'ok':True,'path':rel})
        self._send(404,'not found','text/plain; charset=utf-8')
    def _do_DELETE(self):
        if self._foreign(True): return
        import settings_api as sa
        if self.path.startswith('/api/file?'):
            before=sent_files()
            removed=sa.delete_file(self._q('path'))
            if removed:
                note_saved()
                files_changed(before,'要寄的檔案被刪掉了')
            return self._json(200,{'ok':removed})
        self._send(404,'not found','text/plain; charset=utf-8')
    def do_POST_bank(self):
        """🎤 面試準備:body = {op, item?, id?, job?, kind?},照 interview_bank.apply(題目/出處/面試時間)。
        回整份新的 bank;拿掉東西的那幾種(del、kind 空的 link 和 variant)另外回復原單 undo,原樣送 restore 就放回去。"""
        import interview_bank as ib
        body=self._json_body()
        if body is None: return
        op=body.get('op')
        if op not in ('put','del','link','stage','round','share','variant','restore'): return self._json(400,{'ok':False,'msg':'不知道要做什麼'})
        out={}
        def mut(data,fb):
            before=data.get('bank')
            out['bank']=data['bank']=ib.apply(before,op,body.get('item'),body.get('id'),body.get('job'),body.get('kind'))
            if op=='del' or op in ('link','variant') and body.get('kind') is None: out['undo']=ib.slip(before,out['bank'])
        try:
            bd.set_data(mut,live=STATE)
        except ValueError as e:
            return self._json(400,{'ok':False,'msg':str(e)})
        note_saved()
        prerender_sheets()
        return self._json(200,{'ok':True,**out})
    def do_POST_settings(self):
        import settings_api as sa
        body=self._json_body()
        if body is None: return
        act=self.path[len('/api/settings/'):] if self.path.startswith('/api/settings/') else ''
        if act=='website_notes':
            import website_notes
            try:
                action = body.get('action')
                if action == 'undo':
                    if not website_notes.user_action('undo', undo=body.get('undo')):
                        return self._json(409, {'ok':False,'msg':'網站筆記已變動，不能套用這張復原單'})
                    return self._json(200, {'ok':True})
                if action not in ('add', 'edit', 'delete'):
                    return self._json(400, {'ok':False,'msg':'不認得的網站筆記動作'})
                result = website_notes.user_action(action, url=body.get('url'), text=body.get('text'),
                                                   note_id=body.get('id'))
                if result is None:
                    return self._json(404, {'ok':False,'msg':'找不到這則網站筆記，請重新載入設定頁後再操作'})
            except ValueError as e:
                return self._json(400, {'ok':False,'msg':str(e)})
            return self._json(200, {'ok':True,'note':result['note'],'undo':result['undo']})
        if act=='profile_sync_review':
            import profile_sync
            platform, lang, variant, version = (str(body.get(key) or '')
                                                  for key in ('platform', 'lang', 'variant', 'version'))
            if not all((platform, lang, variant, version)):
                return self._json(400, {'ok':False,'msg':'缺少同步清單版本'})
            try:
                recorded = profile_sync.mark_sync_reviewed(platform, lang, variant, version)
            except ValueError as e:
                return self._json(409, {'ok':False,'msg':str(e)})
            if not recorded:
                return self._json(409, {'ok':False,'msg':'同步清單已更新，請重整設定後看最新一版'})
            return self._json(200, {'ok':True,'version':version})
        if act=='resume_lang_ok':   # 「英文不用改」:現在這樣就算對上(#552)
            import resume_langs
            resume_langs.behind(str(body.get('id') or ''), str(body.get('lang') or ''), accept=True)
            return self._json(200, {'ok':True,'lang_behind':resume_langs.all_behind()})
        if act=='skill':
            skill,msg=sa.create_skill(body.get('name'),body.get('content'),body.get('kind'))
            if skill: note_saved()
            return self._json(200 if skill else 400,{'ok':bool(skill),'skill':skill,'msg':msg})
        if act=='browser':
            # 設定頁的「檢查 ego」:只看裝好沒、指令跑不跑得起來、匯入了沒,不開也不關任何瀏覽器
            import chrome_door
            try: ok,msg=chrome_door.setup()
            except Exception as e:  # noqa: BLE001 — 原因照實回給看板(沒成功:…)
                ok,msg=False,f'沒成功:{str(e)[:120]}'
            return self._json(200 if ok else 400,{'ok':ok,'msg':msg})
        if act=='use_agent':
            # 環境檢查「至少一個能用的 agent」那一列的「改用 X」:把這台電腦上能用的那一種放到 agent 清單最前面
            import doctor
            rt=body.get('runtime')
            if rt not in doctor.RUNTIMES or not doctor.agent_state(rt)[0]:
                return self._json(400,{'ok':False,'msg':'這一種在這台電腦上用不了'})
            old=list(cf.load(cf.HOME)['agent']['agents'])   # 讀檔裡最新的(他可能手改過)
            ids={str(x.get('id')) for x in old if isinstance(x,dict)}
            import chrome_door
            chrome=rt in chrome_door.DOORS      # 這一家能用 agent 的 Chrome
            if chrome:   # 只准一個 agent 用 Chrome:換成新的那個
                old=[{**x,'browser':False} if isinstance(x,dict) else x for x in old]
            new_id=next(i for i in [rt]+[f'{rt}-{n}' for n in range(2,99)] if i not in ids)
            s={'agent.agents':[{'id':new_id,'runtime':rt,'model':'','effort':'max','speed':'standard','browser':chrome}]+old}
            bad=PILOT.save_settings(lambda: sa.save({'set':s})) if PILOT else sa.save({'set':s})
            return self._json(400 if bad else 200,{'ok':not bad,'msg':';'.join(bad) or '改好了,之後會先用它'})
        if act=='find_terms':
            # 找缺那一列的條件格:改了就存(同一套驗證、同一條存檔路);空的 = 不限
            s={'search.terms':body.get('terms') or {}}
            bad=PILOT.save_settings(lambda: sa.save({'set':s})) if PILOT else sa.save({'set':s})
            return self._json(400 if bad else 200,{'ok':not bad,'msg':';'.join(bad)})
        if act=='find_minutes':
            # 找缺那一列的「__ 分鐘」格子:改了就存(同一套驗證、同一條存檔路);空的存成 0 = 不限時
            v=body.get('minutes')
            s={'search.find_minutes':0 if v in (None,'') else v}
            bad=PILOT.save_settings(lambda: sa.save({'set':s})) if PILOT else sa.save({'set':s})
            return self._json(400 if bad else 200,{'ok':not bad,'msg':';'.join(bad)})
        if act=='service':
            # 開機啟動是整台電腦的服務:副本(沙箱、截圖、介面檢查)按了會停掉或換掉真的那一個
            if not is_real():
                return self._json(400,{'ok':False,'msg':'這是副本,不能改開機自動啟動'})
            r=subprocess.run([sys.executable,os.path.join(HERE,'install_service.py')]+(['--remove'] if body.get('act')=='remove' else []),
                             capture_output=True,text=True,env=dict(os.environ,JOBSALVO_HOME=cf.HOME))
            msg=(r.stdout or r.stderr).strip()[-400:]
            if r.returncode==0 and body.get('act')!='remove' and os.environ.get('JOBSALVO_LAUNCHD')!='1':
                # 這個看板不是開機啟動起的:看到裝好了就自己關(_watch),交給它起的那一個
                msg+='\n裝好了。這個看板馬上會自己關掉,交給開機自動啟動接手:大約半分鐘後重整這一頁。'
            return self._json(200 if r.returncode==0 else 400,{'ok':r.returncode==0,'msg':msg})
        before=sent_files()
        bad=PILOT.save_settings(lambda: sa.save(body)) if PILOT else sa.save(body)
        if bad: return self._json(409 if sa.CONFLICT in bad else 400,{'ok':False,'msg':';'.join(bad)})
        note_saved()
        files_changed(before,'設定改了,這張要寄的檔案跟著變了')
        with _PV_LOCK: _PV_CACHE.clear()
        trigger_build()
        if PILOT: PILOT.kick()
        return self._json(200,{'ok':True,'version':sa.version()})   # 同一頁接著再存(上傳後自動存)要帶這一版
    def do_GET_evidence_folder(self):
        """看板「開啟這輪證據」:一輪(r,可以好幾輪)存下的每個檔,寫明是什麼。c 是那張卡的網址,沒有卡的留空。
        檔本身照原樣從證據夾給(/api/evidence-file),不另外複製。"""
        from html import escape
        from urllib.parse import urlencode, urlparse, parse_qs
        import evidence
        card, body = self._q('c'), ''
        for round_id in dict.fromkeys(parse_qs(urlparse(self.path).query).get('r') or ['']):
            if not evidence.ROUND.fullmatch(round_id):
                return self._send(404,'沒有這輪證據','text/plain; charset=utf-8')
            folder = evidence.round_dir(card, round_id, STATE)
            files = sorted((evidence.what_is(entry.name), entry.name) for entry in os.scandir(folder)
                           if entry.is_file(follow_symlinks=False) and evidence.FILE.fullmatch(entry.name)) if folder else []
            body += '<h2>' + escape(evidence.title(round_id)) + '</h2>' + ('<ul>' + ''.join(
                '<li><a href="/api/evidence-file?' + escape(urlencode({'c': card, 'r': round_id, 'f': name}), quote=True)
                + '">' + escape(name) + '</a> ' + escape(what) + '</li>' for (_order, what), name in files) + '</ul>' if files else
                f'<p>這一輪的證據已經不在了:沒有卡片或筆記指著的,只留最近 {evidence.KEEP} 輪。</p>')
        self._send(200,'<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
                   '<title>這輪證據</title><h1>這輪證據</h1>' + body)
    def do_GET_prompt(self):
        """看板上每一顆會派 agent 的按鈕旁邊的「📝 prompt」:按下去會送給 agent 的那一份,當場組給他看。
        prompt 是程式寫的,不用等跑完才知道它拿什麼去問。組的時候不派 agent、不連網、不寫任何檔。
        kind=find(mode=deep|wide|dir,text=方向)、judge(逐張判斷)、prep(跑準備區)、apply(stage=fill|fix|submit)。
        組一份要讀看板、算他的口味索引,不快;同一個看板版本(gen)組過的就記著,他點開才不會頓。"""
        from urllib.parse import urlparse, parse_qs
        q=parse_qs(urlparse(self.path).query)
        kind=(q.get('kind') or [''])[0]; mode=(q.get('mode') or [''])[0]
        stage=(q.get('stage') or [''])[0]
        text=re.sub(r'\s+',' ',(q.get('text') or [''])[0]).strip()[:300]
        key=(cur_gen(),pv_sig(),kind,mode,stage,text)
        with _PV_LOCK:
            hit=_PV_CACHE.get(key)
        if hit is not None:
            self._json(200,hit); return
        # note:這一份哪裡不是最終樣子(用哪張卡當例子、哪一段之後才接上去)。
        # 例子公司容易被看成「prompt 被寫死成某一家」,所以這句話要放在最上面。
        # 由伺服器算、看板只負責顯示在最上面:只有這裡知道實際挑到哪張卡。
        note=''
        try:
            if kind=='prep':
                import cut_tailor as ct; p=ct.preview(STATE)
            elif kind=='judge':
                import agent_run, find; from web.numbered import Numbered
                shared,fb0,jobs0=find.user_materials(STATE)
                p=agent_run.rules_for('main',board=STATE,website_task=True)+find.judge_brief(
                    find.ask_of('judge'),shared,Numbered(),(),(),fb0,jobs0).render(workspace=0)
                note='這是骨架。真的跑的時候每批 5 張:每張的 JD 原文、和他對最像的十幾張舊卡的表態與原話,會接在下面。'
            elif kind=='find' and mode in MODES:
                import agent_run, find
                shared,fb0,jobs0=find.user_materials(STATE)
                p=agent_run.rules_for('main',board=STATE,website_task=True)+find.search_brief(
                    find.ask_of(mode,text or '(你在上面寫的方向會放這裡)'),shared,fb0,jobs0).render(workspace=0)
                if mode=='dir' and not text:
                    note='你還沒寫方向。在框裡寫的那一句,會放進下面「他說:『…』」的位置。'
            elif kind=='replies':
                import board_doc, progress
                doc=board_doc.load(STATE); fb=json.loads(doc['fb'])
                jobs={str(r['id']):r for r in doc['data']['jobs']}      # 跟真的跑一樣只列看板上有的卡
                p=progress.brief_nav({u:fb[u] for u in progress.to_check(fb) if u in jobs},jobs,
                                     progress.sources()).render(workspace=1)
                note='這份列出「已投出」裡所有還在等的卡;真的跑時照你選的「跑幾張」只查前幾張。卡片清單照你按下去那一刻的看板。'
            elif kind=='apply' and stage in ('fill','fix','submit'):
                import card_title, fill, form_record
                jobs, fb=fill._load(STATE)
                picked=fill.eligible(jobs, fb, stage, None, '', form_record.board_status(STATE))[:1]
                p=(fill.brief(stage, picked[0], jobs[picked[0]], fb, '').render(workspace=0) if picked else
                   {'fill':'現在沒有可以填表的卡','fix':'現在沒有要 agent 改的卡','submit':'現在沒有確認過、可以送出的卡'}[stage])
                t=card_title.name(jobs[picked[0]]) if picked else ''
                if not picked:
                    note='現在沒有符合這個階段的卡,組不出例子。下面是程式給的說明,不是會送出去的 prompt。'
                else:
                    note=('這是例子:'+('用「%s」這張組的'%t if t else '用現在符合這個階段的其中一張組的')+
                          '。真的派出去時每張各派一隻,職缺、網址、檔案換成那張的;規矩的段落每張都一樣。')
            else:
                self._json(400,{'msg':'不知道要看哪一段的 prompt'}); return
        except Exception as e:  # noqa: BLE001 — 原因照實顯示在 prompt 預覽裡
            p='組這份 prompt 的時候出錯了:%s\n(這不影響按鈕,只是這裡看不到。)'%e
        out={'prompt':p,'note':note}
        with _PV_LOCK:
            if len(_PV_CACHE)>40: _PV_CACHE.clear()      # 看板一變 gen 就換一批 key,舊的不用留
            _PV_CACHE[key]=out
        self._json(200,out)
    def do_GET_ship_files(self):
        """要寄的檔案。帶 u:只算那一張;resume_id / lang 帶了就蓋過存檔裡的(他剛按、還沒存的),空的 = 清掉。
        只讀,不寫檔、不重建。"""
        from urllib.parse import urlparse, parse_qs
        q=parse_qs(urlparse(self.path).query,keep_blank_values=True)
        s=snapshot(); d=s['parts']; fb=s['fb']; jobs=d['data'].get('jobs',[])
        u=(q.get('u') or [''])[0]
        if not u:
            return self._json(200,ship_files_of(jobs,fb))
        if not any(isinstance(j,dict) and j.get('id')==u for j in jobs):
            return self._json(404,{'ok':False,'msg':'找不到這張卡(可能剛被移除或重建),重新整理看板再試'})
        mark=dict(fb.get(u) or {}) if isinstance(fb.get(u),dict) else {}
        for k in ('resume_id','lang'):
            if k in q:
                v=q[k][0]
                if v: mark[k]=v
                else: mark.pop(k,None)
        fb=dict(fb); fb[u]=mark
        self._json(200,ship_files_of(jobs,fb,only=u)[u])
    def do_GET_jobs(self):
        with _BUILD_LOCK: building=_build_state['running']
        snap=snapshot(); d=snap['parts']
        # 驗收結果(status)也在職缺資料裡,要一起給:以前只給 jobs,重驗過之後頁面上的
        # 「⛔ 驗收未通過」還是舊的那一批,要他自己重整。
        import resume_langs
        jobs=d['data'].get('jobs',[])
        self._json(200,{'building':building,'gen':cur_gen(),'jobs':page_jobs(jobs),
                                   'ship_files':ship_files_of(jobs,snap['fb']),
                                   'status':d['data'].get('status'),'research':d['data'].get('research'),
                                   'lang_behind':resume_langs.all_behind()})

    def do_POST_live_shot(self):
        """👀 代投那張分頁「現在」的整頁畫面:agent 的視窗開在螢幕外(不搶他的畫面),他要看真的頁面就看這張。
        apply_tab 用填這張的那段對話的身分當場截,不經過 agent、不動那一頁。
        會用 agent 的瀏覽器、接不回來還會把卡改成要重填,所以只收 POST(_foreign 擋別的網站送來的)。"""
        import tempfile
        body=self._json_body()
        if body is None: return
        u=str(body.get('u') or '')
        ast=run_status('apply')
        if ast.get('running') and _apply_has(ast,u):
            # agent 正拿著這一頁在填/改/送:這時用同一段對話去截,會搶它的分頁、甚至把它那一輪收掉
            return self._send(409,'Agent 正在處理這一張,跑完再看(進度在最上面的「🚀 填表進度」)','text/plain; charset=utf-8')
        # 照這張卡記的那一家的門路截(chrome_door):那一家停用、移除或卡上沒記,那一頁接不回來,跟卡上講的一樣要重填
        import chrome_door
        try: door=chrome_door.for_card((snapshot()['fb'].get(u) or {}).get('apply'))
        except ValueError: door=None
        except chrome_door.Unreachable as gone:
            if not gone.sure:                          # 設定檔讀不懂:判斷不了,卡不動
                return self._send(503,str(gone),'text/plain; charset=utf-8')
            failed=agent_swapped(u,str(gone))
            if failed:
                return self._send(404,str(gone)+f'。卡上沒改成要重填({failed}):重新整理看板,再按一次 👀。',
                                  'text/plain; charset=utf-8')
            return self._send(404,str(gone)+':按卡上的「▶ 讓 agent 重填這張」。','text/plain; charset=utf-8')
        if door is None:
            return self._send(503,'這次讀不到看板,等一下再按一次 👀。','text/plain; charset=utf-8')
        fd,out=tempfile.mkstemp(prefix='apply-live-',suffix='.png')
        os.close(fd)
        try:
            try:
                code=_run_then_stop([sys.executable,os.path.join(HERE,'apply_tab.py'),'shot','--url',u,'--board',STATE,'--out',out],
                                    door.live_timeout)
                ok=bool(u) and code==0 and os.path.isfile(out)
            except (OSError,subprocess.SubprocessError):   # 截圖程式開不起來:跟截不到同一條,下面照實說頁面不見了或接不上
                ok=False
            if ok:
                with open(out,'rb') as fh: body=fh.read()
                self.send_response(200); self.send_header('Content-Type','image/png')
                self.send_header('X-Refresh',str(door.live_refresh))
                self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
            elif page_gone(u):
                self._send(404,'那一頁已經不在了(agent 的 Chrome 關掉或重開過)。卡上已改成要重填:按卡上的「▶ 讓 agent 重填這張」。',
                           'text/plain; charset=utf-8')
            else:
                # 程序還是填好那時候的那一個:頁面應該還在,只是這次接不上(外掛一時斷線這類),不叫他重填
                self._send(503,'這次接不上 agent 的 Chrome 裡的那一頁,頁面應該還在。等一下再按一次 👀。',
                           'text/plain; charset=utf-8')
        finally:
            with contextlib.suppress(FileNotFoundError):
                os.remove(out)

    def do_POST_iv_pack(self):
        """「預覽、匯出面試資料」:把這場的四份合成一個 PDF。排版會寫進資料夾的 面試備忘/(同公司同職稱的兩場共用檔名)、
        開瀏覽器印,所以只收 POST;排好的留在記憶體(最近幾份),回的編號給 GET /api/iv/pack/<編號> 預覽、下載。"""
        import iv_pack, markdown_pdf, uuid
        body=self._json_body()
        if body is None: return
        job=str(body.get('job') or '')
        snap=snapshot()
        try:
            pdf=iv_pack.pack_bytes(snap['parts']['data'],snap['fb'],job,cf.HOME)
        except StopIteration:
            return self._json(404,{'ok':False,'msg':'沒有這一場'})
        except (markdown_pdf.RenderError,ValueError) as e:
            return self._json(500,{'ok':False,'msg':'四份合不起來:%s'%e})
        key=uuid.uuid4().hex
        with _PACKS_LOCK:
            _PACKS[key]=pdf
            while len(_PACKS)>PACKS_KEPT: del _PACKS[next(iter(_PACKS))]   # dict 照放進去的順序,先刪最舊的
        return self._json(200,{'ok':True,'id':key})

    def _do_POST(self):
        if self._foreign(True) or self._bad_length(): return
        if self.path=='/api/update/check':   # 他按「現在檢查」:當場問遠端,不等每小時那一次
            return self._json(200,update_status(force=True))
        if self.path=='/api/live/shot':
            return self.do_POST_live_shot()
        if self.path=='/api/iv/pack':
            return self.do_POST_iv_pack()
        if self.path=='/api/source-sync':
            # 打開看板、切回看板分頁時頁面送來:比對一次原稿,變了就在背景先建(以前掛在 GET / 和 /api/rev?sync=1)
            trigger_source_sync()
            return self._json(200,{'ok':True})
        if self.path=='/api/live':
            body=self._json_body()
            if body is None:return
            u=body.get('u') or ''
            # 每張卡一個工作區:只擋 agent 正在處理的那一張,別張照樣能接手
            ast=run_status('apply')
            if ast.get('running') and _apply_has(ast,u):
                return self._json(409,{'ok':False,'msg':'Agent 正在處理這一張,等它停下再接手'})
            import chrome_door, delivery_state as ds
            m=snapshot()['fb'].get(u) or {}
            if not (m.get('apply') or {}).get('workspace'):
                return self._json(200,{'ok':True,'handoff':False})
            try:
                door=chrome_door.for_card(m.get('apply'))
                if ds.state(m)!='stuck' and not door.held_by_user():     # 已經在他手上的頁截不到,帶他過去(#767)
                    return self._json(200,{'ok':True,'handoff':False})
                receipt=door.hand_off()
            except (chrome_door.Unreachable,chrome_door.NotNow) as e:
                if ds.state(m)!='stuck': return self._json(200,{'ok':True,'handoff':False})   # 截圖那條路會照實說原因、該重填的改成重填
                return self._json(503,{'ok':False,'msg':str(e)})
            return self._json(200,{'ok':True,'handoff':True,'shown':(receipt or {}).get('shown'),
                                  'page':(receipt or {}).get('page'),'site':(receipt or {}).get('site'),
                                  'msg':'已交給你接手這張卡的頁面;處理完按「修改」繼續'})
        if self.path=='/api/settings' or self.path.startswith('/api/settings/'):
            return self.do_POST_settings()
        if self.path=='/api/pr-previews':
            import pr_preview
            if not (is_real() and pr_preview.enabled()):
                return self._json(404,{'ok':False,'msg':'沒有這個功能'})
            body=self._json_body()
            if body is None: return
            n=body.get('number')
            if not isinstance(n,int) or isinstance(n,bool) or body.get('op') not in ('open','close'):
                return self._json(400,{'ok':False,'msg':'不知道要做什麼'})
            if body['op']=='close':
                pr_preview.close_preview(n)
                return self._json(200,{'ok':True,'state':'off'})
            try: return self._json(200,{'ok':True,**pr_preview.open_preview(n)})
            except ValueError as e: return self._json(400,{'ok':False,'msg':str(e)})
            except (RuntimeError,OSError,subprocess.TimeoutExpired) as e:
                return self._json(502,{'ok':False,'msg':str(e)[:300]})
        if self.path=='/api/update':
            if not is_real():return self._json(400,{'ok':False,'msg':'副本不更新'})
            r=_perform_update()
            return self._json(409 if r.get('skipped') else 200 if r.get('ok') else 400,r)
        if self.path=='/api/bank':
            return self.do_POST_bank()
        if self.path=='/api/customize':
            body=self._json_body()
            if body is None: return
            import customize as cu
            if body.get('op')=='accept':
                ok,msg=cu.accept(str(body.get('url') or ''),str(body.get('item') or ''),board=STATE)
                if ok:trigger_build()
            elif body.get('op')=='reject':
                ok,msg=cu.reject(str(body.get('url') or ''),str(body.get('item') or ''),body.get('feedback'),board=STATE)
            elif body.get('op')=='clear':
                ok,msg=cu.clear(str(body.get('url') or ''),str(body.get('item') or ''),board=STATE)
                if ok:trigger_build()
            else:
                return self._json(400,{'ok':False,'msg':'不知道要做什麼'})
            return self._json(200 if ok else 400,{'ok':ok,'msg':msg})
        kind=self.path[len('/api/run/'):] if self.path.startswith('/api/run/') else ''
        act=''
        if '/' in kind: kind,act=kind.split('/',1)
        if kind in RUNS and act:
            code,st=control_run(kind,act)
            self._json(code,dict(st,ok=code==200)); return
        if self.path!='/api/save' and kind not in RUNS:
            self._send(404,'not found','text/plain; charset=utf-8'); return
        if kind:
            args=self._json_body()   # 讀不懂就回 400:不當成沒帶參數照跑,該只跑一張的會變成全部都跑
            if args is None: return
            code,st=start_run(kind,args)
            self._json(code,dict(st,ok=code==200)); return
        try:
            body=json.loads(self.rfile.read(int(self.headers.get('Content-Length','0'))).decode('utf-8'))
            if not isinstance(body,dict) or not isinstance(body.get('cmds'),list):
                # 看板只送指令:送整份標記的是還開著的舊版分頁,照它存會把別處的新改動蓋掉
                self._json(409,{'ok':False,'err':'stale','msg':'這個分頁的程式是舊版,請重新整理再存'}); return
            cmds=body['cmds']
            client_id,save_seq=body.get('client_id'),body.get('save_seq')
            if (client_id is not None or save_seq is not None) and not (
                    isinstance(client_id,str) and 0<len(client_id)<=128 and
                    type(save_seq) is int and 0<save_seq<=9007199254740991):
                self._json(400,{'ok':False,'msg':'存檔身分或順序無效，請重新整理再試'}); return
            got={}
            rejected=write_fb(cmds,got,client_id,save_seq)
            sets=[c.get('set') for c in cmds if isinstance(c,dict) and isinstance(c.get('set'),dict)]
            # 有卡進待你決定/可投遞、或換了要寄的檔(履歷、語言、自己的檔)→ 背景生可投遞包(single-flight),使用者不用再等人建。
            # 換檔不建的話,夾子裡一直是舊的那一份,自動重填就拿它去傳(#448);接著要跑的填表會先等這一輪建完(_source_preflight)
            import delivery_state as ds
            if any(x.get('app') in ('ready','ship') or any(k in x for k in ds.SWAP_FIELDS) for x in sets):
                trigger_build()
            if PILOT and (any(isinstance(c,dict) and (c.get('ev') or 'back' in c or c.get('u')=='__auto__') for c in cmds)
                          or any(x.get('app') in ('prep','ready','ship') for x in sets)):
                PILOT.kick()
            with _BUILD_LOCK: building=_build_state['running']
            # 有變動的那幾份的新下一步;動到常用答案、封鎖這類整份的資料就每一張都重算
            touched=set(got.get('cards',{}))
            self._json(200,{'ok':True,'building':building,'rejected':rejected,'cards':got.get('cards',{}),'undo':got.get('undo',[]),
                            'next':next_steps(snapshot(),None if any(k.startswith('__') for k in touched) else touched),
                            'save_order':got.get('save_order')})
        except bd.BoardError:
            raise
        except Exception as e:  # noqa: BLE001 — 存檔失敗的原因照實回給看板(存檔列顯示沒存成)
            self._json(400,{'ok':False,'err':str(e)})
    def log_message(self,*a): pass  # 安靜

def resolve_hosts(arg):
    """一律綁 127.0.0.1 與 ::1(純本機迴環,不經過網路卡),再加上 Tailscale IP 給手機連。
    localhost 這條是給本機瀏覽器用的:裸 IP 的 origin 拿不到「永久允許這個站」,
    每個動作都要重按一次權限;localhost 是瀏覽器認得的固定站名,授權一次就記住。
    仍然絕不綁 0.0.0.0:那會把你的求職資料攤給同 Wi-Fi 的陌生人。"""
    if arg in ('0.0.0.0','::'):
        sys.exit('拒絕綁 '+arg+':會把你的求職資料暴露給同 Wi-Fi/LAN 的陌生人。要對外只綁 Tailscale IP。')
    hosts=['127.0.0.1','::1']
    if arg=='auto':
        ip=tailscale_ip()
        if ip:
            hosts.append(ip)
        else:
            print('⚠ 抓不到 Tailscale IP,只綁 localhost(手機連不到)。開 Tailscale 再重起。')
    elif arg not in ('127.0.0.1','::1'):
        hosts.append(arg)
    return hosts

def sandbox_home():
    """副本(沙箱、截圖、介面檢查、測試)用的暫存資料夾:設定頁的改動與上傳寫進這裡,不碰真的設定。
    設定、偏好筆記、網站筆記、客製 skill,以及設定裡每份履歷與附件指到的檔都複製一份(是複製不是連結:
    副本上傳、改檔寫的都是這一份,原檔一個位元組都不動)。以前沒帶履歷檔,副本上找缺會要你貼上履歷內容、
    設定頁顯示開始前 0/1、每份履歷都標找不到檔案。可投遞夾那些建置產物不複製(幾百 MB,副本用不到)。"""
    import tempfile
    tmp=tempfile.mkdtemp(prefix='jobsalvo-sandbox-home-')
    try:
        home=os.path.realpath(cf.HOME)

        def keep(src, rel):
            # 副本保留設定中的相對路徑；來源可由資料夾內的連結指向外部原稿，目的地只能在新副本內。
            dst=os.path.abspath(os.path.join(tmp,rel))
            if not os.path.isfile(src) or os.path.commonpath((tmp,dst))!=tmp:
                return
            os.makedirs(os.path.dirname(dst),exist_ok=True); shutil.copy2(src,dst)   # 只複製內容,不連回原檔
        for f in (os.path.join(cf.HOME,cf.NAME),cf.PREFS,cf.PREFERENCE_NOTE,
                  os.path.join(cf.HOME,'website-notes.json'),os.path.join(cf.HOME,'platform-notes.json'),
                  cf.APPLY_RULES,os.path.join(cf.HOME,'resume.md'),os.path.join(cf.HOME,'.resume-paste.md'),
                  os.path.join(cf.HOME,'profiles.json'),
                  os.path.join(cf.RESEARCH,'judged-no.jsonl')):   # 判過不送的紀錄:副本看板也要列得出來(J-24)
            if os.path.commonpath((home,os.path.realpath(f)))==home:
                keep(f,os.path.relpath(os.path.realpath(f),home))
        import settings_api as sa
        def keep_skill(rel):
            if isinstance(rel,str) and rel.startswith('custom/skills/'):
                src=sa.safe_rel(rel)
                if src: keep(src,rel)
        for item in sa.skill_files():
            keep_skill(item['path'])
        for skill in ((cf.C.get('research') or {}).get('skills') or {}).values():
            keep_skill(skill)
        for kind in ('resumes','attachments'):
            for item in (cf.C.get('resume') or {}).get(kind) or []:
                keep_skill((item or {}).get('skill'))
                for field in ('files','styles'):
                    for rel in ((item or {}).get(field) or {}).values():
                        rel=str(rel or '')
                        src=sa.safe_rel(rel,allow_external_symlink=True)
                        if src: keep(src,rel)
        return tmp
    except BaseException:
        shutil.rmtree(tmp,ignore_errors=True)
        raise


def main():
    global STATE,RUNNING_VERSION
    if os.environ.get('JOBSALVO_LAUNCHD')=='1':
        import shell_env
        shell_env.adopt()   # launchd 不讀 shell 設定:agent 的登入位置、PATH 從登入 shell 補上(#384)
    ap=argparse.ArgumentParser()
    ap.add_argument('--port',type=int,default=cf.PORT)
    ap.add_argument('--host',default='auto',help='auto=127.0.0.1 ＋ ::1 ＋ Tailscale IP(預設,安全);或指定 IP。禁 0.0.0.0')
    ap.add_argument('--state',default=cf.LIVE)
    ap.add_argument('--sandbox-home',default='',help=argparse.SUPPRESS)
    a=ap.parse_args(); STATE=os.path.abspath(a.state); SERVING[0]=True
    first_run(STATE)
    tmp=None; srvs=[]; previous_sigterm=None
    try:
        if not is_real():
            tmp=os.path.abspath(a.sandbox_home) if a.sandbox_home else sandbox_home()
            def stop_sandbox(_sig,_frame):
                raise SystemExit(0)
            previous_sigterm=signal.getsignal(signal.SIGTERM)
            signal.signal(signal.SIGTERM,stop_sandbox)
            os.environ['JOBSALVO_HOME']=tmp; cf.reload(tmp)
        hosts=resolve_hosts(a.host)
        for h in hosts:
            try:
                server=IPv6ThreadingHTTPServer if ':' in h else ThreadingHTTPServer
                srvs.append(server((h,a.port),H))
            except OSError as error:
                if h == '::1' and error.errno in (errno.EAFNOSUPPORT, errno.EADDRNOTAVAIL,
                                                   errno.EPROTONOSUPPORT):
                    print('⚠ 這台機器沒有可用的 IPv6 loopback,略過 ::1。')
                    continue
                raise
        migrate_marks(STATE)   # 舊資料寫回成現在的樣子:自動流程第一次盤點、頁面第一次載入之前
        if is_real():
            cf.upgrade_file()          # 設定檔裡現在不用的舊設定寫回拿掉
            import sync_records
            if why:=sync_records.upgrade_file():
                print('⚠ 平台履歷登記表的舊清單沒有清:'+why)
        if is_real(): tell_unsent()   # 副本上的確認不是這個看板收的,不講
        start_pilot()  # 所有埠先綁好，首次盤點仍在開始接受 HTTP 前完成
        threading.Thread(target=_collect_workspaces,daemon=True).start()
        RUNNING_VERSION=code_version()
        launchd=os.environ.get('JOBSALVO_LAUNCHD')=='1'
        if launchd and is_real(): _resume_deferred_build()
        threading.Thread(target=_watch,args=(srvs,RUNNING_VERSION,launchd),daemon=True).start()
        if launchd and is_real():
            threading.Thread(target=_automatic_update_loop,daemon=True).start()
            import board_words   # 開發者親手送過第一次才會更新(#762)
            threading.Thread(target=board_words.keep_pushed,args=(STATE,threading.Event()),daemon=True).start()
        for h in hosts:
            if h == '::1' and not any(server.server_address[0] == h for server in srvs):
                continue
            shown_host='localhost' if h=='127.0.0.1' else f'[{h}]' if ':' in h else h
            print(f'看板 server 起在 http://{shown_host}:{a.port}  (狀態檔 {STATE})')
        for s in srvs[1:]:
            threading.Thread(target=s.serve_forever,daemon=True).start()
        srvs[0].serve_forever()
    finally:
        if previous_sigterm is not None:
            signal.signal(signal.SIGTERM,previous_sigterm)
        for server in srvs:
            server.server_close()
        if PILOT is not None:
            PILOT.stop()   # 等自動流程正在跑的那一次寫完,再刪副本資料夾
        _drop_own_pidfile()
        if tmp:
            # 派出去的子行程(準備、填表、查回音…)先停下、等它結束,沒有人還在寫,一次刪乾淨
            for p in [x for x in _PROC.values() if x and x.poll() is None]:
                p.terminate()
                with contextlib.suppress(subprocess.TimeoutExpired): p.wait(timeout=10)
            if not a.sandbox_home:       # 開副本的人給的資料夾他還要用(看板檢查換埠會再開一次),由他自己收
                shutil.rmtree(tmp,ignore_errors=True)
                if os.path.exists(tmp):
                    print('副本的暫存資料夾刪不掉,要手動清:'+tmp,file=sys.stderr)
    if launchd and code_version()!=RUNNING_VERSION:
        raise SystemExit(75)

if __name__=='__main__': main()
