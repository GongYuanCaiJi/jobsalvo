"""測試之間互不影響(conftest.py:兩條都先看是不是乾淨的,再弄髒;不管誰先跑都要過),也不影響機器上別的行程(_env.py)。"""
import os
import pathlib
import signal
import subprocess
import sys
import tempfile
import unittest

import _env
import board_server
import config
import cut_tailor
import suggest_cats


class EveryTestStartsClean(unittest.TestCase):
    def clean_then_dirty(self):
        home = pathlib.Path(config.HOME)
        self.assertFalse((home / 'left').exists())
        self.assertNotEqual((home / 'prefs.md').read_text(encoding='utf-8'), 'left')
        (home / 'left').mkdir()
        (home / 'left' / 'file').write_text('left', encoding='utf-8')
        (home / 'prefs.md').write_text('left', encoding='utf-8')
        self.assertEqual((board_server._RESTART_AFTER_UPDATE, 'left' in board_server.QUEUED, hasattr(config, 'LEFT'),
                          'JOBSALVO_LEFT' in os.environ, 'left' in config.C['board']), (False,) * 5)
        board_server._RESTART_AFTER_UPDATE = True
        board_server.QUEUED['left'] = 1
        config.LEFT = 1
        config.C['board']['left'] = 1        # 裡面那一層也要放回去
        os.environ['JOBSALVO_LEFT'] = '1'

    def test_one(self):
        self.clean_then_dirty()

    def test_other(self):
        self.clean_then_dirty()


class ProgressFilesStayInTheTestHome(unittest.TestCase):
    def test_this_process_a_child_and_another_home_all_use_the_test_homes_tmp(self):
        """任務的進度檔放暫存資料夾:放在整台機器共用的 /tmp/jobsalvo,會讀到別輪留下的「查完」(#771)。"""
        own = pathlib.Path(os.environ['JOBSALVO_TEST_HOME'])
        child = subprocess.run([sys.executable, '-c', 'import config; print(config.TMP)'], cwd=pathlib.Path(config.__file__).parent,
                               capture_output=True, text=True, timeout=60, check=True).stdout.strip()
        here = config.TMP
        _env.use_home(self)
        for name, folder in (('這個行程', here), ('另開的行程', child), ('測試自己的家目錄', config.TMP),
                             ('準備履歷的進度檔', cut_tailor.SP), ('分類建議的進度檔', suggest_cats.SP)):
            with self.subTest(name):
                self.assertTrue(pathlib.Path(folder).is_relative_to(own), folder)


class SignalsOnlyReachOurOwnProcesses(unittest.TestCase):
    def test_a_strangers_process_is_refused_and_our_own_tree_is_not(self):
        for send, pid in ((os.kill, 1), (os.killpg, 1), (os.killpg, 0), (os.kill, -1)):
            with self.subTest(send=send, pid=pid), self.assertRaisesRegex(RuntimeError, '不是自己開的行程'):
                send(pid, 0)                                          # 0 只問在不在,守門壞掉也砍不到誰
        with subprocess.Popen(['/bin/sh', '-c', 'sleep 60 & echo $!; wait'], stdout=subprocess.PIPE, text=True,
                              start_new_session=True) as ours:
            grandchild = int(ours.stdout.readline())
            os.kill(grandchild, signal.SIGTERM)
            os.killpg(ours.pid, signal.SIGKILL)


class EveryWorkerHasItsOwnHome(unittest.TestCase):
    def test_two_workers_do_not_share_a_home(self):
        """真的開兩份 pytest 來跑,各把自己的家目錄寫下來:共用一個,一份寫檔就會弄紅另一份正在跑的測試。"""
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as seen:
            pathlib.Path(folder, 'test_home.py').write_text(
                'import os, pathlib\n'
                'def test_home():\n'
                f'    pathlib.Path({seen!r}, os.environ["PYTEST_XDIST_WORKER"]).write_text(os.environ["JOBSALVO_HOME"])\n', encoding='utf-8')
            env = {name: value for name, value in os.environ.items() if not name.startswith(('PYTEST_', 'JOBSALVO_', 'COVERAGE_'))}
            env['PYTHONPATH'] = str(pathlib.Path(__file__).parent)
            done = subprocess.run([sys.executable, '-m', 'pytest', '-q', '-n', '2', '--dist', 'each', '-p', 'no:cacheprovider', '-p', 'conftest', folder],
                                  env=env, capture_output=True, text=True, timeout=120, check=False)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            homes = {path.read_text(encoding='utf-8') for path in pathlib.Path(seen).iterdir()}
        self.assertEqual(len(homes), 2, homes)
