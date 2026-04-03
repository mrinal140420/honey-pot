from __future__ import annotations

import argparse
import asyncio
import random
import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import settings


SERVICE_PORTS = {
    "ssh": 22,
    "telnet": 23,
    "http": 80,
    "https": 443,
    "ftp": 21,
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Simulate one targeted attack and attach a honeypot to a server IP.")
    parser.add_argument("--server-ip", required=True, help="Protected server IP to attach the honeypot to")
    parser.add_argument("--honeypot-ip", required=True, help="Honeypot IP that will receive the simulated attack")
    parser.add_argument("--attacker-ip", required=True, help="Attacker source IP to insert into MongoDB")
    parser.add_argument("--service", required=True, help="Target service name, for example ssh or http")
    parser.add_argument("--asset-name", default=None, help="Optional protected asset name")
    parser.add_argument("--country", default="Unknown", help="Country label for the simulated attack")
    parser.add_argument("--city", default="Unknown", help="City label for the simulated attack")
    return parser.parse_args()


async def main() -> None:
    args = parse_args()
    service = args.service.lower().strip()
    destination_port = SERVICE_PORTS.get(service, 22)
    asset_name = args.asset_name or f"Target-{args.server_ip}"
    now = datetime.utcnow()

    client = AsyncIOMotorClient(settings.mongo_uri)
    db = client[settings.mongo_db_name]

    try:
        asset_id = uuid.uuid4().hex[:12]
        await db["protected_assets"].update_one(
            {"server_ip": args.server_ip},
            {
                "$set": {
                    "name": asset_name,
                    "server_ip": args.server_ip,
                    "honeypot_ip": args.honeypot_ip,
                    "protected_ports": [destination_port],
                    "environment": "production",
                    "status": "active",
                    "notes": f"Targeted simulation for {service}",
                    "updated_at": now,
                },
                "$setOnInsert": {
                    "asset_id": asset_id,
                    "created_at": now,
                },
            },
            upsert=True,
        )

        session_id = uuid.uuid4().hex[:16]
        session_start = now - timedelta(minutes=5)
        session_end = now - timedelta(minutes=4)
        source_port = random.randint(32000, 62000)

        await db["sessions"].insert_one(
            {
                "session_id": session_id,
                "source_ip": args.attacker_ip,
                "source_port": source_port,
                "destination_port": destination_port,
                "protocol": service,
                "start_time": session_start,
                "end_time": session_end,
                "duration_seconds": 60.0,
                "commands": ["uname -a", "whoami"],
                "credentials_attempted": [{"username": "root", "password": "admin123"}],
                "event_count": 2,
                "country": args.country,
                "city": args.city,
                "created_at": session_start,
            }
        )

        event_id = uuid.uuid4().hex
        await db["attacks"].insert_one(
            {
                "event_id": event_id,
                "timestamp": now - timedelta(minutes=4, seconds=30),
                "source_ip": args.attacker_ip,
                "source_port": source_port,
                "country": args.country,
                "city": args.city,
                "service": service,
                "honeypot": args.honeypot_ip,
                "event_type": "login_attempt",
                "username": "root",
                "password": "admin123",
                "command": None,
                "session_id": session_id,
                "protocol_metadata": {
                    "dst_port": destination_port,
                    "dst_ip": args.honeypot_ip,
                    "server_ip": args.server_ip,
                },
                "raw_event": {
                    "eventid": f"cowrie.{service}.login.failed",
                    "src_ip": args.attacker_ip,
                    "dst_ip": args.honeypot_ip,
                },
                "enrichment": {
                    "asset_id": asset_id,
                    "server_ip": args.server_ip,
                    "honeypot_ip": args.honeypot_ip,
                },
                "ml": {
                    "risk_score": 74,
                    "risk_level": "high",
                    "attack_category": "brute_force",
                    "anomaly_score": 0.82,
                    "cluster_id": 0,
                },
                "created_at": now - timedelta(minutes=4, seconds=30),
            }
        )

        await db["attacker_profiles"].update_one(
            {"source_ip": args.attacker_ip},
            {
                "$set": {
                    "source_ip": args.attacker_ip,
                    "first_seen": session_start,
                    "last_seen": session_end,
                    "total_attacks": 1,
                    "total_sessions": 1,
                    "countries": [args.country],
                    "services_targeted": [service],
                    "usernames_tried": ["root"],
                    "commands_executed": ["uname -a", "whoami"],
                    "risk_level": "high",
                    "blacklisted": False,
                    "notes": f"Targeted attack against {args.server_ip}",
                    "updated_at": now,
                }
            },
            upsert=True,
        )

        print(
            {
                "status": "inserted",
                "server_ip": args.server_ip,
                "honeypot_ip": args.honeypot_ip,
                "attacker_ip": args.attacker_ip,
                "service": service,
                "asset_name": asset_name,
                "session_id": session_id,
                "event_id": event_id,
            }
        )
    finally:
        client.close()


if __name__ == "__main__":
    asyncio.run(main())
