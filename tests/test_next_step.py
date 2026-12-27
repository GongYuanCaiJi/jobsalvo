"""一張卡的下一步(#340、docs/adr/0005):後台算一份,看板照畫,事件照它收或擋。

測的接縫(seam)只有三個,都不碰內部怎麼算:
- 狀態表上的分類(tools/delivery_state.json 每種狀態都要標);
- 下一步的 interface:給一份看板(卡片、常用答案、驗收結果),拿回每張卡的下一步(next_step.of);
- 後台收事件和存檔(/api/save、/api/next、頁面):收不收照下一步,擋的原因就是下一步給的那一句。"""
import copy
import datetime
import itertools
import json
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import _env  # noqa: E402,F401  測試跑在暫存資料夾

import delivery_state as ds  # noqa: E402

with open(os.path.join(HERE, 'fixtures', 'delivery-cards.json'), encoding='utf-8') as f:
    FIX = json.load(f)
URL = FIX['url']


class Classification(unittest.TestCase):
    def test_a_card_that_cannot_swap_or_leave_has_a_reason_to_show(self):
        for name, x in ds.TABLE['states'].items():
            if not (x['swap'] and x['leave']):
                with self.subTest(state=name):
                    self.assertTrue(x['busy'])

    def test_a_card_can_leave_exactly_when_the_table_has_a_leave_cell(self):
        """「能不能離開流程」的標記和表上有沒有 leave 那一格是同一件事,不是第二份真相。"""
        for name, x in ds.TABLE['states'].items():
            with self.subTest(state=name):
                self.assertEqual('leave' in ds.TABLE['cells'][name], x['leave'])



import board_status  # noqa: E402

PASSED = {'schema_version': board_status.SCHEMA_VERSION, 'issues': []}     # 投遞前驗收跑完、沒擋
JOB = {'id': URL, 'target': 'Role · Acme'}


def ready_to_confirm():
    """停著等你、答案都好了、網頁也照現在的答案填的:可以確認送出。"""
    m = copy.deepcopy(FIX['cards']['parked'])
    for x in m['form']['f']:
        x.pop('refill', None)
    return {URL: m, '__ans__': copy.deepcopy(FIX['ans'])}


def step(fb, status=PASSED):
    import next_step
    return next_step.of(fb, [JOB], status)[URL]


class ConfirmButton(unittest.TestCase):
    """卡上的「✅ 確認送出」能不能按、為什麼不能(#341、#339 第一條)。"""

    def test_a_filled_card_with_every_answer_ready_can_be_confirmed(self):
        self.assertIsNone(step(ready_to_confirm())['confirm'])

    def test_an_unreviewed_profile_sync_list_is_shown_without_blocking_confirmation_or_send(self):
        fb = ready_to_confirm()
        fb[URL]['apply']['delivery'] = {'method': 'platform_profile',
                                        'profile_url': 'https://example.test/profile'}
        entry = {'read': 'https://example.test/profile',
                 'sync_versions': [{'round_id': 'round-new', 'target': 'old target',
                                    'target_text': {}, 'reviewed_at': None}],
                 'sync_visuals': [{'evidence': 'round-new', 'card': URL, 'item': '作品',
                                   'verdicts': ['頁面內容有變動']}]}
        with mock.patch('profile_sync.slots', return_value=[('example.test', 'zh', 'general', entry)]), \
                mock.patch('profile_registry.load', return_value={'example.test': {'zh/general': entry}}), \
                mock.patch('profile_sync.decided', return_value={
                    'platform': 'example.test', 'lang': 'zh', 'variant': 'general', 'profile_kind': 'fixed'}):
            next_step = step(fb)
            self.assertIsNone(next_step['confirm'])
            self.assertTrue(any('最新同步清單尚未看過' in line[1]
                                for line in next_step['view']['line']))
            import form_record
            ds.fire(fb, URL, 'confirm', approve=form_record.approval(fb, URL))
            self.assertIsNone(step(fb)['send'])

            entry['sync_versions'][-1]['reviewed_at'] = 'reviewed'
            stale = ready_to_confirm()
            stale[URL]['apply']['delivery'] = fb[URL]['apply']['delivery']
            next_step = step(stale)
        self.assertIsNone(next_step['confirm'])
        self.assertTrue(any('平台履歷落後' in line[1] for line in next_step['view']['line']))

    def test_shared_profile_url_shows_only_the_selected_resume_slot(self):
        import next_step
        import profile_sync as ps

        fb = ready_to_confirm()
        profile_url = 'https://example.test/profile/shared'
        fb[URL]['apply']['delivery'] = {'method': 'platform_profile', 'profile_url': profile_url}
        slots = [
            ('example.test', 'zh', 'one', {
                'read': profile_url, 'sync_version': 'one-v1', 'sync_reviewed_version': 'one-v1',
                'sync_visuals': [{'card': URL, 'item': 'zh/one', 'verdicts': ['wrong resume list']}],
            }),
            ('example.test', 'zh', 'two', {
                'read': profile_url, 'sync_version': 'two-v1', 'sync_reviewed_version': 'two-v1',
                'sync_visuals': [{'card': URL, 'item': 'zh/two', 'verdicts': ['selected resume list']}],
            }),
        ]
        decision = {'platform': 'example.test', 'lang': 'zh', 'variant': 'two',
                    'profile_kind': 'fixed', 'fixed_url': profile_url}
        with mock.patch.object(ps, 'slots', return_value=slots), \
                mock.patch.object(ps, 'decided', return_value=decision), \
                mock.patch.object(ps, 'state', return_value='ok'):
            view = next_step.card(fb, URL, job=JOB)['view']
        lines = [line[1] for line in view['line']]
        self.assertTrue(any('selected resume list' in line for line in lines), lines)
        self.assertFalse(any('wrong resume list' in line for line in lines), lines)

    def test_the_resume_as_shown_on_the_employer_page_comes_first_on_the_card(self):
        fb = ready_to_confirm()
        fb[URL]['apply']['proof'] = {'ev': '20261014-000000-000000-apply-fill/proof-1.png',
                                     'url': 'https://job-boards.example/apply', 'name': 'en-nocex.pdf'}
        self.assertEqual(step(fb)['view']['shots'][0],
                         ['proof', '20261014-000000-000000-apply-fill/proof-1.png', '公司申請頁 job-boards.example 上的履歷'])
        fb[URL]['apply']['proof'] = {}                          # 這一輪找過、申請頁上找不到
        fb[URL]['apply']['delivery'] = {'method': 'direct_upload'}
        self.assertIn('找不到送出的檔名', ' '.join(line[1] for line in step(fb)['view']['line']))

    def test_a_card_whose_files_changed_says_so_instead_of_filled(self):
        import delivery_state as ds
        fb = ready_to_confirm()
        ds.fire(fb, URL, 'files_changed', why='送出檔名改了')
        lines = [line[1] for line in step(fb)['view']['line']]
        self.assertIn('送出檔名改了:申請頁上是舊的,要重填', lines)
        self.assertIn('file-text', step(fb)['view']['line_ic'])     # 圖示跟看板其他地方同一套,不是字裡的表情符號
        self.assertFalse(any('停在送出前' in x for x in lines))

    def test_an_answer_still_waiting_for_you_blocks_it(self):
        fb = ready_to_confirm()
        fb['__ans__'][0]['inf'] = 1                    # agent 推論的,你還沒確認
        self.assertIn('答案', step(fb)['confirm'])

    def test_a_card_the_agent_has_not_filled_cannot_be_confirmed(self):
        fb = ready_to_confirm()
        fb[URL].pop('ds')
        self.assertIn('還沒填', step(fb)['confirm'])

    def test_profile_change_list_shows_only_the_list_and_factual_markers(self):
        fb = ready_to_confirm()
        fb[URL]['apply']['delivery'] = {'method': 'platform_profile',
                                        'profile_url': 'https://example.test/profile'}
        rows = [
            {'card': URL, 'item': 'zh/one', 'verdicts': ['原稿沒在頁上一字不差找到'],
             'intended_changes': [{'item': '技能', 'before': '舊技能', 'after': '新技能',
                                   'marker': '原稿沒在頁上一字不差找到'}],
             'page_changes': [{'page_url': 'https://example.test/profile',
                               'verdicts': ['頁面內容有變動'], 'before_text': '舊技能',
                               'after_text': '新技能', 'before_shot': 'round/before.png',
                               'after_shot': 'round/after.png'}]},
        ]
        registry = {'example.test': {'zh/one': {'read': 'https://example.test/profile',
                                                'sync_visuals': rows}}}
        with mock.patch('profile_sync.registry', return_value=registry), \
                mock.patch('profile_sync.decided', return_value={
                    'platform': 'example.test', 'lang': 'zh', 'variant': 'one', 'profile_kind': 'fixed'}):
            view = step(fb)['view']
        labels = [line[1] for line in view['line']]
        self.assertIn('技能：原稿沒在頁上一字不差找到', labels)
        self.assertFalse(any(any(term in label for term in ('成功', '失敗', '已同步', '平台實際結果'))
                             for label in labels))
        self.assertTrue(any(line[2].get('full') for line in view['line']
                            if len(line) > 2 and isinstance(line[2], dict)))
        self.assertEqual([shot[1] for shot in view['shots']][-2:],
                         ['round/before.png', 'round/after.png'])
        shot_line = next(i for i, line in enumerate(view['line'])
                         if len(line) > 2 and isinstance(line[2], dict) and line[2].get('shot_indices'))
        self.assertGreater(shot_line, next(i for i, label in enumerate(labels) if label.startswith('技能：')))

    def test_profile_deletion_shows_both_page_read_results_without_saying_not_compared(self):
        fb = ready_to_confirm()
        fb[URL]['apply']['delivery'] = {'method': 'platform_profile',
                                        'profile_url': 'https://example.test/profile'}
        rows = [{'card': URL, 'item': 'zh/one', 'verdicts': [],
                 'intended_changes': [{'item': '技能', 'before': '舊技能', 'after': '', 'marker': '',
                                       'before_read': True, 'after_read': False}]}]
        registry = {'example.test': {'zh/one': {'read': 'https://example.test/profile',
                                                 'sync_visuals': rows}}}
        with mock.patch('profile_sync.registry', return_value=registry), \
                mock.patch('profile_sync.decided', return_value={
                    'platform': 'example.test', 'lang': 'zh', 'variant': 'one', 'profile_kind': 'fixed'}):
            labels = [line[1] for line in step(fb)['view']['line']]
        self.assertIn('技能：改前讀得到：是；改後讀得到：否', labels)
        self.assertNotIn('技能：沒比到；改前讀得到：是；改後讀得到：否', labels)

    def test_profile_change_list_shows_only_the_latest_round_of_each_item(self):
        fb = ready_to_confirm()
        fb[URL]['apply']['delivery'] = {'method': 'platform_profile',
                                        'profile_url': 'https://example.test/profile'}
        rows = [
            {'card': URL, 'item': '技能', 'verdicts': ['agent 代填待確認'], 'platform_result': '沒做成',
             'before_text': '舊技能', 'after_text': '', 'reason': '存檔後沒有這次新增的文字'},
            {'card': URL, 'item': '技能', 'verdicts': ['照原文'], 'platform_result': '已存上平台',
             'before_text': '舊技能', 'after_text': '新技能'},
        ]
        registry = {'example.test': {'zh/one': {'read': 'https://example.test/profile',
                                                'sync_visuals': rows}}}
        with mock.patch('profile_sync.registry', return_value=registry), \
                mock.patch('profile_sync.decided', return_value={
                    'platform': 'example.test', 'lang': 'zh', 'variant': 'one', 'profile_kind': 'fixed'}):
            labels = [line[1] for line in step(fb)['view']['line']]
        self.assertEqual([label for label in labels if label.startswith('技能：')], ['技能：照原文'])
        self.assertNotIn('平台實際結果：沒做成', ' '.join(labels))


