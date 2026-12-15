"""CLI argument and resolver errors that require no privileged sockets."""

import pytest
from cli_tools import run_tool


@pytest.mark.parametrize("script", ["dnsping.py", "dnstraceroute.py"])
def test_invalid_server_label(script: str) -> None:
    result = run_tool(script, "-s", "a..b", "example.com")
    assert result.returncode == 1
    assert "invalid address format for hostname a..b" in result.stderr


@pytest.mark.network
@pytest.mark.parametrize("script", ["dnsping.py", "dnstraceroute.py"])
def test_invalid_server_address(script: str) -> None:
    result = run_tool(script, "-c", "1", "-s", "server.invalid", "example.com", timeout=10)
    assert result.returncode == 1
    assert "cannot resolve hostname" in result.stderr


@pytest.mark.parametrize("script", ["dnsping.py", "dnseval.py", "dnstraceroute.py"])
@pytest.mark.parametrize("args,message", [
    (["--invalid-option", "example.com"], "not recognized"),
    (["-Z", "example.com"], "not recognized"),
    (["-c", "-5", "example.com"], "count"),
    (["-c", "abc", "example.com"], "count"),
    (["-p", "65536", "example.com"], "port must be"),
    (["-p", "-1", "example.com"], "port must be"),
    (["-p", "abc", "example.com"], "invalid port"),
    (["-w", "-5", "example.com"], "wait time must be"),
    (["-w", "xyz", "example.com"], "invalid wait time"),
    (["-S", "not.an.ip", "example.com"], "invalid IP address"),
    (["-t", "INVALID", "example.com"], "invalid record type"),
    (["-c", "5"], "Usage:"),
    ([""], "invalid hostname"),
    (["invalid..hostname"], "invalid hostname"),
    (["exam@ple.com"], "invalid hostname"),
])
def test_invalid_arguments(script: str, args: list[str], message: str) -> None:
    result = run_tool(script, *args)
    assert result.returncode == 1
    assert "Traceback" not in result.stderr
    assert message in result.stderr + result.stdout


@pytest.mark.parametrize("script", ["dnseval.py", "dnstraceroute.py"])
def test_zero_count(script: str) -> None:
    result = run_tool(script, "-c", "0", "example.com")
    assert result.returncode == 1
    assert "count must be positive" in result.stderr


@pytest.mark.parametrize("script", ["dnsping.py", "dnstraceroute.py"])
@pytest.mark.parametrize("args", [("-4", "-6"), ("-6", "-4")])
def test_conflicting_families(script: str, args: tuple[str, str]) -> None:
    result = run_tool(script, *args, "example.com")
    assert result.returncode == 1
    assert "cannot specify both -4 and -6" in result.stderr


@pytest.mark.parametrize("option,value,message", [
    ("-i", "-1", "interval must be"),
    ("-i", "xyz", "invalid interval"),
    ("-P", "-1", "source port must be"),
    ("-P", "65536", "source port must be"),
    ("--ecs", "192.168.1.1", "invalid ECS format"),
    ("--ecs", "invalid.ip/24", "invalid ECS format"),
    ("--ecs", "192.168.1.0/33", "invalid ECS format"),
])
def test_invalid_ping_options(option: str, value: str, message: str) -> None:
    result = run_tool("dnsping.py", "-s", "127.0.0.1", "-c", "1", option, value, "example.com")
    assert result.returncode == 1
    assert message in result.stderr


@pytest.mark.parametrize("args,message", [
    (["-6", "-s", "8.8.8.8"], "DNS server is IPv4"),
    (["-4", "-s", "2001:4860:4860::8888"], "DNS server is IPv6"),
    (["-S", "127.0.0.1", "-s", "2001:4860:4860::8888"], "expected an IPv6 address"),
])
def test_trace_family_mismatch(args: list[str], message: str) -> None:
    result = run_tool("dnstraceroute.py", *args, "example.com")
    assert result.returncode == 1
    assert message in result.stderr
