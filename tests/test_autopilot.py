"""流程自動往下跑(tools/autopilot.py):替他按「跑準備區／可投遞／填表／查回音」的規則。

鎖住四個會出事的地方:開啟當下已在流程裡的卡不碰(不然一開就派幾十隻 agent)、
失敗過的不自動重跑(不然同一張永遠重跑)、驗收要等這張進來之後跑的那一輪、任何路徑都不會替他送出。"""
import datetime, json, os, tempfile, time, unittest
from unittest import mock
import _env  # noqa: F401
import chrome_door
import autopilot as ap
import board_doc as bd
import board_status
import delivery_state as ds
import demo
import next_step

CFG = {'auto_prep': True, 'auto_advance': True, 'auto_fill': True, 'replies_at': '09:00'}
NOW = datetime.datetime(2026, 1, 5, 10, 0)
OKST = {'schema_version': board_status.SCHEMA_VERSION, 'issues': []}


def data(*ids, **kw):
    return {'jobs': [dict({'id': i}, **kw.get(i, {})) for i in ids], 'status': kw.get('status', OKST)}


def run(d, fb, built=0, tried=None, building=False, running=None, now=NOW, real=True, cfg=CFG, last=None,
        add_waiting=0, add_last=None):
    """built、tried:最近跑完的那一輪、最近一輪幾點開始的(秒);tried 沒給就是跑完的那一輪。"""
    build = {'built': built, 'tried': built if tried is None else tried, 'running': building}
    return ap.plan(d, fb, build=build, running=running or {}, now=now, cfg=cfg, real=real, replies_last=last,
                   add_waiting=add_waiting, add_last=add_last)


def auto(**kw):
    a = {'since': '2026-01-01T00:00:00', 'skip': [], 'tried': [], 'seen': {}}
    a.update(kw)
    return a


