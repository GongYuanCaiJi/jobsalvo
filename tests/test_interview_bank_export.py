import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'tools')))
import interview_bank
import test_board as tb


class InterviewBankExport(unittest.TestCase):
    def test_readable_export_is_one_way_and_replaced_from_canonical_bank(self):
        bank = {
            'cats': ['經驗'],
            'items': [interview_bank.from_form({
                'id': 'q1', 't': '怎麼拆問題？', 'cat': '經驗', 'ask': '描述一個例子',
                'focus': '先確認條件', 'stage': 'ok', 'script': '## 先釐清\n問清楚輸入',
            })],
        }
        with tempfile.TemporaryDirectory(prefix='bank-export-') as home:
            path = interview_bank.export_file(bank, home)
            with open(path, encoding='utf-8') as source:
                content = source.read()
            self.assertIn('# 面試題庫', content)
            self.assertIn('怎麼拆問題？', content)
            self.assertIn('問清楚輸入', content)
            mtime = os.stat(path).st_mtime_ns
            interview_bank.export_file(bank, home)
            self.assertEqual(os.stat(path).st_mtime_ns, mtime)
            with open(path, 'w', encoding='utf-8') as target:
                target.write('edited by hand')
            interview_bank.export_file(bank, home)
            with open(path, encoding='utf-8') as source:
                self.assertEqual(source.read(), content)
            self.assertEqual(bank['items'][0]['t'], '怎麼拆問題？')


class InterviewLinksTest(unittest.TestCase):
    """題目上不記公司;哪一場要準備、被問過只記在 bank['links']。"""

    def test_link_sets_changes_and_removes_without_touching_the_question(self):
        import interview_bank as ib
        G = {'k': 'prep', 'src': 'guess', 'cite': '', 'quote': '', 'why': ''}
        bank = {'items': [{'id': 'q1', 't': '自我介紹', 'b': [['s', ['稿']]]}]}
        b = ib.apply(bank, 'link', item_id='q1', job='J', kind='prep')
        self.assertEqual(b['links'], {'J': {'q1': G}})
        b = ib.apply(b, 'link', item_id='q1', job='J', kind='asked')
        self.assertEqual(b['links'], {'J': {'q1': {'k': 'asked', 'src': 'me', 'cite': '', 'quote': '', 'why': ''}}})
        self.assertEqual(b['items'], bank['items'])
        b = ib.apply(b, 'link', item_id='q1', job='J', kind=None)
        self.assertEqual(b['links'], {})
        with self.assertRaises(ValueError):
            ib.apply(bank, 'link', item_id='nope', job='J', kind='prep')

    def test_deleting_a_question_removes_it_from_every_interview(self):
        import interview_bank as ib
        b = ib.apply({'items': [{'id': 'q1'}, {'id': 'q2'}], 'links': {'J': {'q1': 'prep', 'q2': 'asked'}}}, 'del', item_id='q1')
        self.assertEqual(list(b['links']['J']), ['q2'])
        self.assertEqual(b['links']['J']['q2']['src'], 'me')

    def test_editing_keeps_links_and_never_writes_a_company_on_the_question(self):
        import interview_bank as ib
        b = ib.apply({'items': [{'id': 'q1', 't': 'a'}], 'links': {'J': {'q1': {'k': 'prep', 'src': 'this', 'cite': 'https://x', 'quote': '原文', 'why': ''}}}}, 'put',
                     form={'id': 'q1', 'rev': 0, 't': 'b', 'stage': 'todo', 'asked': 'Acme'})
        self.assertEqual(b['links'], {'J': {'q1': {'k': 'prep', 'src': 'this', 'cite': 'https://x', 'quote': '原文', 'why': ''}}})
        self.assertNotIn('asked', b['items'][0])

    def test_two_questions_added_in_the_same_millisecond_stay_separate(self):
        import interview_bank as ib
        with mock.patch.object(ib.time, 'time', return_value=1700000000.0):
            bank = ib.apply(ib.apply({}, 'put', {'t': 'A'}), 'put', {'t': 'B'})
        a, b = (it['id'] for it in bank['items'])
        self.assertEqual([it['t'] for it in ib.apply(bank, 'del', item_id=b)['items']], ['A'])
        self.assertNotEqual(a, b)

    def test_old_string_links_read_as_structured_sources(self):
        import interview_bank as ib
        self.assertEqual(ib.norm_link('asked'), {'k': 'asked', 'src': 'me', 'cite': '', 'quote': '', 'why': ''})
        self.assertEqual(ib.norm_link({'k': 'prep', 'note': '職缺寫了微調'})['why'], '職缺寫了微調')

    def test_rules_selftest(self):
        import interview_bank as ib
        ib.selftest()


