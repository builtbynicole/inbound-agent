"""Seed import entry point."""

from __future__ import annotations

import argparse
import json

from triage_agent.config import load_config
from triage_agent.integrations.airtable import AirtableClient
from triage_agent.integrations.hubspot import HubSpotClient


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--service", choices=["airtable", "hubspot", "all"], default="all")
    parser.add_argument("--write", action="store_true", help="Attempt live writes instead of preview mode.")
    args = parser.parse_args()

    config = load_config()
    clients = []
    if args.service in {"airtable", "all"}:
        clients.append(AirtableClient(config))
    if args.service in {"hubspot", "all"}:
        clients.append(HubSpotClient(config))

    results = []
    for client in clients:
        results.append(client.validate())
        results.append(client.import_seed_data(dry_run=not args.write))

    print(json.dumps([result.__dict__ for result in results], indent=2))


if __name__ == "__main__":
    main()