class PlanTest(unittest.TestCase):
    def test_first_time_records_backlog_and_does_nothing_else(self):
        fb = {'a': {'app': 'prep'}, 'b': {'app': 'ship'}, 'c': {'s': 'like'}, 'd': {'app': 'ready', 'rm': 1}}
        p = run(data('a', 'b', 'c', 'd'), fb)
        self.assertEqual(p['init']['skip'], ['a', 'b'])
        self.assertIsNone(p['prep']); self.assertEqual(p['fill'], []); self.assertEqual(p['advance'], [])

    def test_backlog_is_never_touched(self):
        fb = {'__auto__': auto(skip=['a', 'b']), 'a': {'app': 'prep'}, 'b': {'app': 'ship'}}
        p = run(data('a', 'b'), fb)
        self.assertIsNone(p['prep']); self.assertEqual(p['fill'], [])

    def test_prep_takes_every_card_handed_to_it_in_one_round(self):
        fb = {'__auto__': auto(), 'a': {'app': 'prep'}, 'b': {'app': 'prep'}}
        self.assertEqual(run(data('a', 'b'), fb)['prep'], 'all')
        fb['__auto__']['skip'] = ['b']
        self.assertEqual(run(data('a', 'b'), fb)['prep'], ['a'])
        fb['c'] = {'app': 'prep'}         # 混著沒交給自動的 b:交給它的 a、c 一輪派完,不是一輪一張(#724)
        p = run(data('a', 'b', 'c'), fb)
        self.assertEqual((p['prep'], p['tried']), (['a', 'c'], ['prep:a', 'prep:c']))

    def test_prep_failure_or_tried_is_not_rerun(self):
        fb = {'__auto__': auto(tried=['prep:a']), 'a': {'app': 'prep'}, 'b': {'app': 'prep'}}
        d = data('a', 'b', b={'prep_note': '抓不到 JD'})
        self.assertIsNone(run(d, fb)['prep'])

    def test_prep_waits_while_running(self):
        fb = {'__auto__': auto(), 'a': {'app': 'prep'}}
        self.assertIsNone(run(data('a'), fb, running={'prep': True})['prep'])

    def test_advance_waits_for_a_build_after_the_card_arrived(self):
        fb = {'__auto__': auto(), 'a': {'app': 'ready'}}
        t = NOW.timestamp()
        p = run(data('a'), fb, built=t - 60)
        self.assertEqual(p['advance'], []); self.assertEqual(p['seen'], {'a': t}); self.assertTrue(p['build'])
        fb['__auto__']['seen'] = p['seen']
        self.assertEqual(run(data('a'), fb, built=t - 60, tried=t + 1, building=True)['advance'], [])  # 還沒有新的一輪
        self.assertFalse(run(data('a'), fb, built=t - 60, tried=t + 1, building=True)['build'])        # 已經在建了
        self.assertEqual(run(data('a'), fb, built=t + 1)['advance'], ['a'])

    def test_advance_once_then_manual_back_stays(self):
        fb = {'__auto__': auto(seen={'a': 0}), 'a': {'app': 'ready'}}
        p = run(data('a'), fb, built=1)
        self.assertEqual(p['advance'], ['a']); self.assertIn('adv:a', p['tried'])
        fb['__auto__']['tried'] = p['tried']
        self.assertEqual(run(data('a'), fb, built=5)['advance'], [])

    def test_advance_seen_during_a_running_build_waits_for_the_next_one(self):
        # 正在跑的那一輪是看到這張之前開始的,可能沒建到它:跑完不算,接著補建一輪
        fb = {'__auto__': auto(), 'a': {'app': 'ready'}}
        t = NOW.timestamp()
        fb['__auto__']['seen'] = run(data('a'), fb, built=t - 60, tried=t - 10, building=True)['seen']
        p = run(data('a'), fb, built=t - 10)
        self.assertEqual(p['advance'], []); self.assertTrue(p['build'])

    def test_a_build_that_did_not_finish_is_not_retried_by_the_flow(self):
        # 看到這張之後開始的那一輪沒跑完(來源壞了):等他改了東西存檔再建,自動流程不每分鐘重跑
        fb = {'__auto__': auto(seen={'a': NOW.timestamp()}), 'a': {'app': 'ready'}}
        p = run(data('a'), fb, built=NOW.timestamp() - 60, tried=NOW.timestamp() + 1)
        self.assertEqual(p['advance'], []); self.assertFalse(p['build'])

    def test_blocked_cards_stay(self):
        fb = {'__auto__': auto(seen={'a': 0, 'b': 0}), 'a': {'app': 'ready'},
              'b': {'app': 'ready', 'resume_id': 'general',
                    'custom_docs': {'resume:general:zh': {'status': 'review', 'name': '履歷'}}}}
        st = {'schema_version': board_status.SCHEMA_VERSION, 'issues': [{'jid': 'a', 'msg': '職缺已下架'}]}
        self.assertEqual(run(data('a', 'b', status=st), fb, built=1)['advance'], [])
        self.assertEqual(run(data('a', 'b', status=None), fb, built=1)['advance'], [])

    def test_custom_record_of_a_file_this_card_no_longer_sends_does_not_block(self):
        # 客製檔等你看的時候換了這張的履歷:舊履歷那筆紀錄留著(換回來還在),但不會寄出去,不能擋推進。
        # 以前擋推進看的是每一筆紀錄,要寄的檔案那邊只看現在這幾份,卡永遠卡在待你決定,也沒有按鈕解得開
        fb = {'__auto__': auto(seen={'b': 0}),
              'b': {'app': 'ready', 'resume_id': 'tech',
                    'custom_docs': {'resume:general:zh': {'status': 'review', 'name': '通用版'}}}}
        self.assertEqual(run(data('b'), fb, built=1)['advance'], ['b'])
        fb['b']['custom_docs']['resume:tech:zh'] = {'status': 'working', 'name': '技術版'}
        self.assertEqual(run(data('b'), fb, built=1)['advance'], [])

    def test_blocked_company_stays_in_ready(self):
        url = 'https://jobs.lever.co/acme/example'
        fb = {'__auto__': auto(seen={url: 0}), '__block__': ['Acme, Inc.'],
              url: {'app': 'ready'}}
        job = {url: {'target': 'Engineer · Acme, Inc.'}}
        self.assertEqual(run(data(url, **job), fb, built=1)['advance'], [])

    def test_unverified_link_hint_does_not_block_auto_advance(self):
        fb = {'__auto__': auto(seen={'a': 0}), 'a': {'app': 'ready'}}
        st = {'schema_version': board_status.SCHEMA_VERSION,
              'issues': [{'jid': 'a', 'stage': 'ready', 'kind': 'unverified', 'soft': True,
                          'msg': '職缺頁擷取失敗,狀態未知'}]}
        self.assertEqual(run(data('a', status=st), fb, built=1)['advance'], ['a'])

    def test_jobs_waiting_for_an_agent_are_retried_every_hour(self):
        # 貼網址加入碰到 agent 都不能用、存著還沒寫的:隔一小時自己再跑一次,不用他再貼(跟自動流程開沒開無關)
        fb = {'__auto__': auto()}
        t = NOW.timestamp()
        self.assertTrue(run(data(), fb, add_waiting=3, add_last={'phase': 'waiting', 'finished_at': t - 3601})['add'])
        self.assertFalse(run(data(), fb, add_waiting=3, add_last={'phase': 'waiting', 'finished_at': t - 60})['add'])
        self.assertFalse(run(data(), fb, add_waiting=3, running={'add': True})['add'])
        self.assertTrue(run(data(), fb, add_waiting=3, add_last={'phase': 'died', 't0': t - 3601})['add'])      # 做到一半當掉
        self.assertFalse(run(data(), fb, add_waiting=3, add_last={'phase': 'stopped', 'finished_at': t - 3601})['add'])   # 他按了停止
        self.assertFalse(run(data(), fb, add_waiting=0)['add'])

    def test_sandbox_advances_without_a_build(self):
        fb = {'__auto__': auto(), 'a': {'app': 'ready'}}
        self.assertEqual(run(data('a'), fb, real=False)['advance'], ['a'])

    def test_unfilled_cards_are_filled_together_up_to_the_parallel_setting_and_the_page_cap(self):
        """一輪派幾張照「同時填幾張」,派出去的加上已經停著的不超過「最多停幾張」;剩下的下一輪再派(#445)。"""
        fb = {'__auto__': auto(), **{i: {'app': 'ship'} for i in 'abcd'}}
        p = run(data(*'abcd'), fb, cfg=dict(CFG, fill_parallel=3))
        self.assertEqual((p['fill'], p['tried']), (['a', 'b', 'c'], ['fill:a:new', 'fill:b:new', 'fill:c:new']))
        fb['__auto__']['tried'] = p['tried']
        self.assertEqual(run(data(*'abcd'), fb)['fill'], ['d'])
        fb['__auto__']['tried'] = []
        self.assertEqual(run(data(*'abcd'), fb, cfg=dict(CFG, fill_parallel=1))['fill'], ['a'])
        fb['a'] = {'app': 'ship', 'ds': 'parked', 'apply': {'stage': 'fill', 'at': 't1', 'tab_id': '7'}}
        self.assertEqual(run(data(*'abcd'), fb, cfg=dict(CFG, fill_max=2))['fill'], ['b'])          # 停著一張,只剩一個位子
        # 停著、要重填的那張不多佔位子,跟新的一起派
        fb['a'] = {'app': 'ship', 'ds': 'stale', 'apply': {'stage': 'fill', 'at': 't1', 'tab_id': '7', 'stale': '履歷換了'}}
        self.assertEqual(run(data(*'abcd'), fb, cfg=dict(CFG, fill_max=2))['fill'], ['a', 'b'])

    def test_apply_again_is_filled_again(self):
        # 第一次是自動填的(fill:a:new 用掉了),被拒後他按「🔁 再投一次」:表單和填表紀錄收進 tries、回到可投遞。
        # 卡上寫「排隊中:會自動填這張」,自動流程就要真的再填一次
        fb = {'__auto__': auto(tried=['fill:a:new']), 'a': {'app': 'ship', 'tries': [{'app': 'sent', 'form': {'lock': 1}}]}}
        p = run(data('a'), fb)
        self.assertEqual(p['fill'], ['a'])
        fb['__auto__']['tried'] += p['tried']
        self.assertEqual(run(data('a'), fb)['fill'], [])                        # 這一次也只填一次

    def test_fill_skips_filled_approved_sent_and_running(self):
        # 填了卡住、停著等你、你已確認、已送出、沒填成(原因在卡上等他)都不自動填
        fb = {'__auto__': auto(), 'a': {'app': 'ship', 'ds': 'stuck', 'apply': {'stage': 'fill', 'at': 't1', 'tab_id': '7'}},
              'b': {'app': 'ship', 'ds': 'confirmed', 'approve': {'at': 'x'}}, 'c': {'app': 'ship', 'ds': 'parked'},
              'd': {'app': 'sent', 'ds': 'sent'}, 'f': {'app': 'ship', 'ds': 'nopage', 'apply': {'stage': 'fill', 'at': 't1'}}}
        self.assertEqual(run(data('a', 'b', 'c', 'd', 'f'), fb)['fill'], [])
        fb['e'] = {'app': 'ship'}
        self.assertEqual(run(data('a', 'b', 'c', 'd', 'e', 'f'), fb, running={'apply': True})['fill'], [])

    def test_nothing_that_needs_the_agents_browser_is_queued_while_another_job_uses_it(self):
        # 共用 agent 瀏覽器的工作一次只跑一個;自動流程跟後台擋人的是同一份(以前自動流程那份少了「全部同步」,
        # 同步跑著時照樣排填表,再被後台擋回來)
        import jobrun
        fb = {'__auto__': auto(), 'e': {'app': 'ship'}}
        self.assertEqual(run(data('e'), fb)['fill'], ['e'])
        for job in jobrun.BROWSER_JOBS:
            self.assertEqual(run(data('e'), fb, running={job: True})['fill'], [], job)
        self.assertIn('sync', jobrun.BROWSER_JOBS)

    def test_fill_stops_when_enough_filled_pages_are_waiting_for_him(self):
        # 每張填好的都開著一個分頁等他看:停滿了就先不填新的,他核准(送出)或退掉一張再接著填
        held = {'app': 'ship', 'ds': 'parked', 'apply': {'stage': 'fill', 'at': 't1', 'tab_id': '7'}}
        fb = {'__auto__': auto(), 'a': dict(held), 'b': dict(held), 'c': {'app': 'ship'}}
        cfg = dict(CFG, fill_max=2)
        self.assertEqual(run(data('a', 'b', 'c'), fb, cfg=cfg)['fill'], [])
        # 已經停著、履歷換過要重填的那張不算新的,照樣填
        fb['a'] = {'app': 'ship', 'ds': 'stale', 'apply': dict(held['apply'], stale='履歷換了')}
        self.assertEqual(run(data('a', 'b', 'c'), fb, cfg=cfg)['fill'], ['a'])
        fb['a'] = {'app': 'sent', 'ds': 'sent', 'form': {'lock': 1}}      # 他送出了一張:空出位子
        self.assertEqual(run(data('a', 'b', 'c'), fb, cfg=cfg)['fill'], ['c'])

    def test_the_cap_counts_codex_and_claude_pages_together(self):
        """停著的頁上限是 Codex、Claude 合計(兩家的頁都佔他要看的一頁)。"""
        fb = {'__auto__': auto(), 'a': {'app': 'ship', 'ds': 'parked', 'apply': {'stage': 'fill', 'tab_id': '7', 'runtime': 'codex'}},
              'b': {'app': 'ship', 'ds': 'stuck', 'apply': {'stage': 'fill', 'tab_id': '8', 'runtime': 'claude-code'}},
              'c': {'app': 'ship'}}
        self.assertEqual(run(data('a', 'b', 'c'), fb, cfg=dict(CFG, fill_max=2))['fill'], [])
        self.assertEqual(run(data('a', 'b', 'c'), fb, cfg=dict(CFG, fill_max=3))['fill'], ['c'])

    def test_a_card_that_was_not_sent_after_all_is_filled_again_once(self):
        """「已試過」分第幾輪(修正 10):沒送成回到還沒填的卡,上一輪收進投遞歷史,自動流程再填一次(只一次)。"""
        fb = {'__auto__': auto(tried=['fill:a:new']),
              'a': {'app': 'ship', 'history': [{'event': 'undo_sent', 'apply': {'stage': 'fill'}}]}}
        p = run(data('a'), fb)
        self.assertEqual(p['fill'], ['a'])
        fb['__auto__']['tried'] += p['tried']
        self.assertEqual(run(data('a'), fb)['fill'], [])

    def test_after_not_sent_after_all_the_card_is_auto_filled_and_stops_before_submit(self):
        """看板按「沒送成」(#303):agent 送出、表單鎖著的卡回到還沒填(表單留著、解凍),自動流程當成新的一次填它,
        填好停在送出前(停著等你),不會自己送出。"""
        sent = {'app': 'sent', 'ds': 'sent', 'sent_by': 'agent', 'sent_at': '2026-01-02',
                'form': {'plat': 'x', 'f': [{'q': 'Q', 'src': 'bank', 'k': 'k1'}], 'lock': 1},
                'apply': {'stage': 'fill', 'at': '2026-01-01T00:00:00', 'tab_id': '',
                          'sent': {'at': '2026-01-02T00:05:00', 'text': '已收到申請'}}}
        fb = {'__auto__': auto(tried=['fill:a:2026-01-01T00:00:00', 'fill:a:new']), 'a': sent}
        ds.fire(fb, 'a', 'undo_sent', at='2026-01-03T00:00:00')
        self.assertIn('form', fb['a'])
        p = run(data('a'), fb)
        self.assertEqual(p['fill'], ['a'])
        ds.fire(fb, 'a', 'fill_start', apply={'stage': 'fill', 'at': '2026-01-04T00:00:00', 'issues': []})
        ds.fire(fb, 'a', 'fill_ok', apply={'stage': 'fill', 'at': '2026-01-04T00:00:00', 'issues': [], 'tab_id': '9'})
        self.assertEqual((ds.state(fb['a']), fb['a']['app']), ('parked', 'ship'))
        self.assertFalse(ds.allowed(fb['a'], 'submit_start'))    # 只有你已確認能走到正在送出

    def test_stale_fill_is_refilled_once(self):
        fb = {'__auto__': auto(), 'a': {'app': 'ship', 'ds': 'stale', 'apply': {'stage': 'fill', 'at': 't1', 'stale': '履歷換了'}}}
        p = run(data('a'), fb)
        self.assertEqual(p['fill'], ['a'])
        fb['__auto__']['tried'] = p['tried']
        self.assertEqual(run(data('a'), fb)['fill'], [])

    def test_page_gone_is_refilled_once(self):
        # 那一頁的工作區被關掉了:卡住的卡平常等他,但頁面不見不是他要處理的事,自動重填
        fb = {'__auto__': auto(), 'a': {'app': 'ship', 'ds': 'parked', 'apply': {'stage': 'fill', 'at': '2026-01-05T09:00:00', 'tab_id': '7'}}}
        self.assertTrue(ds.try_fire(fb, 'a', 'page_lost', issues=[chrome_door.GONE]))
        p = run(data('a'), fb)
        self.assertEqual(p['fill'], ['a'])
        fb['__auto__']['tried'] = p['tried']
        self.assertEqual(run(data('a'), fb)['fill'], [])

    def test_changing_files_after_approval_requires_new_fill_and_approval(self):
        fb = {'__auto__': auto(), 'a': {'app': 'ship', 'ds': 'confirmed', 'approve': {'at': 't1'},
              'apply': {'stage': 'fill', 'at': 't1', 'tab_id': '7'}, 'form': {'f': []}}}
        ds.fire(fb, 'a', 'files_changed', why='履歷換了')
        self.assertEqual(run(data('a'), fb)['fill'], ['a'])
        self.assertNotIn('approve', fb['a'])

    def _filled(self, state='parked', **apply):
        a = dict({'stage': 'fill', 'at': 't1', 'session': 's1', 'tab_id': '7'}, **apply)
        return {'__ans__': [{'k': 'why', 'q': '為什麼', 'zh': '新的', 'v': 'new'}],
                '__auto__': auto(), 'a': {'app': 'ship', 'ds': state, 'apply': a,
                                          'form': {'f': [{'q': '為什麼', 'src': 'bank', 'k': 'why', 'refill': 1}]}}}

    def test_refix_waits_until_he_stops_editing_then_runs_once(self):
        fb = self._filled()
        p = run(data('a'), fb)
        self.assertIsNone(p['fix']); self.assertEqual(p['fill'], [])            # 剛改:先等他停手
        self.assertEqual(p['wait'], 60); self.assertIn('a', p['rf'])
        fb['__auto__']['rf'] = p['rf']
        later = NOW + datetime.timedelta(seconds=30)
        self.assertAlmostEqual(run(data('a'), fb, now=later)['wait'], 30)
        fb['__ans__'][0]['zh'] = '又改了'                                    # 又改一次:重新等
        p2 = run(data('a'), fb, now=NOW + datetime.timedelta(seconds=90))
        self.assertIsNone(p2['fix']); self.assertIn('a', p2['rf'])
        fb['__auto__']['rf'] = p2['rf']
        p3 = run(data('a'), fb, now=NOW + datetime.timedelta(seconds=151))
        self.assertEqual(p3['fix'], 'a'); self.assertEqual(p3['tried'], [])
        fb['__auto__']['rf']['a']['sent'] = True                         # 自動流程叫過了(真的發動才記)
        self.assertIsNone(run(data('a'), fb, now=NOW + datetime.timedelta(seconds=300))['fix'])

    def test_refix_skips_stuck_stale_unfilled_and_waits_for_running(self):
        for st, kw in (('stuck', {}), ('stale', {'stale': '履歷換了'}), ('parked', {'session': ''}), ('confirmed', {})):
            fb = self._filled(st, **kw)
            self.assertFalse(run(data('a'), fb, real=False)['rf'], (st, kw))
        fb = self._filled()
        fb['a']['form']['f'].append({'q': '還沒答', 'src': 'bank', 'k': 'nope'})   # 還有答案等他確認
        self.assertFalse(run(data('a'), fb)['rf'])
        fb = self._filled()
        self.assertFalse(run(data('a'), fb, running={'apply': True})['rf'])
        fb['a'].update(app='sent', ds='sent')
        self.assertFalse(run(data('a'), fb)['rf'])

    def test_refix_goes_before_fill_and_blocks_it(self):
        fb = self._filled()
        fb['__auto__']['rf'] = {'a': {'sig': next_step.fix_sig(fb, 'a'), 'since': '2026-01-01T00:00:00'}}
        fb['b'] = {'app': 'ship'}
        p = run(data('a', 'b'), fb)
        self.assertEqual(p['fix'], 'a'); self.assertEqual(p['fill'], [])

    def test_an_uncertain_submit_is_not_touched_automatically(self):
        # 送出沒確認成功(可能其實送出去了):自動流程不替它重打、也不重填,等他先確認到底送出沒有
        sf = {'at': 't1', 'problems': ['沒看到成功頁面']}
        fb = self._filled('unsure', submit_fail=sf)
        fb['__auto__']['rf'] = {'a': {'sig': next_step.fix_sig(fb, 'a'), 'since': '2026-01-01T00:00:00'}}
        self.assertIsNone(run(data('a'), fb)['fix'])
        ds.fire(fb, 'a', 'page_lost', issues=[ds.GONE])                    # Chrome 關過:仍是送出結果不明
        self.assertEqual(run(data('a'), fb)['fill'], [])
        ds.fire(fb, 'a', 'not_sent', issues=[ds.GONE])                      # 他確認過沒送出、頁也不在:重填
        self.assertEqual(run(data('a'), fb)['fill'], ['a'])

    def test_replies_once_a_day_after_the_time(self):
        fb = {'__auto__': auto(), 'a': {'app': 'sent'}}
        self.assertTrue(run(data('a'), fb)['replies'])
        self.assertFalse(run(data('a'), fb, now=NOW.replace(hour=8))['replies'])
        fb['__auto__']['replies_day'] = '2026-01-05'
        self.assertFalse(run(data('a'), fb)['replies'])
        self.assertFalse(run(data('a'), {'__auto__': auto(), 'a': {'app': 'sent', 'oc': 'rej'}})['replies'])

    def test_failed_replies_run_is_retried_hourly_that_day_at_most_three_times(self):
        """#289 決定 3:排程那一輪沒跑成(failed,或跑到一半死掉 died),當天每小時再試一次,最多再試 3 次。"""
        def last(phase, mins, key='finished_at'):
            return {'phase': phase, key: (NOW - datetime.timedelta(minutes=mins)).timestamp()}
        fb = {'__auto__': auto(replies_day='2026-01-05'), 'a': {'app': 'sent'}}
        self.assertTrue(run(data('a'), fb, last=last('failed', 61))['replies'])
        self.assertTrue(run(data('a'), fb, last=last('died', 61, 't0'))['replies'])
        self.assertFalse(run(data('a'), fb, last=last('failed', 30))['replies'])        # 還不到一小時
        self.assertFalse(run(data('a'), fb, last=last('done', 120))['replies'])
        self.assertFalse(run(data('a'), fb, last=last('incomplete', 120))['replies'])   # 部分完成不是沒跑成
        self.assertFalse(run(data('a'), fb, last=last('failed', 11 * 60))['replies'])   # 昨天沒跑成的不算今天的
        fb['__auto__']['replies_retry'] = {'day': '2026-01-05', 'n': 2}
        self.assertTrue(run(data('a'), fb, last=last('failed', 61))['replies'])
        fb['__auto__']['replies_retry'] = {'day': '2026-01-05', 'n': 3}
        self.assertFalse(run(data('a'), fb, last=last('failed', 61))['replies'])
        fb['__auto__']['replies_retry'] = {'day': '2026-01-04', 'n': 3}                   # 昨天的次數不算
        self.assertTrue(run(data('a'), fb, last=last('failed', 61))['replies'])

    def test_checking_one_card_does_not_stand_in_for_the_whole_round(self):
        """他按「只查這張」的結果不算每天那一輪的:那一輪沒跑成照樣再試,跑成了就不因單查失敗整輪重來(#391)。"""
        def status(phase, mins):
            return {'phase': phase, 'finished_at': (NOW - datetime.timedelta(minutes=mins)).timestamp()}
        fb = {'__auto__': auto(replies_day='2026-01-05'), 'a': {'app': 'sent'}, 'b': {'app': 'sent'}}
        for whole, one, again in (('failed', 'done', True), ('done', 'failed', False), (None, 'failed', False)):
            last = dict(status(one, 61), url='b', **({'round': status(whole, 62)} if whole else {}))
            self.assertEqual(run(data('a', 'b'), fb, last=last)['replies'], again, (whole, one))

    def test_invalid_saved_replies_time_never_wraps_to_another_hour(self):
        fb = {'__auto__': auto(), 'a': {'app': 'sent'}}
        self.assertFalse(run(data('a'), fb, cfg=dict(CFG, replies_at='99:99'))['replies'])

    def test_switches_off(self):
        fb = {'__auto__': auto(), 'a': {'app': 'prep'}, 'b': {'app': 'ship'}, 'c': {'app': 'sent'}}
        p = run(data('a', 'b', 'c'), fb, cfg={'replies_at': ''})
        self.assertIsNone(p['prep']); self.assertEqual(p['fill'], []); self.assertFalse(p['replies'])


