"""Unit tests for KAUMOD local UI request security."""
import unittest

from apex_core.ui.security import is_loopback_client, is_valid_local_request_host


class LocalRequestSecurityTests(unittest.TestCase):
    def test_loopback_addresses_are_accepted(self):
        self.assertTrue(is_loopback_client("127.0.0.1"))
        self.assertTrue(is_loopback_client("::1"))

    def test_non_loopback_and_hostnames_are_rejected(self):
        self.assertFalse(is_loopback_client("192.168.1.10"))
        self.assertFalse(is_loopback_client("example.com"))
        self.assertFalse(is_loopback_client(""))

    def test_local_host_and_same_origin_are_accepted(self):
        self.assertTrue(is_valid_local_request_host(
            "127.0.0.1:8080", "http://127.0.0.1:8080", 8080
        ))
        self.assertTrue(is_valid_local_request_host(
            "localhost:8080", None, 8080
        ))

    def test_dns_rebinding_and_cross_origin_are_rejected(self):
        self.assertFalse(is_valid_local_request_host(
            "attacker.example:8080", "http://attacker.example:8080", 8080
        ))
        self.assertFalse(is_valid_local_request_host(
            "127.0.0.1:8080", "http://attacker.example:8080", 8080
        ))

    def test_wrong_port_and_malformed_host_are_rejected(self):
        self.assertFalse(is_valid_local_request_host(
            "127.0.0.1:9090", "http://127.0.0.1:9090", 8080
        ))
        self.assertFalse(is_valid_local_request_host(
            "127.0.0.1", None, 8080
        ))
        self.assertFalse(is_valid_local_request_host(
            "user@127.0.0.1:8080", None, 8080
        ))


if __name__ == "__main__":
    unittest.main()
