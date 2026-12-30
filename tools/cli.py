"""Command-line interface for the HFish Threat Feed."""
import argparse
import json
import sys

try:
    from tools.client import ThreatFeedClient
except ImportError:
    from client import ThreatFeedClient


def main():
    parser = argparse.ArgumentParser(description="HFish Threat Feed CLI Tool")
    parser.add_argument("--update", action="store_true", help="Download latest threat data")
    parser.add_argument("--check", type=str, help="Check if a specific IP is listed (exit 1 if listed)")
    parser.add_argument("--lookup", type=str, help="Show structured threat details for an IP")
    parser.add_argument("--export", type=str, choices=["json", "txt"], help="Export data to format")
    parser.add_argument("--tier", type=str, choices=["high", "extended"], default="high",
                        help="Feed tier: high (default) or extended")
    parser.add_argument("--stats", action="store_true", help="Show feed metadata and counts")
    parser.add_argument("--base-url", type=str, default=None,
                        help="Override feed root URL (for self-hosted mirrors)")

    args = parser.parse_args()
    if len(sys.argv) == 1:
        parser.print_help()
        sys.exit(1)

    client = ThreatFeedClient(tier=args.tier, base_url=args.base_url)

    if args.stats:
        stats = client.get_stats()
        if not stats:
            print("Error: Could not fetch feed.json.", file=sys.stderr)
            sys.exit(1)
        print(json.dumps(stats, indent=2, ensure_ascii=False))
        return

    if args.lookup:
        result = client.lookup(args.lookup)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        sys.exit(1 if result.get("listed") else 0)

    if args.update or args.check or args.export:
        if not client.fetch_data():
            print("Error: Could not fetch data.", file=sys.stderr)
            sys.exit(1)

    if args.check:
        ip = args.check
        if client.is_malicious(ip):
            print(f"DANGER: IP {ip} is in the {args.tier} blocklist!")
            sys.exit(1)
        print(f"SAFE: IP {ip} is not currently listed in the {args.tier} blocklist.")
        sys.exit(0)

    if args.export == "json":
        print(json.dumps(client.export_to_json(), indent=2))
    elif args.export == "txt":
        for ip in client.get_all_ips():
            print(ip)


if __name__ == "__main__":
    main()