class StageTest(unittest.TestCase):
    def test_stage_changes_only_the_stage(self):
        import interview_bank as ib
        bank = {'items': [{'id': 'q1', 't': 't', 'st': 'wip', 'raw': True, 'b': [['s', ['稿']]]}]}
        for k, st, raw in (('ok', 'ok', True), ('first', 'todo', True), ('todo', 'todo', False), ('wip', 'wip', True)):
            it = ib.apply(bank, 'stage', item_id='q1', kind=k)['items'][0]
            self.assertEqual((it['st'], it['raw'], it['b']), (st, raw, [['s', ['稿']]]))

    def test_final_parent_says_how_many_follow_ups_are_not_final(self):
        s = [['s', ['稿']]]
        bank = {'items': [{'id': 'p', 't': '原題', 'st': 'ok', 'raw': True, 'b': s},
                          {'id': 'k1', 't': '追問一', 'parent': 'p', 'st': 'ok', 'raw': True, 'b': s},
                          {'id': 'k2', 't': '追問二', 'parent': 'p', 'st': 'wip', 'raw': True, 'b': s}]}
        self.assertIn('- 狀態：定案(只算這一題;追問 2 題,1 題還沒定案)', interview_bank.export_markdown(bank))
        bank['items'][2]['st'] = 'ok'
        self.assertEqual(interview_bank.kids_line(bank['items'], 'p'), '追問 2 題,都定案')
        self.assertEqual(interview_bank.kids_line(bank['items'], 'k1'), '')

    def test_no_script_cannot_be_final(self):
        import interview_bank as ib
        with self.assertRaises(ValueError):
            ib.apply({'items': [{'id': 'q1', 'b': []}]}, 'stage', item_id='q1', kind='ok')

    def test_editor_rejects_unscripted_late_stages_without_silently_downgrading(self):
        import interview_bank as ib
        bank = ib.apply({}, 'put', form={'id': 'q1', 't': '面試練習', 'stage': 'first'})
        original = dict(bank)
        form = ib.to_form(bank['items'][0])
        for stage in ('wip', 'ok'):
            with self.subTest(stage=stage):
                with self.assertRaisesRegex(ValueError, '逐字稿'):
                    ib.apply(bank, 'put', form=dict(form, stage=stage, script=' \n '))
                self.assertEqual(bank, original)
                saved = ib.apply(bank, 'put', form=dict(form, stage=stage, script='保留我實際寫的逐字稿'))
                self.assertEqual(ib.to_form(saved['items'][0])['stage'], stage)


class RoundPersistenceTest(unittest.TestCase):
    def test_long_round_notes_and_location_survive_save_reload_and_edit(self):
        note = '\n'.join(f'{i}：聯絡人與面試準備 — bring the portfolio <draft>.' for i in range(40))
        where = 'https://example.test/interview?' + 'access=long-meeting-link&' * 20
        form = {'at': '2026-11-01', 'how': '視訊', 'where': where, 'note': note}
        bank = interview_bank.apply({}, 'round', form=form, job='job-1', kind='set')
        reloaded = interview_bank.normalize(json.loads(json.dumps(bank)))
        self.assertEqual(reloaded['rounds']['job-1'], [form])

        edited = dict(form, at='2026-11-02', note=note + '\n補上會議議程', old_at=form['at'])
        bank = interview_bank.apply(reloaded, 'round', form=edited, job='job-1', kind='set')
        self.assertEqual(len(bank['rounds']['job-1']), 1)
        self.assertEqual(bank['rounds']['job-1'][0]['where'], where)
        self.assertEqual(bank['rounds']['job-1'][0]['note'], edited['note'])