FLOW = {'auto_prep': True, 'auto_advance': True, 'auto_fill': True, 'fill_max': 0, 'replies_at': ''}
NOW = datetime.datetime(2026, 1, 5, 10, 0)


def flow_board(**cards):
    """自動流程開著的看板:卡號 → 投遞狀態(照 delivery-cards.json 的那張卡,網頁照現在的答案填好);
    'prep'、'ready' 是還在準備區、待你決定的卡。回 (標記, 看板上的卡)。"""
    fb = {'__auto__': {'since': '2026-01-01T00:00:00', 'skip': [], 'tried': [], 'seen': {}, 'rf': {}},
          '__ans__': copy.deepcopy(FIX['ans'])}
    for i, s in cards.items():
        if s in ('prep', 'ready'):
            fb[i] = {'app': s}
            continue
        fb[i] = copy.deepcopy(FIX['cards'][s])
        for x in (fb[i].get('form') or {}).get('f', []):
            x.pop('refill', None)
    return fb, [{'id': i, 'target': 'Role ' + i + ' · Co ' + i} for i in cards]


def steps(fb, jobs, flow=FLOW, now=NOW, real=True, status=PASSED):
    import next_step
    return next_step.of(fb, jobs, status, flow=flow, now=now, real=real)


def plan(fb, jobs, flow=FLOW, now=NOW, real=True, running=None, built=0):
    import autopilot
    return autopilot.plan({'jobs': jobs, 'status': PASSED}, copy.deepcopy(fb), build={'built': built, 'tried': built, 'running': False},
                          running=running or {}, now=now, cfg=flow, real=real)


def does(fb, jobs, i, **kw):
    """下一步說 agent 會替這張做什麼(沒有 = None)。"""
    return (steps(fb, jobs, **kw)[i]['auto'] or {}).get('do')


class HeldPages(unittest.TestCase):
    """停著的頁上限只有一種算法:看板說會不會自動填新卡,就是自動流程填不填(#339、#340 user story 15、16)。"""

    def test_a_new_card_is_filled_by_the_agent_and_the_flow_picks_it(self):
        fb, jobs = flow_board(new='todo')
        self.assertEqual((does(fb, jobs, 'new'), plan(fb, jobs)['fill']), ('fill', ['new']))

    def test_when_the_held_pages_reach_the_cap_no_new_card_is_filled(self):
        fb, jobs = flow_board(a='parked', b='parked', new='todo')
        cap = dict(FLOW, fill_max=2)
        self.assertEqual((does(fb, jobs, 'new', flow=cap), plan(fb, jobs, flow=cap)['fill']), (None, []))

    def test_the_cap_written_as_a_decimal_or_left_blank_is_read_one_way(self):
        """設定檔手改成小數或空白:看板和自動流程同一個解讀(小數無條件捨去、空的或看不懂照預設 5、負的當不限)。"""
        for cap, held, want in (('2.7', 2, None), (2.7, 1, 'fill'), ('', 4, 'fill'), ('', 5, None), (None, 5, None),
                                ('很多張', 5, None), (' 3 ', 3, None), ('-1', 6, 'fill'), (0, 6, 'fill')):
            with self.subTest(cap=cap, held=held):
                fb, jobs = flow_board(**{'h%d' % n: 'parked' for n in range(held)}, new='todo')
                flow = dict(FLOW, fill_max=cap)
                self.assertEqual(does(fb, jobs, 'new', flow=flow), want)
                self.assertEqual(plan(fb, jobs, flow=flow)['fill'], ['new'] if want else [])


def later(seconds):
    return NOW + datetime.timedelta(seconds=seconds)


def settle(fb, pl):
    """自動流程這一輪記下的(看到的新改動、派出去的記號)寫回看板,像 Pilot 做的那樣。"""
    a = fb['__auto__']
    a['rf'] = dict(a.get('rf') or {}, **pl['rf'])
    if pl['fix'] in a['rf']:                       # 叫了重打:這一次改動記成叫過
        a['rf'][pl['fix']] = dict(a['rf'][pl['fix']], sent=True)
    a['tried'] = list(a['tried']) + pl['tried']


