# -*- coding: utf-8 -*-
"""公開鏡像同步前擋看板上的真實公司、地址、聯絡人(#762):看板服務列清單送出去,同一份清單在 CI 擋下要公開的檔。
公司、地址、人名都是虛構的。"""
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

import _env  # noqa: F401
import board_doc as bd
import board_words
import pr_preview

SCAN = os.path.join(_env.TOOLS, 'privacy_scan.py')
FAKE_GH = '''#!/bin/sh
case "$1 $2" in
  "repo view") echo ADMIN ;;
  "secret list") echo OTHER; [ -f "$FAKE_GH_SECRET" ] && echo PRIVATE_BOARD_WORDS; exit 0 ;;
  "secret set") echo "$3" >> "$FAKE_GH_LOG"; cat > "$FAKE_GH_SECRET" ;;
esac
'''


class BoardWordsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.board = os.path.join(self.tmp, 'board.html')
        self.secret, self.log = os.path.join(self.tmp, 'secret'), os.path.join(self.tmp, 'log')
        gh = os.path.join(self.tmp, 'gh')
        with open(gh, 'w', encoding='utf-8') as f:
            f.write(FAKE_GH)
        os.chmod(gh, 0o700)  # nosemgrep: python.lang.security.audit.insecure-file-permissions.insecure-file-permissions  暫存夾裡的假指令要能執行
        self.enterContext(mock.patch.dict(os.environ, {'PATH': self.tmp + os.pathsep + os.environ['PATH'],
                                                       'FAKE_GH_LOG': self.log, 'FAKE_GH_SECRET': self.secret}))
        self.enterContext(mock.patch.object(pr_preview, '_PERM', {}))
        self.enterContext(mock.patch.object(board_words, '_sent', None))
        self.save_board('月球甜點股份有限公司', 'Gate', 'Moonbeam Labs_月光實驗')

    def save_board(self, *companies):
        data = {'jobs': [{'id': f'https://jobs.example/{i}', 'target': '工程師', 'company': c} for i, c in enumerate(companies)],
                'bank': {'rounds': {'https://jobs.example/0': [
                    {'at': '2026-01-01', 'how': '現場', 'where': '月球市隕石區寧靜海路 7 號 3 樓', 'note': '聯絡窗口範小姐 00-1234567#8'}]}}}
        bd.write_doc(self.board, bd.assemble('', '<b id="stat-first">0</b>', '', data, '{}', ''))

    def pushed(self):
        """本人送過第一次之後,看板服務的背景工作跑一輪,回送進密鑰的清單檔。"""
        open(self.secret, 'a').close()
        return self.background()

    def background(self):
        stop = threading.Event()
        stop.set()
        board_words.keep_pushed(self.board, stop)
        return self.secret

    def tree(self, name, text):
        root = os.path.join(self.tmp, name)
        os.makedirs(root)
        with open(os.path.join(root, 'a.md'), 'w', encoding='utf-8') as f:
            f.write(text)
        subprocess.run(['git', 'init', '-q', root], check=True)
        subprocess.run(['git', '-C', root, 'add', 'a.md'], check=True)
        return root

    def scan(self, name, text, published='', message='乾淨的標題'):
        with open(os.path.join(self.tmp, 'words'), 'w', encoding='utf-8') as f:
            f.write('Doe\n')
        old = self.tree(name + '-published', published)
        return subprocess.run([sys.executable, SCAN, '--all', '--words', os.path.join(self.tmp, 'words'),
                               '--board-words', self.pushed(), '--published', old, '--message', message],
                              cwd=self.tree(name, text), capture_output=True, text=True)

    def test_a_real_company_address_or_contact_is_blocked_before_it_goes_public(self):
        for i, leak in enumerate(('python3 iv.py show 月球甜點', '在寧靜海路7號面試', '找範小姐', 'moonbeam labs', '電話 00-1234567')):
            with self.subTest(leak=leak):
                result = self.scan(f't{i}', '第一行\n' + leak + '\n')
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn('a.md:2', result.stdout)
        self.assertEqual(self.scan('message', '乾淨', message='改月球甜點那張').returncode, 1)

    def test_ordinary_words_and_names_already_public_pass(self):
        result = self.scan('clean', 'gate 是英文單字;範例科技是假的;支援 Moonbeam Labs\n', published='平台 Moonbeam Labs\n')
        self.assertEqual((result.returncode, result.stdout), (0, ''))

    def test_list_is_sent_again_only_after_the_board_changed(self):
        self.pushed()
        self.pushed()
        self.save_board('火星麵包')
        with open(self.pushed(), encoding='utf-8') as f:
            self.assertIn('火星麵包', f.read())
        with open(self.log, encoding='utf-8') as f:
            self.assertEqual(f.read().split(), ['PRIVATE_BOARD_WORDS'] * 2)

    def test_a_failed_update_is_reported_on_the_board(self):
        with open(os.path.join(self.tmp, 'gh'), 'w', encoding='utf-8') as f:
            f.write('#!/bin/sh\n[ "$1" = repo ] && echo ADMIN && exit 0\n[ "$2" = list ] && echo PRIVATE_BOARD_WORDS && exit 0\necho "HTTP 403" >&2; exit 1\n')
        self.pushed()
        inbox = lambda: json.loads(bd.load(self.board)['fb'])['__inbox__'][0]
        self.assertIn('HTTP 403', inbox()['msg'])
        self.assertFalse(inbox().get('done'))
        with open(os.path.join(self.tmp, 'gh'), 'w', encoding='utf-8') as f:
            f.write(FAKE_GH)
        self.pushed()                                    # 下一個小時更新成功:那一則自己收掉
        self.assertTrue(inbox().get('done'))

    def test_nothing_leaves_this_computer_until_the_owner_sends_the_first_list(self):
        self.assertFalse(os.path.exists(self.background()))
        self.assertGreater(board_words.push(self.board, first=True), 0)
        self.save_board('火星麵包')
        with open(self.background(), encoding='utf-8') as f:
            self.assertIn('火星麵包', f.read())

    def test_someone_who_cannot_push_the_development_repo_sends_nothing(self):
        with open(os.path.join(self.tmp, 'gh'), 'w', encoding='utf-8') as f:
            f.write('#!/bin/sh\n[ "$1" = repo ] && echo READ && exit 0\ntouch "$FAKE_GH_SECRET"\n')
        self.assertFalse(os.path.exists(self.background()))


if __name__ == '__main__':
    unittest.main()
