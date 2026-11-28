import tempfile
import unittest
from pathlib import Path

from coagent.config import Config, ConfigError


class ConfigTests(unittest.TestCase):
    def test_default_config_is_loopback(self):
        config = Config.load(path=Path("/definitely/not/a/config.toml"))
        self.assertEqual(config.ollama_url, "http://127.0.0.1:11434")

    def test_remote_model_endpoint_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.toml"
            path.write_text('[ollama]\nbase_url = "http://192.168.1.10:11434"\nmodel = "qwen3:4b"\n')
            with self.assertRaises(ConfigError):
                Config.load(path)

    def test_memory_path_parsed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.toml"
            path.write_text('[ollama]\nmodel = "qwen3:4b"\n[memory]\npath = "~/coagent-test.sqlite3"\n')
            config = Config.load(path)
            self.assertTrue(str(config.memory_path).endswith("coagent-test.sqlite3"))


if __name__ == "__main__":
    unittest.main()