class Refix(unittest.TestCase):
    """答案改過、停著的頁要照新答案重打:卡上寫的重打、重翻範圍就是自動流程真的會做的(#339 第三條、user story 12、14)。"""

    def test_a_card_with_only_an_answer_to_retranslate_is_retyped_automatically(self):
        fb, jobs = flow_board(c='parked')
        fb['__ans__'][0]['tr'] = 1                     # 他改了中文,英文還沒照著重翻;表單上沒有要重打的欄
        nx = steps(fb, jobs)['c']['auto']
        self.assertEqual(nx['do'], 'fix')
        self.assertIn('重翻 1 條', nx['line'])
        pl = plan(fb, jobs)
        self.assertEqual((pl['fix'], pl['wait']), (None, 60))     # 剛改:等他停手
        settle(fb, pl)
        self.assertEqual(plan(fb, jobs, now=later(61))['fix'], 'c')

    def test_the_line_counts_the_fields_to_retype_and_the_answers_to_retranslate(self):
        fb, jobs = flow_board(c='parked')
        fb['c']['form']['f'].append({'q': 'Where?', 'src': 'bank', 'k': 'k2', 'refill': 1})
        fb['__ans__'].append({'k': 'k2', 'q': 'Where?', 'v': 'Taipei', 'at': '2026-01-01'})
        fb['c']['form']['f'][0]['refill'] = 1
        fb['__ans__'][0]['tr'] = 1
        line = steps(fb, jobs)['c']['auto']['line']
        self.assertIn('重翻 1 條', line)
        self.assertIn('重打 2 欄', line)

    def test_on_a_copy_of_the_board_the_wait_is_short(self):
        fb, jobs = flow_board(c='parked')
        fb['c']['form']['f'][0]['refill'] = 1
        self.assertIn('3 秒', steps(fb, jobs, real=False)['c']['auto']['line'])


class AgentStops(unittest.TestCase):
    """自動流程本來會接、這次不接的:卡上改成要你處理並講原因,不會一直空等(#339 第二條、user story 11、13)。"""

    def refill(self):
        fb, jobs = flow_board(c='parked')
        fb['c']['form']['f'][0]['refill'] = 1
        fb['__auto__']['rf'] = {}
        return fb, jobs

    def test_an_answer_missing_evidence_is_reported_as_missing_evidence_not_retyped(self):
        import form_record as fr
        fb, jobs = self.refill()
        fb['__ans__'][0].update(inf='2026-01-02', noev='沒有程式自己截的那一頁')
        nx = steps(fb, jobs)['c']
        self.assertEqual((nx['auto'], nx['stop'], nx['ask']), (None, fr.NO_EVIDENCE, []))
        settle(fb, plan(fb, jobs))
        self.assertIsNone(plan(fb, jobs, now=later(999))['fix'])

    def test_an_answer_waiting_for_you_is_listed_and_the_retype_waits_for_it(self):
        fb, jobs = self.refill()
        fb['__ans__'][0]['inf'] = '2026-01-02'
        nx = steps(fb, jobs)['c']
        self.assertEqual((nx['auto'], nx['stop'], nx['ask']), (None, None, ['k1']))

    def test_a_retype_that_left_the_mark_is_not_retried_and_says_why(self):
        import next_step
        fb, jobs = self.refill()
        fb['__auto__']['rf'] = {'c': {'sig': next_step.fix_sig(fb, 'c'), 'sent': True}}   # 自動重打過這一次改動
        nx = steps(fb, jobs)['c']
        self.assertIsNone(nx['auto'])
        self.assertIn('不會再自動重試', nx['stop'])
        self.assertIsNone(plan(fb, jobs, now=later(999))['fix'])

    def test_changing_the_answer_again_hands_it_back_to_the_agent(self):
        import next_step
        fb, jobs = self.refill()
        fb['__auto__']['rf'] = {'c': {'sig': next_step.fix_sig(fb, 'c'), 'sent': True}}   # 自動重打過這一次改動
        fb['__ans__'][0]['v'] = 'Because, again.'
        nx = steps(fb, jobs)['c']
        self.assertEqual(((nx['auto'] or {}).get('do'), nx['stop']), ('fix', None))

    def test_with_the_automatic_flow_off_nothing_is_promised_or_stopped(self):
        fb, jobs = self.refill()
        nx = steps(fb, jobs, flow=dict(FLOW, auto_fill=False))['c']
        self.assertEqual((nx['auto'], nx['stop']), (None, None))


def card_view(state, status=PASSED, flow=None, **change):
    """一張「可以投了」的卡在這個投遞狀態(網頁照現在的答案填好),卡上畫什麼(next_step 的 view)。"""
    fb, jobs = flow_board(**{URL: state})
    fb[URL].update(change)
    return steps(fb, jobs, flow=flow or {}, status=status)[URL]['view']


def shown(v):
    """卡上畫了什麼(不比字):那一行每段的樣子、按鈕(做什麼、是不是停用)、有沒有擋住的原因、有沒有要你處理的、
    填表進度放哪一格。"""
    return {'line': [k for k, _ in v['line']], 'buttons': [(b['b'], bool(b.get('off'))) for b in v['buttons']],
            'why': bool(v['why']), 'todo': bool(v['todo']), 'fill': v['fill']['kind']}