from _env import read_board as _read  # noqa: E402


class PilotStepTest(unittest.TestCase):
    """接上一份真的看板檔:寫得進 __auto__、推進得了可投遞、派出去的只有填表,不會送出。"""

    def setUp(self):
        self.dir = self.enterContext(tempfile.TemporaryDirectory(prefix='autopilot-'))
        self.board = demo.build(os.path.join(self.dir, 'board.html'))
        self.calls = []

    def pilot(self, real=False):
        def start_run(kind, args):
            self.calls.append((kind, args)); return 200, {}
        return ap.Pilot(self.board, start_run, lambda k: {}, lambda: {'built': 0, 'tried': 0, 'running': False}, lambda: real)

    def fb(self):
        return json.loads(_read(self.board)['fb'])

    def sent(self):
        return {i for i, m in self.fb().items() if isinstance(m, dict) and m.get('app') == 'sent'}

    def test_a_retry_of_a_failed_replies_run_is_counted(self):
        now = datetime.datetime.now()
        if now.hour < 1:
            self.skipTest('剛過午夜:一小時前是昨天,本來就不重試')
        fin = max(now.replace(hour=0, minute=0, second=1).timestamp(), now.timestamp() - 3700)
        if now.timestamp() - fin < 3600:
            self.skipTest('一小時前是昨天')
        st = {'replies': {'phase': 'failed', 'finished_at': fin}}
        self.pilot().step()                                    # 第一次:盤點
        today = datetime.date.today().isoformat()
        bd.set_fb(lambda f: f['__auto__'].update(replies_day=today), live=self.board, by='test')
        calls = []
        p = ap.Pilot(self.board, lambda kind, args: (calls.append(kind), (200, {}))[1], lambda k: st.get(k, {}),
                     lambda: {'built': 0, 'tried': 0, 'running': False}, lambda: False)
        with mock.patch.object(ap, 'flow', return_value=dict(CFG, auto_prep=False, auto_advance=False,
                                                             auto_fill=False, replies_at='00:00')):
            p.step()
        self.assertEqual(calls, ['replies'])
        self.assertEqual(self.fb()['__auto__']['replies_retry'], {'day': today, 'n': 1})

    def test_a_page_whose_family_is_no_longer_used_is_marked_gone_without_waiting_for_him(self):
        # 設定裡把 Codex 換成 Claude 之後,Codex 開的那一頁接不回來:每分鐘看的時候就改成頁面不見了、要重填,
        # 不用等他按確認送出、按 👀 才發現(卡上一直寫停著等你、還能確認)
        import chrome_door
        import config as cf
        jobs = [j['id'] for j in _read(self.board)['data']['jobs']]
        page = {'stage': 'fill', 'issues': [], 'session': 'S1', 'tab_id': '7', 'runtime': 'codex'}
        bd.set_fb(lambda fb: fb.update({jobs[0]: {'app': 'ship', 'ds': 'parked', 'apply': dict(page)},
                                        jobs[1]: {'app': 'ship', 'ds': 'parked', 'apply': dict(page, runtime='claude-code')}}),
                  live=self.board)
        claude = {'agent': {'agents': [{'id': 'cc', 'runtime': 'claude-code', 'model': '', 'effort': 'max', 'browser': True}]}}
        with mock.patch.dict(cf.C, claude), mock.patch('chrome_door.gone_pages', return_value=[]), \
             mock.patch.object(bd, 'LIVE', self.board), \
             mock.patch.object(ap, 'flow', return_value=dict(CFG, auto_prep=False, auto_advance=False, auto_fill=False,
                                                             replies_at='')):
            self.pilot(real=True).step()
        fb = self.fb()
        self.assertEqual((ds.state(fb[jobs[0]]), fb[jobs[0]]['apply']['issues']), ('gone', [chrome_door.AGENT_SWAPPED]))
        self.assertEqual(ds.state(fb[jobs[1]]), 'parked')                  # 還在用的那一家開的頁不動

    def test_end_to_end_on_a_board_file(self):
        before = self.sent()
        p = self.pilot()
        p.step()
        backlog = self.fb()['__auto__']['skip']
        new = [j['id'] for j in _read(self.board)['data']['jobs']
               if j['id'] not in backlog and not self.fb().get(j['id'], {}).get('app')][0]

        def put(fb):
            fb.setdefault(new, {})['app'] = 'ready'
        bd.set_fb(put, live=self.board)
        bd.set_data(lambda d, fb: d.__setitem__('status', OKST), live=self.board)
        p.step()
        self.assertEqual(self.fb()[new]['app'], 'ship')
        p.step()
        self.assertIn(('apply', {'stage': 'fill', 'url': new}), self.calls)
        self.assertFalse([c for c in self.calls if c[1].get('stage') == 'submit'])
        self.assertEqual(self.sent(), before)          # 不會替他送出

    def test_restart_after_fill_launch_does_not_dispatch_the_same_mark_again(self):
        class ServerStopped(BaseException):
            pass

        cfg = dict(CFG, auto_prep=False, auto_advance=False, auto_fill=True, replies_at='')
        with mock.patch.object(ap, 'flow', return_value=cfg):
            self.pilot().step()                         # 建立自動流程記號
            doc = _read(self.board)
            url = doc['data']['jobs'][0]['id']
            def make_eligible(fb):
                if url in fb['__auto__']['skip']:
                    fb['__auto__']['skip'].remove(url)
                fb.setdefault(url, {}).update(app='ship')
            bd.set_fb(make_eligible, live=self.board)

            def launch_then_stop(kind, args):
                self.calls.append((kind, args))          # 子行程已派出,伺服器在 end-of-step 寫入前重開
                launch_status.update(phase='start', stage='fill', url=url, t0=time.time())
                raise ServerStopped

            launch_status = {}
            with self.assertRaises(ServerStopped):
                ap.Pilot(self.board, launch_then_stop, lambda k: {},
                         lambda: {'built': 0, 'tried': 0, 'running': False}, lambda: False).step()
            ap.Pilot(self.board, lambda kind, args: (self.calls.append((kind, args)), (200, {}))[1],
                     lambda k: launch_status if k == 'apply' else {},
                     lambda: {'built': 0, 'tried': 0, 'running': False}, lambda: False).step()  # 新伺服器讀進度檔

        self.assertEqual(self.calls, [('apply', {'stage': 'fill', 'url': url})])

    def test_nothing_progress_with_url_proves_that_this_fill_was_dispatched(self):
        class ServerStopped(BaseException):
            pass

        cfg = dict(CFG, auto_prep=False, auto_advance=False, auto_fill=True, replies_at='')
        with mock.patch.object(ap, 'flow', return_value=cfg):
            self.pilot().step()
            url = _read(self.board)['data']['jobs'][0]['id']

            def make_eligible(fb):
                if url in fb['__auto__']['skip']:
                    fb['__auto__']['skip'].remove(url)
                fb.setdefault(url, {}).update(app='ship')
            bd.set_fb(make_eligible, live=self.board)
            progress = {}

            def child_finished_without_work(kind, args):
                self.calls.append((kind, args))
                progress.update(phase='nothing', stage='fill', url=url, t0=time.time())
                raise ServerStopped  # 子行程已寫完進度,伺服器在結尾 mut 前重開

            with self.assertRaises(ServerStopped):
                ap.Pilot(self.board, child_finished_without_work, lambda k: {},
                         lambda: {'built': 0, 'tried': 0, 'running': False}, lambda: False).step()
            ap.Pilot(self.board, lambda kind, args: (self.calls.append((kind, args)), (200, {}))[1],
                     lambda k: progress if k == 'apply' else {},
                     lambda: {'built': 0, 'tried': 0, 'running': False}, lambda: False).step()

        self.assertEqual(self.calls, [('apply', {'stage': 'fill', 'url': url})])
        auto = self.fb()['__auto__']
        mark = 'fill:' + url + ':new'
        self.assertIn(mark, auto['tried'])
        self.assertNotIn(mark, auto['pending'])

    def test_page_lost_state_change_does_not_prove_a_pending_fill_was_dispatched(self):
        class ServerStopped(BaseException):
            pass

        cfg = dict(CFG, auto_prep=False, auto_advance=False, auto_fill=True, replies_at='')
        with mock.patch.object(ap, 'flow', return_value=cfg):
            self.pilot().step()
            url = _read(self.board)['data']['jobs'][0]['id']
            at = '2026-01-05T10:05:00'

            def make_stale(fb):
                if url in fb['__auto__']['skip']:
                    fb['__auto__']['skip'].remove(url)
                fb[url] = {'app': 'ship', 'ds': 'stale',
                           'apply': {'stage': 'fill', 'at': at, 'tab_id': 't1', 'issues': ['舊檔']}}
            bd.set_fb(make_stale, live=self.board)

            def crash_before_dispatch(kind, args):
                raise ServerStopped
            with self.assertRaises(ServerStopped):
                ap.Pilot(self.board, crash_before_dispatch, lambda k: {},
                         lambda: {'built': 0, 'tried': 0, 'running': False}, lambda: False).step()

            fb = self.fb()
            mark = 'fill:' + url + ':' + at
            self.assertIn(mark, fb['__auto__']['pending'])
            self.assertNotIn('pending_state', fb['__auto__'])
            bd.set_fb(lambda current: ds.try_fire(current, url, 'page_lost', issues=[ds.GONE]), live=self.board)
            gone = self.fb()[url]
            self.assertEqual(ds.state(gone), 'gone')
            self.assertEqual(gone['apply']['at'], at)

            p = ap.Pilot(self.board, lambda kind, args: (self.calls.append((kind, args)), (200, {}))[1],
                         lambda k: {}, lambda: {'built': 0, 'tried': 0, 'running': False}, lambda: False)
            p.step()

        self.assertEqual(self.calls, [('apply', {'stage': 'fill', 'url': url})])
        auto = self.fb()['__auto__']
        self.assertIn(mark, auto['tried'])
        self.assertNotIn(mark, auto['pending'])

    def test_fill_launch_error_releases_the_mark(self):
        cfg = dict(CFG, auto_prep=False, auto_advance=False, auto_fill=True, replies_at='')
        with mock.patch.object(ap, 'flow', return_value=cfg):
            self.pilot().step()
            url = _read(self.board)['data']['jobs'][0]['id']
            def make_eligible(fb):
                if url in fb['__auto__']['skip']:
                    fb['__auto__']['skip'].remove(url)
                fb.setdefault(url, {}).update(app='ship')
            bd.set_fb(make_eligible, live=self.board)

            def broken(kind, args):
                raise RuntimeError('派不出去')
            with self.assertRaises(RuntimeError):
                ap.Pilot(self.board, broken, lambda k: {},
                         lambda: {'built': 0, 'tried': 0, 'running': False}, lambda: False).step()
            auto = json.loads(_read(self.board)['fb'])['__auto__']
            mark = next(k for k in auto['tried'] if k.startswith('fill:' + url + ':'))
            self.assertGreater(auto['pending'][mark], 0)  # 例外時先留待下輪查證
            self.pilot().step()
        self.assertEqual(self.calls, [('apply', {'stage': 'fill', 'url': url})])
        auto = self.fb()['__auto__']
        self.assertIn(mark, auto['tried'])
        self.assertNotIn(mark, auto['pending'])

    def test_fill_launch_progress_survives_start_run_error(self):
        cfg = dict(CFG, auto_prep=False, auto_advance=False, auto_fill=True, replies_at='')
        with mock.patch.object(ap, 'flow', return_value=cfg):
            self.pilot().step()
            url = _read(self.board)['data']['jobs'][0]['id']

            def make_eligible(fb):
                if url in fb['__auto__']['skip']:
                    fb['__auto__']['skip'].remove(url)
                fb.setdefault(url, {}).update(app='ship')
            bd.set_fb(make_eligible, live=self.board)
            progress = {}

            def launched_then_error(kind, args):
                self.calls.append((kind, args))  # Popen 和進度檔已完成,回傳路徑才丟例外
                progress.update(phase='start', stage='fill', url=url, t0=time.time())
                raise RuntimeError('進度回傳失敗')

            with self.assertRaises(RuntimeError):
                ap.Pilot(self.board, launched_then_error, lambda k: progress if k == 'apply' else {},
                         lambda: {'built': 0, 'tried': 0, 'running': False}, lambda: False).step()
            auto = self.fb()['__auto__']
            mark = next(k for k in auto['tried'] if k.startswith('fill:' + url + ':'))
            self.assertIn(mark, auto['pending'])

            ap.Pilot(self.board, lambda kind, args: (self.calls.append((kind, args)), (200, {}))[1],
                     lambda k: progress if k == 'apply' else {},
                     lambda: {'built': 0, 'tried': 0, 'running': False}, lambda: False).step()

        self.assertEqual(self.calls, [('apply', {'stage': 'fill', 'url': url})])
        auto = self.fb()['__auto__']
        self.assertIn(mark, auto['tried'])
        self.assertNotIn(mark, auto['pending'])

    def test_several_cards_dispatched_together_are_each_sent_once_across_a_restart(self):
        """一次派好幾張、伺服器在派工前後停掉(#445):派出去的每一張都不再派第二次,沒派出去的每一張下次都再派。"""
        class ServerStopped(BaseException):
            pass

        cfg = dict(CFG, auto_prep=False, auto_advance=False, auto_fill=True, replies_at='', fill_parallel=3)
        idle = {'built': 0, 'tried': 0, 'running': False}
        with mock.patch.object(ap, 'flow', return_value=cfg):
            self.pilot().step()
            urls = [j['id'] for j in _read(self.board)['data']['jobs'][:2]]

            def make_eligible(fb):
                fb['__auto__'].update(tried=[], pending={}, skip=[i for i in fb['__auto__']['skip'] if i not in urls])
                fb.update({u: {'app': 'ship'} for u in urls})
            for launched in (True, False):
                with self.subTest(launched=launched):
                    bd.set_fb(make_eligible, live=self.board)
                    calls, progress = [], {}

                    def stopped(kind, args, launched=launched, calls=calls, progress=progress):
                        if launched:
                            calls.append((kind, args))
                            progress.update(phase='start', stage='fill', url='', urls=args['urls'], t0=time.time())
                        raise ServerStopped
                    with self.assertRaises(ServerStopped):
                        ap.Pilot(self.board, stopped, lambda k: {}, lambda: idle, lambda: False).step()
                    ap.Pilot(self.board, lambda kind, args, calls=calls: (calls.append((kind, args)), (200, {}))[1],
                             lambda k, progress=progress: progress if k == 'apply' else {}, lambda: idle, lambda: False).step()
                    self.assertEqual(calls, [('apply', {'stage': 'fill', 'urls': urls})])
                    auto = self.fb()['__auto__']
                    self.assertEqual((auto['tried'], auto['pending']), (['fill:' + u + ':new' for u in urls], {}))

    def test_fill_explicit_non_200_releases_the_mark(self):
        cfg = dict(CFG, auto_prep=False, auto_advance=False, auto_fill=True, replies_at='')
        with mock.patch.object(ap, 'flow', return_value=cfg):
            self.pilot().step()
            url = _read(self.board)['data']['jobs'][0]['id']

            def make_eligible(fb):
                if url in fb['__auto__']['skip']:
                    fb['__auto__']['skip'].remove(url)
                fb.setdefault(url, {}).update(app='ship')
            bd.set_fb(make_eligible, live=self.board)
            calls = []

            def reject_once(kind, args):
                calls.append((kind, args))
                return (409, {}) if len(calls) == 1 else (200, {})

            p = ap.Pilot(self.board, reject_once, lambda k: {},
                         lambda: {'built': 0, 'tried': 0, 'running': False}, lambda: False)
            p.step()
            auto = self.fb()['__auto__']
            mark = 'fill:' + url + ':new'
            self.assertNotIn(mark, auto['tried'])
            self.assertNotIn(mark, auto['pending'])
            p.step()

        self.assertEqual(calls, [('apply', {'stage': 'fill', 'url': url})] * 2)
        auto = self.fb()['__auto__']
        self.assertIn(mark, auto['tried'])
        self.assertNotIn(mark, auto['pending'])

    def test_restart_rebuilds_before_advancing_a_ready_card(self):
        url = _read(self.board)['data']['jobs'][0]['id']
        skipped = [j['id'] for j in _read(self.board)['data']['jobs'] if j['id'] != url]
        bd.set_fb(lambda fb: fb.update({'__auto__': auto(skip=skipped, seen={url: 7}), url: {'app': 'ready'}}),
                  live=self.board)
        bd.set_data(lambda d, fb: d.__setitem__('status', OKST), live=self.board)
        generation = {'built': 0, 'tried': 0, 'running': False}   # 伺服器剛重開:這一程還沒建過
        builds = []
        p = ap.Pilot(self.board, lambda kind, args: (200, {}), lambda kind: {},
                     lambda: generation, lambda: True, build=lambda: builds.append(1))
        with mock.patch.object(ap, 'flow', return_value=dict(CFG, replies_at='')):
            p.step()
            self.assertEqual(builds, [1], '重啟後須補跑這張卡的新一輪驗收')
            self.assertEqual(self.fb()[url]['app'], 'ready')
            generation.update(built=time.time(), tried=time.time())
            p.step()
        self.assertEqual(self.fb()[url]['app'], 'ship')

    def test_advance_rechecks_the_latest_verdict_when_writing(self):
        jobs = _read(self.board)['data']['jobs']
        url = jobs[0]['id']
        seen = time.time() - 10
        blocked = dict(OKST, issues=[{'jid': url, 't': 'x', 'stage': 'ready',
                                     'kind': 'closed', 'msg': '職缺已下架'}])
        bd.set_fb(lambda fb: fb.update({
            '__auto__': {'since': '2026-01-01T00:00:00', 'skip': [j['id'] for j in jobs[1:]],
                         'tried': [], 'seen': {url: seen}, 'flow': ap.flow_modes(CFG)},
            url: {'app': 'ready'},
        }), live=self.board)
        bd.set_data(lambda d, fb: d.__setitem__('status', OKST), live=self.board)

        def build_state():
            # _step 已讀到通過的快照;在 plan 之前寫入這一輪的新失敗驗收。
            bd.set_data(lambda d, fb: d.__setitem__('status', blocked), live=self.board)
            return {'built': seen + 5, 'tried': seen + 5, 'running': False}

        p = ap.Pilot(self.board, lambda kind, args: (200, {}), lambda k: {}, build_state, lambda: True)
        with mock.patch.object(ap, 'flow', return_value=CFG):
            p.step()
        fb = self.fb()
        self.assertEqual(fb[url]['app'], 'ready')
        self.assertNotIn('adv:' + url, fb['__auto__']['tried'])

    def test_enabling_after_a_pause_skips_existing_pipeline_cards(self):
        enabled = {'value': True}
        off = {'auto_prep': False, 'auto_advance': False, 'auto_fill': False, 'replies_at': ''}
        with mock.patch.object(ap, 'flow', side_effect=lambda: CFG if enabled['value'] else off):
            p = self.pilot()
            p.step()
            url = [j['id'] for j in _read(self.board)['data']['jobs']
                   if j['id'] not in self.fb()['__auto__']['skip']
                   and not self.fb().get(j['id'], {}).get('app')][0]
            enabled['value'] = False
            p.step()
            bd.set_fb(lambda fb: fb.setdefault(url, {}).__setitem__('app', 'prep'), live=self.board)
            enabled['value'] = True
            p.step()
        self.assertIn(url, self.fb()['__auto__']['skip'])
        self.assertFalse([call for call in self.calls if call[0] == 'prep'])

    def test_rapid_disable_and_enable_captures_cards_before_timer_runs(self):
        enabled = {'value': True}
        off = {'auto_prep': False, 'auto_advance': False, 'auto_fill': False, 'replies_at': ''}
        with mock.patch.object(ap, 'flow', side_effect=lambda: CFG if enabled['value'] else off):
            p = self.pilot()
            p.step()
            url = [j['id'] for j in _read(self.board)['data']['jobs']
                   if j['id'] not in self.fb()['__auto__']['skip']
                   and not self.fb().get(j['id'], {}).get('app')][0]
            p.save_settings(lambda: enabled.__setitem__('value', False) or [])
            bd.set_fb(lambda fb: fb.setdefault(url, {}).__setitem__('app', 'prep'), live=self.board)
            p.save_settings(lambda: enabled.__setitem__('value', True) or [])
            p.step()
        self.assertIn(url, self.fb()['__auto__']['skip'])
        self.assertFalse([call for call in self.calls if call[0] == 'prep'])

    def test_enabling_only_auto_fill_skips_existing_ship_cards(self):
        enabled = {'fill': False}
        cfg = dict(CFG, auto_prep=False, auto_advance=True, auto_fill=False, replies_at='')
        with mock.patch.object(ap, 'flow', side_effect=lambda: dict(cfg, auto_fill=enabled['fill'])):
            p = self.pilot()
            p.step()
            url = [j['id'] for j in _read(self.board)['data']['jobs']
                   if j['id'] not in self.fb()['__auto__']['skip']
                   and not self.fb().get(j['id'], {}).get('app')][0]
            bd.set_fb(lambda fb: fb.setdefault(url, {}).__setitem__('app', 'ship'), live=self.board)
            p.save_settings(lambda: enabled.__setitem__('fill', True) or [])
            p.step()
        self.assertIn(url, self.fb()['__auto__']['skip'])
        self.assertFalse([call for call in self.calls if call[0] == 'apply'])

    def test_start_records_existing_cards_before_accepting_new_actions(self):
        p = self.pilot()
        p.start()
        self.assertIn('__auto__', self.fb())
        if p._timer: p._timer.cancel()

    def test_start_fails_if_existing_cards_cannot_be_inventoried(self):
        p = self.pilot()
        with mock.patch.object(ap.bd, 'load', side_effect=ValueError('broken board')):
            with self.assertRaisesRegex(ValueError, 'broken board'):
                p.start()
        self.assertIsNone(p._timer)

    def test_existing_flow_waits_for_server_to_serve_before_dispatch(self):
        p = self.pilot()
        p.step()
        url = [j['id'] for j in _read(self.board)['data']['jobs']
               if j['id'] not in self.fb()['__auto__']['skip']
               and not self.fb().get(j['id'], {}).get('app')][0]
        bd.set_fb(lambda fb: fb.setdefault(url, {}).__setitem__('app', 'ship'), live=self.board)
        self.calls.clear()
        restarted = self.pilot()
        restarted.start()
        self.assertEqual(self.calls, [], 'HTTP 還沒開始服務時不能先派填表 Agent')
        if restarted._timer: restarted._timer.cancel()

    def test_refix_on_a_board_file(self):
        p = self.pilot()
        p.step()
        new = [j['id'] for j in _read(self.board)['data']['jobs'] if j['id'] not in self.fb()['__auto__']['skip']
               and not self.fb().get(j['id'], {}).get('app')][0]

        def put(fb):
            fb.setdefault('__ans__', []).append({'k': 'why', 'q': '為什麼', 'zh': '新的', 'v': 'new'})
            fb.setdefault(new, {}).update(app='ship', ds='parked', apply={'stage': 'fill', 'at': 't1', 'session': 's1', 'tab_id': '7'},
                                          form={'f': [{'q': '為什麼', 'src': 'bank', 'k': 'why', 'refill': 1}]})
        bd.set_fb(put, live=self.board)
        p.step()
        self.assertIn(new, self.fb()['__auto__']['rf'])
        applies = lambda: [c for c in self.calls if c[0] == 'apply']   # 查回音看的是現在幾點,不管它
        self.assertFalse(applies())                    # 剛改,還在等他停手
        bd.set_fb(lambda fb: fb['__auto__']['rf'][new].__setitem__('since', '2026-01-01T00:00:00'), live=self.board)
        p.step()
        self.assertEqual(applies(), [('apply', {'stage': 'fix', 'url': new})])
        self.assertTrue(self.fb()['__auto__']['rf'][new].get('sent'))
        doc = _read(self.board)                        # 派過了:卡上不再寫會自動重打
        self.assertIsNone(next_step.of(self.fb(), doc['data']['jobs'], doc['data'].get('status'), flow=ap.flow())[new]['auto'])

        # 重打好了(標記清掉)→ 記號跟著清掉;他之後把答案改回同一個值,還是會再重打一次
        def done(fb):
            fb[new]['form']['f'][0].pop('refill', None)
            fb[new]['apply'].update(stage='fix', at='t2')
        bd.set_fb(done, live=self.board)
        p.step()
        self.assertNotIn(new, self.fb()['__auto__'].get('rf') or {})
        bd.set_fb(lambda fb: fb[new]['form']['f'][0].__setitem__('refill', 1), live=self.board)   # 同一個值再標一次
        p.step()
        bd.set_fb(lambda fb: fb['__auto__']['rf'][new].__setitem__('since', '2026-01-01T00:00:00'), live=self.board)
        self.calls.clear()
        p.step()
        self.assertEqual(applies(), [('apply', {'stage': 'fix', 'url': new})])


