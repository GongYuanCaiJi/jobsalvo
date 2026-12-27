"""文件寫的 python3 沒裝第三方套件時,面試資料的指令照樣能用;真的沒裝好就停下來,不存一半(#750)。"""
import os, shutil, subprocess, sys, tempfile, unittest

import _env

BARE = getattr(sys, '_base_executable', sys.executable)      # 開 .venv 用的那個 python:沒有 markdown、pypdf


def run(tools, *argv):
    return subprocess.run([BARE, os.path.join(tools, argv[0]), *argv[1:]], capture_output=True, text=True, timeout=60)


@unittest.skipIf(subprocess.run([BARE, '-c', 'import markdown, pypdf'], capture_output=True).returncode == 0,
                 '這個 python 自己就有套件')
class BarePython(unittest.TestCase):
    def test_the_documented_command_works_without_the_packages(self):
        done = run(_env.TOOLS, 'iv_pack.py', '--help')
        self.assertEqual((done.returncode, done.stderr), (0, ''))

    def test_it_stops_before_saving_when_nothing_is_installed(self):
        with tempfile.TemporaryDirectory(prefix='no-venv-') as app:
            tools = os.path.join(app, 'tools')
            shutil.copytree(_env.TOOLS, tools)
            for script in ('iv.py', 'iv_sheet.py', 'iv_pack.py'):
                with self.subTest(script):
                    done = run(tools, script, '--help')
                    self.assertNotEqual(done.returncode, 0)
                    self.assertIn('uv sync', done.stderr)


if __name__ == '__main__':
    unittest.main()
