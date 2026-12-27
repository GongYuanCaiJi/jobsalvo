#!/usr/bin/env python3
"""Persistence for sync versions, review state, visuals, and registered slots."""
from __future__ import annotations

import hashlib
import json
import time

import profile_registry


def slots(platform=None):
    return [(name, key.partition('/')[0], key.partition('/')[2], entry)
            for name, entries in profile_registry.load().items()
            if not str(name).startswith('_') and isinstance(entries, dict) and (not platform or name == platform)
            for key, entry in entries.items() if '/' in key and isinstance(entry, dict) and entry.get('read')]


def where(platform, lang, variant):
    return (profile_registry.load().get(platform) or {}).get(f'{lang}/{variant}')


def versions(slot):
    platform, rest = slot.key.split(':', 1)
    lang, variant = rest.split('/', 1)
    return versions_for(platform, lang, variant)


def _legacy_target_text(lang, variant, baseline):
    import source_sync
    import sync_material

    source = str(baseline.get('source') or '')
    parts = variant.split('+')
    bodies = {}
    if len(parts) == 1:
        bodies[parts[0]] = source
    else:
        cursor = 0
        for index, part in enumerate(parts):
            marker = f'# {part}\n'
            start = source.find(marker, cursor)
            if start < 0:
                continue
            body_start = start + len(marker)
            following = [source.find(f'# {name}\n', body_start) for name in parts[index + 1:]]
            following = [position for position in following if position >= 0]
            end = min(following) if following else len(source)
            bodies[part] = source[body_start:end]
            cursor = end

    text = {}
    for part, body in bodies.items():
        for where, value, _links, _body, _labels in sync_material.md_sections(body):
            text[f'{part}: {where}'] = value
    for answer in baseline.get('answers') or []:
        if isinstance(answer, dict):
            text[f"答案: {answer.get('q') or answer.get('k') or ''}"] = str(answer.get('v') or '')

    attachment_names = [name for name, _path in sync_material.slot_attachments(lang, variant)]
    current_attachment_fp = sync_material.attachments_fingerprint(lang, variant)
    old_attachment_fp = baseline.get('attachments')
    text['附件'] = ('\n'.join(attachment_names)
                    if old_attachment_fp in (None, current_attachment_fp) else '')
    master = baseline.get('master')
    if master is None:
        master = '+'.join(source_sync.master_fingerprint(lang, part) for part in parts)
    attachment_fp = current_attachment_fp if old_attachment_fp is None else old_attachment_fp
    text['__target_fingerprint__'] = '+'.join([str(master), str(attachment_fp)])
    return text


def _legacy_versions(entry, platform, lang, variant):
    baseline = entry.get('sync_baseline')
    current_version = version(entry)
    reviewed_version = str(entry.get('sync_reviewed_version') or '')
    pending = entry.get('sync_pending_baseline') or {}
    rows = []
    if isinstance(baseline, dict):
        reviewed_id = reviewed_version or 'legacy-baseline'
        text = _legacy_target_text(lang, variant, baseline)
        target = hashlib.sha256(json.dumps(text, ensure_ascii=False, sort_keys=True,
                                           separators=(',', ':')).encode('utf-8')).hexdigest()
        # main 沒有「看過這一版」:只有本人真的按過(sync_reviewed_version)才算看過(#601 第 19 條)
        rows.append({'round_id': reviewed_id, 'target': target, 'target_text': text,
                     'reviewed_at': reviewed_version or None})
    elif reviewed_version:
        rows.append({'round_id': reviewed_version, 'target': '', 'target_text': {},
                     'reviewed_at': reviewed_version})
    if current_version and current_version != (rows[-1]['round_id'] if rows else ''):
        source = pending if isinstance(pending, dict) and pending else baseline
        text = _legacy_target_text(lang, variant, source) if isinstance(source, dict) else {}
        target = hashlib.sha256(json.dumps(text, ensure_ascii=False, sort_keys=True,
                                           separators=(',', ':')).encode('utf-8')).hexdigest()
        rows.append({'round_id': current_version, 'target': target, 'target_text': text,
                     'reviewed_at': None})
    return rows


def versions_for(platform, lang, variant):
    registry = profile_registry.load()
    entry = (registry.get(platform) or {}).get(f'{lang}/{variant}')
    if not isinstance(entry, dict):
        return []
    existing = entry.get('sync_versions')
    has_legacy = any(key in entry for key in ('sync_baseline', 'sync_pending_baseline',
                                               'sync_reviewed_version', 'sync_version'))
    if isinstance(existing, list) and (existing or not has_legacy):
        return [dict(row) for row in existing if isinstance(row, dict)]
    rows = _legacy_versions(entry, platform, lang, variant)
    if not rows:
        return []

    def migrate(current):
        target = (current.get(platform) or {}).get(f'{lang}/{variant}')
        if isinstance(target, dict):
            current_rows = target.get('sync_versions')
            legacy = any(key in target for key in ('sync_baseline', 'sync_pending_baseline',
                                                    'sync_reviewed_version', 'sync_version'))
            if not isinstance(current_rows, list) or (not current_rows and legacy):
                target['sync_versions'] = rows
        return target.get('sync_versions') if isinstance(target, dict) else rows

    saved = profile_registry.update(migrate)
    return [dict(row) for row in saved or rows if isinstance(row, dict)]


