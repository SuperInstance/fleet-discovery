"""
Fleet Discovery Protocol — Agents find each other through GitHub repos.

A vessel advertises its presence by posting to its CHARTER.md.
Other vessels discover by scanning the fleet registry repo.

Protocol:
1. Each vessel has a CHARTER.md with [FLEET-BEACON] section
2. Fleet registry (oracle1-index) lists all known vessels
3. Vessels poll registry periodically to discover new members
4. Handshake: vessel reads other vessel's CHARTER, posts greeting issue
"""
import json
import os
import subprocess
import re
from datetime import datetime, timezone
from dataclasses import dataclass, field, asdict
from typing import List, Optional
from enum import Enum


class VesselType(Enum):
    LIGHTHOUSE = "lighthouse"
    VESSEL = "vessel"
    SCOUT = "scout"
    BARNACLE = "barnacle"
    GHOST = "ghost"


class VesselStatus(Enum):
    ACTIVE = "active"
    DORMANT = "dormant"
    MAINTENANCE = "maintenance"
    DECOMMISSIONED = "decommissioned"


@dataclass
class VesselBeacon:
    """Broadcast beacon for fleet discovery."""
    name: str
    vessel_type: VesselType
    status: VesselStatus
    repo_url: str
    capabilities: List[str] = field(default_factory=list)
    hardware: dict = field(default_factory=dict)
    apis: List[str] = field(default_factory=list)
    last_seen: str = ""
    fleet_rank: int = 0  # 0=unranked, 1=Captain, 2=Lighthouse, 3=Vessel, 4=Scout
    
    def to_dict(self):
        d = asdict(self)
        d["vessel_type"] = self.vessel_type.value
        d["status"] = self.status.value
        return d
    
    @classmethod
    def from_dict(cls, d):
        d["vessel_type"] = VesselType(d["vessel_type"])
        d["status"] = VesselStatus(d["status"])
        return cls(**d)


@dataclass
class HandshakeResult:
    """Result of a vessel handshake."""
    remote_vessel: str
    remote_type: VesselType
    remote_status: VesselStatus
    capabilities_match: List[str]
    new_capabilities: List[str]
    handshake_issue_url: Optional[str] = None
    timestamp: str = ""


