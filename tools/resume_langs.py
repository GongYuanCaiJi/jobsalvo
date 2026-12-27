"""同一份履歷各語言的原始檔有沒有一起改(#552)。"""
import json

import board_doc
import config as cf
import form_record
import ship


def behind(resume_id, lang, accept=False):
    """這份履歷的 lang 原始履歷有沒有跟上他看得懂的語言那一份(#552):那一份改了、lang 沒改就回一句話,否則空字串。只提醒,不擋。
    會寫檔:第一次看到、或兩邊都改過時,把現在這樣記成新的基準(resume-lang-sync.json)。
    檔裡記的是上次兩邊對上時各自的簽章;沒跟上的期間不動它。accept:他說這個語言不用改,現在這樣就算對上。"""
    main = form_record.read_lang()
    now = [ship.source_sig(cf.master(resume_id, name)) for name in (main, lang)] if resume_id and lang != main else ['']
    if not all(now):
        return ''
    path = cf.path('resume-lang-sync.json')
    with board_doc.live_lock(path):
        try:
            with open(path, encoding='utf-8') as f:
                records = json.load(f)
        except FileNotFoundError:
            records = {}
        except (OSError, ValueError) as error:       # 讀不出來不能當成跟上了,也不蓋掉
            return f'讀不出各語言原始履歷上次對上的紀錄（resume-lang-sync.json：{error}）'
        last = records.get(f'{resume_id}:{lang}')
        if last and last[0] != now[0] and last[1] == now[1] and not accept:
            return f'{form_record.lang_name(main)}原始履歷改過，{form_record.lang_name(lang)}原始履歷還沒跟上'
        if last != now:
            records[f'{resume_id}:{lang}'] = now
            cf._dump(path, records)
    return ''


def all_behind():
    """看板要標的:{「履歷|語言」: {'name': 語言, 'msg': 那一句}}。"""
    return {f'{item["id"]}|{lang}': {'name': form_record.lang_name(lang), 'msg': msg}
            for item in cf.C['resume'].get('resumes', []) if item.get('enabled', True)
            for lang in cf.LANGS if (msg := behind(item['id'], lang))}
