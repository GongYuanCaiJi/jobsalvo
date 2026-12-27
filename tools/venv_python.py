"""文件寫的是 `python3 tools/…`,但第三方套件只裝在 repo 的 .venv:會排 PDF 的指令開頭先叫這裡,缺套件就換 .venv 的 python 重跑自己(#750)。"""
import importlib.util, os, sys

VENV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.venv')


def ensure():
    """套件都在就什麼都不做;不在就改用 .venv 重跑,連 .venv 都沒裝好就停下來講清楚,不要做一半。"""
    if all(importlib.util.find_spec(name) for name in ('markdown', 'pypdf')):
        return
    python = os.path.join(VENV, 'bin', 'python')
    if os.path.realpath(sys.prefix) == os.path.realpath(VENV) or not os.path.exists(python):
        sys.exit('排 PDF 的套件還沒裝:先在程式資料夾跑 uv sync,再跑一次這個指令')
    os.execv(python, [python, *sys.argv])
