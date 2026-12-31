import unittest

import pyperclip


class TestClear(unittest.TestCase):
    def setUp(self):
        self.original_copy = pyperclip.copy

    def tearDown(self):
        pyperclip.copy = self.original_copy

    def test_clear_uses_current_backend(self):
        writes = []
        pyperclip.copy = writes.append
        self.assertIsNone(pyperclip.clear())
        self.assertEqual(writes, [''])

    def test_clear_propagates_backend_error(self):
        def unavailable(text):
            raise pyperclip.PyperclipException('Unavailable')

        pyperclip.copy = unavailable
        self.assertRaises(pyperclip.PyperclipException, pyperclip.clear)
