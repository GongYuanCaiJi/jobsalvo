#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import _env  # noqa: E402
import agent_run as ar  # noqa: E402
import evidence  # noqa: E402
from test_evidence import agent_writes  # noqa: E402


class SuggestCategories(unittest.TestCase):
    def setUp(self):
        self.home = self.enterContext(tempfile.TemporaryDirectory(prefix='suggest-cats-'))
        root = patch.object(evidence, 'root', return_value=os.path.join(self.home, 'evidence'))
        root.start()
        self.addCleanup(root.stop)

    def test_main_writes_suggestions_and_sends_card_name_to_agent(self):
        import suggest_cats

        board_path = _env.make_board(os.path.join(self.home, 'board.html'), jobs=[
            {'id': 'https://ex.test/job/1', 'target': 'Engineer · Acme'}])
        out = os.path.join(self.home, 'suggest.json')
        proposed = {'name': '後端工程', 'icon': '🛠️', 'match': 'Engineer|Backend'}
        launch, wait = agent_writes(lambda _of: {
            out: {'categories': [proposed], 'tags': [], 'why': '依照職缺內容分類'}
        })

        with launch, wait, patch.object(suggest_cats, 'SP', self.home), \
             patch.object(suggest_cats.jobrun, 'write'), \
             patch.object(ar, 'run', wraps=ar.run) as agent_run, \
             patch('sys.argv', ['suggest_cats.py', '--board', board_path]):
            self.assertEqual(suggest_cats.main(), 0)

        prompt = agent_run.call_args.args[0]
        self.assertIn('Engineer · Acme', prompt)
        with open(os.path.join(self.home, 'suggestion.json'), encoding='utf-8') as f:
            suggestion = json.load(f)
        self.assertEqual(suggestion['categories'][0]['name'], proposed['name'])
