import os
import unittest
from unittest.mock import patch

from spectator import Config


class ConfigTest(unittest.TestCase):
    @staticmethod
    def all_expected_tags() -> dict[str, str]:
        return {
            "nf.container": "main",
            "nf.process": "python",
        }

    @staticmethod
    def setup_environment() -> None:
        os.environ["NETFLIX_PROCESS_NAME"] = "python"
        os.environ["TITUS_CONTAINER_NAME"] = "main"

    @staticmethod
    def clear_environment() -> None:
        keys = [
            "NETFLIX_CONTAINER_NAME",
            "NETFLIX_PROCESS_NAME",
            "SPECTATOR_OUTPUT_LOCATION",
            "TITUS_CONTAINER_NAME",
        ]

        for key in keys:
            os.environ.pop(key, None)

    def setUp(self) -> None:
        self.clear_environment()

    def tearDown(self) -> None:
        self.clear_environment()

    @staticmethod
    def get_location(location: str) -> str:
        return Config(location).location

    def test_is_valid_output_location(self):
        config = Config()
        self.assertTrue(config.is_valid_output_location("none"))
        self.assertTrue(config.is_valid_output_location("memory"))
        self.assertTrue(config.is_valid_output_location("stdout"))
        self.assertTrue(config.is_valid_output_location("stderr"))
        self.assertTrue(config.is_valid_output_location("udp"))
        self.assertTrue(config.is_valid_output_location("unix"))
        self.assertTrue(config.is_valid_output_location("file://testfile.txt"))
        self.assertTrue(config.is_valid_output_location("udp://localhost:1234"))
        self.assertTrue(config.is_valid_output_location("unix:///tmp/socket.sock"))
        self.assertFalse(config.is_valid_output_location("invalid"))

    def test_default_config(self):
        self.setup_environment()
        config = Config()
        self.assertEqual(self.all_expected_tags(), config.extra_common_tags)
        self.assertEqual("udp", config.location)
        self.clear_environment()

    def test_env_location_override(self):
        os.environ["SPECTATOR_OUTPUT_LOCATION"] = "memory"
        config = Config()
        self.assertEqual("memory", config.location)
        self.clear_environment()

    def test_invalid_env_location_override(self):
        os.environ["SPECTATOR_OUTPUT_LOCATION"] = "invalid"
        self.assertRaises(ValueError, Config)
        self.clear_environment()

    def test_extra_common_tags(self):
        self.setup_environment()
        config = Config(extra_common_tags={"extra-tag": "foo"})
        self.assertEqual("udp", config.location)
        self.assertEqual(
            {"extra-tag": "foo", "nf.container": "main", "nf.process": "python"},
            config.extra_common_tags,
        )
        self.clear_environment()

    def test_env_tags_override_extra_common_tags(self):
        self.setup_environment()
        os.environ["NETFLIX_CONTAINER_NAME"] = "app"
        config = Config(
            extra_common_tags={"nf.container": "passed-in", "nf.process": "passed-in"}
        )
        self.assertEqual(
            {"nf.container": "app", "nf.process": "python"}, config.extra_common_tags
        )
        self.clear_environment()

    def test_valid_output_locations(self):
        self.assertEqual("none", self.get_location("none"))
        self.assertEqual("memory", self.get_location("memory"))
        self.assertEqual("stderr", self.get_location("stderr"))
        self.assertEqual("stdout", self.get_location("stdout"))
        self.assertEqual("udp", self.get_location("udp"))
        self.assertEqual("unix", self.get_location("unix"))
        self.assertEqual("file://", self.get_location("file://"))
        self.assertEqual(
            "udp://localhost:1234", self.get_location("udp://localhost:1234")
        )
        self.assertEqual(
            "udp://127.0.0.1:1234", self.get_location("udp://127.0.0.1:1234")
        )
        self.assertEqual("udp://[::1]:1234", self.get_location("udp://[::1]:1234"))

    def test_invalid_output_locations(self):
        self.assertRaises(ValueError, self.get_location, None)
        self.assertRaises(ValueError, self.get_location, "foo")

    def test_udp_location_requires_host_and_port(self):
        # these used to be accepted, and then every write raised a TypeError
        for location in (
            "udp://",
            "udp://127.0.0.1",
            "udp://:1234",
            "udp://127.0.0.1:abc",
            "udp://127.0.0.1:99999",
            "udp://[::1",
        ):
            with self.subTest(location=location):
                self.assertFalse(Config.is_valid_output_location(location))
                self.assertRaises(ValueError, self.get_location, location)

    def test_env_location_override_udp_requires_host_and_port(self):
        with patch.dict(os.environ, {"SPECTATOR_OUTPUT_LOCATION": "udp://127.0.0.1"}):
            self.assertRaises(ValueError, Config)
