"""把題庫的舊題掛到另一場面試(#868):內容、還用在哪幾場、寫著別家公司的地方,指令自己講,不靠 agent 另外去查。"""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'tools')))
import interview_bank as ib
import iv

MOON, STAR = 'https://jobs.example/moon', 'https://jobs.example/star'


def _data():
    bank = ib.apply({}, 'put', {'id': 'why', 't': '為什麼想來', 'cat': '職涯方向與動機', 'ask': '月球光學為什麼吸引你?',
                                'ref': '月球光學的職缺寫了夜班津貼。', 'script': '我喜歡做鏡頭。'})
    bank = ib.apply(bank, 'link', {'src': 'guess', 'why': '職缺寫的'}, 'why', MOON)
    return {'jobs': [{'id': MOON, 'company': '月球光學股份有限公司', 'title': '工程師'},
                     {'id': STAR, 'company': '星塵科技', 'title': '工程師'}], 'bank': bank}


class ReuseTest(unittest.TestCase):
    def iv(self, *argv):
        """跑一次 iv.py,看板換成 self.data;回 (印出來的字, 離開碼)。"""
        def set_data(change):
            change(self.data, {})
        out, code = io.StringIO(), 0
        with mock.patch.object(iv.bd, 'load', side_effect=lambda: {'data': self.data, 'fb': {}}), \
                mock.patch.object(iv.bd, 'set_data', side_effect=set_data), mock.patch.object(iv.ib, 'export_file'), \
                mock.patch('folder_history.note_saved'), mock.patch.object(sys, 'argv', ['iv.py', *argv]), \
                contextlib.redirect_stdout(out):
            try:
                iv.main()
            except SystemExit as stop:
                code = stop.code
        return out.getvalue(), code

    def setUp(self):
        self.data = _data()

    def test_linking_an_old_question_shows_what_it_says_and_whose_interview_it_was_written_for(self):
        out, _ = self.iv('link', '星塵科技', '為什麼想來', '--src', 'guess', '--why', '常見題')
        for words in ('月球光學為什麼吸引你?', '夜班津貼', '我喜歡做鏡頭。', '月球光學股份有限公司 工程師'):
            self.assertIn(words, out)
        self.assertIn('寫著別場面試的公司「月球光學」', out)

    def test_check_lists_content_about_another_company_until_this_interview_gets_its_own(self):
        self.iv('link', '星塵科技', '為什麼想來', '--src', 'guess', '--why', '常見題')
        out, code = self.iv('check')
        self.assertIn('「為什麼想來」寫著別場面試的公司「月球光學」,用在:星塵科技 工程師', out)
        self.assertEqual(code, 0)       # 提醒,不算不合規則
        with tempfile.TemporaryDirectory() as folder:
            for name, text in (('ask', '你為什麼想來?'), ('ref', '星塵的職缺原文。')):
                with open(os.path.join(folder, name), 'w', encoding='utf-8') as target:
                    target.write(text)
            self.iv('variant', '星塵科技', '為什麼想來', '--ask-file', os.path.join(folder, 'ask'),
                    '--ref-file', os.path.join(folder, 'ref'))
        self.assertNotIn('寫著別場', self.iv('check')[0])
        here = ib.to_form(ib.effective(ib.normalize(self.data['bank']), STAR, 'why'))
        there = ib.to_form(ib.effective(ib.normalize(self.data['bank']), MOON, 'why'))
        self.assertEqual((here['ask'], here['ref'], here['script']), ('你為什麼想來?', '星塵的職缺原文。', '我喜歡做鏡頭。'))
        self.assertEqual((there['ask'], there['ref']), ('月球光學為什麼吸引你?', '月球光學的職缺寫了夜班津貼。'))

    def test_an_english_company_name_inside_another_word_is_not_a_mention(self):
        self.data['jobs'][0]['company'] = 'Arm'
        self.data['bank'] = ib.apply(ib.apply({}, 'put', {'id': 'q', 't': '警報', 'script': 'The alarm rings.'}),
                                     'link', {'src': 'guess', 'why': 'x'}, 'q', MOON)
        self.iv('link', '星塵科技', '警報', '--src', 'guess', '--why', 'x')
        self.assertNotIn('寫著別場', self.iv('check')[0])


if __name__ == '__main__':
    unittest.main()
