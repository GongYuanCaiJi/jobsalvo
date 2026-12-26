"""每條測試跑完,把程式的共用狀態放回原樣:測試分給好幾個處理器同時跑時,誰排在誰後面每次都不同,留下東西就會讓別條忽紅忽綠。"""
import os
import pathlib
import pkgutil
import importlib
import sys
import threading

import pytest

if 'PYTEST_XDIST_WORKER' in os.environ:   # 同時跑的每一份各用自己的暫存資料夾;分派的那個程式已經建了一個,環境變數會傳下來
    os.environ.pop('JOBSALVO_TEST_HOME', None)
import _env  # noqa: E402,F401  測試跑在暫存資料夾;要在載入任何 tools 模組之前

HOME = pathlib.Path(os.environ['JOBSALVO_TEST_HOME'])
TOOLS = pathlib.Path(__file__).resolve().parent.parent / 'tools'
sys.path.insert(0, str(TOOLS))
# 先全部載入:測試途中才第一次載入的模組,沒有「原樣」可以放回去
MODULES = [importlib.import_module(found.name)   # nosemgrep: python.lang.security.audit.non-literal-import.non-literal-import  名字來自這個 repo 自己的 tools 資料夾
           for found in pkgutil.walk_packages([str(TOOLS)])]


def _note(value, seen):
    """記下 value 和它裡面一層層的 dict、list、set 現在的內容,裡面的排在外面的後面。"""
    if id(value) in seen or type(value) not in (dict, list, set, tuple):
        return
    seen[id(value)] = (value, value if type(value) is tuple else value.copy())
    for inner in value.values() if type(value) is dict else value:
        _note(inner, seen)


def _put_content_back(value, content):
    if value is not content and value != content:
        value.clear()
        (value.extend if type(value) is list else value.update)(content)


def _files():
    """測試家目錄裡的每個檔和內容(資料夾記 None)。"""
    return {path: path.read_bytes() if path.is_file() else None for path in HOME.rglob('*')}


def _put_files_back(then):
    for path in sorted(set(HOME.rglob('*')) - then.keys(), reverse=True):   # 先裡面再外面
        path.rmdir() if path.is_dir() and not path.is_symlink() else path.unlink(missing_ok=True)
    for path, content in sorted(then.items()):
        if content is None:
            path.mkdir(exist_ok=True)
        elif not path.is_file() or path.read_bytes() != content:
            path.write_bytes(content)


def _restored():
    """記下每個 tools 模組的全域變數(連裡面一層層的 dict、list、set;別種物件裡面的屬性不管)、環境變數、所在資料夾、測試家目錄裡的檔案;跑完放回去。還沒到時間的 Timer 取消,不會在別條測試裡才動手。"""
    before, contents = [(vars(module), dict(vars(module))) for module in MODULES], {}
    for _, then in before:
        for value in then.values():
            _note(value, contents)
    env, folder, threads = dict(os.environ), os.getcwd(), set(threading.enumerate())
    files = _files()
    yield
    for thread in set(threading.enumerate()) - threads:
        if isinstance(thread, threading.Timer):
            thread.cancel()
    os.chdir(folder)
    _put_files_back(files)
    os.environ.clear()
    os.environ.update(env)
    for now, then in before:
        for name in now.keys() - then.keys():
            del now[name]
        now.update(then)
    for value, content in reversed(list(contents.values())):   # 先裡面再外面
        _put_content_back(value, content)


@pytest.fixture(autouse=True, scope='class')
def _class_leaves_nothing_behind():
    yield from _restored()


@pytest.fixture(autouse=True)
def _test_leaves_nothing_behind():
    yield from _restored()
