"""一場面試要帶去的四份,合成一個 PDF,順序固定:自己的履歷、平台履歷、附件、面試備忘。

- 自己的履歷、附件:這張卡寄出(或會寄出)的那幾份(ship.documents),跟投遞用同一套規則。
- 面試備忘:iv_sheet 排的那份。
- 平台履歷:先用人或 agent 放進來的 PDF(<資料夾>/平台履歷/<卡片編號>.pdf,用 `python3 tools/iv_pack.py <職缺網址> <PDF>` 放);
  沒放就用同步、填表時程式拍過的那份平台頁面,取投遞那天以前最後一次。兩個都沒有就印一頁「平台履歷:尚未放入」,寫原因和放哪裡,不靜默少一份。
"""
import os, shutil, tempfile

if __name__ == '__main__':
    import venv_python
    venv_python.ensure()
import card
import config as cf
import evidence
import iv_sheet
import markdown_pdf
import pdf_tools
import profile_sync
import ship

SLOT_DIR = '平台履歷'
SHOT_STYLE = '@page { size: A4; margin: 8mm; } body, p { margin: 0; } p { overflow: hidden; } body { font-family: "Heiti TC", sans-serif; font-size: 11pt; } h1 { font-size: 15pt; } img { display: block; width: 100%; }'


def slot_path(job_id, home=None):
    """這場的平台履歷 PDF 該放在哪(不管有沒有放)。"""
    return os.path.join(home or cf.HOME, SLOT_DIR, card.card_id_from_url(job_id) + '.pdf')


def _page(text, work, name, style=iv_sheet.STYLE):
    md = os.path.join(work, name + '.md')
    with open(md, 'w', encoding='utf-8') as fh:
        fh.write(text + '\n')
    pdf = os.path.join(work, name + '.pdf')
    markdown_pdf.render(md, pdf, style, 'zh')
    return pdf


def _capture(job, fb):
    """這張卡投遞時平台上那一份:(截圖, 頁面或編輯頁, 平台, 拍的那天, 投遞那天);拿不到就 ValueError 說為什麼。"""
    mark = fb.get(job['id']) or {}
    if ((mark.get('apply') or {}).get('delivery') or {}).get('method') == 'direct_upload':
        raise ValueError('這張是直接上傳檔案投的,沒有用平台履歷。')
    if not ship.pick(job, fb)['sent']:
        raise ValueError('這張卡沒記下寄出的是哪一份履歷。')
    chosen = profile_sync.decided(job, fb, job['id'])
    if chosen['profile_kind'] == 'custom':
        raise ValueError('這張寄的是客製履歷,不是平台上固定的那一份。')
    entry = profile_sync.where(chosen['platform'], chosen['lang'], chosen['variant'])
    if not entry:
        raise ValueError(f"{chosen['platform']} 沒有登記這份履歷({chosen['lang']}/{chosen['variant']})的平台履歷。")
    sent, found = str(mark.get('sent_at') or '')[:10], []
    if not sent:
        raise ValueError('這張卡沒記下是哪天投的。')
    for row in entry.get('sync_visuals') or []:
        round_id = str(row.get('evidence') or '')
        day = f'{round_id[:4]}-{round_id[4:6]}-{round_id[6:8]}'
        folder = evidence.platform_round_dir(round_id)
        if not folder or day > sent:
            continue
        for page in row.get('pages_compared') or []:
            shot = os.path.join(folder, os.path.basename(page.get('after_shot') or page.get('before_shot') or ''))
            if page.get('page_url') in (entry.get('read'), entry.get('edit')) and os.path.isfile(shot):
                found.append((row.get('card') == job['id'], round_id, page['page_url'] == entry.get('read'), shot, day))
    if not found:
        raise ValueError(f'投遞那天 {sent} 以前沒有拍過平台上那一份(同步、填表時才會拍)。')
    _own, _round, viewed, shot, day = max(found)
    return shot, '頁面' if viewed else '編輯頁', chosen['platform'], day, sent