class CardView(unittest.TestCase):
    """卡上幫你填表那一塊畫什麼,全部後台算(#343、user story 4、33):看板照它畫,自己不比投遞狀態名。
    每種投遞狀態一例,加上檢查清單擋住、agent 會接手的幾種。"""

    def test_a_card_not_filled_yet(self):
        self.assertEqual(shown(card_view('todo')), {
            'line': ['idle'], 'buttons': [('fill', False), ('approve', True)], 'why': True, 'todo': False, 'fill': 'todo'})

    def test_a_card_the_flow_will_fill_says_so_and_asks_nothing(self):
        self.assertEqual(shown(card_view('todo', flow=FLOW)), {
            'line': ['idle', 'run'], 'buttons': [('fill', False)], 'why': False, 'todo': False, 'fill': 'todo'})

    def test_a_filled_card_ready_to_confirm(self):
        v = card_view('parked')
        self.assertEqual(shown(v), {
            'line': ['ok'], 'buttons': [('approve', False), ('fix', False)], 'why': False, 'todo': True, 'fill': 'ok'})
        self.assertTrue(v['eye'])

    def test_a_filled_card_with_an_answer_waiting_for_you(self):
        fb, jobs = flow_board(**{URL: 'parked'})
        fb['__ans__'][0]['inf'] = '2026-01-02'
        v = steps(fb, jobs, flow={})[URL]['view']
        self.assertEqual(shown(v), {
            'line': ['ok'], 'buttons': [('fix', False)], 'why': False, 'todo': True, 'fill': 'wait'})

    def test_a_filled_card_before_the_check_has_run_cannot_be_confirmed(self):
        v = shown(card_view('parked', status=None))
        self.assertEqual((v['buttons'], v['why']), ([('fix', False), ('approve', True)], True))

    def test_a_confirmed_card_is_sent_with_one_button(self):
        v = card_view('confirmed')
        self.assertEqual(shown(v), {
            'line': ['okb'], 'buttons': [('submit', False), ('unapprove', False)], 'why': False, 'todo': True, 'fill': 'ok'})
        self.assertTrue(v['soon'])

    def test_a_card_the_agent_is_filling_shows_only_that(self):
        v = card_view('running')
        self.assertEqual(shown(v), {'line': ['run'], 'buttons': [], 'why': False, 'todo': False, 'fill': 'run'})
        self.assertEqual((v['busy'], v['stage']), (True, 'fill'))

    def test_a_card_sent_without_seeing_the_success_page(self):
        # 查到底送出沒有是查應徵進度的事(#389):卡上寫 agent 會去查,不算要你處理;他自己查過照樣能按
        v = card_view('unsure')
        self.assertEqual(shown(v), {
            'line': ['bad', 'run'], 'buttons': [('clear', False), ('actsent', False)], 'why': True, 'todo': False, 'fill': 'unsure'})
        self.assertIn('信箱', v['line'][1][1])

    def test_a_card_whose_page_is_gone_is_refilled(self):
        # 頁面不見只要重填,是程式的事:不列進要你處理,填表進度算在還沒填(#446)
        v = card_view('gone')
        self.assertEqual(shown(v), {
            'line': ['bad'], 'buttons': [('fill', False), ('approve', True)], 'why': False, 'todo': False, 'fill': 'todo'})

    def test_a_card_whose_page_is_gone_still_asks_for_your_answer_with_the_flow_on_or_off(self):
        """#716:頁不見了是程式的事,待確認的答案是他的事:開不開自動重填,「要你處理」都寫答案那件事。"""
        for flow, state in itertools.product(({}, FLOW), ('gone', 'nopage')):
            with self.subTest(flow=flow, state=state):
                fb, jobs = flow_board(**{URL: state})
                fb['__ans__'][0].update(inf='2026-01-02', at=None)
                self.assertEqual(steps(fb, jobs, flow=flow)[URL]['view']['todo'], '1 條答案等你確認')

    def test_a_fact_about_the_job_outlives_later_page_events(self):
        # 職缺關了、要本人登入:之後 Chrome 重開(頁面不見)、換檔,卡上講的還是它;自動流程不重填(#446)
        block = {'kind': 'posting', 'text': '這個網址上的職缺已經關了或換成別的'}
        for event in ('page_lost', 'files_changed'):
            with self.subTest(event=event):
                fb, jobs = flow_board(**{URL: 'stuck'})
                fb[URL]['apply']['block'] = block
                ds.fire(fb, URL, event, issues=[ds.GONE], why='履歷換過了')
                self.assertEqual(fb[URL]['apply']['block'], block)
                v = steps(fb, jobs)[URL]['view']
                # 他的決定直接是按鈕:不投就移除、其實沒變就重填
                self.assertEqual(shown(v), {'line': ['bad'], 'buttons': [('rm', False), ('fill', False)], 'why': False,
                                            'todo': True, 'fill': 'bad'})
                self.assertTrue(all(block['text'] in t for t in (v['line'][0][1], v['todo'], v['fill']['text'])))
                self.assertIsNone(does(fb, jobs, URL))

    def test_a_page_waiting_for_you_to_sign_in(self):
        # 要本人登入(接手):頁還開著就給看現在的頁面,不用等到有表單;頁已經不在,唯一的路是讓 agent 重開那一頁
        for up in (True, False):
            with self.subTest(up=up):
                fb, jobs = flow_board(**{URL: 'stuck'})
                a = fb[URL]['apply']
                a['block'] = {'kind': 'human', 'text': '要你本人登入'}
                fb[URL].pop('form', None)
                if not up:
                    a.pop('session', None)
                v = steps(fb, jobs)[URL]['view']
                self.assertEqual(v['eye'], up)
                if not up:
                    self.assertEqual([b['label'] for b in v['buttons']], ['讓 Agent 重開那一頁'])

    def test_a_card_whose_files_miss_a_posting_requirement_is_handled_step_by_step(self):
        # 要寄的檔跟職缺要求不符(#449):自動客製 → 改的時候等 → 通過自動收下 → 可投遞夾重建 → 重填;舊卡也接;
        # 客製沒通過就停在卡上,不再自動
        fb, jobs = flow_board(**{URL: 'stuck'})
        fb['__auto__']['skip'] = [URL]
        a = fb[URL]['apply']
        a['unmet'] = [{'quote': '履歷請控制在兩頁以內', 'file': 'cv.pdf', 'act': 'adapt'}]
        entry = {'id': 'resume:r:zh', 'kind': 'resume', 'name': '履歷', 'auto': True, 'status': 'queued',
                 'feedbacks': [{'id': 'f1', 'auto': 'unmet', 'at': a['at'], 'text': '這家職缺要求:「履歷請控制在兩頁以內」'}]}
        fb[URL]['custom_docs'] = {'resume:r:zh': entry}
        with mock.patch('ship.chosen_not_built', return_value=None):
            for status, want in (('queued', 'customize'), ('working', 'wait'), ('review', 'accept'), ('accepted', 'fill')):
                with self.subTest(status=status):
                    entry['status'] = status
                    self.assertEqual(does(fb, jobs, URL), want)
            with mock.patch('ship.chosen_not_built', return_value='夾子還是舊的'):
                self.assertEqual(does(fb, jobs, URL), 'build')
            entry['status'] = 'queued'
            self.assertEqual(plan(fb, jobs)['customize'], {'url': URL, 'items': ['resume:r:zh']})   # 自動流程真的排這一輪
            entry['status'] = 'review'
            self.assertEqual(plan(fb, jobs)['accept'], [(URL, ['resume:r:zh'])])
            entry['error'] = '客製版比原檔長'
            self.assertIsNone(does(fb, jobs, URL))

    def test_a_card_stuck_says_why(self):
        v = card_view('stuck')
        self.assertEqual(shown(v), {
            'line': ['bad'], 'buttons': [('fix', False), ('approve', True)], 'why': True, 'todo': True, 'fill': 'bad'})
        issue = FIX['cards']['stuck']['apply']['issues'][0]          # 卡上的原因就是 agent 回報的那一條
        self.assertTrue(all(issue in t for t in (v['line'][0][1], v['why'], v['todo'], v['fill']['text'])))

    def fix_view(self, kind):
        """停著等你、自動填表開著:只剩要重翻(tr)、只缺證據(noev)、自動重打過一次還沒好(tried)(#339 第二、三條、#342)。"""
        import next_step
        fb, jobs = flow_board(**{URL: 'parked'})
        if kind == 'tr':
            fb['__ans__'][0]['tr'] = 1
        else:
            fb[URL]['form']['f'][0]['refill'] = 1
        if kind == 'noev':
            fb['__ans__'][0].update(inf='2026-01-02', noev='沒有程式自己截的那一頁')
        if kind == 'tried':
            fb['__auto__']['rf'] = {URL: {'sig': next_step.fix_sig(fb, URL), 'sent': True}}
        return steps(fb, jobs, flow=dict(FLOW, auto_fill=True))[URL]['view']

    def test_only_a_retranslation_left_is_done_by_the_agent_not_by_you(self):
        v = self.fix_view('tr')
        self.assertEqual((shown(v)['line'][-1], v['todo']), ('run', ''))
        self.assertNotIn(('fix', False), shown(v)['buttons'])

    def test_only_missing_evidence_is_reported_not_promised(self):
        import form_record as fr
        v = self.fix_view('noev')
        self.assertNotIn('run', shown(v)['line'])
        self.assertEqual((v['why'], v['todo']), ('⚠ ' + fr.NO_EVIDENCE, fr.NO_EVIDENCE))

    def test_a_retype_that_did_not_take_says_why_and_hands_you_the_button(self):
        v = self.fix_view('tried')
        self.assertNotIn('run', shown(v)['line'])
        self.assertIn('不會再自動重試', v['why'])
        self.assertEqual((v['buttons'][0]['b'], v['rf']), ('fix', 1))

    def test_a_card_sent_back_as_not_sent_is_queued_when_the_flow_fills(self):
        fb, jobs = flow_board(**{URL: 'sent'})
        ds.fire(fb, URL, 'undo_sent')
        self.assertIn('run', shown(steps(fb, jobs)[URL]['view'])['line'])

    def test_a_sent_card_has_no_delivery_block(self):
        self.assertTrue(card_view('sent')['locked'])

    def test_a_sent_card_gives_back_the_button_its_evidence_allows(self):
        """agent 親手送出的給「沒送成」,你在外部送出的給「退回」(狀態表的 guard 看證據來源)。"""
        for by, want in (('agent', 'undo_sent'), ('manual', 'back')):
            with self.subTest(sent_by=by):
                fb, jobs = flow_board(**{URL: 'sent'})
                fb[URL]['sent_by'] = by
                self.assertEqual(steps(fb, jobs, flow={})[URL]['back'], want)

    def test_whether_a_batch_fill_would_take_the_card(self):
        for state, want in (('todo', True), ('parked', False), ('gone', True), ('running', False)):
            with self.subTest(state=state):
                fb, jobs = flow_board(**{URL: state})
                self.assertEqual(steps(fb, jobs, flow={})[URL]['fillable'], want)


