import tempfile
import unittest
from pathlib import Path

from coagent.memory import MemoryStore


class MemoryTests(unittest.TestCase):
    def test_messages_persist_and_clear(self):
        with tempfile.TemporaryDirectory() as directory:
            store = MemoryStore(Path(directory) / "private" / "memory.sqlite3")
            store.append_many([
                {"role": "user", "content": "Check disk"},
                {"role": "assistant", "content": "I can inspect disk usage."},
            ])
            self.assertEqual(len(store.load(10)), 2)
            self.assertEqual(store.count(), 2)
            store.clear()
            self.assertEqual(store.count(), 0)


if __name__ == "__main__":
    unittest.main()