def platform_pdf(job, fb, work, home):
    """平台履歷那一格的 PDF:放進來的 → 程式拍過的平台頁面 → 一頁「尚未放入」和原因。"""
    slot = slot_path(job['id'], home)
    if os.path.isfile(slot):
        return slot
    try:
        shot, page, platform, day, sent = _capture(job, fb)
    except (OSError, ValueError) as why:
        return _page(f'# 平台履歷:尚未放入\n\n{why}\n\n要補的話,執行 `python3 tools/iv_pack.py <職缺網址> <平台履歷 PDF>`,\n'
                     f'檔案會放到 `{slot}`,再按一次「預覽、匯出面試資料」就會合進來。', work, 'platform')
    shutil.copyfile(shot, os.path.join(work, 'platform.png'))
    style = os.path.join(work, 'platform.css')
    with open(style, 'w', encoding='utf-8') as fh:
        fh.write(SHOT_STYLE)
    # 圖前不留白、說明放圖後面:長圖前面只要有東西,瀏覽器就整張推到下一頁,第一張紙是空的;
    # p 的 overflow 是同一種瀏覽器毛病的另一頭,少了它長圖後面會多一張空白
    return _page(f'![](platform.png)\n\n# 平台履歷:{platform}\n\n上面是程式 {day} 拍到的平台{page},是投遞那天({sent})以前最後一次。'
                 '那之後在平台上自己改過的,這裡看不到。', work, 'platform', style)


def _doc_pdf(doc, work):
    """一份文件的 PDF:排好的在就用,沒有就現排(Markdown 原稿)。"""
    path = doc.get('effective_path') or ''
    if path and os.path.isfile(path):
        return path
    src = doc.get('custom_path') if doc.get('custom') else doc.get('source')
    if not src or not os.path.isfile(src):
        raise markdown_pdf.RenderError(f"找不到「{doc.get('name')}」的檔案")
    if not markdown_pdf.is_markdown(src):
        return src
    out = os.path.join(work, f"{doc['id'].replace('/', '_')}.pdf")
    markdown_pdf.render(src, out, doc.get('style_path') or None, 'zh')
    return out


def pack_bytes(data, fb, job_id, home=None):
    """合成的 PDF 位元組。哪一格空著,就在那個位置印一頁說明,不跳過。"""
    home = home or cf.HOME
    job = iv_sheet._job(data, job_id)
    docs = ship.documents(job, fb)
    own = [d for d in docs if d['kind'] == 'resume']
    atts = [d for d in docs if d['kind'] == 'attachment']
    with tempfile.TemporaryDirectory(prefix='.iv-pack-') as work:
        files = [_doc_pdf(d, work) for d in own] or [_page(
            '# 自己的履歷:尚未放入\n\n這張卡還沒挑好履歷,所以這一格是空的。先在卡片上挑一份履歷。', work, 'own')]
        files.append(platform_pdf(job, fb, work, home))
        files += [_doc_pdf(d, work) for d in atts]
        memo = os.path.join(work, 'memo.pdf')
        with open(memo, 'wb') as fh:
            fh.write(iv_sheet.pdf_bytes(data, job_id, home))
        files.append(memo)
        out = os.path.join(work, 'pack.pdf')
        pdf_tools.merge(files, out)
        with open(out, 'rb') as fh:
            return fh.read()


def put(job_id, pdf_path, home=None):
    """把平台履歷 PDF 放進這場的空格(人或 agent 都走這裡)。回放到哪。"""
    with open(pdf_path, 'rb') as fh:
        if fh.read(5) != b'%PDF-':
            raise ValueError('這不是 PDF')
    dest = slot_path(job_id, home)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    shutil.copyfile(pdf_path, dest)
    return dest


def main():
    import argparse
    ap = argparse.ArgumentParser(description='把平台履歷 PDF 放進一場面試的「印出四份」')
    ap.add_argument('job', help='職缺網址(看板上那張卡的網址)')
    ap.add_argument('pdf', help='平台履歷的 PDF 檔')
    a = ap.parse_args()
    print(put(a.job, a.pdf))


if __name__ == '__main__':
    main()