class AnswerBank(unittest.TestCase):
    """常用答案每一條等不等你、能不能改、哪幾張表單在用,整份看板後台算一次(#343、user story 23):
    看板的 ⚠、分頁數字、「答案一次確認完」都照它。"""

    def bank(self):
        fb = {URL: copy.deepcopy(FIX['cards']['unsure']), OFF: {'app': 'ship', 'form': {'f': [
            {'q': 'Where?', 'src': 'bank', 'k': 'k2'}, {'q': 'Proof?', 'src': 'bank', 'k': 'k4'}]}},
            'old': {'app': 'sent', 'form': {'lock': 1, 'f': [{'q': 'Salary?', 'src': 'bank', 'k': 'k3'}]}},
            '__ans__': [{'k': 'k1', 'q': 'Why?', 'v': 'Because.', 'inf': '2026-01-02'},
                        {'k': 'k2', 'q': 'Where?', 'v': ''},
                        {'k': 'k3', 'q': 'Salary?', 'v': ''},
                        {'k': 'k4', 'q': 'Proof?', 'v': 'Yes', 'inf': '2026-01-02', 'noev': '沒有程式自己截的那一頁'},
                        {'k': 'k5', 'q': 'Spare?', 'v': 'x', 'redo': '2026-01-03'}]}
        import next_step
        return next_step.answers(fb)

    def test_inferred_and_empty_answers_an_unsent_form_uses_wait_for_you(self):
        self.assertEqual(self.bank()['need'], ['k1', 'k2', 'k4'])      # 只剩已送出的表單在用的空答案是紀錄,不催

    def test_an_answer_missing_evidence_is_not_asked(self):
        self.assertEqual(self.bank()['ask'], ['k1', 'k2'])

    def test_an_answer_a_card_sent_without_confirmation_uses_cannot_be_changed(self):
        self.assertEqual(self.bank()['locked'], ['k1'])

    def test_the_forms_using_each_answer_count_the_whole_board(self):
        self.assertEqual(self.bank()['users']['k3'], [['old', True]])


class BlockedCompany(unittest.TestCase):
    """封鎖一家公司:名字裡有什麼字元都算同一家,那家的卡不會被準備、不會被填表(#339 第五條、user story 27)。"""

    def board(self, stage):
        fb, _ = flow_board(**{URL: stage})
        fb['__block__'] = ['STRASSE']
        return fb, [{'id': URL, 'target': 'Engineer · Straße GmbH'}]

    def test_the_card_says_which_block_it_falls_under(self):
        fb, jobs = self.board('todo')
        self.assertEqual(steps(fb, jobs)[URL]['blocked'], 'STRASSE')

    def test_a_blocked_companys_card_is_neither_prepared_nor_filled(self):
        for stage in ('prep', 'todo'):
            with self.subTest(stage=stage):
                fb, jobs = self.board(stage)
                self.assertIsNone(steps(fb, jobs)[URL]['auto'])
                fb['__block__'] = []
                self.assertIsNotNone(steps(fb, jobs)[URL]['auto'])


class PrepWhy(unittest.TestCase):
    """準備區的卡,自動準備開著卻不接的原因(#703):頁頂照這個分開寫,每張只算一種。"""

    def board(self):
        fb, jobs = flow_board(auto='prep', old='prep', oldtried='prep', tried='prep', note='prep', blocked='prep')
        fb['__auto__']['skip'] = ['old', 'oldtried', 'blocked']
        fb['__auto__']['tried'] = ['prep:oldtried', 'prep:tried']
        fb['__block__'] = ['CO BLOCKED']
        for j in jobs:
            if j['id'] == 'note':
                j['prep_note'] = '抓不到 JD'
            if j['id'] == 'blocked':
                j['target'] = 'Role · Co blocked'
        return fb, jobs

    def test_each_card_has_exactly_one_reason(self):
        fb, jobs = self.board()
        got = {i: x['prep_why'] for i, x in steps(fb, jobs).items()}
        self.assertEqual(got, {'auto': None, 'old': 'old', 'oldtried': 'tried', 'tried': 'tried', 'note': 'note',
                               'blocked': None})   # 公司被封鎖的不在準備那一頁,不算哪一種原因

    def test_only_the_old_reason_is_one_handing_over_makes_auto_take(self):
        """「之前的 N 張也交給自動」只算交出去自動真的會接的:試過一次的、blocked 的交出去也照樣不接。"""
        for card, takes in (('old', True), ('oldtried', False), ('blocked', False)):
            with self.subTest(card=card):
                fb, jobs = self.board()
                fb['__auto__']['skip'].remove(card)
                self.assertEqual(steps(fb, jobs)[card]['auto'] is not None, takes)

    def test_no_reason_when_auto_prep_is_off(self):
        fb, jobs = self.board()
        got = {x['prep_why'] for x in steps(fb, jobs, flow=dict(FLOW, auto_prep=False)).values()}
        self.assertEqual(got, {None})


def custom_waiting(m):
    """這張要寄的履歷有一份客製版還在等你看。"""
    m.update(resume_id='general', custom_docs={'resume:general:zh': {'status': 'review', 'name': '履歷'}})


class CustomVersionWaiting(unittest.TestCase):
    """客製版還在等你檢查:卡上和後台都擋住,原因同一句(#340 user story 19)。"""

    def test_a_filled_card_can_be_neither_confirmed_nor_sent(self):
        fb = ready_to_confirm()
        custom_waiting(fb[URL])
        got = step(fb)
        self.assertTrue(got['gate'])
        self.assertEqual((got['confirm'], got['send']), (got['gate'],) * 2)

    def test_a_card_waiting_for_you_to_decide_is_not_advanced(self):
        fb, jobs = flow_board(r='ready')
        custom_waiting(fb['r'])
        got = steps(fb, jobs, real=False)['r']
        self.assertTrue(got['gate'])
        self.assertIsNone(got['auto'])


FILES = dict(PASSED, issues=[{'jid': URL, 'kind': 'files', 'msg': '要寄的檔案還沒做好、還沒驗收'}])


class Gate(unittest.TestCase):
    """投遞前把關的結果和原因:進「可以投了」那顆按鈕、卡上那一句、確認送出都照它。"""

    def test_a_file_problem_holds_the_card_and_blocks_confirming(self):
        got = next_step_of({URL: {'app': 'ready'}}, FILES)
        self.assertEqual((got['gate'], got['holds']), ('驗收未通過：要寄的檔案還沒做好、還沒驗收', FILES['issues']))
        self.assertEqual(step(ready_to_confirm(), FILES)['confirm'], got['gate'])


def next_step_of(fb, status):
    import next_step
    return next_step.of(fb, [JOB], status)[URL]