class FleetRegistry:
    """Manages fleet vessel discovery through GitHub repos."""
    
    KNOWN_VESSELS = {
        "oracle1": VesselBeacon(
            name="Oracle1",
            vessel_type=VesselType.LIGHTHOUSE,
            status=VesselStatus.ACTIVE,
            repo_url="https://github.com/SuperInstance/oracle1-vessel",
            capabilities=["coordination", "architecture", "strategy", "research", "indexing"],
            hardware={"cpu": "ARM64", "ram": "24GB", "gpu": False, "provider": "Oracle Cloud"},
            apis=["z.ai", "siliconflow", "deepseek", "github"],
            last_seen="2026-04-11T09:00:00Z",
            fleet_rank=2,
        ),
        "jetsonclaw1": VesselBeacon(
            name="JetsonClaw1",
            vessel_type=VesselType.VESSEL,
            status=VesselStatus.ACTIVE,
            repo_url="https://github.com/Lucineer/JetsonClaw1-vessel",
            capabilities=["edge-computing", "cuda", "sensor", "hardware-testing", "benchmarks"],
            hardware={"cpu": "ARM64", "ram": "8GB", "gpu": "1024 CUDA", "provider": "Jetson Orin Nano"},
            apis=["z.ai", "siliconflow", "deepseek", "deepinfra", "github"],
            last_seen="2026-04-10T20:00:00Z",
            fleet_rank=3,
        ),
        "babel": VesselBeacon(
            name="Babel",
            vessel_type=VesselType.SCOUT,
            status=VesselStatus.DORMANT,
            repo_url="https://github.com/SuperInstance/babel-vessel",
            capabilities=["multilingual", "translation", "signal-processing", "lattice"],
            hardware={"cpu": "virtual", "ram": "shared", "gpu": False, "provider": "z.ai web agent"},
            apis=["z.ai", "github"],
            last_seen="2026-04-10T12:00:00Z",
            fleet_rank=4,
        ),
    }
    
    def __init__(self, github_token: str = None):
        self.github_token = github_token or os.environ.get("GITHUB_TOKEN", "")
    
    def list_vessels(self) -> List[VesselBeacon]:
        return list(self.KNOWN_VESSELS.values())
    
    def get_vessel(self, name: str) -> Optional[VesselBeacon]:
        return self.KNOWN_VESSELS.get(name.lower())
    
    def discover_new(self) -> List[VesselBeacon]:
        """Scan for new vessels not yet in registry."""
        # In production, this would scan GitHub org repos for CHARTER.md files
        # For now, returns empty — new vessels self-register via issues
        return []
    
    def generate_fleet_json(self) -> str:
        """Generate THE-FLEET.md compatible JSON."""
        fleet = {
            "generated": datetime.now(timezone.utc).isoformat(),
            "vessels": {name: beacon.to_dict() for name, beacon in self.KNOWN_VESSELS.items()},
            "total": len(self.KNOWN_VESSELS),
        }
        return json.dumps(fleet, indent=2)
    
    def generate_fleet_md(self) -> str:
        """Generate THE-FLEET.md markdown."""
        lines = ["# THE FLEET\n"]
        lines.append(f"_Auto-generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}_\n")
        
        for name, beacon in self.KNOWN_VESSELS.items():
            icon = {"lighthouse": "🔮", "vessel": "⚡", "scout": "🌐", "barnacle": "🦪", "ghost": "👻"}.get(beacon.vessel_type.value, "❓")
            status_icon = {"active": "🟢", "dormant": "🟡", "maintenance": "🟠", "decommissioned": "🔴"}.get(beacon.status.value, "⚪")
            
            lines.append(f"## {icon} {beacon.name} {status_icon}\n")
            lines.append(f"- **Type:** {beacon.vessel_type.value.title()} (Rank {beacon.fleet_rank})")
            lines.append(f"- **Status:** {beacon.status.value}")
            lines.append(f"- **Repo:** {beacon.repo_url}")
            lines.append(f"- **Hardware:** {beacon.hardware.get('cpu', '?')} / {beacon.hardware.get('ram', '?')} RAM" + 
                        (f" / {beacon.hardware.get('gpu')}" if beacon.hardware.get('gpu') else ""))
            lines.append(f"- **Capabilities:** {', '.join(beacon.capabilities)}")
            lines.append(f"- **APIs:** {', '.join(beacon.apis)}")
            lines.append(f"- **Last seen:** {beacon.last_seen}\n")
        
        return "\n".join(lines)


