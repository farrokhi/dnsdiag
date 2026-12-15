"""Live resolver tests for dnseval."""

import json
import sys

import pytest
from cli_tools import assert_clean_exit, run_tool

pytestmark = pytest.mark.network


@pytest.mark.parametrize("options", [(), ("--skip-warmup",)])
def test_table_and_warmup(options: tuple[str, ...]) -> None:
    servers = ["8.8.8.8", "1.1.1.1", "9.9.9.9"]
    result = run_tool("dnseval.py", *options, "-c", "2", "-f", "-", "google.com",
                      stdin="\n".join(servers))
    assert_clean_exit(result)
    assert ("Warming up DNS caches" in result.stdout) == (not options)
    assert "avg(ms)" in result.stdout and "min(ms)" in result.stdout
    rows = [line.split() for line in result.stdout.splitlines() if line.endswith("NOERROR")]
    assert sorted(row[0] for row in rows) == sorted(servers), result.stdout


@pytest.mark.parametrize("flag,server", [
    ("--tcp", "8.8.8.8"),
    ("--tls", "8.8.8.8"),
    ("--quic", "94.140.14.14"),
    ("--http3", "1.1.1.1"),
    pytest.param("--http3", "2606:4700:4700::1111", marks=pytest.mark.ipv6),
    # These resolvers exercise passing the original name for SNI.
    *((flag, server) for server in ("dns.adguard-dns.com", "dns.nextdns.io")
      for flag in ("--tls", "--doh", "--http3", "--quic")),
])
def test_protocol(flag: str, server: str) -> None:
    result = run_tool("dnseval.py", flag, "-c", "2", "-f", "-", "-j", "-", "google.com", stdin=server)
    assert_clean_exit(result)
    assert json.loads(result.stdout)["data"]["rcode_text"] == "NOERROR", result.stdout


@pytest.mark.parametrize("record_type", ["A", "AAAA", "MX"])
def test_json_output(record_type: str) -> None:
    result = run_tool("dnseval.py", "-c", "2", "-t", record_type, "-f", "-", "-j", "-", "google.com",
                      stdin="8.8.8.8\n")
    assert_clean_exit(result)
    record = json.loads(result.stdout)
    data = record["data"]
    assert record["hostname"] == data["hostname"] == "google.com"
    assert data["resolver"] == "8.8.8.8"
    assert data["rcode_text"] == "NOERROR", result.stdout
    assert {"timestamp", "s_ttl", "text_flags", "rcode"} <= data.keys()
    for field in ("r_min", "r_avg", "r_max", "r_stddev", "r_lost_percent"):
        assert isinstance(data[field], float)
    assert isinstance(data["flags"], int)
    assert isinstance(data["ednsflags"], int)


def test_json_dnssec() -> None:
    result = run_tool("dnseval.py", "--dnssec", "-c", "2", "-f", "-", "-j", "-", "google.com",
                      stdin="8.8.8.8\n")
    assert_clean_exit(result)
    data = json.loads(result.stdout)["data"]
    assert data["ednsflags"] != 0
    assert "DO" in data["text_flags"].split()


def test_jsonl_multiple_servers() -> None:
    servers = ["8.8.8.8", "1.1.1.1"]
    result = run_tool("dnseval.py", "-c", "2", "-f", "-", "-j", "-", "google.com",
                      stdin="\n".join(servers))
    assert_clean_exit(result)
    records = [json.loads(line)["data"] for line in result.stdout.splitlines()]
    assert sorted(record["resolver"] for record in records) == sorted(servers)


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:]]))