class StaleAfterFillTest(unittest.TestCase):
    """agent 填好之後換了要上傳的檔:網頁上傳的是舊的,核准要擋(form_record)、收下客製版要標起來(customize)。"""

    def test_accepting_a_custom_version_marks_the_filled_page_stale(self):
        import customize as cu
        d = self.enterContext(tempfile.TemporaryDirectory(prefix='stale-'))
        board = demo.build(os.path.join(d, 'board.html'))
        url = _read(board)['data']['jobs'][0]['id']
        bd.set_fb(lambda fb: fb.__setitem__(url, {'app': 'ship', 'ds': 'parked', 'apply': {'stage': 'fill', 'tab_id': '7'}}), live=board)
        cu._set_entries(board, url, {'resume:x': {'status': 'review', 'name': '履歷', 'candidate_path': 'x.pdf'}})
        self.assertNotIn('stale', json.loads(_read(board)['fb'])[url]['apply'])     # 還在等他看,不算換
        cu._set_entries(board, url, {'resume:x': {'status': 'accepted', 'name': '履歷', 'path': 'x.pdf'}})
        m = json.loads(_read(board)['fb'])[url]
        self.assertEqual(ds.state(m), 'stale')
        self.assertIn('履歷', m['apply']['stale'])


class FlowSettingsTest(unittest.TestCase):
    def test_replies_time_format(self):
        import settings_api as sa
        self.assertTrue([b for b in sa._check({'flow': {'replies_at': '9點'}}) if '查應徵進度' in b])
        self.assertTrue([b for b in sa._check({'flow': {'replies_at': '99:99'}}) if '查應徵進度' in b])
        self.assertFalse([b for b in sa._check({'flow': {'replies_at': '08:30'}}) if '查應徵進度' in b])
        self.assertFalse([b for b in sa._check({'flow': {'replies_at': ''}}) if '查應徵進度' in b])


