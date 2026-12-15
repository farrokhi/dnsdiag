#!/usr/bin/env python3
"""Live traceroute tests requiring ICMP socket access."""

import sys

import pytest
from cli_tools import assert_clean_exit, run_tool

pytestmark = [pytest.mark.network, pytest.mark.privileged]


class TestAddressFamilyHandling:
    @pytest.mark.parametrize("server", [
        "8.8.8.8", "1.1.1.1",
        pytest.param("2001:4860:4860::8888", marks=pytest.mark.ipv6),
        pytest.param("2606:4700:4700::1111", marks=pytest.mark.ipv6),
    ])
    def test_auto_detect(self, server: str) -> None:
        result = run_tool("dnstraceroute.py", "-c", "3", "-s", server, "google.com", timeout=15)
        assert_clean_exit(result)
        address = f"[{server}]" if ":" in server else server
        assert f"DNS: {address}:53" in result.stdout

    @pytest.mark.parametrize("flag,addresses", [
        ("-4", ("8.8.8.8", "8.8.4.4")),
        pytest.param("-6", ("[2001:4860:4860:",), marks=pytest.mark.ipv6),
    ])
    def test_hostname(self, flag: str, addresses: tuple[str, ...]) -> None:
        result = run_tool("dnstraceroute.py", flag, "-c", "2", "-s", "dns.google", "google.com", timeout=15)
        assert_clean_exit(result)
        assert any(f"DNS: {address}" in result.stdout for address in addresses), result.stdout


@pytest.mark.parametrize("flag,server,port", [
    ("-T", "8.8.8.8", 53),
    ("-T", "1.1.1.1", 53),
    ("-Q", "94.140.14.14", 853),
    ("-3", "8.8.8.8", 443),
    ("-3", "1.1.1.1", 443),
])
def test_protocol(flag: str, server: str, port: int) -> None:
    result = run_tool("dnstraceroute.py", flag, "-c", "3", "-s", server, "google.com", timeout=15)
    assert_clean_exit(result)
    assert f"DNS: {server}:{port}" in result.stdout
    output = result.stdout + result.stderr
    assert "unexpected error" not in output.lower()
    assert "[Errno 65]" not in output


class TestCLIOptions:
    @pytest.mark.parametrize("server", [
        "8.8.8.8",
        pytest.param("2001:4860:4860::8888", marks=pytest.mark.ipv6),
    ])
    def test_no_hostname_resolution(self, server: str) -> None:
        result = run_tool("dnstraceroute.py", "-n", "-c", "2", "-s", server, "google.com", timeout=15)
        assert_clean_exit(result)
        hops = [line.split() for line in result.stdout.splitlines() if "\t" in line]
        assert 1 <= len(hops) <= 2
        for hop in hops:
            if hop[1] != "*":
                assert hop[2] == f"({hop[1]})"

    def test_quiet_mode(self) -> None:
        result = run_tool("dnstraceroute.py", "-q", "-c", "2", "-s", "8.8.8.8", "google.com", timeout=15)
        assert_clean_exit(result)
        assert "DNS:" not in result.stdout
        assert "1\t" in result.stdout


def test_ipv4_source_with_ipv4_target() -> None:
    result = run_tool("dnstraceroute.py", "-S", "127.0.0.1", "-c", "1", "-s", "8.8.8.8",
                      "google.com", timeout=15)
    assert_clean_exit(result)


def test_destination_asn_is_printed() -> None:
    result = run_tool("dnstraceroute.py", "-a", "-n", "-w", "1", "-s", "8.8.8.8",
                      "google.com", timeout=90)
    assert_clean_exit(result)
    assert "[AS15169 " in result.stdout


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
