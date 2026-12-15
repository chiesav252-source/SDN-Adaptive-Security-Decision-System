from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass
class SDNNode:
    id: str
    label: str
    role: str  # "core" | "aggregation" | "edge" | "server" | "host" | "external"
    tier: int
    x: float
    y: float
    tcam_capacity: int = 1000
    tcam_used: int = 40
    cpu_load: float = 0.12
    status: str = "healthy"  # "healthy" | "elevated" | "congested" | "compromised" | "isolated"
    is_primary_core: bool = False
    is_ingress_edge: bool = False
    is_attacker_source: bool = False
    is_lateral_target: bool = False
    is_critical_service: bool = False


@dataclass
class SDNLink:
    id: str
    source: str
    target: str
    capacity_mbps: float
    base_latency_ms: float
    link_role: str = "internal"  # "primary_core" | "backup" | "ingress" | "service" | "internal"
    is_backup: bool = False
    utilization: float = 0.1
    status: str = "active"  # "active" | "congested" | "throttled" | "rerouted"


TOPOLOGY_PRESETS: List[Dict[str, str]] = [
    {
        "id": "ENTERPRISE_3TIER",
        "name": "General 3-Tier Enterprise",
        "description": "Redundant Core/Aggregation/Edge OpenFlow fabric with WAN ingress, user segments, and server cluster.",
    },
    {
        "id": "DATA_CENTER_SPINE_LEAF",
        "name": "Data Center Spine-Leaf",
        "description": "High-bandwidth Spine-Leaf Clos fabric for east-west microservices, API gateways, and storage.",
    },
    {
        "id": "ISP_BACKBONE_WAN",
        "name": "ISP / Multi-Region WAN",
        "description": "Regional PoP backbone with IX peering, scrubbing clean-path PoP, CDN origin, and subscriber edge.",
    },
    {
        "id": "IOT_INDUSTRIAL_EDGE",
        "name": "Industrial / IoT Edge",
        "description": "OT/IT segmented SDN testbed connecting field sensor meshes, PLC actuators, fog gateways, and SCADA.",
    },
    {
        "id": "CAMPUS_NETWORK",
        "name": "University / Campus Topology",
        "description": "Multi-building campus SDN fabric with Dorm Wi-Fi, Academic Labs, Guest/BYOD ingress, LMS, and Research HPC.",
    },
]