class FlowPicksExactlyTheNextStep(unittest.TestCase):
    """自動流程選中的卡,正好就是下一步說 agent 會接手的那些,一張不多、一張不少(#342 第一條、user story 1、2)。"""

    def board(self):
        fb, jobs = flow_board(p1='prep', p2='prep', p3='prep', r1='ready', r2='ready', f1='todo', f2='todo', f3='todo',
                              g1='gone', s1='stale', x1='parked', x2='parked', n1='parked', e1='parked', c1='confirmed',
                              u1='unsure', t1='stuck', d1='sent')
        jobs[[j['id'] for j in jobs].index('p2')]['prep_note'] = '抓不到 JD'      # 上一輪沒產出:等他決定
        fb['__auto__']['skip'] = ['p3']                                            # 開啟當下就在流程裡的舊卡
        fb['__auto__']['tried'] = ['adv:r2']                                       # 推過一次、他又退回來的
        fb['f3']['rm'] = 1
        bank = fb['__ans__']
        for i, k, mark in (('x1', 'k1', 'refill'), ('x2', 'k2', 'tr'), ('n1', 'k3', 'noev'), ('e1', 'k4', 'refill')):
            fb[i]['form']['f'] = [{'q': k + '?', 'src': 'bank', 'k': k, 'refill': 1} if mark != 'tr'
                                  else {'q': k + '?', 'src': 'bank', 'k': k}]
            e = {'k': k, 'q': k + '?', 'v': 'v-' + k, 'zh': '中-' + k, 'at': '2026-01-01'}
            if mark == 'tr':
                e['tr'] = 1
            if mark == 'noev':
                e.update(inf='2026-01-02', noev='沒有程式自己截的那一頁')
            bank[:] = [x for x in bank if x['k'] != k] + [e]
        import next_step
        fb['__auto__'].setdefault('rf', {})['e1'] = {'sig': next_step.fix_sig(fb, 'e1'), 'sent': True}   # 自動重打過、還沒改好的
        return fb, jobs

    def drain(self, fb, jobs, flow=FLOW):
        """真的看板上,自動流程一輪一輪跑到沒事可做(每輪派幾張填表或一張重打,每輪之間建置和驗收跑完一輪);
        回派過的 (做什麼, 哪張)。"""
        picked, t = set(), NOW
        for _ in range(60):
            pl = plan(fb, jobs, flow=flow, now=t, built=(t - datetime.timedelta(seconds=5)).timestamp())
            got = {('advance', i) for i in pl['advance']} | {('fix', pl['fix'])} - {('fix', None)} | {('fill', i) for i in pl['fill']}
            if pl['prep']:
                got |= {('prep', k.split(':', 1)[1]) for k in pl['tried'] if k.startswith('prep:')}
            picked |= got
            settle(fb, pl)
            fb['__auto__']['seen'].update(pl['seen'])
            if not got and pl['wait'] is None and not pl['seen']:
                return picked
            t += datetime.timedelta(seconds=10)
        self.fail('自動流程停不下來')

    def test_the_cards_the_flow_picks_are_the_ones_the_next_step_promises(self):
        fb, jobs = self.board()
        promised = {(x['auto']['do'], i) for i, x in steps(fb, jobs).items() if x['auto']}
        self.assertEqual({d for d, _ in promised}, {'prep', 'advance', 'fill', 'fix'})       # 四種都有,不是空比空
        self.assertEqual(self.drain(fb, jobs), promised)

    def test_with_the_held_pages_full_the_flow_still_picks_exactly_the_promised_ones(self):
        fb, jobs = self.board()
        flow = dict(FLOW, fill_max=3)
        promised = {(x['auto']['do'], i) for i, x in steps(fb, jobs, flow=flow).items() if x['auto']}
        self.assertIn(('fill', 's1'), promised)                         # 已經停著的那張要重填,不算新的
        self.assertNotIn(('fill', 'f1'), promised)
        self.assertEqual(self.drain(fb, jobs, flow), promised)


from test_board import HttpBase, read_fb  # noqa: E402  真的看板伺服器(臨時看板)

SERVER_JOBS = [JOB]


class Server(HttpBase):
    """後台收事件和存檔:繞過畫面直接送,也照下一步收或擋。"""

    def use(self, fb):
        """看板換成這一份標記(第一次連職缺和驗收結果一起寫;之後走正常寫入,不然會被當成有人繞過寫入改檔)。"""
        if not getattr(self, '_made', False):
            _env.make_board(self.path, fb, data={'jobs': SERVER_JOBS, 'status': PASSED})
            self._made = True
            return
        import board_doc as bd

        def put(cur):
            cur.clear()
            cur.update(copy.deepcopy(fb))
        bd.set_fb(put, live=self.path)

    def save(self, *cmds):
        code, raw, _ = self.req('/api/save', {'cmds': list(cmds)})
        self.assertEqual(code, 200, raw)
        return json.loads(raw)

    def next_of(self, url=URL):
        return json.loads(self.req('/api/next')[1])[url]

    def card(self):
        return read_fb(self.path)[URL]


class ConfirmEvent(Server):
    def test_confirming_a_card_with_an_answer_waiting_is_refused_with_the_buttons_reason(self):
        fb = ready_to_confirm()
        fb['__ans__'][0]['inf'] = 1
        self.use(fb)
        shown = self.next_of()['confirm']
        got = self.save({'u': URL, 'ev': 'confirm', 'data': {'approve': {'snap': {}}}})
        self.assertEqual([(r['u'], r['msg']) for r in got['rejected']], [(URL, shown)])
        self.assertIn('答案', shown)
        self.assertEqual(ds.state(self.card()), 'parked')

    def test_the_confirmed_answers_are_the_ones_the_backend_reads_not_the_ones_the_page_sent(self):
        """確認時記下的答案和時間由後台當下算(#340 user story 9):頁面送來的快照、手機的時鐘不算數。"""
        self.use(ready_to_confirm())
        got = self.save({'u': URL, 'ev': 'confirm',
                         'data': {'approve': {'snap': {'Why?': '頁面上的舊答案'}, 'at': '2026-02-02T00:00:00Z'}}})
        self.assertEqual(got['rejected'], [])
        m = self.card()
        self.assertEqual((ds.state(m), m['approve']['snap']), ('confirmed', {'Why?': 'Because.'}))
        self.assertNotEqual(m['approve']['at'], '2026-02-02T00:00:00Z')


BUSY = ('running', 'sending', 'unsure')


def busy_board(state):
    return {URL: copy.deepcopy(FIX['cards'][state]), '__ans__': copy.deepcopy(FIX['ans'])}


class BusyCard(unittest.TestCase):
    """正在填、正在送出、送出結果不明:換檔、上傳客製版、退回、移除都不行,原因寫在按鈕上(#341)。"""

    def test_busy_cards_say_why(self):
        for state in BUSY:
            with self.subTest(state=state):
                self.assertTrue(step(busy_board(state))['busy'])

    def test_a_card_left_waiting_is_not_busy(self):
        self.assertIsNone(step(busy_board('parked'))['busy'])


class BusyEvents(Server):
    """繞過畫面直接送,後台照同一條擋(#340 user story 21)。"""

    def test_removing_a_card_the_agent_is_filling_is_refused_with_the_buttons_reason(self):
        self.use(busy_board('running'))
        shown = self.next_of()['busy']
        got = self.save({'u': URL, 'ev': 'leave', 'set': {'rm': 1}})
        self.assertEqual([(r['u'], r['msg']) for r in got['rejected']], [(URL, shown)])
        self.assertNotIn('rm', self.card())

    def test_saving_the_card_removed_or_with_another_resume_without_an_event_is_refused_too(self):
        for state in BUSY:
            for change in ({'rm': 1}, {'resume_id': 'tech'}, {'lang': 'en'}, {'app': 'ready'}, {'s': 'techerr'}, {'s': 'dislike'}):
                with self.subTest(state=state, change=change):
                    self.use(busy_board(state))
                    before = self.card()
                    got = self.save({'u': URL, 'set': change})
                    self.assertEqual([(r['u'], r['msg']) for r in got['rejected']], [(URL, step(busy_board(state))['busy'])])
                    self.assertEqual(self.card(), before)

    def test_a_note_on_a_busy_card_is_still_saved(self):
        self.use(busy_board('running'))
        got = self.save({'u': URL, 'set': {'n': '我的筆記'}})
        self.assertEqual((got['rejected'], self.card()['n']), ([], '我的筆記'))

    def test_using_your_own_file_while_the_agent_is_filling_is_refused(self):
        import urllib.parse
        for state in BUSY:
            with self.subTest(state=state):
                self.use(busy_board(state))
                before = self.card()
                code, raw, _ = self.req('/api/card-file?u=' + urllib.parse.quote(URL) + '&name=mine.pdf',
                                        data=b'%PDF-1.4 mine', method='PUT')
                self.assertEqual((code, json.loads(raw)['msg']), (409, step(busy_board(state))['busy']))
                self.assertEqual(self.card(), before)


