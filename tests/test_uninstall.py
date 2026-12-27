"""反安裝只動自己的:pid 被別的程式拿去用了不砍,別的資料夾的看板照樣開機啟動(#789)。"""
import os, plistlib, shutil, subprocess, sys, tempfile, unittest

import _env


class Uninstall(unittest.TestCase):
    def setUp(self):
        self.root = os.path.realpath(self.enterContext(tempfile.TemporaryDirectory(prefix='uninstall-')))
        self.agents = os.path.join(self.root, 'Library', 'LaunchAgents')
        self.data = os.path.join(self.root, 'jobsearch')
        fake = os.path.join(self.root, 'bin')
        for folder in (self.agents, self.data, fake):
            os.makedirs(folder)
        os.symlink('/usr/bin/true', os.path.join(fake, 'launchctl'))      # 真的會停掉這台電腦的看板
        with open(os.path.join(self.data, 'jobsalvo.json'), 'w') as out:
            out.write('{"paths": {"tmp": "%s/tmp"}}' % self.root)
        self.env = {'HOME': self.root, 'JOBSALVO_HOME': self.data, 'PATH': fake + os.pathsep + os.environ['PATH']}

    def service(self, name, app, home):
        path = os.path.join(self.agents, f'dev.jobsalvo.board-server{name}.plist')
        with open(path, 'wb') as out:
            plistlib.dump({'ProgramArguments': ['/bin/sh', f'{app}/tools/board_serve.sh'], 'WorkingDirectory': home}, out)
        return path

    def uninstall(self, app):
        tools = os.path.join(app, 'tools')
        os.makedirs(tools)
        for name in ('uninstall.sh', 'config.py', 'install_service.py'):
            shutil.copy(os.path.join(_env.TOOLS, name), tools)
        subprocess.run(['bash', os.path.join(tools, 'uninstall.sh')], env=self.env, check=True, capture_output=True, timeout=60)

    def alive_after(self, *argv):
        child = subprocess.Popen([sys.executable, *argv])
        self.addCleanup(child.wait)
        self.addCleanup(child.kill)
        with open(os.path.join(self.data, '.jobsalvo-server.pid'), 'w') as out:
            out.write(str(child.pid))
        self.uninstall(os.path.join(self.root, 'clone'))
        try:
            child.wait(timeout=2)
        except subprocess.TimeoutExpired:
            return True
        return False

    def test_a_program_that_took_over_the_old_pid_is_not_killed(self):
        self.assertTrue(self.alive_after('-c', 'import time; time.sleep(60)'))

    def test_the_board_itself_is_stopped(self):
        board = os.path.join(self.root, 'board_server.py')
        with open(board, 'w') as out:
            out.write('import time; time.sleep(60)')
        self.assertFalse(self.alive_after(board))

    def test_another_folders_board_keeps_starting_at_login(self):
        other = self.service('.abc123', '/elsewhere/jobsalvo', os.path.join(self.root, 'trial'))
        mine = self.service('', os.path.join(self.root, 'clone'), self.data)
        self.uninstall(os.path.join(self.root, 'clone'))
        self.assertEqual((os.path.exists(mine), os.path.exists(other)), (False, True))

    def test_services_running_the_deleted_program_go_with_it(self):
        app = os.path.join(self.root, 'Applications', 'jobsalvo')
        other = self.service('.abc123', app, os.path.join(self.root, 'trial'))
        self.uninstall(app)
        self.assertEqual((os.path.exists(app), os.path.exists(other)), (False, False))