class SDNTopology:
    """Models general multi-domain OpenFlow SDN testbed topologies with redundant clean paths."""

    def __init__(self, topology_id: str = "ENTERPRISE_3TIER") -> None:
        self.topology_id: str = topology_id
        self.name: str = ""
        self.description: str = ""
        self.tier_labels: List[str] = ["CORE LAYER", "AGGREGATION", "EDGE SWITCHES", "HOSTS & GATEWAYS"]
        self.nodes: Dict[str, SDNNode] = {}
        self.links: List[SDNLink] = []
        self.set_topology(topology_id)

    def set_topology(self, topology_id: str) -> None:
        builders = {
            "ENTERPRISE_3TIER": self._build_enterprise_3tier,
            "DATA_CENTER_SPINE_LEAF": self._build_datacenter_spine_leaf,
            "ISP_BACKBONE_WAN": self._build_isp_backbone_wan,
            "IOT_INDUSTRIAL_EDGE": self._build_iot_industrial_edge,
            "CAMPUS_NETWORK": self._build_campus_network,
        }
        if topology_id not in builders:
            topology_id = "ENTERPRISE_3TIER"
        self.topology_id = topology_id
        preset = next(p for p in TOPOLOGY_PRESETS if p["id"] == topology_id)
        self.name = preset["name"]
        self.description = preset["description"]
        builders[topology_id]()

    def _build_enterprise_3tier(self) -> None:
        self.tier_labels = ["CORE LAYER", "AGGREGATION", "EDGE SWITCHES", "ENDPOINTS & WAN"]
        nodes = [
            SDNNode("core-1", "OF-Core-1", "core", 0, 320, 70, tcam_capacity=2000, is_primary_core=True),
            SDNNode("core-2", "OF-Core-2 (Clean)", "core", 0, 580, 70, tcam_capacity=2000),
            SDNNode("agg-1", "OF-Agg-1", "aggregation", 1, 200, 185, tcam_capacity=1200, is_primary_core=True),
            SDNNode("agg-2", "OF-Agg-2", "aggregation", 1, 450, 185, tcam_capacity=1200),
            SDNNode("agg-3", "OF-Agg-3", "aggregation", 1, 700, 185, tcam_capacity=1200),
            SDNNode("edge-1", "OF-Edge-Ingress", "edge", 2, 160, 305, tcam_capacity=1000, is_ingress_edge=True),
            SDNNode("edge-2", "OF-Edge-Users", "edge", 2, 450, 305, tcam_capacity=1000),
            SDNNode("edge-3", "OF-Edge-Services", "edge", 2, 740, 305, tcam_capacity=1000),
            SDNNode("ext-gw", "External WAN", "external", 3, 100, 420, tcam_capacity=500),
            SDNNode("bot-gw", "Untrusted Peer", "external", 3, 240, 420, tcam_capacity=500, is_attacker_source=True),
            SDNNode("host-1", "Branch Workstations", "host", 3, 390, 420, tcam_capacity=500),
            SDNNode("host-2", "Remote / BYOD Pool", "host", 3, 520, 420, tcam_capacity=500, is_lateral_target=True),
            SDNNode("web-srv", "Web / API Cluster", "server", 3, 670, 420, tcam_capacity=800, is_critical_service=True),
            SDNNode("db-srv", "Core DB / Auth", "server", 3, 800, 420, tcam_capacity=800, is_critical_service=True),
        ]
        self.nodes = {n.id: n for n in nodes}
        self.links = [
            SDNLink("l-c1-a1", "core-1", "agg-1", 100.0, 2.0, "primary_core"),
            SDNLink("l-c1-a2", "core-1", "agg-2", 100.0, 2.0, "primary_core"),
            SDNLink("l-c1-a3", "core-1", "agg-3", 100.0, 2.5, "primary_core"),
            SDNLink("l-c2-a1", "core-2", "agg-1", 100.0, 2.8, "backup", is_backup=True),
            SDNLink("l-c2-a2", "core-2", "agg-2", 100.0, 2.5, "backup", is_backup=True),
            SDNLink("l-c2-a3", "core-2", "agg-3", 100.0, 2.2, "backup", is_backup=True),
            SDNLink("l-a1-e1", "agg-1", "edge-1", 80.0, 1.8, "ingress"),
            SDNLink("l-a1-e2", "agg-1", "edge-2", 80.0, 2.0, "primary_core"),
            SDNLink("l-a2-e1", "agg-2", "edge-1", 80.0, 2.2, "backup", is_backup=True),
            SDNLink("l-a2-e2", "agg-2", "edge-2", 80.0, 1.8, "internal"),
            SDNLink("l-a2-e3", "agg-2", "edge-3", 80.0, 2.0, "service"),
            SDNLink("l-a3-e2", "agg-3", "edge-2", 80.0, 2.2, "backup", is_backup=True),
            SDNLink("l-a3-e3", "agg-3", "edge-3", 100.0, 1.5, "service"),
            SDNLink("l-e1-ext", "edge-1", "ext-gw", 100.0, 3.0, "ingress"),
            SDNLink("l-e1-bot", "edge-1", "bot-gw", 80.0, 3.5, "ingress"),
            SDNLink("l-e2-h1", "edge-2", "host-1", 60.0, 1.2, "internal"),
            SDNLink("l-e2-h2", "edge-2", "host-2", 60.0, 1.2, "internal"),
            SDNLink("l-e3-web", "edge-3", "web-srv", 100.0, 1.0, "service"),
            SDNLink("l-e3-db", "edge-3", "db-srv", 100.0, 1.0, "service"),
        ]

    def _build_datacenter_spine_leaf(self) -> None:
        self.tier_labels = ["SPINE FABRIC", "LEAF SWITCHES", "TOR / RACK EDGE", "WORKLOADS & INGRESS"]
        nodes = [
            SDNNode("spine-1", "OF-Spine-1", "core", 0, 310, 70, tcam_capacity=2500, is_primary_core=True),
            SDNNode("spine-2", "OF-Spine-2 (Clean)", "core", 0, 590, 70, tcam_capacity=2500),
            SDNNode("leaf-1", "OF-Leaf-Ingress", "aggregation", 1, 160, 185, tcam_capacity=1500, is_primary_core=True),
            SDNNode("leaf-2", "OF-Leaf-App", "aggregation", 1, 385, 185, tcam_capacity=1500),
            SDNNode("leaf-3", "OF-Leaf-Compute", "aggregation", 1, 565, 185, tcam_capacity=1500),
            SDNNode("leaf-4", "OF-Leaf-Data", "aggregation", 1, 755, 185, tcam_capacity=1500),
            SDNNode("tor-1", "ToR-Border-GW", "edge", 2, 160, 305, tcam_capacity=1000, is_ingress_edge=True),
            SDNNode("tor-2", "ToR-K8s-Mesh", "edge", 2, 475, 305, tcam_capacity=1200),
            SDNNode("tor-3", "ToR-Storage", "edge", 2, 755, 305, tcam_capacity=1000),
            SDNNode("wan-ix", "BGP Transit IX", "external", 3, 95, 420, tcam_capacity=500),
            SDNNode("ext-atk", "Rogue Ingress", "external", 3, 225, 420, tcam_capacity=500, is_attacker_source=True),
            SDNNode("rack-a", "API / Microservices", "host", 3, 380, 420, tcam_capacity=600, is_critical_service=True),
            SDNNode("rack-b", "Worker Pool B", "host", 3, 540, 420, tcam_capacity=600, is_lateral_target=True),
            SDNNode("cache-srv", "Redis / Cache", "server", 3, 685, 420, tcam_capacity=800, is_critical_service=True),
            SDNNode("obj-db", "Primary DB Cluster", "server", 3, 815, 420, tcam_capacity=800, is_critical_service=True),
        ]
        self.nodes = {n.id: n for n in nodes}
        self.links = [
            SDNLink("dc-s1-l1", "spine-1", "leaf-1", 120.0, 1.2, "primary_core"),
            SDNLink("dc-s1-l2", "spine-1", "leaf-2", 120.0, 1.2, "primary_core"),
            SDNLink("dc-s1-l3", "spine-1", "leaf-3", 120.0, 1.2, "primary_core"),
            SDNLink("dc-s1-l4", "spine-1", "leaf-4", 120.0, 1.2, "primary_core"),
            SDNLink("dc-s2-l1", "spine-2", "leaf-1", 120.0, 1.5, "backup", is_backup=True),
            SDNLink("dc-s2-l2", "spine-2", "leaf-2", 120.0, 1.5, "backup", is_backup=True),
            SDNLink("dc-s2-l3", "spine-2", "leaf-3", 120.0, 1.5, "backup", is_backup=True),
            SDNLink("dc-s2-l4", "spine-2", "leaf-4", 120.0, 1.5, "backup", is_backup=True),
            SDNLink("dc-l1-t1", "leaf-1", "tor-1", 100.0, 1.0, "ingress"),
            SDNLink("dc-l2-t1", "leaf-2", "tor-1", 100.0, 1.2, "backup", is_backup=True),
            SDNLink("dc-l2-t2", "leaf-2", "tor-2", 100.0, 0.9, "internal"),
            SDNLink("dc-l3-t2", "leaf-3", "tor-2", 100.0, 0.9, "internal"),
            SDNLink("dc-l4-t3", "leaf-4", "tor-3", 120.0, 0.8, "service"),
            SDNLink("dc-t1-wan", "tor-1", "wan-ix", 100.0, 2.0, "ingress"),
            SDNLink("dc-t1-atk", "tor-1", "ext-atk", 90.0, 2.2, "ingress"),
            SDNLink("dc-t2-ra", "tor-2", "rack-a", 100.0, 0.7, "service"),
            SDNLink("dc-t2-rb", "tor-2", "rack-b", 100.0, 0.7, "internal"),
            SDNLink("dc-t3-ca", "tor-3", "cache-srv", 100.0, 0.6, "service"),
            SDNLink("dc-t3-db", "tor-3", "obj-db", 120.0, 0.6, "service"),
        ]

    def _build_isp_backbone_wan(self) -> None:
        self.tier_labels = ["CORE BACKBONE", "REGIONAL POPS", "PEERING / ACCESS", "SUBSCRIBERS & IX"]
        nodes = [
            SDNNode("bb-main", "ISP-Core-North", "core", 0, 320, 70, tcam_capacity=2400, is_primary_core=True),
            SDNNode("bb-scrub", "ISP-Clean-PoP", "core", 0, 590, 70, tcam_capacity=2400),
            SDNNode("pop-w", "PoP-West-IX", "aggregation", 1, 185, 185, tcam_capacity=1400, is_primary_core=True),
            SDNNode("pop-c", "PoP-Central", "aggregation", 1, 450, 185, tcam_capacity=1400),
            SDNNode("pop-e", "PoP-East-Cloud", "aggregation", 1, 715, 185, tcam_capacity=1400),
            SDNNode("pe-1", "Peering-Border-1", "edge", 2, 165, 305, tcam_capacity=1100, is_ingress_edge=True),
            SDNNode("pe-2", "Metro-Access-GW", "edge", 2, 450, 305, tcam_capacity=1100),
            SDNNode("pe-3", "Cloud-Transit-PE", "edge", 2, 735, 305, tcam_capacity=1100),
            SDNNode("ix-tier1", "Tier-1 Upstream", "external", 3, 95, 420, tcam_capacity=600),
            SDNNode("bot-as", "Spoofed Transit AS", "external", 3, 235, 420, tcam_capacity=600, is_attacker_source=True),
            SDNNode("fiber-bb", "Fiber Subscribers", "host", 3, 385, 420, tcam_capacity=600),
            SDNNode("ran-5g", "5G Mobile Core", "host", 3, 520, 420, tcam_capacity=600, is_lateral_target=True),
            SDNNode("cdn-edge", "CDN / Streaming", "server", 3, 675, 420, tcam_capacity=900, is_critical_service=True),
            SDNNode("dns-auth", "Anycast DNS / Auth", "server", 3, 810, 420, tcam_capacity=900, is_critical_service=True),
        ]
        self.nodes = {n.id: n for n in nodes}
        self.links = [
            SDNLink("wan-m-w", "bb-main", "pop-w", 120.0, 4.0, "primary_core"),
            SDNLink("wan-m-c", "bb-main", "pop-c", 120.0, 3.5, "primary_core"),
            SDNLink("wan-m-e", "bb-main", "pop-e", 120.0, 4.2, "primary_core"),
            SDNLink("wan-s-w", "bb-scrub", "pop-w", 120.0, 4.8, "backup", is_backup=True),
            SDNLink("wan-s-c", "bb-scrub", "pop-c", 120.0, 4.2, "backup", is_backup=True),
            SDNLink("wan-s-e", "bb-scrub", "pop-e", 120.0, 4.0, "backup", is_backup=True),
            SDNLink("wan-pw-1", "pop-w", "pe-1", 100.0, 2.8, "ingress"),
            SDNLink("wan-pw-2", "pop-w", "pe-2", 90.0, 3.0, "primary_core"),
            SDNLink("wan-pc-1", "pop-c", "pe-1", 90.0, 3.2, "backup", is_backup=True),
            SDNLink("wan-pc-2", "pop-c", "pe-2", 90.0, 2.5, "internal"),
            SDNLink("wan-pc-3", "pop-c", "pe-3", 100.0, 2.5, "service"),
            SDNLink("wan-pe-3", "pop-e", "pe-3", 110.0, 2.0, "service"),
            SDNLink("wan-p1-ix", "pe-1", "ix-tier1", 100.0, 3.5, "ingress"),
            SDNLink("wan-p1-bot", "pe-1", "bot-as", 90.0, 4.0, "ingress"),
            SDNLink("wan-p2-fib", "pe-2", "fiber-bb", 80.0, 2.2, "internal"),
            SDNLink("wan-p2-5g", "pe-2", "ran-5g", 80.0, 2.0, "internal"),
            SDNLink("wan-p3-cdn", "pe-3", "cdn-edge", 110.0, 1.5, "service"),
            SDNLink("wan-p3-dns", "pe-3", "dns-auth", 110.0, 1.5, "service"),
        ]

    def _build_iot_industrial_edge(self) -> None:
        self.tier_labels = ["SUPERVISORY CORE", "FOG AGGREGATION", "OT / IT EDGE", "SENSORS, PLC & SCADA"]
        nodes = [
            SDNNode("ot-core-1", "SDN-OT-Core-1", "core", 0, 320, 70, tcam_capacity=1800, is_primary_core=True),
            SDNNode("ot-core-2", "SDN-Failover-2", "core", 0, 580, 70, tcam_capacity=1800),
            SDNNode("fog-1", "Fog-Gateway-DMZ", "aggregation", 1, 210, 185, tcam_capacity=1000, is_primary_core=True),
            SDNNode("fog-2", "Fog-Field-Agg", "aggregation", 1, 460, 185, tcam_capacity=1000),
            SDNNode("fog-3", "Fog-SCADA-Zone", "aggregation", 1, 700, 185, tcam_capacity=1000),
            SDNNode("sw-dmz", "OF-DMZ-Ingress", "edge", 2, 165, 305, tcam_capacity=900, is_ingress_edge=True),
            SDNNode("sw-plc", "OF-Field-Bus", "edge", 2, 460, 305, tcam_capacity=900),
            SDNNode("sw-scada", "OF-Control-Zone", "edge", 2, 740, 305, tcam_capacity=900),
            SDNNode("it-uplink", "Corp IT Uplink", "external", 3, 100, 420, tcam_capacity=400),
            SDNNode("rogue-iot", "Compromised Node", "external", 3, 235, 420, tcam_capacity=400, is_attacker_source=True),
            SDNNode("sensors", "Telemetry Sensors", "host", 3, 390, 420, tcam_capacity=500),
            SDNNode("plc-grid", "PLC / Actuators", "host", 3, 525, 420, tcam_capacity=500, is_lateral_target=True),
            SDNNode("scada-hmi", "SCADA Controller", "server", 3, 675, 420, tcam_capacity=700, is_critical_service=True),
            SDNNode("historian", "Time-Series DB", "server", 3, 805, 420, tcam_capacity=700, is_critical_service=True),
        ]
        self.nodes = {n.id: n for n in nodes}
        self.links = [
            SDNLink("iot-c1-f1", "ot-core-1", "fog-1", 90.0, 1.8, "primary_core"),
            SDNLink("iot-c1-f2", "ot-core-1", "fog-2", 90.0, 1.8, "primary_core"),
            SDNLink("iot-c1-f3", "ot-core-1", "fog-3", 90.0, 2.0, "primary_core"),
            SDNLink("iot-c2-f1", "ot-core-2", "fog-1", 90.0, 2.2, "backup", is_backup=True),
            SDNLink("iot-c2-f2", "ot-core-2", "fog-2", 90.0, 2.0, "backup", is_backup=True),
            SDNLink("iot-c2-f3", "ot-core-2", "fog-3", 90.0, 1.8, "backup", is_backup=True),
            SDNLink("iot-f1-dmz", "fog-1", "sw-dmz", 80.0, 1.6, "ingress"),
            SDNLink("iot-f1-plc", "fog-1", "sw-plc", 80.0, 1.8, "primary_core"),
            SDNLink("iot-f2-dmz", "fog-2", "sw-dmz", 80.0, 2.0, "backup", is_backup=True),
            SDNLink("iot-f2-plc", "fog-2", "sw-plc", 80.0, 1.4, "internal"),
            SDNLink("iot-f2-sc", "fog-2", "sw-scada", 80.0, 1.6, "service"),
            SDNLink("iot-f3-sc", "fog-3", "sw-scada", 90.0, 1.2, "service"),
            SDNLink("iot-dmz-it", "sw-dmz", "it-uplink", 80.0, 2.5, "ingress"),
            SDNLink("iot-dmz-rogue", "sw-dmz", "rogue-iot", 70.0, 2.8, "ingress"),
            SDNLink("iot-plc-sen", "sw-plc", "sensors", 60.0, 1.2, "internal"),
            SDNLink("iot-plc-act", "sw-plc", "plc-grid", 60.0, 1.2, "internal"),
            SDNLink("iot-sc-hmi", "sw-scada", "scada-hmi", 90.0, 1.0, "service"),
            SDNLink("iot-sc-hist", "sw-scada", "historian", 90.0, 1.0, "service"),
        ]

    def _build_campus_network(self) -> None:
        self.tier_labels = ["CAMPUS CORE", "DISTRIBUTION", "ACCESS SWITCHES", "CAMPUS ZONES"]
        nodes = [
            SDNNode("cam-c1", "Campus-Core-1", "core", 0, 320, 70, tcam_capacity=2000, is_primary_core=True),
            SDNNode("cam-c2", "Campus-Core-2 (Clean)", "core", 0, 580, 70, tcam_capacity=2000),
            SDNNode("dist-acad", "Dist-Academic", "aggregation", 1, 200, 185, tcam_capacity=1200, is_primary_core=True),
            SDNNode("dist-dorm", "Dist-Dorms-WiFi", "aggregation", 1, 450, 185, tcam_capacity=1200),
            SDNNode("dist-res", "Dist-Research-DC", "aggregation", 1, 700, 185, tcam_capacity=1200),
            SDNNode("acc-gw", "Access-Border-WAN", "edge", 2, 165, 305, tcam_capacity=1000, is_ingress_edge=True),
            SDNNode("acc-stu", "Access-Student-WLAN", "edge", 2, 450, 305, tcam_capacity=1000),
            SDNNode("acc-srv", "Access-Campus-DC", "edge", 2, 735, 305, tcam_capacity=1000),
            SDNNode("isp-uplink", "NREN / ISP Uplink", "external", 3, 105, 420, tcam_capacity=500),
            SDNNode("guest-wifi", "Guest Wi-Fi / Rogue", "external", 3, 240, 420, tcam_capacity=500, is_attacker_source=True),
            SDNNode("dorms", "Student Dorms", "host", 3, 390, 420, tcam_capacity=600),
            SDNNode("fac-labs", "Engineering Labs", "host", 3, 525, 420, tcam_capacity=600, is_lateral_target=True),
            SDNNode("lms-srv", "LMS / Student Portal", "server", 3, 675, 420, tcam_capacity=800, is_critical_service=True),
            SDNNode("hpc-db", "Research HPC / DB", "server", 3, 805, 420, tcam_capacity=800, is_critical_service=True),
        ]
        self.nodes = {n.id: n for n in nodes}
        self.links = [
            SDNLink("cam-c1-da", "cam-c1", "dist-acad", 100.0, 1.8, "primary_core"),
            SDNLink("cam-c1-dd", "cam-c1", "dist-dorm", 100.0, 2.0, "primary_core"),
            SDNLink("cam-c1-dr", "cam-c1", "dist-res", 100.0, 1.8, "primary_core"),
            SDNLink("cam-c2-da", "cam-c2", "dist-acad", 100.0, 2.2, "backup", is_backup=True),
            SDNLink("cam-c2-dd", "cam-c2", "dist-dorm", 100.0, 2.4, "backup", is_backup=True),
            SDNLink("cam-c2-dr", "cam-c2", "dist-res", 100.0, 2.0, "backup", is_backup=True),
            SDNLink("cam-da-gw", "dist-acad", "acc-gw", 90.0, 1.6, "ingress"),
            SDNLink("cam-da-st", "dist-acad", "acc-stu", 80.0, 1.8, "primary_core"),
            SDNLink("cam-dd-gw", "dist-dorm", "acc-gw", 80.0, 2.0, "backup", is_backup=True),
            SDNLink("cam-dd-st", "dist-dorm", "acc-stu", 80.0, 1.5, "internal"),
            SDNLink("cam-dd-sv", "dist-dorm", "acc-srv", 80.0, 1.8, "service"),
            SDNLink("cam-dr-st", "dist-res", "acc-stu", 80.0, 2.0, "backup", is_backup=True),
            SDNLink("cam-dr-sv", "dist-res", "acc-srv", 100.0, 1.2, "service"),
            SDNLink("cam-gw-isp", "acc-gw", "isp-uplink", 100.0, 2.5, "ingress"),
            SDNLink("cam-gw-gst", "acc-gw", "guest-wifi", 80.0, 3.0, "ingress"),
            SDNLink("cam-st-drm", "acc-stu", "dorms", 70.0, 1.2, "internal"),
            SDNLink("cam-st-lab", "acc-stu", "fac-labs", 70.0, 1.2, "internal"),
            SDNLink("cam-sv-lms", "acc-srv", "lms-srv", 100.0, 1.0, "service"),
            SDNLink("cam-sv-hpc", "acc-srv", "hpc-db", 100.0, 1.0, "service"),
        ]

    def set_custom_topology(
        self,
        name: str,
        description: str = "",
        tier_labels: List[str] | None = None,
        dist_labels: List[str] | None = None,
        edge_labels: List[str] | None = None,
        zone_labels: List[str] | None = None,
        link_capacity_mbps: float = 100.0,
    ) -> None:
        """Build a live custom 3-tier topology tailored to any university or organization."""
        self.topology_id = "CUSTOM_TOPOLOGY"
        self.name = (name or "Custom University Campus").strip()[:60]
        self.description = (
            description.strip()
            if description
            else f"Live customized SDN campus fabric for {self.name}."
        )
        t_labels = tier_labels if tier_labels and len(tier_labels) == 4 else [
            "CAMPUS CORE",
            "DISTRIBUTION",
            "ACCESS SWITCHES",
            "BUILDINGS & SERVICES",
        ]
        self.tier_labels = [str(t).upper()[:24] for t in t_labels]

        d_lbls = dist_labels if dist_labels and len(dist_labels) == 3 else [
            "Dist-Academic",
            "Dist-Admin",
            "Dist-DataCenter",
        ]
        e_lbls = edge_labels if edge_labels and len(edge_labels) == 3 else [
            "Edge-WAN-GW",
            "Edge-Student-LAN",
            "Edge-Core-Apps",
        ]
        z_lbls = zone_labels if zone_labels and len(zone_labels) == 6 else [
            "ISP / NREN Uplink",
            "Guest Wi-Fi / BYOD",
            "Student Buildings",
            "IT / CS Labs",
            "University LMS",
            "Registrar & DB",
        ]

        cap = float(max(20.0, min(1000.0, link_capacity_mbps)))
        nodes = [
            SDNNode("cust-c1", "Core-Primary-1", "core", 0, 320, 70, tcam_capacity=2000, is_primary_core=True),
            SDNNode("cust-c2", "Core-Clean-2", "core", 0, 580, 70, tcam_capacity=2000),
            SDNNode("cust-d1", d_lbls[0][:22], "aggregation", 1, 200, 185, tcam_capacity=1200, is_primary_core=True),
            SDNNode("cust-d2", d_lbls[1][:22], "aggregation", 1, 450, 185, tcam_capacity=1200),
            SDNNode("cust-d3", d_lbls[2][:22], "aggregation", 1, 700, 185, tcam_capacity=1200),
            SDNNode("cust-e1", e_lbls[0][:22], "edge", 2, 165, 305, tcam_capacity=1000, is_ingress_edge=True),
            SDNNode("cust-e2", e_lbls[1][:22], "edge", 2, 450, 305, tcam_capacity=1000),
            SDNNode("cust-e3", e_lbls[2][:22], "edge", 2, 735, 305, tcam_capacity=1000),
            SDNNode("cust-z1", z_lbls[0][:22], "external", 3, 105, 420, tcam_capacity=500),
            SDNNode("cust-z2", z_lbls[1][:22], "external", 3, 240, 420, tcam_capacity=500, is_attacker_source=True),
            SDNNode("cust-z3", z_lbls[2][:22], "host", 3, 390, 420, tcam_capacity=600),
            SDNNode("cust-z4", z_lbls[3][:22], "host", 3, 525, 420, tcam_capacity=600, is_lateral_target=True),
            SDNNode("cust-z5", z_lbls[4][:22], "server", 3, 675, 420, tcam_capacity=800, is_critical_service=True),
            SDNNode("cust-z6", z_lbls[5][:22], "server", 3, 805, 420, tcam_capacity=800, is_critical_service=True),
        ]
        self.nodes = {n.id: n for n in nodes}
        self.links = [
            SDNLink("cu-c1-d1", "cust-c1", "cust-d1", cap, 1.8, "primary_core"),
            SDNLink("cu-c1-d2", "cust-c1", "cust-d2", cap, 2.0, "primary_core"),
            SDNLink("cu-c1-d3", "cust-c1", "cust-d3", cap, 1.8, "primary_core"),
            SDNLink("cu-c2-d1", "cust-c2", "cust-d1", cap, 2.2, "backup", is_backup=True),
            SDNLink("cu-c2-d2", "cust-c2", "cust-d2", cap, 2.4, "backup", is_backup=True),
            SDNLink("cu-c2-d3", "cust-c2", "cust-d3", cap, 2.0, "backup", is_backup=True),
            SDNLink("cu-d1-e1", "cust-d1", "cust-e1", cap * 0.9, 1.6, "ingress"),
            SDNLink("cu-d1-e2", "cust-d1", "cust-e2", cap * 0.8, 1.8, "primary_core"),
            SDNLink("cu-d2-e1", "cust-d2", "cust-e1", cap * 0.8, 2.0, "backup", is_backup=True),
            SDNLink("cu-d2-e2", "cust-d2", "cust-e2", cap * 0.8, 1.5, "internal"),
            SDNLink("cu-d2-e3", "cust-d2", "cust-e3", cap * 0.8, 1.8, "service"),
            SDNLink("cu-d3-e2", "cust-d3", "cust-e2", cap * 0.8, 2.0, "backup", is_backup=True),
            SDNLink("cu-d3-e3", "cust-d3", "cust-e3", cap, 1.2, "service"),
            SDNLink("cu-e1-z1", "cust-e1", "cust-z1", cap, 2.5, "ingress"),
            SDNLink("cu-e1-z2", "cust-e1", "cust-z2", cap * 0.8, 3.0, "ingress"),
            SDNLink("cu-e2-z3", "cust-e2", "cust-z3", cap * 0.7, 1.2, "internal"),
            SDNLink("cu-e2-z4", "cust-e2", "cust-z4", cap * 0.7, 1.2, "internal"),
            SDNLink("cu-e3-z5", "cust-e3", "cust-z5", cap, 1.0, "service"),
            SDNLink("cu-e3-z6", "cust-e3", "cust-z6", cap, 1.0, "service"),
        ]

    def reset(self) -> None:
        for node in self.nodes.values():
            node.tcam_used = 45
            node.cpu_load = 0.12
            node.status = "healthy"
        for link in self.links:
            link.utilization = 0.10
            link.status = "active"

    def update_telemetry(
        self,
        benign_mbps: float,
        attack_mbps: float,
        attack_type: str,
        active_flows: int,
        action: int,
    ) -> Dict[str, float]:
        """Update per-node and per-link utilization uniformly across any SDN topology preset."""
        total_mbps = benign_mbps + attack_mbps
        rerouted = action == 3
        throttled = action in (1, 2)
        isolated = action in (4, 5)

        primary_load_ratio = min(1.35, total_mbps / 100.0)
        if rerouted:
            core1_util = min(1.1, (attack_mbps * 0.95 + benign_mbps * 0.25) / 100.0)
            core2_util = min(0.95, (benign_mbps * 0.85) / 100.0)
        else:
            core1_util = min(1.3, primary_load_ratio * 0.92)
            core2_util = min(0.8, primary_load_ratio * 0.22)

        peak_util = 0.0
        for link in self.links:
            if link.is_backup or link.link_role == "backup":
                u = core2_util * (0.95 if "c2" in link.id or "s2" in link.id or "s-" in link.id else 0.78)
                link.status = "rerouted" if rerouted else "active"
            elif link.link_role == "ingress":
                ingress_load = attack_mbps * (0.25 if isolated else (0.55 if throttled else 1.0)) + benign_mbps * 0.35
                u = min(1.3, ingress_load / link.capacity_mbps)
                if (isolated or throttled) and attack_type != "NORMAL":
                    link.status = "throttled"
                elif u > 0.82:
                    link.status = "congested"
                else:
                    link.status = "active"
            elif link.link_role == "service":
                effective_attack = attack_mbps * (0.12 if isolated else (0.45 if throttled else 0.95))
                u = min(1.25, (benign_mbps * 0.8 + effective_attack) / link.capacity_mbps)
                link.status = "congested" if u > 0.85 else ("rerouted" if rerouted else "active")
            else:
                u = min(1.25, core1_util * 0.88)
                link.status = "congested" if u > 0.85 else "active"

            link.utilization = round(float(max(0.03, u)), 3)
            peak_util = max(peak_util, link.utilization)

        tcam_factor = min(1.0, active_flows / 4000.0)
        switch_nodes = [n for n in self.nodes.values() if n.role in ("core", "aggregation", "edge")]
        for node in self.nodes.values():
            if node.role in ("core", "aggregation", "edge"):
                scale = 1.15 if (node.is_ingress_edge or node.is_primary_core) else 0.78
                node.tcam_used = int(min(node.tcam_capacity, 40 + tcam_factor * node.tcam_capacity * scale))
                node.cpu_load = round(min(0.99, 0.10 + 0.55 * tcam_factor + 0.35 * min(1.0, core1_util)), 3)
                if isolated and node.is_ingress_edge and attack_type != "NORMAL":
                    node.status = "isolated"
                elif node.cpu_load > 0.82 or node.tcam_used / node.tcam_capacity > 0.85:
                    node.status = "congested"
                elif attack_type != "NORMAL" and (node.is_ingress_edge or node.is_primary_core):
                    node.status = "elevated"
                else:
                    node.status = "healthy"
            elif node.is_attacker_source:
                if attack_type != "NORMAL":
                    node.status = "isolated" if isolated else "compromised"
                else:
                    node.status = "healthy"
            elif node.is_lateral_target and attack_type == "BOTNET_LATERAL":
                node.status = "isolated" if isolated else "compromised"
            elif node.is_critical_service:
                node.cpu_load = round(
                    min(0.99, 0.15 + 0.65 * min(1.0, (benign_mbps + attack_mbps * (0.15 if isolated else 0.8)) / 120.0)),
                    3,
                )
                node.status = "congested" if node.cpu_load > 0.85 else "healthy"
            else:
                node.status = "healthy"

        avg_tcam = sum(n.tcam_used / n.tcam_capacity for n in switch_nodes) / max(1, len(switch_nodes))
        return {
            "peak_link_utilization": min(1.0, peak_util),
            "avg_tcam_ratio": avg_tcam,
        }

    def to_dict(self) -> Dict:
        return {
            "id": self.topology_id,
            "name": self.name,
            "description": self.description,
            "tier_labels": self.tier_labels,
            "nodes": [
                {
                    "id": n.id,
                    "label": n.label,
                    "role": n.role,
                    "tier": n.tier,
                    "x": n.x,
                    "y": n.y,
                    "tcam_capacity": n.tcam_capacity,
                    "tcam_used": n.tcam_used,
                    "cpu_load": n.cpu_load,
                    "status": n.status,
                }
                for n in self.nodes.values()
            ],
            "links": [
                {
                    "id": l.id,
                    "source": l.source,
                    "target": l.target,
                    "capacity_mbps": l.capacity_mbps,
                    "base_latency_ms": l.base_latency_ms,
                    "is_backup": l.is_backup,
                    "utilization": l.utilization,
                    "status": l.status,
                }
                for l in self.links
            ],
        }
