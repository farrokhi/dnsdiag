"""Live resolver tests for dnsping."""

import platform
import re
import sys

import pytest
from cli_tools import assert_clean_exit, run_tool

pytestmark = pytest.mark.network
IS_ARM64 = platform.machine().lower() in ("aarch64", "arm64")


def ping(server: str, *options: str, name: str = "google.com") -> str:
    result = run_tool("dnsping.py", "-c", "1", "-s", server, *options, name, timeout=10)
    assert_clean_exit(result)
    assert "1 responses received, 0% lost" in result.stdout, result.stdout + result.stderr
    return result.stdout


class TestProtocols:
    @pytest.mark.parametrize("server", ["1.1.1.1", "8.8.8.8", "9.9.9.9"])
    def test_udp(self, server: str) -> None:
        output = ping(server)
        match = re.search(r"time=\s*([\d.]+)\s*ms", output)
        assert match and float(match[1]) > 0, output

    @pytest.mark.parametrize("flag", ["--tls", "--doh"])
    @pytest.mark.parametrize("server", [
        "1.1.1.1", "8.8.8.8",
        pytest.param("9.9.9.9", marks=pytest.mark.xfail(reason="CI may block Quad9")),
    ])
    def test_protocol_with_ip(self, flag: str, server: str) -> None:
        ping(server, flag)

    @pytest.mark.parametrize("server", [
        "1.1.1.1", "8.8.8.8",
        pytest.param("9.9.9.9", marks=pytest.mark.xfail(IS_ARM64, reason="ARM64 network restrictions")),
    ])
    def test_tcp(self, server: str) -> None:
        ping(server, "--tcp")

    @pytest.mark.parametrize("flag,server", [
        ("--http3", "1.1.1.1"),
        ("--http3", "one.one.one.one"),
        ("--http3", "dns.google"),
        ("--quic", "dns.adguard-dns.com"),
    ])
    def test_quic_transports(self, flag: str, server: str) -> None:
        result = run_tool("dnsping.py", "-c", "2", "-s", server, flag, "google.com", timeout=10)
        assert_clean_exit(result)
        assert "UnexpectedEOF" not in result.stdout + result.stderr
        assert re.search(r"[12] responses received", result.stdout), result.stdout + result.stderr

    @pytest.mark.parametrize("options", [(), ("--tcp",)])
    @pytest.mark.parametrize("server", [
        "one.one.one.one", "dns.google",
        pytest.param("dns.quad9.net", marks=pytest.mark.xfail(IS_ARM64, reason="ARM64 network restrictions")),
    ])
    def test_hostname(self, server: str, options: tuple[str, ...]) -> None:
        ping(server, *options)

    @pytest.mark.parametrize("server", [
        "dns.google",
        pytest.param("dns.quad9.net", marks=pytest.mark.xfail(reason="CI may block Quad9 port 443")),
    ])
    def test_doh_hostname(self, server: str) -> None:
        ping(server, "--doh")


@pytest.mark.parametrize("record_type", ["A", "AAAA", "MX", "TXT", "CNAME"])
def test_record_types(record_type: str) -> None:
    name = "www.github.com" if record_type == "CNAME" else "google.com"
    ping("8.8.8.8", "-t", record_type, name=name)


class TestEDNSFeatures:
    @pytest.mark.parametrize("server", ["8.8.8.8", "9.9.9.9"])
    def test_nsid(self, server: str) -> None:
        ping(server, "--nsid")

    @pytest.mark.parametrize("server", ["8.8.8.8", "9.9.9.9", "1.1.1.1"])
    def test_ecs(self, server: str) -> None:
        ping(server, "--ecs", "203.0.113.0/24")

    def test_dns_cookies(self) -> None:
        output = ping("anyns.pch.net", "--cookie", name="quad9.net")
        assert re.search(r"\[COOKIE:[0-9a-f]{8}\.\.\.\]", output), output

    def test_no_cookie_echo(self) -> None:
        ping("8.8.8.8", "--cookie")

    def test_dnssec(self) -> None:
        ping("8.8.8.8", "--dnssec")


def test_unreachable_server() -> None:
    result = run_tool("dnsping.py", "-c", "1", "-s", "192.0.2.1", "google.com", timeout=10)
    assert_clean_exit(result)
    assert "0 responses received, 100% lost" in result.stdout


def test_tcp_fixed_source_port_no_loss() -> None:
    result = run_tool("dnsping.py", "-c", "3", "-s", "8.8.8.8", "--tcp", "-P", "60321",
                      "-i", "0", "google.com", timeout=10)
    assert_clean_exit(result)
    assert "3 responses received, 0% lost" in result.stdout, result.stdout


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:]]))