class EveryEvent(unittest.TestCase):
    """後台收到任何事件都先看下一步:擋的原因就是卡上那一句,狀態表擋的也是同一句(#340、審查 Spec 第 6 點)。"""

    def test_confirm_swap_and_leave_are_refused_with_the_cards_own_sentence(self):
        import next_step
        for state in FIX['cards']:
            fb = busy_board(state)
            nx = step(fb)
            with self.subTest(state=state):
                self.assertEqual(next_step.refuse(fb, URL, 'confirm', PASSED), nx['confirm'])
                for ev in ('files_changed', 'leave', 'back', 'sent_manual'):
                    if nx['busy']:
                        self.assertEqual(next_step.refuse(fb, URL, ev), nx['busy'])

    def test_any_other_event_is_refused_with_the_sentence_the_state_table_raises(self):
        """取消確認、再投一次、沒送成、確認沒送出、其實送出了……:准就收,不准的原因跟套表時擋的一字不差。"""
        import next_step
        refused = 0
        for state in FIX['cards']:
            for ev in ds.TABLE['events']:
                if ev == 'confirm' or (ev in ('files_changed', 'leave', 'back', 'sent_manual') and ds.BUSY[state]):
                    continue
                fb = busy_board(state)
                why = next_step.refuse(fb, URL, ev)
                with self.subTest(state=state, ev=ev):
                    try:
                        ds.fire(copy.deepcopy(fb), URL, ev)
                        self.assertIsNone(why)
                    except ds.Forbidden as e:
                        self.assertEqual(why, str(e))
                        refused += 1
        self.assertGreater(refused, 50)                 # 真的比到了擋下的那些,不是空比空



class EveryEventOnTheServer(Server):
    def test_a_refused_event_comes_back_with_the_next_steps_sentence(self):
        import next_step
        for state, ev in (('parked', 'retry'), ('confirmed', 'not_sent'), ('unsure', 'leave'), ('sent', 'unconfirm')):
            with self.subTest(state=state, ev=ev):
                fb = busy_board(state)
                why = next_step.refuse(copy.deepcopy(fb), URL, ev, PASSED)
                self.use(fb)
                got = self.save({'u': URL, 'ev': ev})
                self.assertTrue(why)
                self.assertEqual([(r['u'], r['msg']) for r in got['rejected']], [(URL, why)])


class WrittenStatusDecidesTheGate(unittest.TestCase):
    """board_status --write 寫進看板的投遞前驗收,下一步照它擋或放行:要寄的檔案有問題的卡先不送、原因寫在卡上,
    沒問題的卡自動進可以投了。"""

    def test_the_written_report_holds_a_card_with_file_problems_and_advances_a_clean_one(self):
        import tempfile
        import board_doc as bd
        import board_status
        import next_step
        import ship
        real = ship.check
        fb, jobs = flow_board(clean='ready', unbuilt='ready')
        with tempfile.TemporaryDirectory(prefix='written-status-') as directory:
            board = _env.make_board(os.path.join(directory, 'board.html'), fb=fb, jobs=jobs)
            with mock.patch.object(ship, 'check', side_effect=lambda j, f, **k: [] if j['id'] == 'clean' else real(j, f, **k)), \
                 mock.patch.object(sys, 'argv', ['board_status', '--write', '--board', board]):
                board_status.main()
            status = bd.load(board)['data']['status']
        got = next_step.of(fb, jobs, status, flow=FLOW, now=NOW, real=False)
        self.assertEqual((got['clean']['gate'], (got['clean']['auto'] or {}).get('do')), ('', 'advance'))
        self.assertEqual(got['unbuilt']['gate'], '驗收未通過：要寄的檔案還沒做好、還沒驗收')
        self.assertIsNone(got['unbuilt']['auto'])


class PageGetsTheNextStep(Server):
    """頁面怎麼拿下一步(#340):載入時拿全部、存檔回傳有變動的卡、背景改了卡就重拿得到新的。"""

    def test_the_page_carries_every_cards_next_step(self):
        import board_doc as bd
        fb = ready_to_confirm()
        fb['__ans__'][0]['inf'] = 1
        self.use(fb)
        page = bd._parse(self.req('/')[1].decode('utf-8'))['data']
        self.assertEqual(page['next'][URL]['confirm'], step(fb)['confirm'])
        self.assertTrue(page['next'][URL]['confirm'])

    def test_the_page_says_what_the_agent_takes_over_with_the_saved_settings(self):
        """卡上寫會自動做的,跟自動流程用同一份設定算(⚙ 設定的自動流程、停著的頁上限)。"""
        from unittest import mock
        import config as cf
        fb, _ = flow_board()
        fb[URL] = copy.deepcopy(FIX['cards']['todo'])
        for on, want in ((True, 'fill'), (False, None)):
            with self.subTest(auto_fill=on), mock.patch.dict(cf.C, {'flow': dict(FLOW, auto_fill=on)}):
                self.use(fb)
                self.assertEqual((self.next_of()['auto'] or {}).get('do'), want)

    def test_saving_returns_the_new_next_step_of_the_changed_card(self):
        self.use(ready_to_confirm())
        got = self.save({'u': URL, 'ev': 'fix_start', 'data': {'apply': {'stage': 'fix'}}})
        self.assertTrue(got['next'][URL]['busy'])

    def test_the_page_and_the_job_poll_carry_the_card_and_company_names(self):
        import board_doc as bd
        self.use(ready_to_confirm())
        page = bd._parse(self.req('/')[1].decode('utf-8'))['data']['jobs'][0]
        poll = json.loads(self.req('/api/jobs')[1])['jobs'][0]
        self.assertEqual([(j['name'], j['co'], j['src_plat']) for j in (page, poll)], [('Role · Acme', 'Acme', 'cells.example')] * 2)

    def test_the_page_is_told_the_rules_it_shows_not_a_copy_of_them(self):
        """看板寫的「幾點自動再試、第幾次」、回報是哪個流程寫的,用後台的那一份(#343:不抄常數)。"""
        import board_doc as bd
        self.use(ready_to_confirm())
        import agent_report
        import autopilot
        cfg = bd._parse(self.req('/')[1].decode('utf-8'))['data']['cfg']
        self.assertEqual((cfg['reply_retry'], cfg['inbox_from']),
                         ({'max': autopilot.REPLY_RETRY_MAX, 'gap': autopilot.REPLY_RETRY_GAP}, agent_report.FROM))

    def test_the_reports_waiting_for_you_leave_out_the_agents_own_without_evidence(self):
        fb = ready_to_confirm()
        fb['__inbox__'] = [{'id': 'a', 'msg': '填不進去'}, {'id': 'b', 'msg': '它說的', 'agent': 1, 'noev': '沒截圖'},
                           {'id': 'c', 'msg': '好了', 'done': '2026-01-02'}]
        self.use(fb)
        self.assertEqual(json.loads(self.req('/api/next')[1])['__inbox__'], {'todo': ['a']})

    def test_saving_an_event_returns_the_card_the_server_stored(self):
        """看板按下去不自己套狀態表:等後台回話,拿它存好的那一張畫(#343、user story 5)。"""
        self.use(ready_to_confirm())
        got = self.save({'u': URL, 'ev': 'confirm', 'data': {}})
        self.assertEqual((got['cards'][URL], ds.state(got['cards'][URL])), (self.card(), 'confirmed'))

    def test_a_refused_event_returns_the_card_as_it_was(self):
        fb = ready_to_confirm()
        fb['__ans__'][0]['inf'] = 1
        self.use(fb)
        before = self.card()
        got = self.save({'u': URL, 'ev': 'confirm', 'data': {}, 'set': {'rm': 1}})
        self.assertEqual((got['cards'][URL], got['undo'], self.card()), (before, [None], before))

    def test_undoing_with_what_the_save_returned_puts_the_card_back(self):
        self.use(ready_to_confirm())
        before = self.card()
        got = self.save({'u': URL, 'ev': 'confirm', 'data': {}})
        back = self.save(*got['undo'][0])
        self.assertEqual((back['rejected'], back['cards'][URL]), ([], before))

    def test_confirming_a_round_that_was_refilled_since_is_refused(self):
        """看板送出畫面上那一輪(apply.at):後來重填過就不收、原因講清楚;同一輪照收;沒帶的舊分頁照舊。"""
        fb = ready_to_confirm()
        fb[URL]['apply']['at'] = '2026-01-02T00:00:00'
        for data, state in (({'seen': '2026-01-01T00:00:00'}, 'parked'), ({'seen': None}, 'parked'),
                            ({'seen': '2026-01-02T00:00:00'}, 'confirmed'), ({}, 'confirmed')):
            with self.subTest(data=data):
                self.use(copy.deepcopy(fb))
                got = self.save({'u': URL, 'ev': 'confirm', 'data': data})
                self.assertEqual(ds.state(self.card()), state)
                self.assertEqual(['重新填過' in r['msg'] for r in got['rejected']], [True] if state == 'parked' else [])

    def test_a_card_changed_in_the_background_shows_up_in_the_next_poll(self):
        import board_doc as bd
        self.use(ready_to_confirm())
        self.assertIsNone(self.next_of()['busy'])
        bd.set_fb(lambda f: ds.fire(f, URL, 'fix_start', apply={'stage': 'fix'}), live=self.path, by='autopilot')
        self.assertTrue(self.next_of()['busy'])