class BankOverHttp(tb.HttpBase):
    """看板頁面送的那幾種 /api/bank 請求。"""
    A, B = 'https://jobs.example/a', 'https://jobs.example/b'
    SAID = {'src': 'this', 'cite': 'https://interview.example/1', 'quote': '那一篇的原文', 'why': '這場想練'}

    def post(self, op, code=200, **body):
        got, raw, _ = self.req('/api/bank', dict(body, op=op))
        out = json.loads(raw)
        self.assertEqual(got, code, out)
        return out

    def form(self, qid, job=''):
        return json.loads(self.req(f'/api/bank/form?id={qid}' + (f'&job={job}' if job else ''))[1])['form']

    def mine(self, qid, job, script):
        """在這一場打開這一題、換成這場的逐字稿存起來。"""
        return self.post('variant', id=qid, job=job, kind=True, item=dict(self.form(qid, job), script=script))

    def three(self):
        """原題 + 兩題追問,兩場各有自己的出處、理由、逐字稿。回存好的整份題庫。"""
        for form in ({'id': 'first', 't': '排在前面的題'}, {'id': 'top', 't': '原題', 'script': '共有的稿'},
                     {'id': 'k1', 't': '追問一', 'parent': 'top'}, {'id': 'k2', 't': '追問二', 'parent': 'top'}):
            self.post('put', item=form)
        for job in (self.A, self.B):
            self.post('link', id='top', job=job, kind='prep', item=dict(self.SAID, kids=True))
            out = self.mine('top', job, job + ' 這場的稿')
        return out['bank']

    def test_undoing_a_deleted_question_brings_back_every_interviews_own_version(self):
        before = self.three()
        slip = self.post('del', id='top')['undo']
        self.assertEqual(self.post('restore', item=slip)['bank'], before)
        self.assertIn('已經在題庫裡', self.post('restore', 400, item=slip)['msg'])   # 復原按兩下

    def test_unchecking_then_checking_again_brings_back_what_this_interview_had(self):
        before = self.three()
        slip = self.post('link', id='top', job=self.A, kind=None, item={'kids': True})['undo']
        self.assertEqual(self.post('restore', item=slip)['bank'], before)
        slip = self.post('link', id='top', job=self.A, kind=None, item={'kids': True})['undo']
        self.post('link', id='top', job=self.A, kind='prep', item=dict(self.SAID, why='手機上重寫的理由'))
        self.assertIn('後來又改過', self.post('restore', 400, item=slip)['msg'])

    def test_two_interviews_on_one_day_without_times_never_overwrite_each_other(self):
        def save(code=200, **form):
            return self.post('round', code, job=self.A, kind='set', item=form)
        phone = {'at': '2026-10-23', 'how': '電話', 'where': '', 'note': '人資'}
        save(**phone)
        self.assertIn('填上時間', save(400, at='2026-10-23', how='現場', note='主管')['msg'])
        save(**phone)                                                    # 一模一樣的再送一次:沒有東西會不見
        save(at='2026-10-23T15:00', how='現場', note='主管')
        self.assertIn('填上時間', save(400, at='2026-10-23', how='現場', note='主管', old_at='2026-10-23T15:00')['msg'])
        bank = save(**dict(phone, note='人資改約下午'), old_at='2026-10-23')['bank']
        self.assertEqual([(r['at'], r['note']) for r in bank['rounds'][self.A]],
                         [('2026-10-23', '人資改約下午'), ('2026-10-23T15:00', '主管')])

    def test_the_later_of_two_devices_editing_this_interviews_version_is_refused(self):
        self.three()
        computer, phone = self.form('top', self.A), self.form('top', self.A)
        self.post('variant', id='top', job=self.A, kind=True, item=dict(phone, focus='手機寫的考點'))
        late = dict(computer, script='電腦晚一步存的')
        self.assertIn('打開之後被改過', self.post('variant', 400, id='top', job=self.A, kind=True, item=late)['msg'])
        self.assertEqual(self.form('top', self.A)['focus'], '手機寫的考點')
        # 共有版在那之後改了:這場版還照著舊的字,存下去會把這一場留在舊內容
        late = dict(self.form('top', self.B), script='電腦晚一步存的')
        self.post('put', item=dict(self.form('top'), ref='手機改了共有的準備材料'))
        self.post('variant', 400, id='top', job=self.B, kind=True, item=late)
        self.mine('top', self.B, '重新打開再存')
        self.assertEqual(self.form('top', self.B)['script'], '重新打開再存')
