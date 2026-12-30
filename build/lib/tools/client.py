"""HFish Threat Feed SDK.

Programmatic access to the HFish honeypot threat intelligence feed.
Supports both tiered plain-text blocklists and structured JSON records.
"""
import ipaddress
import logging
import requests

logger = logging.getLogger("ThreatFeed")


class ThreatFeedClient:
    """Client for https://yuexuan.cv/honeypot-blocklist/"""

    BASE_URL = "https://yuexuan.cv/honeypot-blocklist"
    DEFAULT_URL = BASE_URL + "/ip_list.txt"

    def __init__(self, url=None, base_url=None, tier="high", timeout=15):
        """
        :param url: explicit blocklist URL (overrides tier)
        :param base_url: feed root URL for JSON / other files
        :param tier: "high" (ip_list.txt) or "extended" (ip_list_extended.txt)
        :param timeout: HTTP timeout in seconds
        """
        if tier not in ("high", "extended"):
            raise ValueError("tier must be 'high' or 'extended'")
        self.base_url = (base_url or self.BASE_URL).rstrip("/")
        self.tier = tier
        self.timeout = timeout
        self.url = url or f"{self.base_url}/{self._filename(tier)}"
        self.ips = set()
        self._records = None
        self._index = None
        self._generated_at = None

    @staticmethod
    def _filename(tier):
        return "ip_list.txt" if tier == "high" else "ip_list_extended.txt"

    def _list_url(self, tier):
        return self.url if tier == self.tier else f"{self.base_url}/{self._filename(tier)}"

    def fetch_data(self, tier=None):
        """Download the blocklist and populate self.ips. Returns bool."""
        target_tier = tier or self.tier
        url = self._list_url(target_tier)
        try:
            logger.info("Fetching data from %s", url)
            resp = requests.get(url, timeout=self.timeout)
            resp.raise_for_status()
            self.ips = {
                line.strip()
                for line in resp.text.splitlines()
                if line.strip() and not line.lstrip().startswith("#")
            }
            logger.info("Successfully loaded %d IPs.", len(self.ips))
            return True
        except Exception as exc:
            logger.error("Failed to fetch data: %s", exc)
            return False

    def fetch_json(self):
        """Download feed.json with per-IP attack details. Returns dict or None."""
        url = f"{self.base_url}/feed.json"
        try:
            logger.info("Fetching JSON from %s", url)
            resp = requests.get(url, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
            self._generated_at = data.get("generated_at")
            self._records = data.get("records", [])
            self._index = {r["ip"]: r for r in self._records if r.get("ip")}
            return data
        except Exception as exc:
            logger.error("Failed to fetch JSON: %s", exc)
            return None

    def is_malicious(self, ip_address, tier=None):
        """Check whether an IP is listed (backward-compatible boolean API)."""
        if self._index and tier is None:
            rec = self._index.get(str(ip_address).strip())
            if rec:
                return True
        if not self.ips or tier is not None:
            if not self.fetch_data(tier=tier):
                return False
        return str(ip_address).strip() in self.ips

    def lookup(self, ip_address):
        """Return structured threat details for an IP.

        Result contains: ip, listed, tier ('high'|'extended'|None), hits,
        ports, services, country, first_seen, last_seen, generated_at.
        """
        ip = str(ip_address).strip()
        try:
            ipaddress.ip_address(ip)
        except ValueError:
            return {"ip": ip, "listed": False, "error": "invalid IPv4 address"}

        if self._index is None:
            self.fetch_json()
        rec = self._index.get(ip)
        if not rec:
            return {"ip": ip, "listed": False, "tier": None, "hits": 0}
        return {
            "ip": ip,
            "listed": True,
            "tier": rec.get("tier"),
            "hits": rec.get("hits", 0),
            "ports": rec.get("ports", []),
            "services": rec.get("services", []),
            "country": rec.get("country", ""),
            "first_seen": rec.get("first_seen"),
            "last_seen": rec.get("last_seen"),
            "generated_at": self._generated_at,
        }

    def get_all_ips(self, tier=None):
        """Return all IPs in the selected blocklist."""
        if not self.ips or tier is not None:
            self.fetch_data(tier=tier)
        return list(self.ips)

    def get_stats(self):
        """Return feed metadata (generated_at, counts, criteria)."""
        data = self._records if self._records is not None else self.fetch_json()
        if not data:
            return None
        return {
            "generated_at": data.get("generated_at"),
            "window_hours": data.get("window_hours"),
            "criteria": data.get("criteria"),
            "high_confidence_count": data.get("high_confidence_count"),
            "extended_count": data.get("extended_count"),
        }

    def export_to_json(self):
        """Backward-compatible export format."""
        if not self.ips:
            self.fetch_data()
        return {
            "source": "HFish Honeypot Feed",
            "count": len(self.ips),
            "ips": list(self.ips),
        }