class PilotErrorTest(unittest.TestCase):
    """自動流程這一步出錯:伺服器照樣活著、下一次再試,但他要在看板的回報看到出了什麼事(以前只記在沒人看的變數裡)。"""

    def test_a_failing_step_is_reported_on_the_board(self):
        from unittest.mock import patch
        said = []
        p = ap.Pilot('unused.html', None, None, None, lambda: False,
                     report=lambda src, msg, **k: said.append((src, msg)))
        with patch.object(p, 'step', side_effect=RuntimeError('看板讀不懂')):
            p._safe_step()                       # 不能丟出去拖垮伺服器
        self.assertEqual(len(said), 1)
        self.assertEqual(said[0][0], '自動流程')
        self.assertIn('看板讀不懂', said[0][1])


    def test_a_clean_step_closes_earlier_crash_reports_once(self):
        # 當掉的回報講的是已經不在的問題(多半是改版前的程式):這個行程第一次整步跑完、或出錯後又跑完,就收掉(#446)
        from unittest.mock import patch
        p = ap.Pilot('unused.html', None, None, None, lambda: False, report=lambda src, msg, **k: None)
        with patch('agent_report.resolve') as closed, patch.object(p, 'step'):
            p._safe_step()
            p._safe_step()
            self.assertEqual(closed.call_count, 1)          # 伺服器重開前留下的,第一次跑完就收
            with patch.object(p, 'step', side_effect=RuntimeError('壞了')):
                p._safe_step()
            p._safe_step()
            self.assertEqual(closed.call_count, 2)
        only = closed.call_args.kwargs['only']
        self.assertTrue(only({'msg': ap.CRASH + 'NameError: x'}))
        self.assertFalse(only({'msg': '要讓 agent 填表,但 agent 的瀏覽器(ego)沒準備好'}))


class PilotStopTest(unittest.TestCase):
    """伺服器關掉時:stop() 等正在跑的那一次做完才回,之後不再排下一次(副本資料夾才刪得乾淨)。"""

    def test_stop_waits_for_the_running_step_and_blocks_new_ones(self):
        import threading, time as _time
        from unittest.mock import patch
        inside = threading.Event()
        p = ap.Pilot('unused.html', None, None, None, lambda: False)
        done, calls = [], []

        def slow_step():
            calls.append(1)
            inside.set()
            _time.sleep(0.3)
            done.append(_time.time())

        with patch.object(p, '_step', side_effect=slow_step):
            t = threading.Thread(target=p.step)
            t.start()
            self.assertTrue(inside.wait(60))     # 讓它先進去跑
            p.stop()
            stopped_at = _time.time()
            self.assertTrue(done and done[0] <= stopped_at)   # stop 回來時那一次已經寫完
            p.kick(delay=0.01)
            p._safe_step()
            _time.sleep(0.1)
            self.assertEqual(len(calls), 1)      # 停了之後不再跑
            t.join()


if __name__ == '__main__':
    unittest.main()
