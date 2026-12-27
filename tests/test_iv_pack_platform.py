"""「印出四份」的平台履歷那一格(#736):用同步、填表時程式拍過的平台頁面,只取投遞那天以前的;拿不到就寫原因。"""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'tools')))
import _env  # noqa: E402,F401  測試跑在暫存資料夾
import config as cf
import evidence
import iv_pack
import profile_registry
import sync_records

JOB = 'https://www.board.example/job/1'
PAGE = 'https://pda.board.example/profile?vno=1'
OLD, NEW = '20261020-090000-000001-sync-a', '20261110-090000-000001-sync-a'


class PlatformSlotTest(unittest.TestCase):
    def setUp(self):
        self.home = self.enterContext(tempfile.TemporaryDirectory())
        self.addCleanup(cf.reload, cf.HOME)
        self.enterContext(mock.patch.dict(os.environ, JOBSALVO_HOME=self.home))
        cf.reload(self.home)
        rows = []
        for round_id in (OLD, NEW):
            folder = os.path.join(evidence.flow_dir('sync'), round_id)
            os.makedirs(folder)
            with open(os.path.join(folder, 'snap-after.png'), 'wb') as target:
                target.write(round_id.encode())
            rows.append({'evidence': round_id, 'pages_compared': [
                {'page_url': 'https://pda.board.example/other', 'after_shot': f'{round_id}/snap-other.png'},
                {'page_url': PAGE, 'after_shot': f'{round_id}/snap-after.png'}]})
        profile_registry.save({'board.example': {'zh/main': {'read': PAGE, 'edit': PAGE, 'sync_visuals': rows}}})
        self.card = {'app': 'sent', 'oc': 'iv', 'sent_v': 'zh-main', 'sent_at': '2026-11-02'}

    def slot(self):
        """這一格排出來的那一頁:(頁上的字, 頁上那張圖的內容)。"""
        def page(text, work, _name, *_style):
            shots = [open(os.path.join(work, f), 'rb').read() for f in os.listdir(work) if f.endswith('.png')]
            return text, b''.join(shots).decode()
        with tempfile.TemporaryDirectory() as work, mock.patch.object(iv_pack, '_page', side_effect=page):
            return iv_pack.platform_pdf({'id': JOB, 'target': '工程師 · 月球光學'}, {JOB: self.card}, work, self.home)

    def test_the_last_capture_before_the_application_fills_the_slot(self):
        body, shot = self.slot()
        self.assertIn('平台履歷:board.example', body)
        self.assertEqual(shot, OLD)
        self.assertIn('2026-10-20', body)
        self.assertIn('2026-11-02', body)

    def test_clearing_old_sync_lists_keeps_the_capture_from_before_the_application(self):
        # #608 清登記表和 #736 各自都對,合在一起時清掉的正是投遞前那一次
        registry = profile_registry.load()
        entry = registry['board.example']['zh/main']
        entry['sync_version'] = NEW
        gone = [dict(row, evidence=f'20260101-090000-0000{n:02}-sync-a') for n in range(40) for row in entry['sync_visuals'][:1]]
        entry['sync_visuals'] = gone + [dict(row, before_pages={'p': {'page': {'url': PAGE, 'text': '長' * 5000}}})
                                        for row in entry['sync_visuals'] for _again in range(3)]
        profile_registry.save(registry)
        self.assertEqual(sync_records.upgrade_file(), '')
        self.assertEqual(self.slot()[1], OLD)
        self.assertEqual([row['evidence'] for row in profile_registry.load()['board.example']['zh/main']['sync_visuals']],
                         [OLD, NEW, NEW, NEW])

    def test_a_pdf_somebody_put_in_the_slot_wins(self):
        given = os.path.join(self.home, 'given.pdf')
        with open(given, 'wb') as target:
            target.write(b'%PDF-1.4')
        self.assertEqual(self.slot()[1], OLD)
        self.assertEqual(iv_pack.put(JOB, given, self.home), self.slot())

    def test_an_empty_slot_says_why(self):
        for change, why in (({'sent_at': '2026-10-01'}, '2026-10-01 以前沒有拍過'), ({'sent_v': 'zh-another'}, '沒有登記'),
                            ({'sent_v': ''}, '沒記下寄出的是哪一份'), ({'sent_at': ''}, '沒記下是哪天投的'),
                            ({'apply': {'delivery': {'method': 'direct_upload'}}}, '直接上傳')):
            with self.subTest(why=why):
                before, self.card = self.card, {**self.card, **change}
                body, shot = self.slot()
                self.card = before
                self.assertEqual(shot, '')
                self.assertIn('平台履歷:尚未放入', body)
                self.assertIn(why, body)
                self.assertIn('tools/iv_pack.py', body)


if __name__ == '__main__':
    unittest.main()
