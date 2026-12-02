import contextlib
import io
import unittest
from unittest.mock import patch

import pyperclip


def _fake_open_factory(proc_version_content):
    real_open = open

    def _fake_open(file, *args, **kwargs):
        if file == '/proc/version':
            return io.StringIO(proc_version_content)
        return real_open(file, *args, **kwargs)

    return _fake_open


@contextlib.contextmanager
def _wsl_environment(proc_version, executable_exists, getenv=None):
    if getenv is None:
        def getenv(_name, default=None):
            return default
    with contextlib.ExitStack() as stack:
        stack.enter_context(
            patch('pyperclip.platform.system', return_value='Linux')
        )
        stack.enter_context(patch('pyperclip.os.name', 'posix'))
        stack.enter_context(
            patch(
                'pyperclip.os.path.isfile',
                side_effect=lambda p: p == '/proc/version',
            )
        )
        stack.enter_context(
            patch(
                'builtins.open',
                side_effect=_fake_open_factory(proc_version),
            )
        )
        stack.enter_context(
            patch('pyperclip._executable_exists', side_effect=executable_exists)
        )
        stack.enter_context(patch('pyperclip.os.getenv', side_effect=getenv))
        yield


class TestWSLDetection(unittest.TestCase):
    WSL2_PROC_VERSION = 'Linux version 5.15.153.1-microsoft-standard-WSL2'

    def test_wsl_falls_back_to_wayland_when_clip_exe_missing(self):
        def fake_exists(name):
            return name in ('wl-copy', 'wl-paste')

        def fake_getenv(name, default=None):
            if name == 'WAYLAND_DISPLAY':
                return 'wayland-0'
            return default

        with _wsl_environment(
            self.WSL2_PROC_VERSION,
            executable_exists=fake_exists,
            getenv=fake_getenv,
        ):
            copy_fn, paste_fn = pyperclip.determine_clipboard()

        self.assertEqual(copy_fn.__name__, 'copy_wl')
        self.assertEqual(paste_fn.__name__, 'paste_wl')

    def test_wsl_falls_back_to_xclip_when_clip_exe_missing(self):
        def fake_exists(name):
            return name == 'xclip'

        def fake_getenv(name, default=None):
            if name == 'DISPLAY':
                return ':0'
            return default

        with _wsl_environment(
            self.WSL2_PROC_VERSION,
            executable_exists=fake_exists,
            getenv=fake_getenv,
        ):
            copy_fn, paste_fn = pyperclip.determine_clipboard()

        self.assertEqual(copy_fn.__name__, 'copy_xclip')
        self.assertEqual(paste_fn.__name__, 'paste_xclip')

    def test_wsl_falls_back_when_powershell_exe_missing(self):
        def fake_exists(name):
            return name == 'clip.exe'

        with _wsl_environment(
            self.WSL2_PROC_VERSION,
            executable_exists=fake_exists,
        ):
            copy_fn, paste_fn = pyperclip.determine_clipboard()

        self.assertFalse(bool(copy_fn))
        self.assertFalse(bool(paste_fn))

    def test_wsl_falls_back_to_no_clipboard_when_no_backend_available(self):
        with _wsl_environment(
            self.WSL2_PROC_VERSION,
            executable_exists=lambda _name: False,
        ):
            copy_fn, paste_fn = pyperclip.determine_clipboard()

        self.assertFalse(bool(copy_fn))
        self.assertFalse(bool(paste_fn))
        with self.assertRaises(pyperclip.PyperclipException):
            copy_fn('hello')

    def test_wsl_selected_when_clip_and_powershell_exist(self):
        def fake_exists(name):
            return name in ('clip.exe', 'powershell.exe')

        with _wsl_environment(
            self.WSL2_PROC_VERSION,
            executable_exists=fake_exists,
        ):
            copy_fn, paste_fn = pyperclip.determine_clipboard()

        self.assertEqual(copy_fn.__name__, 'copy_wsl')
        self.assertEqual(paste_fn.__name__, 'paste_wsl')


if __name__ == '__main__':
    unittest.main()
