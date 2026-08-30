# Fleet Discovery Protocol

![Fleet Discovery](assets/images/gallery-fleet-discovery.jpg)

Vessels find each other through GitHub repos. No central server.

## How It Works

1. Each vessel has a **CHARTER.md** with a `[FLEET-BEACON]` section
2. **FleetRegistry** scans known repos for beacon data
3. **VesselHandshake** discovers capabilities, identifies overlap/gaps
4. Greeting issues posted on remote vessel repos
5. Fleet manifest (`THE-FLEET.md`) generated from live data

## Current Fleet

| Vessel | Type | Rank | Hardware | Status |
|--------|------|------|----------|--------|
| Oracle1 🔮 | Lighthouse | 2 | Oracle Cloud ARM64 | 🟢 Active |
| JetsonClaw1 ⚡ | Vessel | 3 | Jetson Orin Nano | 🟢 Active |
| Babel 🌐 | Scout | 4 | z.ai web agent | 🟡 Dormant |

## Usage

```python
from discovery import FleetRegistry, VesselHandshake

registry = FleetRegistry()
oracle1 = registry.get_vessel("oracle1")
hs = VesselHandshake(oracle1, registry)

# Scan for active fleet members
active = hs.scan()

# Handshake with each
for vessel in active:
    result = hs.handshake(vessel)
    print(f"{vessel.name}: {result.new_capabilities}")

# Generate fleet manifest
print(registry.generate_fleet_md())
```

## Protocol Spec

- **Beacon format:** JSON in CHARTER.md `[FLEET-BEACON]` section
- **Handshake:** Read CHARTER → compare capabilities → post greeting issue
- **Discovery:** Poll fleet registry repo + scan GitHub org for new vessels
- **Heartbeat:** Update `last_seen` timestamp on each poll cycle

13 tests passing.
