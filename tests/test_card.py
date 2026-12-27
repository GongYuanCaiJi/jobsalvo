import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, TOOLS)
import card


class CardName(unittest.TestCase):
    def test_shared_name_cases(self):
        path = os.path.join(HERE, 'fixtures', 'board-rule-cases.json')
        with open(path, encoding='utf-8') as f:
            cases = json.load(f)['card_names']
        for case in cases:
            with self.subTest(target=case['target']):
                self.assertEqual(card.name(case['target']), case['expected'])

    def test_shared_company_cases(self):
        """公司名只有後台這一份(看板拿 label_jobs 算好的 co)。"""
        path = os.path.join(HERE, 'fixtures', 'board-rule-cases.json')
        with open(path, encoding='utf-8') as f:
            cases = json.load(f)
        for case in cases['companies']:
            with self.subTest(target=case['target'], alias=case.get('alias')):
                job = {'id': case.get('id', ''), 'target': case['target']}
                expected = '其他' if case.get('id') else case['expected']
                self.assertEqual(card.company(job, case.get('alias') or {}), expected)
        for case in cases['company_same']:
            with self.subTest(a=case['a'], b=case['b']):
                self.assertEqual(card.legacy_same_company(case['a'], case['b']), case['same'], '升級前的舊卡照舊')
                self.assertEqual(card.same_company(case['a'], case['b']), bool(case['a']) and case['a'] == case['b'],
                                 '有 agent 引的公司的卡:一字不差才算同一家')

    def test_own_title_words_from_settings(self):
        """內建清單認不出的職稱(咖啡師 Barista),使用者在設定加了就認得,那一段不會被當成公司。"""
        job = {'id': '', 'target': 'Acme · Barista'}
        self.assertEqual(card.company(job), 'Barista')
        self.assertEqual(card.company(job, {}, ['Barista']), 'Acme')
        self.assertEqual(card.company({'id': '', 'target': 'Acme · C++ Dev'}, {}, ['C++ Dev']), 'Acme')

    def test_name_adds_missing_company_once(self):
        self.assertEqual(card.name('Engineer', 'Acme'), 'Engineer · Acme')
        self.assertEqual(card.name('Engineer · Acme', 'Acme'), 'Engineer · Acme')

    def test_name_replacement_preserves_source_suffix(self):
        target = 'Engineer · Acme（[LinkedIn](https://example.test/job)）'
        self.assertEqual(card.with_name(target, 'Senior Engineer · Acme'),
                         'Senior Engineer · Acme（[LinkedIn](https://example.test/job)）')

    def test_the_board_gets_one_company_name_for_the_same_company_whatever_its_letters(self):
        """看板直接用後台給的卡名和公司名(#343、#339 第五條):大小寫、德文的雙 s、法律字尾不同還是同一家,分在同一組。"""
        got = card.label_jobs([{'id': 'a', 'target': 'Engineer · Straße GmbH'}, {'id': 'b', 'target': 'Designer · STRASSE'}])
        self.assertEqual([(j['name'], j['co']) for j in got],
                         [('Engineer · Straße GmbH', 'Straße'), ('Designer · STRASSE', 'Straße')])

    def test_a_card_whose_company_nobody_knows_is_not_grouped_as_a_company(self):
        """沒讀到公司的卡(卡名是網址、只有職稱、舊版的暫用字)都在「其他」,不拿網址或職稱當一家公司(#630、#709)。"""
        url = 'https://jobs.example/campaigns/11'
        got = card.label_jobs([{'id': url, 'target': url, 'title': '', 'company': ''},
                               {'id': 'b', 'target': '工作頁－某人力銀行', 'title': '工作頁－某人力銀行', 'company': ''},
                               {'id': 'c', 'target': '職缺頁待確認'}])
        self.assertEqual([j['co'] for j in got], ['其他'] * 3)

    def test_a_card_whose_title_field_repeats_the_whole_name_still_has_its_company(self):
        """職稱欄整段存成「職稱 · 公司」的舊卡:公司就寫在卡名裡,歸那一家,不進「其他」(#709)。"""
        name = '資安工程師 · 甲科技有限公司'
        self.assertEqual(card.company({'id': 'a', 'target': name, 'title': name, 'company': ''}), '甲科技')

    def test_a_company_whose_name_contains_a_job_word_is_still_a_company(self):
        """公司名自己帶職稱字(顧問、Operations):有法律字尾的那一段就是公司,不丟進「其他」(#709)。"""
        self.assertEqual([card.company({'id': 'a', 'target': target}) for target in
                          ('AI 解決方案工程師 · 甲乙諮詢顧問有限公司', 'AI Engineer | Remote · Acme Operations Limited',
                           '工程師 · 專員')], ['甲乙諮詢顧問', 'Acme Operations', '其他'])

    def test_other_spellings_of_one_company(self):
        """舊卡(公司是從卡名切的)併進有引公司的那一組;兩張都有引公司、只差字尾或大小寫的不自動併,提示給使用者按(#632)。"""
        got = card.label_jobs([
            {'id': 'old', 'target': '工程師 · 甲科技股份有限公司'},
            {'id': '1', 'target': 'x', 'title': 'x', 'company': '甲科技股份有限公司'},
            {'id': '2', 'target': 'x', 'title': 'x', 'company': '乙科技'},
            {'id': '3', 'target': 'x', 'title': 'x', 'company': '乙科技股份有限公司'}])
        self.assertEqual([(j['co'], j.get('co_like')) for j in got],
                         [('甲科技股份有限公司', None), ('甲科技股份有限公司', None),
                          ('乙科技', '乙科技股份有限公司'), ('乙科技股份有限公司', '乙科技')])
        self.assertEqual([j['co'] for j in card.label_jobs(got, {'乙科技': '乙科技股份有限公司'})][2:],
                         ['乙科技股份有限公司'] * 2)

    def test_the_board_gets_the_deadline_day_and_it_is_still_in_time_all_that_day(self):
        """死線由後台認出是哪一天(dl),看板只比今天過了沒:那一天整天都還來得及(以前用 UTC 零點,台灣早上 8 點就算過了)。"""
        def dl(text):
            return card.label_jobs([{'id': 'a', 'target': 'x', 'sum': {'deadline': text}}])[0]['dl']
        self.assertEqual([dl('2026-09-27'), dl('2026/9/27'), dl('截止日期:2026.9.26 前'), dl('盡快'), dl('')],
                         ['2026-09-27', '2026-09-27', '2026-09-26', '', ''])
        self.assertEqual(card.label_jobs([{'id': 'a', 'target': 'x'}])[0]['dl'], '')

    def test_a_long_company_name_with_emoji_is_cut_by_characters(self):
        name = '🚀🚀🚀 星際旅行社 Galactic Tours Taipei'
        self.assertEqual(card.label_jobs([{'id': 'a', 'target': name}])[0]['co'], name[:22])

    def test_the_board_shows_every_card_as_title_then_company(self):
        """GLOSSARY「卡名」:舊卡各種寫法,看板上都是「職稱 · 公司」,公司只寫一次;看不出公司的照原字。"""
        for target, shown in (
                ('資安工程師｜範例科技股份有限公司', '資安工程師 · 範例科技股份有限公司'),
                ('Cyber｜Threat Researcher | Example Labs', 'Cyber｜Threat Researcher · Example Labs'),
                ('範例科技 · 資安工程師', '資安工程師 · 範例科技'),
                ('資安工程師｜範例科技股份有限公司 · 範例科技', '資安工程師 · 範例科技'),
                ('資安工程師 · 範例科技', '資安工程師 · 範例科技'),
                ('工程師 · Example Labs_範例科技股份有限公司', '工程師 · Example Labs_範例科技股份有限公司'),
                ('資安工程師', '資安工程師')):
            with self.subTest(target):
                self.assertEqual(card.label_jobs([{'id': 'a', 'target': target}])[0]['name'], shown)
        self.assertEqual(card.label_jobs([{'id': 'a', 'target': 'Junior Trader', 'company': '範例交易'}])[0]['name'],
                         'Junior Trader · 範例交易')
        # 職稱裡有公司的字,公司照樣接上(#634、#773);公司已經自成一段就不寫兩次
        for target, shown in (('Acme Cloud Engineer', 'Acme Cloud Engineer · Acme'), ('acme · Engineer', 'Engineer · acme')):
            self.assertEqual(card.label_jobs([{'id': 'a', 'target': target, 'company': 'Acme'}])[0]['name'], shown)
        # 使用者把公司別名列成另一個寫法:卡名照原字留著,不多寫一次;公司寫在前面的照樣換到後面
        self.assertEqual(card.label_jobs([{'id': 'a', 'target': '範例大 Labs · 工程師'}], {'範例大': 'Example Mobile'})[0]['name'],
                         '工程師 · 範例大 Labs')
        self.assertEqual(card.label_jobs([{'id': 'a', 'target': '範例大工程師 · 別家科技'}], {'範例大': 'Example Mobile'})[0]['name'],
                         '範例大工程師 · 別家科技')
        self.assertEqual(card.label_jobs([{'id': 'a', 'target': '工程師 · 範例大'}], {'範例大': 'Example Mobile'})[0]['name'],
                         '工程師 · 範例大')

    def test_the_board_gets_the_source_platform(self):
        jobs = [{'id': 'https://www.104.com.tw/job/8bbbb'}, {'id': 'https://jobs.lever.co/northwind/1'},
                {'id': 'https://job-boards.greenhouse.io/northwind/jobs/1'}, {'id': 'old-card-id'},
                {'id': 'x', 'src': {'site': 'www.linkedin.com'}}]
        self.assertEqual([j['src_plat'] for j in card.label_jobs(jobs)],
                         ['104.com.tw', 'jobs.lever.co', 'job-boards.greenhouse.io', '不明', 'linkedin.com'])

    def test_url_identifier_is_shared_twelve_character_prefix(self):
        url = 'https://example.test/jobs/123'
        self.assertEqual(len(card.card_id_from_url(url)), 12)
        self.assertTrue(card.card_id_from_url(url).startswith(card.legacy_id(url)))


if __name__ == '__main__':
    unittest.main()
