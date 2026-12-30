[English](README.md) | [简体中文](README_CN.md) | [繁體中文](README_TW.md) | [日本語](README_JP.md) | [Français](README_FR.md) | [Español](README_ES.md)

# HFish Honeypot Threat Feed

> [Live Statistics Dashboard](statistics.md) — auto-updated every 2 hours

[![Status](https://img.shields.io/badge/Status-Active-brightgreen.svg)](https://github.com/yuexuan521/honeypot-blocklist)
[![Source](https://img.shields.io/badge/Source-HFish-blue.svg)](https://hfish.net/)
[![License](https://img.shields.io/badge/License-MIT-orange.svg)](LICENSE)
[![Data Quality Check](https://github.com/yuexuan521/honeypot-blocklist/actions/workflows/data_quality.yml/badge.svg)](https://github.com/yuexuan521/honeypot-blocklist/actions/workflows/data_quality.yml)
[![Release](https://img.shields.io/github/v/release/yuexuan521/honeypot-blocklist)](https://github.com/yuexuan521/honeypot-blocklist/releases)

High-fidelity malicious IP feed generated from **HFish honeypot telemetry**, built for **Firewall / WAF / SIEM / IPSet / EDL** workflows.

This project continuously collects attacker IPs observed by publicly exposed HFish honeypots, applies automated filtering and whitelisting, and publishes a clean blocklist that can be consumed by security controls and automation pipelines.

> **Warning**
> This feed is generated automatically. Although filtering and whitelisting are applied, you should validate enforcement strategy before using it in production.

---

## Why this project exists

Internet-facing honeypots observe a large volume of brute-force attempts, exploit scans, and opportunistic intrusion traffic. This repository turns those observations into a reusable **defensive threat feed** so operators can:

- block recent attacker IPs at the edge
- enrich SIEM detections with known hostile sources
- automate deny rules in Linux firewalls and web infrastructure
- build their own HFish-based threat feed workflows

---

## What you get

- **24-hour rolling malicious IP feed, tiered by confidence**
- **Automatic refresh every 2 hours**
- **Plain-text subscription URLs + structured JSON**
- **Live dashboard & online IP lookup tool**
- **Python SDK, CLI, and Docker support**
- **Reference integrations** for Nginx, Linux firewall, Cloudflare, and Palo Alto
- **MIT-licensed open-source tooling**

---

## Endpoints

All endpoints are served from the repository root via GitHub Pages (custom domain `yuexuan.cv`). The legacy `yuexuan521.github.io/honeypot-blocklist/...` URLs redirect here automatically.

| Format | URL | Recommended use |
| ------ | --- | --------------- |
| TXT (high confidence) | `https://yuexuan.cv/honeypot-blocklist/ip_list.txt` | Firewall EDL, IPSet, WAF deny rules |
| TXT (extended) | `https://yuexuan.cv/honeypot-blocklist/ip_list_extended.txt` | SIEM enrichment, correlation, watchlists |
| JSON | `https://yuexuan.cv/honeypot-blocklist/feed.json` | Structured per-IP hits, ports, services, country, timestamps |
| Dashboard | `https://yuexuan.cv/honeypot-blocklist/` | Visual overview & trends |
| IP lookup | `https://yuexuan.cv/honeypot-blocklist/lookup.html` | Check whether an IP is listed |
| Markdown report | `https://yuexuan.cv/honeypot-blocklist/statistics.md` | Machine- and human-readable summary |

---

## Feed profile

| Item               | Value                                                        |
| ------------------ | ------------------------------------------------------------ |
| Source             | HFish Honeypot (V3+)                                         |
| Observation scope  | Public Internet                                              |
| Included activity  | SSH/RDP brute-force, web exploitation/scanning, unauthorized service probing |
| Time window        | Last 24 hours (rolling)                                      |
| Update cadence     | Every 2 hours                                                |
| High-confidence criteria | `hits >= 3` or `distinct_ports >= 2` in 24h               |
| Tiers              | `ip_list.txt` (high, for direct blocking) / `ip_list_extended.txt` (all observed IPs) |
| Filtering          | Local + GitHub + Cloudflare whitelists with cache fallback; private/reserved IPs excluded |
| Typical exclusions | Known legitimate infrastructure such as GitHub services, Cloudflare, BingBot, GoogleBot (where reachable) |

---

## Why trust this feed

This repository is designed to be simple, inspectable, and automation-friendly:

- **Open data format**: one IP per line, easy to audit and consume
- **Open tooling**: generation, client, and CLI logic live in the repository
- **Documented risk boundary**: false positives are possible and explicitly acknowledged
- **Operational focus**: built for direct use in real security controls, not just as a demo dataset

That said, no automated threat feed is perfect. Shared hosting, NAT gateways, compromised endpoints, and dynamic IP reassignment can all create noise. Review enforcement strategy before applying blocks globally.

---

## Quick start

### Linux IPSet + iptables

```bash
# 1) Download the latest high-confidence feed
wget -O /tmp/blacklist.txt https://yuexuan.cv/honeypot-blocklist/ip_list.txt

# 2) Create an IP set
ipset create honeypot_blacklist hash:ip hashsize 4096

# 3) Import IPs
while read ip; do
  ipset add honeypot_blacklist "$ip"
done < /tmp/blacklist.txt

# 4) Drop matching traffic
iptables -I INPUT -m set --match-set honeypot_blacklist src -j DROP

```

------

## Developer usage

### HTTP / curl (no dependencies)

```bash
# High-confidence blocklist (one IP per line, '#' comments)
curl -fsSL https://yuexuan.cv/honeypot-blocklist/ip_list.txt

# Extended list (all observed IPs in the last 24h)
curl -fsSL https://yuexuan.cv/honeypot-blocklist/ip_list_extended.txt

# Structured JSON with per-IP evidence
curl -fsSL https://yuexuan.cv/honeypot-blocklist/feed.json | jq '.high_confidence_count, .records[0]'

# Feed metadata
curl -fsSL https://yuexuan.cv/honeypot-blocklist/feed.json | jq '{generated_at, window_hours, criteria, high_confidence_count, extended_count}'
```

`feed.json` record fields: `ip`, `hits`, `ports`, `services`, `country`, `first_seen`, `last_seen`, `tier` (`"high"` or `"extended"`). Unix timestamps are in seconds.

### Python SDK

```bash
pip install .
```

```python
from tools.client import ThreatFeedClient

feed = ThreatFeedClient()  # defaults to tier="high"
feed.fetch_data()

# Simple boolean check (backward-compatible)
if feed.is_malicious("1.2.3.4"):
    print("Block this IP")

# Extended tier
ext = ThreatFeedClient(tier="extended")
ext.fetch_data()

# Structured lookup with attack evidence
info = feed.lookup("117.72.147.15")
# {"ip": ..., "listed": True, "tier": "high", "hits": 106,
#  "ports": ["8080", "9000"], "services": [...], "country": ..., ...}

# Feed summary
print(feed.get_stats())
```

### CLI

```bash
# Download the latest high-confidence feed
python3 tools/cli.py --update

# Check a single IP (exit code 1 if listed, 0 otherwise)
python3 tools/cli.py --check 1.2.3.4
python3 tools/cli.py --check 1.2.3.4 --tier extended

# Structured lookup
python3 tools/cli.py --lookup 117.72.147.15

# Feed metadata
python3 tools/cli.py --stats

# Export as JSON / TXT
python3 tools/cli.py --export json
python3 tools/cli.py --export txt
```

### Docker

```bash
docker build -t hfish-feed .
docker run --rm hfish-feed --check 1.1.1.1
```

------

## Integrations

The `integrations/` directory contains platform-specific examples:

| Platform       | Type          | Purpose                                         |
| -------------- | ------------- | ----------------------------------------------- |
| Nginx          | Script        | Generate deny rules for web servers             |
| Linux Firewall | Script        | Use `ipset` + `iptables` for efficient blocking |
| Cloudflare     | Worker        | Edge-side blocking logic                        |
| Palo Alto      | Documentation | External Dynamic List (EDL) integration         |

------

## Build your own feed from HFish

If you run your own HFish deployment, you can reuse this project to generate a private or organization-specific blocklist.

Relevant tooling:

- `tools/generate_feed.py` and `tools/update_feed.sh` (reference implementation for HFish API)
- Production data on this repository is generated by the collector server and published to the root of `main`.

Reference article:

- **Practical Guide: Building an Automated Threat Intelligence Source Based on HFish + Python + GitHub Pages**

------

## Repository layout

```text
.
├── .github/workflows/       # data quality / automation
├── integrations/            # platform-specific integration examples
├── tools/                   # client SDK, CLI, reference generator
├── tests/                   # validation scripts
├── index.html               # live dashboard (GitHub Pages)
├── lookup.html              # online IP lookup tool
├── ip_list.txt              # high-confidence threat feed
├── ip_list_extended.txt     # extended 24h threat feed
├── feed.json                # structured per-IP attack evidence
├── statistics.md            # auto-generated Markdown dashboard
└── README*.md               # multilingual documentation
```

------

## Project maturity

This repository is maintained as a practical security utility rather than a research-only proof of concept.

Current project signals:

- public repository
- open license
- documented feed semantics
- CLI and SDK access patterns
- integration examples
- automated data quality workflow badge

For production adoption, users should still evaluate:

- enforcement scope
- false-positive handling
- refresh cadence expectations
- rollback strategy
- local allowlist requirements

------

## Reporting false positives

False positives are possible.

If you believe an IP was listed incorrectly, please open an Issue and include:

- the affected IP
- why it should be removed
- relevant supporting evidence
- approximate timestamp if known

This helps improve feed quality over time.

------

## Security

This repository publishes a blocklist and supporting tooling. It is **not** a prevention guarantee, and it should not be treated as a complete threat intelligence solution.

Recommended usage:

- apply as one signal among multiple controls
- combine with local allowlists
- test in monitor mode before hard enforcement
- review impact on shared or dynamic IP ranges

For vulnerability reports related to repository code or automation, please use GitHub Issues unless you prefer a private disclosure path.

------

## Contributing

Contributions are welcome.

Good contribution areas include:

- feed quality improvements
- false-positive reduction
- parser and client improvements
- new integrations
- documentation and translation fixes
- tests and CI hardening

Please open an Issue first for larger changes so design and scope can be discussed before implementation.

------

## Roadmap

Already delivered:

- tiered feeds (high confidence / extended) with hit-count and port thresholds
- richer metadata feed format (`feed.json`)
- stricter whitelisting with cache fallback
- live dashboard, Markdown statistics report, and online IP lookup tool

Planned or desirable future improvements:

- additional firewall / SIEM integrations
- better testing coverage
- historical trend archive

------

## Disclaimer

1. **Accuracy**
   Data is collected and processed automatically. We aim to reduce noise, but compromised hosts, shared infrastructure, or dynamic IPs may still appear.
2. **Use at your own risk**
   You are responsible for evaluating the suitability of this feed before using it in production.
3. **No liability**
   The maintainer is not responsible for service interruption, loss of connectivity, or data loss caused by enforcement decisions based on this feed.

------

## License

Released under the **MIT License**.

------

Powered by [HFish](https://hfish.net/) and Python automation.
