"""測試一律跑在暫存資料夾:先設 JOBSALVO_HOME 再 import 任何 tools,正式看板和資料碰都碰不到。"""
import json, os, sys, tempfile, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, '..', 'tools'))
if 'JOBSALVO_TEST_HOME' not in os.environ:
    os.environ['JOBSALVO_TEST_HOME'] = tempfile.mkdtemp(prefix='jobsalvo-test-')
    home = os.environ['JOBSALVO_TEST_HOME']
    ex = os.path.join(HERE, '..', 'examples')
    for n in ('prefs.md', 'apply-rules.md', 'resume.md'):
        shutil.copyfile(os.path.join(ex, n), os.path.join(home, n))
    with open(os.path.join(HERE, 'fixtures', 'jobsalvo.json'), encoding='utf-8') as source:
        settings = dict(json.load(source), paths={'tmp': os.path.join(home, 'tmp')})   # 另外開的行程也讀得到
    with open(os.path.join(home, 'jobsalvo.json'), 'w', encoding='utf-8') as target:
        json.dump(settings, target, ensure_ascii=False)
os.environ['JOBSALVO_HOME'] = os.environ['JOBSALVO_TEST_HOME']
# Tests always create their own target. Do not let an inherited agent board redirect writes.
os.environ.pop('AGENT_BOARD', None)
os.environ.pop('JOBSALVO_BOARD_ID', None)
# 副本(測試的假看板)的證據夾放這次測試的暫存,不留在共用的 /tmp/jobsalvo(#315)
os.environ['EVIDENCE_TMP'] = os.path.join(os.environ['JOBSALVO_TEST_HOME'], 'tmp')
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import config as _cf  # noqa: E402
# 進度檔、截圖放這次測試自己的暫存:預設的 /tmp/jobsalvo 整台機器共用,會讀到別輪、也會蓋到真的看板的(#771)
_cf.DEFAULTS['paths']['tmp'] = os.path.join(os.environ['JOBSALVO_TEST_HOME'], 'tmp')
_cf.reload(os.environ['JOBSALVO_HOME'])
import chrome_door as _cd  # noqa: E402
REAL_EGO_BIN = _cd.ego_bin
_cd.EGO_STATE = os.path.join(os.environ['JOBSALVO_TEST_HOME'], 'ego-local-state.json')
_cd.ego_bin = lambda: None  # 真 ego 是固定的機器路徑;單元測試只能顯式換入假的指令邊界。



def use_home(test, **overrides):
    """這個測試用一個假的資料夾當家目錄(test.tmp/home,裡面有 resume/):設定照預設值,
    overrides 逐段蓋過(例如 resume={'langs': ['zh']}),寫進 jobsalvo.json 並 reload。
    設好 test.tmp、test.home、test.settings;測試結束換回原本的家目錄、刪掉暫存。"""
    import copy
    from unittest import mock
    import config as cf
    test.tmp = test.enterContext(tempfile.TemporaryDirectory(prefix='jobsalvo-home-'))
    test.home = os.path.join(test.tmp, 'home')
    os.makedirs(os.path.join(test.home, 'resume'))
    test.settings = copy.deepcopy(cf.DEFAULTS)
    for key, value in overrides.items():
        test.settings[key].update(value)
    with open(os.path.join(test.home, cf.NAME), 'w', encoding='utf-8') as f:
        json.dump(test.settings, f, ensure_ascii=False)
    test.addCleanup(cf.reload, cf.HOME)
    test.enterContext(mock.patch.dict(os.environ, JOBSALVO_HOME=test.home))
    cf.reload(test.home)


def tiny_pdf(path, text='', pages=1):
    """寫一份合法的小 PDF(不靠套件):pages 頁,每頁一行 text(text 不同,內容就不同)。"""
    body = f'BT /F1 18 Tf 72 720 Td ({text}) Tj ET'.encode('ascii')
    kids = ' '.join(f'{4 + 2 * i} 0 R' for i in range(pages))
    objects = [b'<< /Type /Catalog /Pages 2 0 R >>', f'<< /Type /Pages /Kids [{kids}] /Count {pages} >>'.encode(),
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
    for i in range(pages):
        objects += [f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {5 + 2 * i} 0 R '
                    '/Resources << /Font << /F1 3 0 R >> >> >>'.encode(),
                    b'<< /Length %d >>\nstream\n' % len(body) + body + b'\nendstream']
    out, offsets = bytearray(b'%PDF-1.4\n'), []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out += b'%d 0 obj\n' % i + obj + b'\nendobj\n'
    xref = len(out)
    out += b'xref\n0 %d\n0000000000 65535 f \n' % (len(objects) + 1)
    out += b''.join(b'%010d 00000 n \n' % offset for offset in offsets)
    out += b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objects) + 1, xref)
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'wb') as f:
        f.write(out)