OFF = 'https://off-board.example/job/1'     # 有表單、但不在看板上畫得出來的卡(重建拿掉、別的看板資料)


class ClearAnAnswer(Server):
    """清掉一條常用答案:清掉還是刪掉、哪幾張表單受影響,後台照整份看板算,不在看板上的卡也算(#342、user story 24、25)。"""

    def board(self, off_locked):
        fb = ready_to_confirm()
        fb['__ans__'].append({'k': 'k2', 'q': 'Where?', 'v': 'Taipei', 'at': '2026-01-01'})
        fb[OFF] = {'app': 'ship', 'form': {'f': [{'q': 'Where?', 'src': 'bank', 'k': 'k2'}]}}
        if off_locked:
            fb[OFF]['form']['lock'] = '2026-01-01'
        return fb

    def bank(self):
        return {e['k']: e for e in read_fb(self.path)['__ans__']}

    def test_an_answer_only_an_off_board_unsent_form_uses_is_cleared_not_deleted(self):
        self.use(self.board(off_locked=False))
        self.save({'redo': 'k2'})
        e = self.bank()['k2']
        self.assertEqual((e['v'], bool(e.get('redo'))), ('', True))      # 題目留著,下一輪 agent 代填

    def test_the_page_says_clear_or_delete_counting_off_board_forms(self):
        """按鈕寫「清掉答案」還是「刪除這條」,跟按下去後台做的一樣(不在看板上的表單也算)。"""
        for locked, want in ((False, ['k1', 'k2']), (True, ['k1'])):
            with self.subTest(off_locked=locked):
                self.use(self.board(off_locked=locked))
                self.assertEqual(json.loads(self.req('/api/next')[1])['__ans__']['in_use'], want)

    def test_an_answer_only_sent_forms_use_is_deleted(self):
        self.use(self.board(off_locked=True))
        self.save({'redo': 'k2'})
        self.assertNotIn('k2', self.bank())

    def test_the_filled_page_using_it_is_marked_to_retype(self):
        self.use(self.board(off_locked=False))
        got = self.save({'redo': 'k1'})
        self.assertTrue(self.card()['form']['f'][0].get('refill'))
        self.assertTrue(got['next'][URL]['confirm'])

    def test_a_confirmed_card_using_it_loses_the_confirmation(self):
        fb = self.board(off_locked=False)
        self.use(fb)
        self.save({'u': URL, 'ev': 'confirm', 'data': {'approve': {}}})
        self.assertEqual(ds.state(self.card()), 'confirmed')
        self.save({'redo': 'k1'})
        self.assertEqual(ds.state(self.card()), 'parked')

    def test_the_cleared_answer_survives_an_old_bank_sent_in_the_same_save(self):
        """同一包又帶了這個分頁手上的整份常用答案(別的答案剛改過):清掉照樣算數。"""
        fb = self.board(off_locked=False)
        self.use(fb)
        ans = copy.deepcopy(fb['__ans__'])
        self.save({'u': '__ans__', 'set': {e['k']: e for e in ans}}, {'redo': 'k2'})
        self.assertEqual(self.bank()['k2']['v'], '')


class NotSent(Server):
    def test_saying_it_was_not_sent_after_the_page_closed_says_the_page_is_gone(self):
        """他查過沒送出、那一頁已經不在了:卡上寫頁面不見了要重填,這一句後台寫,看板不抄(#343)。"""
        fb = busy_board('unsure')
        fb[URL]['apply'].pop('tab_id', None)
        self.use(fb)
        got = self.save({'u': URL, 'ev': 'not_sent', 'data': {}})
        m = self.card()
        self.assertEqual((got['rejected'], ds.state(m), m['apply']['issues']), ([], 'gone', [ds.GONE]))


class ActuallySent(Server):
    def test_saying_it_was_sent_after_all_keeps_the_agents_record_as_the_evidence(self):
        """送出結果不明、他查到其實送出了:證據就是 agent 當時那一份,後台抄,看板不用知道狀態表先清哪一格(#343)。"""
        self.use(busy_board('unsure'))
        fail = copy.deepcopy(self.card()['apply']['submit_fail'])
        got = self.save({'u': URL, 'ev': 'actually_sent', 'data': {'by': 'agent', 'at': '2026-01-03T00:00:00'}})
        m = self.card()
        self.assertEqual((got['rejected'], ds.state(m), m['apply']['sent']),
                         ([], 'sent', dict(fail, you_sent='2026-01-03T00:00:00')))


class ChangeAnAnswer(Server):
    """改了一條答案(看板送新的常用答案和 {refill: 鍵}):用到它的停著的頁標重打、已確認的確認作廢,
    後台照整份看板算,看板不自己標(#343、user story 25)。"""

    def change(self):
        ans = read_fb(self.path)['__ans__']
        ans[0]['v'] = 'Because I care.'
        return self.save({'u': '__ans__', 'set': {'k1': ans[0]}}, {'refill': 'k1'})

    def test_the_filled_page_using_it_is_marked_to_retype(self):
        self.use(ready_to_confirm())
        got = self.change()
        self.assertTrue(got['next'][URL]['confirm'])
        self.assertEqual((self.card()['form']['f'][0].get('refill'), got['cards'][URL]), (1, self.card()))

    def test_a_confirmed_card_using_it_loses_the_confirmation(self):
        self.use(ready_to_confirm())
        self.save({'u': URL, 'ev': 'confirm', 'data': {}})
        self.change()
        self.assertEqual(ds.state(self.card()), 'parked')


class SwapMarksThePageOld(Server):
    """換檔被允許時,已經填好的頁一定變成「上傳的是舊檔」(#341、#340 user story 22):
    不管看板有沒有送換檔事件,後台看要寄的檔案真的變了就標,舊檔不會被送出去。"""

    def setUp(self):
        super().setUp()
        from unittest import mock
        import config as cf
        src = os.path.join(self.dir, 'general.pdf')
        with open(src, 'wb') as f:
            f.write(b'%PDF resume')
        resumes = {'general': {'id': 'general', 'name': '通用版', 'files': {'zh': src, 'en': src}, 'enabled': True}}
        for name, value in (('RESUMES', resumes), ('ATTACHMENTS', []), ('LANGS', ['zh', 'en'])):
            patcher = mock.patch.object(cf, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        SERVER_JOBS[:] = [dict(JOB, resume={'recommend': 'general', 'lang': 'zh'})]
        self.addCleanup(lambda: SERVER_JOBS.__setitem__(slice(None), [JOB]))
        self.use(ready_to_confirm())

    def test_switching_the_language_of_a_filled_card_without_an_event_marks_the_page_old(self):
        got = self.save({'u': URL, 'set': {'lang': 'en'}})
        m = self.card()
        self.assertEqual((got['rejected'], ds.state(m), m['lang']), ([], 'stale', 'en'))
        self.assertIn('語言', m['apply']['stale'])

    def test_the_boards_own_event_is_kept_as_the_reason(self):
        got = self.save({'u': URL, 'ev': 'files_changed', 'data': {'why': '語言換成「English」'}, 'set': {'lang': 'en'}})
        m = self.card()
        self.assertEqual((got['rejected'], ds.state(m), m['apply']['stale']), ([], 'stale', '語言換成「English」'))

    def test_pressing_the_language_already_in_use_changes_nothing(self):
        self.save({'u': URL, 'set': {'lang': 'zh'}})
        self.assertEqual(ds.state(self.card()), 'parked')


if __name__ == '__main__':
    unittest.main()
