#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
agent 不能繞過投遞狀態表直接改看板檔(#307):
  · 派出去的 agent 拿不到看板檔的位置,它用的小工具自己知道要改哪一份;
  · 小工具只收狀態表允許的事件;
  · 不經正常寫入改過的看板檔,下一次讀就被抓到、不照改過的內容做事;使用者自己在看板上改照常。

跑法(repo 根目錄):uv run pytest tests/test_board_guard.py
"""
import contextlib
import functools
import io
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import _env  # noqa: E402  測試跑在暫存資料夾
import agent_run as ar        # noqa: E402
import board_doc as bd        # noqa: E402
import board_server as bs     # noqa: E402
import config as cf           # noqa: E402

TOOLS = os.path.abspath(os.path.join(HERE, '..', 'tools'))
U = 'https://jobs.lever.co/acme/1'
K = 'a1b2c3d4'


make_board = functools.partial(_env.make_board, jobs=[{'id': U}])


def filling_fb():
    """一張正在填的卡,答案庫有一條他改了中文、英文待重翻的。"""
    return {U: {'app': 'ship', 'ds': 'running', 'apply': {'stage': 'fill', 'at': '2026-09-30T10:00:00'}},
            '__ans__': [{'k': K, 'q': 'Why us?', 'v': 'Old answer.', 'zh': '新的中文', 'tr': 1,
                         'at': '2026-09-01'}]}


# 假 agent:只用派它時拿到的環境,照 prompt 教的三條路改看板(記表單、寫回翻譯、回報問題)。
FAKE_AGENT = textwrap.dedent('''
    import json, os, subprocess, sys
    tools, work = sys.argv[1], sys.argv[2]
    with open(os.path.join(work, 'env.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(os.environ), f)
    fill = os.path.join(work, 'fill.json')
    with open(fill, 'w', encoding='utf-8') as f:
        json.dump({'platform': 'Lever', 'fields': [{'q': 'Name', 'value': 'Ann', 'src': 'rz'}]}, f)
    runs = [
        [sys.executable, os.path.join(tools, 'agent_report.py'), '--from', '代投', '--job', sys.argv[3],
         '這家要你本人登入'],
    ]
    for argv in runs:
        r = subprocess.run(argv, capture_output=True, text=True)
        sys.stdout.write(r.stdout + r.stderr)
        if r.returncode:
            sys.exit(r.returncode)
''')


class AgentHasNoBoardLocation(unittest.TestCase):
    def setUp(self):
        self.d = self.enterContext(tempfile.TemporaryDirectory(prefix='board-guard-'))
        self.copy = make_board(os.path.join(self.d, 'copy', 'board.html'), filling_fb())
        self.work = os.path.join(self.d, 'work')
        os.makedirs(self.work)
        self.script = os.path.join(self.d, 'fake_agent.py')
        with open(self.script, 'w', encoding='utf-8') as f:
            f.write(FAKE_AGENT)
        # 現行看板(暫存家目錄裡那一份):小工具要是找錯看板,就會寫到這裡
        self.made_live = not os.path.exists(cf.LIVE)
        if self.made_live:
            make_board(cf.LIVE, {})
        with open(cf.LIVE, encoding='utf-8') as f:
            self.live_before = f.read()

    def tearDown(self):
        if self.made_live:
            for p in (cf.LIVE, cf.LIVE + '.sha256', cf.LIVE + '.lock'):
                if os.path.exists(p):
                    os.remove(p)

    def launch(self, prompt='填這張'):
        argv = [sys.executable, self.script, TOOLS, self.work, U, K]
        with mock.patch.dict(os.environ, {'AGENT_BOARD': self.copy}), \
                mock.patch.object(ar, 'argv_for', return_value=(argv, cf.HOME)), \
                mock.patch.object(ar, 'prompt_stdin', return_value=''):
            proc = ar.launch(prompt, os.path.join(self.work, 'agent.log'), cf.HOME, board=self.copy)
        proc.wait(60)
        with open(os.path.join(self.work, 'agent.log'), encoding='utf-8') as f:
            log = f.read()
        self.assertEqual(proc.returncode, 0, log)

    def test_fake_agent_changes_the_card_without_knowing_where_the_board_is(self):
        self.launch()
        with open(os.path.join(self.work, 'env.json'), encoding='utf-8') as f:
            env = json.load(f)
        leaks = {k: v for k, v in env.items()
                 if self.copy in v or os.path.realpath(self.copy) in v or v.endswith('board.html')}
        self.assertEqual(leaks, {})
        fb = _env.read_fb(self.copy)
        self.assertEqual([x['msg'] for x in fb['__inbox__']], ['這家要你本人登入'])   # 回報
        with open(cf.LIVE, encoding='utf-8') as f:
            self.assertEqual(f.read(), self.live_before)                          # 現行看板沒被碰

    def test_a_prompt_that_names_the_board_file_is_not_sent(self):
        with self.assertRaises(ValueError):
            self.launch(prompt=f'改完寫回 {self.copy}')

    def test_fill_and_fix_prompts_do_not_name_the_board_file(self):
        import fill
        fb = filling_fb()
        fb[U]['form'] = {'plat': 'Lever', 'f': [{'q': 'Why us?', 'src': 'bank', 'k': K}], 'at': '2026-09-30'}
        for stage in ('fill', 'fix'):
            prompt = fill.brief(stage, U, {'id': U}, fb, '').render(workspace=1)
            self.assertIn('交件單格式(fill)', prompt)
            self.assertNotIn(self.copy, prompt)
            self.assertNotIn('--board', prompt)


def sneak(path, mutate):
    """不經正常寫入直接改看板檔(agent 自己開檔改的樣子)。"""
    with open(path, encoding='utf-8') as f:
        p = bd._parse(f.read())
    fb = json.loads(p['fb'])
    mutate(fb)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(bd.assemble(p['sty'], p['thdr'], p['tail'], p['data'], json.dumps(fb, ensure_ascii=False), p['app']))


def confirm_behind_the_back(fb):
    fb[U].update(ds='confirmed', approve={'at': '2026-09-30'})


class SneakedEditsAreCaught(unittest.TestCase):
    def setUp(self):
        self.d = self.enterContext(tempfile.TemporaryDirectory(prefix='board-guard-fp-'))
        self.board = make_board(os.path.join(self.d, 'board.html'), filling_fb())
        bd.set_fb(lambda fb: fb[U].__setitem__('s', 'like'), live=self.board)     # 正常寫過一次

    def test_the_next_program_write_stops_and_leaves_the_sneaked_file_alone(self):
        sneak(self.board, confirm_behind_the_back)
        with open(self.board, encoding='utf-8') as f:
            sneaked = f.read()
        seen = []
        with self.assertRaises(bd.Tampered) as caught:
            bd.set_fb(seen.append, live=self.board)
        self.assertEqual(seen, [])                             # 沒拿改過的內容做事
        self.assertIn('繞過', str(caught.exception))
        self.assertNotIn(self.d, str(caught.exception))        # 回報不帶看板檔的位置(agent 也會看到這句)
        with open(self.board, encoding='utf-8') as f:
            self.assertEqual(f.read(), sneaked)                # 也沒被蓋成「正常」的樣子
        with self.assertRaises(bd.Tampered):
            bd.set_data(lambda data, fb: None, live=self.board)

    def test_the_agent_tool_reports_it_and_changes_nothing(self):
        sneak(self.board, lambda fb: fb[U].__setitem__('n', '偷寫的'))
        r = subprocess.run([sys.executable, os.path.join(TOOLS, 'fill.py'), '--stage', 'fill', '--url', U,
                            '--board', self.board], env=ar.agent_env(self.board), capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('繞過', r.stderr)
        self.assertNotIn(self.d, r.stdout + r.stderr)
        self.assertNotIn('form', _env.read_fb(self.board)[U])

    def test_he_can_say_the_current_content_is_fine_but_an_agent_cannot(self):
        sneak(self.board, lambda fb: fb[U].__setitem__('n', '我自己用編輯器改的'))
        cli = [sys.executable, os.path.join(TOOLS, 'board_doc.py'), '--trust', self.board]
        r = subprocess.run(cli, env=ar.agent_env(self.board), capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        with self.assertRaises(bd.Tampered):
            bd.set_fb(lambda fb: None, live=self.board)
        env = {k: v for k, v in os.environ.items() if k not in ('AGENT_BOARD', bd.BOARD_ID)}
        r = subprocess.run(cli, env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        bd.set_fb(lambda fb: None, live=self.board)
        self.assertEqual(_env.read_fb(self.board)[U]['n'], '我自己用編輯器改的')


    def test_read_only_tools_do_not_act_on_a_sneaked_board(self):
        import board_marks, board_server, form_record, prefs
        sneak(self.board, confirm_behind_the_back)
        with self.assertRaises(bd.Tampered):
            prefs.load(self.board)
        self.assertIsNone(form_record.board_status(self.board))     # 讀不到驗收結果:核准一律擋
        self.assertEqual(board_marks.titles(self.board), {})        # 他被叫去看流水帳:照樣能看,只是不拿改過的內容當卡名
        self.assertIsNone(board_server.migrate_marks(self.board))   # 伺服器照樣起來講原因,不照改過的內容轉換


class OnlyLoadHandsOutASplitBoard(unittest.TestCase):
    def test_nobody_outside_board_doc_splits_board_text_itself(self):
        """拆好的看板只能從 bd.load / bd.load_doc 拿(先對指紋)。拆文字的那一步不對外:以前 parse 收文字,
        20 幾處自己 open 看板檔丟進去,指紋檢查就被跳過(#787)。外面一律不准碰 board_doc 底線開頭的名字,
        也不准自己照區塊標記切看板文字(bd.M1–M5、SUF、pre,或字面寫出 <script id="data-…">);
        只有看板伺服器拿 load_doc 讀到的原文算版本(snap_of)要用標記。"""
        import ast
        self.assertFalse(hasattr(bd, 'parse'))
        marks = {'M1', 'M2', 'M3', 'M4', 'M5', 'SUF', 'pre'}
        root = os.path.dirname(TOOLS)
        bad = []
        for base in (TOOLS, os.path.join(root, '.claude')):
            for folder, _dirs, files in os.walk(base):
                for name in files:
                    path = os.path.join(folder, name)
                    rel = os.path.relpath(path, root)
                    if not name.endswith('.py') or rel == os.path.join('tools', 'board_doc.py'):
                        continue
                    with open(path, encoding='utf-8') as f:
                        tree = ast.parse(f.read())
                    names = {a.asname or a.name for n in ast.walk(tree) if isinstance(n, ast.Import)
                             for a in n.names if a.name == 'board_doc'}

                    def is_board_doc(v):
                        if isinstance(v, ast.Name):
                            return v.id in names
                        return (isinstance(v, ast.Call) and ast.unparse(v.func) in ('__import__', 'importlib.import_module')
                                and [ast.unparse(a) for a in v.args[:1]] == ["'board_doc'"])

                    def off_limits(attr, fn):
                        hidden = attr.startswith('_') and not attr.startswith('__')
                        return hidden or (attr in marks and (rel, fn) != (os.path.join('tools', 'board_server.py'), 'snap_of'))

                    def walk(node, fn):
                        for c in ast.iter_child_nodes(node):
                            here = c.name if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef)) else fn
                            if ((isinstance(c, ast.Attribute) and is_board_doc(c.value) and off_limits(c.attr, here))
                                    or (isinstance(c, ast.ImportFrom) and c.module == 'board_doc'
                                        and any(off_limits(a.name, here) for a in c.names))
                                    or (isinstance(c, ast.Constant) and isinstance(c.value, str)
                                        and '<script id="data-' in c.value)):
                                bad.append(f'{rel}:{c.lineno}')
                            walk(c, here)
                    walk(tree, '')
        self.assertEqual(bad, [], '這些地方繞過 bd.load 自己拆看板文字:讀看板改用 bd.load(看板) / bd.load_doc(看板)')


class NormalWritesAreNotMistakenForSneaking(unittest.TestCase):
    def setUp(self):
        self.d = self.enterContext(tempfile.TemporaryDirectory(prefix='board-guard-ok-'))
        self.board = make_board(os.path.join(self.d, 'board.html'), filling_fb())

    def test_every_normal_writer_in_a_row(self):
        import apply_shell
        bd.set_fb(lambda fb: fb[U].__setitem__('s', 'like'), live=self.board)
        bd.set_data(lambda data, fb: data['jobs'].append({'id': U + '2'}), live=self.board)
        with contextlib.redirect_stdout(io.StringIO()):
            apply_shell.apply_to(self.board, ':root{--b:2}', '/*app2*/', '<b id="stat-first">0</b>')
        bd.set_fb(lambda fb: fb[U].__setitem__('s', 'meh'), live=self.board)
        self.assertEqual(_env.read_fb(self.board)[U]['s'], 'meh')

    def test_a_board_never_written_normally_is_trusted(self):
        """升級後第一次、剛複製出來的副本:還沒有指紋,照常用。"""
        sneak(self.board, lambda fb: fb[U].__setitem__('s', 'like'))
        bd.set_fb(lambda fb: fb[U].__setitem__('s', 'meh'), live=self.board)
        self.assertEqual(_env.read_fb(self.board)[U]['s'], 'meh')

    def test_an_empty_fingerprint_file_is_not_called_sneaking(self):
        open(self.board + '.sha256', 'w').close()
        bd.set_fb(lambda fb: fb[U].__setitem__('s', 'meh'), live=self.board)
        self.assertEqual(_env.read_fb(self.board)[U]['s'], 'meh')

    def test_copying_a_board_over_an_old_copy(self):
        other = make_board(os.path.join(self.d, 'other.html'), {U: {'s': 'like'}})
        bd.set_fb(lambda fb: None, live=other)
        bd.set_fb(lambda fb: None, live=self.board)
        bd.copy_board(self.board, other)                      # 沙箱那種:同一個位置一再複製
        bd.set_fb(lambda fb: fb[U].__setitem__('s', 'meh'), live=other)

    def test_a_crash_between_the_two_files_is_not_called_sneaking(self):
        bd.set_fb(lambda fb: None, live=self.board)
        real, calls = os.replace, []

        def replace(src, dst):                                 # 指紋先記好、看板檔還沒換上去就斷電
            calls.append(dst)
            if dst == self.board:
                raise OSError('斷電')
            return real(src, dst)
        with mock.patch.object(bd._os, 'replace', side_effect=replace):
            with self.assertRaises(OSError):
                bd.set_fb(lambda fb: fb[U].__setitem__('s', 'meh'), live=self.board)
        bd.set_fb(lambda fb: fb[U].__setitem__('s', 'like'), live=self.board)
        self.assertEqual(_env.read_fb(self.board)[U]['s'], 'like')


from test_board import HttpBase  # noqa: E402


class BoardPage(HttpBase):
    def test_his_own_saves_keep_working(self):
        u = next(iter(_env.read_fb(self.path)))
        for s in ('meh', 'like', 'dislike'):
            code, body, _h = self.req('/api/save', {'cmds': [{'u': u, 'set': {'s': s}}]})
            self.assertEqual(code, 200, body)
        self.assertEqual(self.req('/')[0], 200)
        self.assertEqual(_env.read_fb(self.path)[u]['s'], 'dislike')

    def test_an_upload_that_fails_on_the_server_is_answered_with_the_reason(self):
        """伺服器處理到一半出錯:照樣回話、講原因;以前直接斷線,畫面只有「Failed to fetch」(#894)。"""
        put = lambda: self.req('/api/file?path=resume/x.md', method='PUT', data='示範'.encode())  # noqa: E731
        with mock.patch('settings_api.put_file', side_effect=PermissionError(13, 'Permission denied')), \
                contextlib.redirect_stderr(io.StringIO()) as log:
            code, body, _h = put()
        self.assertEqual(code, 500)
        self.assertIn('Permission denied', json.loads(body)['msg'])
        self.assertIn('Traceback', log.getvalue())
        self.assertEqual(put()[0], 200)                                  # 下一次照常

    def test_a_poll_that_fails_on_the_server_is_not_mistaken_for_board_data(self):
        """輪詢的 GET 出錯回純文字:頁面讀不懂就當這次沒拿到,不會拿錯誤訊息換掉整份看板。"""
        with mock.patch.object(bs, 'snapshot', side_effect=OSError('disk')), contextlib.redirect_stderr(io.StringIO()):
            code, body, _h = self.req('/api/state')
        self.assertEqual(code, 500)
        with self.assertRaises(ValueError):
            json.loads(body)

    def test_uploading_or_deleting_after_a_sneaked_edit_says_so(self):
        u = next(iter(_env.read_fb(self.path)))
        self.req('/api/save', {'cmds': [{'u': u, 'set': {'s': 'meh'}}]})
        sneak(self.path, lambda fb: fb[u].__setitem__('s', 'grow'))
        for method, data in (('PUT', b'x'), ('DELETE', None)):
            code, body, _h = self.req('/api/file?path=resume/x.md', method=method, data=data)
            self.assertEqual((code, json.loads(body)['err']), (423, 'tampered'), method)

    def test_after_a_sneaked_edit_the_page_says_so_and_saving_stops(self):
        u = next(iter(_env.read_fb(self.path)))
        self.req('/api/save', {'cmds': [{'u': u, 'set': {'s': 'meh'}}]})
        sneak(self.path, lambda fb: fb[u].__setitem__('s', 'grow'))
        code, body, _h = self.req('/api/rev')                            # 頁面輪詢也知道
        self.assertEqual((code, json.loads(body)['err']), (423, 'tampered'))
        code, body, _h = self.req('/api/save', {'cmds': [{'u': u, 'set': {'s': 'like'}}]})
        self.assertEqual(code, 423)
        self.assertEqual(json.loads(body)['err'], 'tampered')
        self.assertIn('繞過', json.loads(body)['msg'])
        self.assertEqual(_env.read_fb(self.path)[u]['s'], 'grow')     # 沒照改過的內容再寫一次
        code, body, _h = self.req('/')
        self.assertEqual(code, 423)
        self.assertIn('繞過', body.decode('utf-8'))


class WritesAtTheSameTime(unittest.TestCase):
    def test_two_writers_of_one_file_do_not_trip_over_a_shared_temp_name(self):
        # 2026-10-07 同一程序同時派好幾隻 agent:固定的 .tmp 被另一個搬走,agent 啟動失敗「所有 Agent 都不能使用」
        import tempfile, threading
        d = tempfile.mkdtemp()
        path, errors = os.path.join(d, 'f'), []

        def write(i):
            try:
                for _ in range(100):
                    bd._put_file(path, str(i).encode())
            except Exception as e:  # noqa: BLE001 — 收集起來,下面一起看
                errors.append(e)
        threads = [threading.Thread(target=write, args=(i,)) for i in range(6)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        self.assertEqual(os.listdir(d), ['f'])


class BoardIdentity(unittest.TestCase):
    """派出去的 agent 只拿代號:同一份看板永遠同一個代號;代號對不到就停,不能默默改到現行看板。"""

    def test_same_board_same_id_and_a_stale_record_is_rewritten(self):
        d = self.enterContext(tempfile.TemporaryDirectory(prefix='board-id-'))
        board = make_board(os.path.join(d, 'board.html'), {})
        tok = bd.board_id(board)
        self.assertEqual(bd.board_id(board), tok)
        with open(os.path.join(bd._ids_dir(), tok), 'w', encoding='utf-8') as f:
            f.write('/somewhere/else.html')
        self.assertEqual(bd.board_id(board), tok)
        with mock.patch.dict(os.environ, {bd.BOARD_ID: tok}):
            self.assertEqual(bd.target(), os.path.realpath(board))

    def test_a_malformed_id_stops_instead_of_writing_the_live_board(self):
        with mock.patch.dict(os.environ, {bd.BOARD_ID: '../../etc'}):
            with self.assertRaises(SystemExit) as e:
                bd.target()
        self.assertIn('找不到這一輪的看板', str(e.exception))


class TrustByName(unittest.TestCase):
    def test_trust_takes_a_board_name_next_to_the_live_board(self):
        folder = os.path.dirname(bd.LIVE)
        os.makedirs(folder, exist_ok=True)
        board = make_board(os.path.join(folder, 'trust-by-name.html'), {U: {'s': 'like'}})
        self.addCleanup(lambda: os.path.exists(board) and os.remove(board))
        sneak(board, lambda fb: fb[U].__setitem__('n', '我自己改的'))
        env = {k: v for k, v in os.environ.items() if k not in ('AGENT_BOARD', bd.BOARD_ID)}
        r = subprocess.run([sys.executable, os.path.join(TOOLS, 'board_doc.py'), '--trust', 'trust-by-name.html'],
                           env=env, capture_output=True, text=True, cwd=tempfile.gettempdir())
        self.assertEqual(r.returncode, 0, r.stderr)
        bd.set_fb(lambda fb: None, live=board)