def multipart(fields=None, files=()):
    """組 multipart/form-data:fields 是一般欄位,files 是 (欄位, 檔名, 內容) 的清單(都當 PDF)。回 (內容, Content-Type)。"""
    boundary = 'jobsalvo-test-boundary'
    parts = [f'--{boundary}\r\nContent-Disposition: form-data; name="{n}"\r\n\r\n{v}\r\n'.encode()
             for n, v in (fields or {}).items()]
    parts += [f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"; filename="{name}"\r\n'
              'Content-Type: application/pdf\r\n\r\n'.encode() + content + b'\r\n' for field, name, content in files]
    parts.append(f'--{boundary}--\r\n'.encode())
    return b''.join(parts), f'multipart/form-data; boundary={boundary}'


def make_board(path, fb=None, jobs=(), data=None, sty=':root{--a:1}', app='/*app v1*/'):
    """寫一份測試用的假看板:data 給了就整份用它,不然是 {'jobs': jobs};fb 是標記(dict)。回 path。"""
    import json, board_doc
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(board_doc.assemble(sty, '<b id="stat-first">0</b>', '', data or {'jobs': list(jobs)},
                                   json.dumps(fb or {}, ensure_ascii=False), app))
    return path


def read_board(path):
    """看板檔讀出來拆好(data、fb 都在裡面)。好幾個測試檔各寫過一份一模一樣的,收在這。"""
    import board_doc
    with open(path, encoding='utf-8') as f:
        return board_doc._parse(f.read())


def read_fb(path):
    """看板上的標記(fb)。"""
    import json
    return json.loads(read_board(path)['fb'])


def evidence_rounds(url, board=None):
    """那張卡的每一輪證據夾(資料夾路徑),舊的在前。"""
    import evidence
    home = evidence.card_dir(url, board)
    try:
        return [os.path.join(home, n) for n in sorted(os.listdir(home)) if evidence.ROUND.match(n)]
    except OSError:
        return []


def evidence_events(round_dir):
    """一輪證據的事件,照時間排;寫到一半的那一行(當掉)不算。"""
    import contextlib, json, evidence
    out = []
    try:
        with open(os.path.join(round_dir, evidence.EVENTS), encoding='utf-8') as f:
            for line in f:
                with contextlib.suppress(ValueError):
                    out.append(json.loads(line))
    except OSError:
        return []
    return sorted(out, key=lambda e: (str(e.get('at')), e.get('n') or 0))

# 測試絕不能真的開 agent 的 Chrome(#275:漏 mock 的測試開了兩個有視窗的 Chrome,留在他的 Dock 上)。
# 單元測試不准碰真的 agent 瀏覽器:ego-browser 指令、把 ego lite 叫到前面(open -a ego lite),碰到就當場失敗。
import subprocess as _sp  # noqa: E402
import threading  # noqa: E402


# 訊號只准送給測試自己開的行程。假行程的 pid 是隨手寫的數字,機器上剛好有那個編號就會砍到別人(#883:在容器裡砍掉跑測試的外殼,整輪無聲中斷)。
_OURS = {os.getpid()}
_REAL_POPEN = _sp.Popen


def _only_our_processes(real):
    def guard(pid, sig):
        if pid not in _OURS:   # 我們開的行程再開的,也算:照行程表一層層往下找
            with _REAL_POPEN(['ps', '-A', '-o', 'pid=,ppid='], stdout=_sp.PIPE, text=True) as ps:
                table = [tuple(map(int, line.split())) for line in ps.communicate()[0].splitlines()]
            while more := {child for child, parent in table if parent in _OURS} - _OURS:
                _OURS.update(more)
        if pid not in _OURS:
            if threading.current_thread().name.endswith('mutmut-timeout-checker'):   # 突變工具對跑完的工人計時到了:照系統的說法回「已經不在」,丟別的錯它的計時就死了
                raise ProcessLookupError(pid)
            raise RuntimeError(f'單元測試不准對不是自己開的行程送訊號(pid {pid}):假行程要把送訊號的那一步換掉')
        return real(pid, sig)
    return guard


os.kill = _only_our_processes(os.kill)
os.killpg = _only_our_processes(os.killpg)


def _no_real_agent_browser(real):
    def guard(args, *a, **k):
        argv = [str(x) for x in (args if isinstance(args, (list, tuple)) else [args])]
        if (argv and os.path.basename(argv[0]) == 'ego-browser'
                and os.environ.get('JOBSALVO_EGO_INTEGRATION') != '1'):
            raise RuntimeError('單元測試不准呼叫真 ego:把外部指令換成假的回應')
        if argv[:1] == ['open'] and 'ego lite' in argv:
            raise RuntimeError('單元測試不准把 ego lite 叫到前面:把 subprocess.run mock 掉')
        got = real(args, *a, **k)
        if hasattr(got, 'pid'):
            _OURS.add(got.pid)
        return got
    return guard


_sp.run = _no_real_agent_browser(_sp.run)
_sp.Popen = _no_real_agent_browser(_sp.Popen)  # type: ignore[misc]
