"""他看得懂的語言那份原始履歷改了、別的語言沒改:看板與那張卡都說還沒跟上,同步和投遞照常(#552)。"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from _env import use_home  # noqa: E402
import form_record  # noqa: E402
import next_step  # noqa: E402
import resume_langs  # noqa: E402

URL = 'https://jobs.example/1'
BEHIND = '中文原始履歷改過，英文原始履歷還沒跟上'


class LangBehind(unittest.TestCase):
    def setUp(self):
        use_home(self, resume={'langs': ['zh', 'en'], 'read_lang': 'zh', 'resumes': [
            {'id': 'main', 'name': '主履歷', 'files': {'zh': 'resume/zh.md', 'en': 'resume/en.md'}}]})
        self.write(zh='中文第一版', en='English v1')
        self.assertEqual(resume_langs.all_behind(), {})     # 第一次只記下來,沒有基準不標

    def write(self, **texts):
        for lang, text in texts.items():
            path = os.path.join(self.home, 'resume', f'{lang}.md')
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as out:
                out.write(text)

    def said(self):
        return [row['msg'] for row in resume_langs.all_behind().values()]

    def card(self, lang):
        fb = {URL: {'app': 'ship', 'ds': 'parked', 'resume_id': 'main', 'lang': lang, 'apply': {}}}
        return next_step.card(fb, URL, job={'id': URL}), form_record.ship_blocked(fb, {'id': URL}, {})

    def test_only_the_language_left_behind_is_flagged_until_it_is_edited_or_he_says_it_is_fine(self):
        self.write(zh='中文第二版')
        self.assertEqual((self.said(), self.said()), ([BEHIND], [BEHIND]))      # 再看一次還在
        self.write(en='English v2')
        self.assertEqual(self.said(), [])
        self.write(zh='中文第三版', en='English v3')
        self.assertEqual(self.said(), [])
        self.write(zh='中文第四版')
        self.assertEqual(resume_langs.behind('main', 'en', accept=True), '')       # 按「英文不用改」
        self.assertEqual(self.said(), [])

    def test_the_card_that_would_send_it_says_so_and_is_not_held_back(self):
        _view, before = self.card('en')
        self.write(zh='中文第二版')
        (english, gate), (chinese, _gate) = self.card('en'), self.card('zh')
        self.assertIn('⚠ ' + BEHIND, json.dumps(english['view'], ensure_ascii=False))
        self.assertNotIn(BEHIND, json.dumps(chinese['view'], ensure_ascii=False))
        self.assertEqual(gate, before)

    def test_a_broken_record_is_said_and_kept(self):
        path = os.path.join(self.home, 'resume-lang-sync.json')
        with open(path, 'w', encoding='utf-8') as out:
            out.write('{broken')
        self.assertIn('讀不出', self.said()[0])
        with open(path, encoding='utf-8') as source:
            self.assertEqual(source.read(), '{broken')


if __name__ == '__main__':
    unittest.main()