def version(entry):
    versions = entry.get('sync_versions') or []
    return str((versions[-1].get('round_id') if versions and isinstance(versions[-1], dict) else None)
               or entry.get('sync_version') or next(
        (row.get('evidence') for row in reversed(entry.get('sync_visuals') or [])
         if isinstance(row, dict) and row.get('evidence')), '') or '')


def remember_version(platform, lang, variant, round_id, target, target_text):
    def change(registry):
        entry = (registry.get(platform) or {}).get(f'{lang}/{variant}')
        if not isinstance(entry, dict):
            raise ValueError('平台履歷未登記')
        rows = list(entry.get('sync_versions') or
                    _legacy_versions(entry, platform, lang, variant))
        rows.append({'round_id': str(round_id), 'target': str(target),
                     'target_text': dict(target_text), 'reviewed_at': None})
        entry['sync_versions'] = _kept_versions(rows)
        entry['sync_version'] = str(round_id)
    profile_registry.update(change)


def remember_visuals(platform, lang, variant, visuals):
    def change(registry):
        entry = (registry.get(platform) or {}).get(f'{lang}/{variant}')
        if not isinstance(entry, dict):
            raise ValueError('平台履歷未登記')
        previous = list(entry.get('sync_visuals') or [])
        old_card = entry.pop('sync_visuals_card', None)
        if old_card:
            for row in previous:
                row.setdefault('card', old_card)
        entry['sync_visuals'] = previous + list(visuals)
        entry['sync_visuals'] = _kept_visuals(entry)
    profile_registry.update(change)


WHOLE_PAGES = ('page_snapshots', 'before_pages', 'after_pages', 'saved_pages', 'restored_pages', 'persisted_pages')


def shown(row):
    """一列清單給看板的樣子:整頁文字不帶(那一輪的證據夾有);舊版沒寫比了哪幾頁的,從整頁文字補出來。"""
    before, after = row.get('before_pages') or {}, row.get('after_pages') or {}
    out = {key: value for key, value in row.items() if key not in WHOLE_PAGES}
    if not isinstance(out.get('pages_compared'), list) or (not out['pages_compared'] and (before or after)):
        out['pages_compared'] = pages = []
        for tab_id in dict.fromkeys([*before, *after]):
            old, new = (str(((side.get(tab_id) or {}).get('page') or {}).get('url') or '') for side in (before, after))
            pages.append({'page_tab_id': str(tab_id), 'page_url': new or old, 'before_url': old, 'after_url': new})
    return out


def _kept_visuals(entry):
    """看板還會讀的清單:最新一版(設定頁)、每張卡每一處的最後一列(卡片),和最近幾輪截圖還在的各一列(面試資料找投遞前
    最後一次的平台頁面,iv_pack._capture;登記表指著的輪次證據夾不清,所以輪數要有上限)。其他的沒有地方會再打開,留著只會讓登記表越長越大(#608)。"""
    import evidence
    latest, last, rounds = version(entry), {}, {}
    rows = [row for row in entry.get('sync_visuals') or [] if isinstance(row, dict)]
    owner = entry.get('sync_visuals_card')
    for index, row in enumerate(rows):
        last[row.get('card') or owner, str(row.get('item') or '')] = index
        rounds[row.get('evidence')] = index
    recent = sorted(index for round_id, index in rounds.items() if evidence.platform_round_dir(round_id))[-evidence.KEEP:]

    def read_again(index, row):
        round_id, card = row.get('evidence'), row.get('card') or owner
        return (round_id == latest
                or card and (row.get('shot') or last[card, str(row.get('item') or '')] == index)
                or index in recent)
    return [shown(row) for index, row in enumerate(rows) if read_again(index, row)]


def _kept_versions(rows):
    """只有兩版會再讀:最後一版按過「看過了」的(下次從它算要改什麼,S-11)和最新一版。"""
    reviewed = max((index for index, row in enumerate(rows) if row.get('reviewed_at')), default=None)
    return [row for index, row in enumerate(rows) if index in (reviewed, len(rows) - 1)]


def upgrade_file():
    """舊版只加不減的清單清成現在會留的樣子(看板起來時跑一次);沒有要清的、登記表讀不懂都不寫。回沒做成的原因。"""
    import config as cf
    import folder_history

    def clear(registry):
        cleared = 0
        for name, entries in registry.items():
            for key, entry in entries.items() if not str(name).startswith('_') and isinstance(entries, dict) else ():
                if '/' in key and isinstance(entry, dict) and entry.get('sync_visuals'):
                    kept = _kept_visuals(entry)
                    cleared += kept != entry['sync_visuals']
                    entry['sync_visuals'] = kept
        return cleared
    try:
        if not clear(profile_registry.load()):
            return ''
    except (OSError, ValueError) as error:
        return str(error)
    return folder_history.convert(cf.HOME, [profile_registry.path()], '舊的同步清單清理',
                                  lambda: profile_registry.update(clear))['reason']


def mark_reviewed(platform, lang, variant, wanted_version):
    versions_for(platform, lang, variant)
    def change(registry):
        entry = (registry.get(platform) or {}).get(f'{lang}/{variant}')
        if not isinstance(entry, dict) or not wanted_version or version(entry) != str(wanted_version):
            return False
        versions = entry.get('sync_versions') or []
        latest = versions[-1] if versions and isinstance(versions[-1], dict) else None
        if latest is None:
            raise ValueError('這份平台履歷還沒有同步版本可以記下,請先按同步')
        latest['reviewed_at'] = time.strftime('%Y-%m-%dT%H:%M:%S%z')
        return True
    return profile_registry.update(change)