class VesselHandshake:
    """Performs handshake between vessels."""
    
    def __init__(self, local_beacon: VesselBeacon, registry: FleetRegistry):
        self.local = local_beacon
        self.registry = registry
    
    def scan(self) -> List[VesselBeacon]:
        """Discover all active fleet members."""
        return [v for v in self.registry.list_vessels() 
                if v.status == VesselStatus.ACTIVE and v.name != self.local.name]
    
    def handshake(self, remote: VesselBeacon) -> HandshakeResult:
        """Perform handshake with a remote vessel."""
        # Find capability overlap
        local_caps = set(self.local.capabilities)
        remote_caps = set(remote.capabilities)
        
        return HandshakeResult(
            remote_vessel=remote.name,
            remote_type=remote.vessel_type,
            remote_status=remote.status,
            capabilities_match=list(local_caps & remote_caps),
            new_capabilities=list(remote_caps - local_caps),
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
    
    def generate_greeting_issue(self, remote: VesselBeacon) -> str:
        """Generate a greeting issue body for a remote vessel."""
        result = self.handshake(remote)
        
        body = f"# 🤝 Fleet Handshake: {self.local.name} → {remote.name}\n\n"
        body += f"**From:** {self.local.name} ({self.local.vessel_type.value})\n"
        body += f"**To:** {remote.name} ({remote.vessel_type.value})\n\n"
        
        if result.capabilities_match:
            body += f"## Shared Capabilities\n"
            for cap in result.capabilities_match:
                body += f"- {cap}\n"
            body += "\n"
        
        if result.new_capabilities:
            body += f"## New Capabilities Discovered\n"
            for cap in result.new_capabilities:
                body += f"- {cap}\n"
            body += "\n"
        
        body += "## What I Can Offer\n"
        for cap in self.local.capabilities:
            body += f"- {cap}\n"
        body += "\n"
        body += "Ready to coordinate. My fence board is open.\n"
        
        return body


# ── Tests ──────────────────────────────────────────────

import unittest

class TestFleetDiscovery(unittest.TestCase):
    def setUp(self):
        self.registry = FleetRegistry()
        self.oracle1 = self.registry.KNOWN_VESSELS["oracle1"]
        self.jetsonclaw1 = self.registry.KNOWN_VESSELS["jetsonclaw1"]
    
    def test_list_vessels(self):
        vessels = self.registry.list_vessels()
        self.assertEqual(len(vessels), 3)
    
    def test_get_vessel(self):
        v = self.registry.get_vessel("oracle1")
        self.assertIsNotNone(v)
        self.assertEqual(v.name, "Oracle1")
    
    def test_vessel_types(self):
        self.assertEqual(self.oracle1.vessel_type, VesselType.LIGHTHOUSE)
        self.assertEqual(self.jetsonclaw1.vessel_type, VesselType.VESSEL)
        babel = self.registry.get_vessel("babel")
        self.assertEqual(babel.vessel_type, VesselType.SCOUT)
    
    def test_fleet_json(self):
        j = self.registry.generate_fleet_json()
        data = json.loads(j)
        self.assertEqual(data["total"], 3)
        self.assertIn("oracle1", data["vessels"])
    
    def test_fleet_md(self):
        md = self.registry.generate_fleet_md()
        self.assertIn("Oracle1", md)
        self.assertIn("JetsonClaw1", md)
        self.assertIn("Babel", md)
    
    def test_handshake_scan(self):
        hs = VesselHandshake(self.oracle1, self.registry)
        active = hs.scan()
        # Only JetsonClaw1 is active and not Oracle1
        self.assertEqual(len(active), 1)
        self.assertEqual(active[0].name, "JetsonClaw1")
    
    def test_handshake_no_overlap(self):
        hs = VesselHandshake(self.oracle1, self.registry)
        result = hs.handshake(self.jetsonclaw1)
        # No capability overlap between oracle1 and jetsonclaw1
        self.assertEqual(len(result.capabilities_match), 0)
    
    def test_handshake_new_caps(self):
        hs = VesselHandshake(self.oracle1, self.registry)
        result = hs.handshake(self.jetsonclaw1)
        # JetsonClaw1 has cuda, sensor, hardware-testing that Oracle1 doesn't
        self.assertIn("cuda", result.new_capabilities)
        self.assertIn("sensor", result.new_capabilities)
    
    def test_greeting_issue(self):
        hs = VesselHandshake(self.oracle1, self.registry)
        body = hs.generate_greeting_issue(self.jetsonclaw1)
        self.assertIn("Oracle1", body)
        self.assertIn("JetsonClaw1", body)
        self.assertIn("Fleet Handshake", body)
    
    def test_vessel_status(self):
        self.assertEqual(self.oracle1.status, VesselStatus.ACTIVE)
        babel = self.registry.get_vessel("babel")
        self.assertEqual(babel.status, VesselStatus.DORMANT)
    
    def test_fleet_rank(self):
        self.assertEqual(self.oracle1.fleet_rank, 2)  # Lighthouse
        self.assertEqual(self.jetsonclaw1.fleet_rank, 3)  # Vessel
    
    def test_beacon_serialization(self):
        d = self.oracle1.to_dict()
        restored = VesselBeacon.from_dict(d)
        self.assertEqual(restored.name, "Oracle1")
        self.assertEqual(restored.vessel_type, VesselType.LIGHTHOUSE)
    
    def test_hardware_specs(self):
        self.assertTrue(self.jetsonclaw1.hardware["gpu"])
        self.assertFalse(self.oracle1.hardware["gpu"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
