from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DOCS_DIR = ROOT_DIR / "docs"
FIG_DIR = DOCS_DIR / "figures"
ARCH_PNG = FIG_DIR / "system_architecture.png"
OUT_DOCX = DOCS_DIR / "Capstone_Chapters_1_to_3.docx"


def generate_architecture_diagram() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(10.5, 5.2))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 56)
    ax.axis("off")

    def draw_box(x: float, y: float, w: float, h: float, title: str, body: str, fc: str, ec: str) -> None:
        box = FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.6,rounding_size=1.4",
            facecolor=fc,
            edgecolor=ec,
            linewidth=1.8,
        )
        ax.add_patch(box)
        ax.text(x + w / 2, y + h - 3.2, title, ha="center", va="top", fontsize=9.5, fontweight="bold", color="#0f172a")
        ax.text(x + w / 2, y + h / 2 - 1.5, body, ha="center", va="center", fontsize=8.0, color="#1e293b", linespacing=1.35)

    def draw_arrow(x1: float, y1: float, x2: float, y2: float, label: str = "", lx_off: float = 0, ly_off: float = 1.4) -> None:
        ax.annotate(
            "",
            xy=(x2, y2),
            xytext=(x1, y1),
            arrowprops=dict(arrowstyle="-|>,head_width=0.45,head_length=0.7", lw=1.6, color="#334155"),
        )
        if label:
            ax.text((x1 + x2) / 2 + lx_off, (y1 + y2) / 2 + ly_off, label, ha="center", va="center", fontsize=7.5, color="#334155", fontweight="bold")

    ax.text(50, 53.5, "Adaptive SDN Security Decision Support System Architecture", ha="center", va="center", fontsize=12, fontweight="bold", color="#0f172a")

    draw_box(3, 30, 25, 17, "1. SDN Data Plane Simulator", "5 Testbeds (Enterprise, DC,\nISP WAN, IoT, Campus)\nTraffic & 6 Attack Profiles\nOpenFlow TCAM & Link Stats", "#e0f2fe", "#0284c7")
    draw_box(37, 30, 26, 17, "2. Real-Time Analytics Engine", "5-Tick Sliding Window\nShannon Entropy (SrcIP, Port)\nTCP SYN/ACK Asymmetry\nGated EWMA Anomaly Score", "#ede9fe", "#7c3aed")
    draw_box(72, 30, 25, 17, "3. RL Decision Engine", "12-D Normalized State Vector\nDouble DQN / PPO-Clip\n6 Graduated OpenFlow Actions\nInput-Gradient Saliency", "#dcfce7", "#16a34a")

    draw_box(55, 5, 42, 16, "4. Explainable DSS & HITL Interface (Next.js + FastAPI)", "Action Probabilities / Q-Values & Top-4 Driving Features\nAuto-RL or Human-in-the-Loop (Approve / Override)\n1 Hz WebSocket Telemetry Stream & Audit Ledger", "#fef3c7", "#d97706")
    draw_box(3, 5, 38, 16, "5. OpenFlow Policy Enforcer", "Allow & Monitor | Rate-Limit (60% / 25%)\nClean-Path Reroute | Quarantine | Subnet Drop\nUpdates Topology Loads & Multi-Objective Reward", "#ffe4e6", "#e11d48")

    draw_arrow(28.8, 38.5, 36.2, 38.5, "1 Hz Stats", ly_off=2.4)
    draw_arrow(63.8, 38.5, 71.2, 38.5, "State s_t", ly_off=2.4)
    draw_arrow(84.5, 29.2, 84.5, 21.8, "Recommendation\n+ Saliency", lx_off=8.0, ly_off=0)
    draw_arrow(54.2, 13, 41.8, 13, "Approved Policy", ly_off=2.4)
    draw_arrow(15.5, 21.8, 15.5, 29.2, "FlowMod & Reward r_t", lx_off=10.5, ly_off=0)

    fig.tight_layout()
    fig.savefig(ARCH_PNG, dpi=220, facecolor="white")
    plt.close(fig)


def _add_page_number(run) -> None:
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls("w"))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def _set_cell_shading(cell, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _set_table_borders(table) -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="6" w:space="0" w:color="1E293B"/>'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="1E293B"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        '<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
    )
    tblPr.append(borders)


def add_body_paragraph(doc: Document, text: str, indent: bool = True, bold_prefix: str = "") -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_after = Pt(6)
    pf.space_before = Pt(0)
    if indent:
        pf.first_line_indent = Inches(0.5)
    if bold_prefix:
        r_b = p.add_run(bold_prefix)
        r_b.bold = True
        r_b.font.name = "Times New Roman"
        r_b.font.size = Pt(12)
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)


def add_numbered_item(doc: Document, num_label: str, bold_title: str, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_after = Pt(4)
    pf.left_indent = Inches(0.5)
    pf.first_line_indent = Inches(-0.25)

    r1 = p.add_run(f"{num_label} ")
    r1.bold = True
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(12)

    if bold_title:
        r2 = p.add_run(f"{bold_title} ")
        r2.bold = True
        r2.font.name = "Times New Roman"
        r2.font.size = Pt(12)

    r3 = p.add_run(text)
    r3.font.name = "Times New Roman"
    r3.font.size = Pt(12)


def add_chapter_heading(doc: Document, chapter_num: str, chapter_title: str) -> None:
    p1 = doc.add_paragraph()
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p1.paragraph_format.space_before = Pt(12)
    p1.paragraph_format.space_after = Pt(4)
    r1 = p1.add_run(chapter_num.upper())
    r1.bold = True
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(14)

    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.paragraph_format.space_after = Pt(14)
    r2 = p2.add_run(chapter_title.upper())
    r2.bold = True
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(14)


def add_section_heading(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)


def add_styled_table(doc: Document, caption: str, headers: list[str], rows: list[list[str]]) -> None:
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
    cap.paragraph_format.space_before = Pt(8)
    cap.paragraph_format.space_after = Pt(4)
    cap.paragraph_format.keep_with_next = True
    rc = cap.add_run(caption)
    rc.bold = True
    rc.italic = True
    rc.font.name = "Times New Roman"
    rc.font.size = Pt(11)

    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl)

    for j, h in enumerate(headers):
        cell = tbl.rows[0].cells[j]
        _set_cell_shading(cell, "E2E8F0")
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Times New Roman"
        r.font.size = Pt(10.5)

    for i, row in enumerate(rows, start=1):
        for j, val in enumerate(row):
            cell = tbl.rows[i].cells[j]
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            r = p.add_run(val)
            r.font.name = "Times New Roman"
            r.font.size = Pt(10.5)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(6)


def build_docx() -> None:
    generate_architecture_diagram()

    doc = Document()

    # Global Normal style
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.font.color.rgb = RGBColor(0, 0, 0)

    # Thesis margins: 1.25 in left (binding), 1.0 in top/bottom/right
    section = doc.sections[0]
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.25)
    section.right_margin = Inches(1.0)
    section.different_first_page_header_footer = True

    # Page numbers on subsequent pages
    footer = section.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    fr = fp.add_run()
    fr.font.name = "Times New Roman"
    fr.font.size = Pt(11)
    _add_page_number(fr)

    # ---------------- TITLE PAGE ----------------
    for _ in range(3):
        doc.add_paragraph()

    tp_title = doc.add_paragraph()
    tp_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp_title.paragraph_format.line_spacing = 1.5
    rt = tp_title.add_run(
        "AN INTELLIGENT DECISION SUPPORT SYSTEM FOR ADAPTIVE SECURITY IN "
        "SOFTWARE-DEFINED NETWORKS USING REAL-TIME NETWORK ANALYTICS AND "
        "REINFORCEMENT LEARNING"
    )
    rt.bold = True
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(14)

    for _ in range(3):
        doc.add_paragraph()

    tp_sub = doc.add_paragraph()
    tp_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp_sub.paragraph_format.line_spacing = 1.5
    rs = tp_sub.add_run(
        "A Capstone Project Presented to the Faculty of the\n"
        "[Department / College Name]\n"
        "[Name of University / Institution]"
    )
    rs.font.name = "Times New Roman"
    rs.font.size = Pt(12)

    for _ in range(3):
        doc.add_paragraph()

    tp_req = doc.add_paragraph()
    tp_req.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp_req.paragraph_format.line_spacing = 1.5
    rr = tp_req.add_run(
        "In Partial Fulfillment of the Requirements for the Degree\n"
        "[Bachelor of Science in Computer Science / Information Technology]"
    )
    rr.font.name = "Times New Roman"
    rr.font.size = Pt(12)

    for _ in range(3):
        doc.add_paragraph()

    tp_auth = doc.add_paragraph()
    tp_auth.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp_auth.paragraph_format.line_spacing = 1.5
    ra = tp_auth.add_run(
        "By:\n"
        "[Author Name(s)]\n\n"
        "Adviser: [Adviser Name]\n"
        "December 2026"
    )
    ra.font.name = "Times New Roman"
    ra.font.size = Pt(12)

    doc.add_page_break()

    # ---------------- CHAPTER 1 ----------------
    add_chapter_heading(doc, "Chapter 1", "Introduction")

    add_section_heading(doc, "1.1 Background of the Study")
    add_body_paragraph(
        doc,
        "Over the past decade, organizations have moved away from rigid, device-by-device network configuration "
        "toward Software-Defined Networking (SDN). By separating the control plane from the forwarding hardware, "
        "SDN lets a central controller monitor link loads, inspect flow statistics, and push forwarding rules across "
        "switches in real time. Whether deployed in a university campus, an enterprise branch, a data center, or an "
        "industrial edge environment, this programmability makes traffic management far more flexible than traditional static routing."
    )
    add_body_paragraph(
        doc,
        "That same centralization, however, creates a demanding security problem. When a network is struck by a TCP SYN flood, "
        "a UDP amplification surge, a port scan, or a slow connection-holding attack such as Slowloris, switches send bursts of "
        "unmatched flow events toward the controller while their Ternary Content-Addressable Memory (TCAM) flow tables fill up. "
        "In practice, administrators still rely heavily on fixed threshold rules or static Access Control Lists (ACLs) to react to "
        "these events. Those rules are simple to configure, yet difficult to tune: set a threshold too low and a sudden wave of "
        "legitimate users—such as students logging into a campus portal at the same time—gets flagged and dropped as an attack; "
        "set it too high and stealthy attacks slip past until critical services slow to a crawl."
    )
    add_body_paragraph(
        doc,
        "There is also a human trust barrier inside Security Operations Centers (SOCs). Many machine-learning intrusion detectors "
        "behave like black boxes: they label traffic as malicious or immediately drop a subnet without telling the analyst why. "
        "Because a misclassified block can take down legitimate services, operators hesitate to let an automated model enforce "
        "drastic rules unsupervised."
    )
    add_body_paragraph(
        doc,
        "This capstone project addresses both issues together. It integrates real-time network analytics—specifically sliding-window "
        "traffic rates, Shannon entropy, and an adaptive Exponentially Weighted Moving Average (EWMA) baseline—into a Reinforcement "
        "Learning (RL) decision loop powered by Double Deep Q-Networks (Double DQN) and Proximal Policy Optimization (PPO). Instead "
        "of acting opaquely behind the scenes, the RL engine operates inside an Intelligent Decision Support System (DSS) that shows "
        "operators which telemetry features drove a recommendation, synthesizes the corresponding OpenFlow rule, and allows a human "
        "analyst to approve or override high-risk actions before they disrupt genuine users."
    )

    add_section_heading(doc, "1.2 Statement of the Problem")
    add_body_paragraph(
        doc,
        "Static firewall rules and conventional threshold-based Intrusion Detection Systems (IDS) struggle to protect dynamic "
        "SDN environments for four practical reasons:",
        indent=False,
    )
    add_numbered_item(
        doc,
        "1.",
        "False alarms during legitimate traffic spikes:",
        "Threshold systems monitor raw volume metrics such as packets per second. When a legitimate flash crowd arrives, those systems frequently mistake normal users for attackers and drop benign traffic.",
    )
    add_numbered_item(
        doc,
        "2.",
        "Blind spots across different attack styles:",
        "High-volume floods behave very differently from port scans or Slowloris-style TCAM exhaustion. A single fixed rule cannot easily capture TCP SYN/ACK imbalance, sudden shifts in source IP or port randomness, and long-lived low-rate flows simultaneously.",
    )
    add_numbered_item(
        doc,
        "3.",
        "All-or-nothing mitigation choices:",
        "Many security tools only allow or drop traffic, overlooking SDN's intermediate controls such as soft rate-limiting, rerouting legitimate services onto a clean backup core link, or quarantining suspicious flows.",
    )
    add_numbered_item(
        doc,
        "4.",
        "Lack of explanation for human operators:",
        "Even when an AI model picks the right defense, SOC analysts need clear visibility into why that action was chosen before trusting it to quarantine or block live network traffic.",
    )

    add_body_paragraph(doc, "In light of these gaps, this study seeks to answer three central research questions:", indent=False)
    add_numbered_item(doc, "1.", "", "How can real-time SDN telemetry—combining volumetric rates, Shannon entropy, and EWMA baseline deviations—be organized into a compact state representation for adaptive threat detection?")
    add_numbered_item(doc, "2.", "", "How effectively do Double DQN and PPO policies preserve legitimate traffic while stopping multi-vector attacks compared to a threshold-based IDS and an unmitigated static baseline?")
    add_numbered_item(doc, "3.", "", "How can gradient-based feature attribution and Human-in-the-Loop controls be integrated into an interactive DSS so operators can audit and steer automated OpenFlow policies?")

    add_section_heading(doc, "1.3 Objectives of the Study")
    add_body_paragraph(
        doc,
        "The general objective of this study is to design, develop, and evaluate an Intelligent Decision Support System for adaptive "
        "security in Software-Defined Networks using real-time network analytics and reinforcement learning that mitigates diverse "
        "cyberattacks while preserving service quality for legitimate traffic across general network environments."
    )
    add_body_paragraph(doc, "Specifically, the study aims to:", indent=False)
    add_numbered_item(doc, "1.", "", "Model and simulate diverse, multi-domain SDN environments—covering general enterprise, campus, data center, wide-area, and edge topologies—capable of generating normal traffic, benign traffic surges, and multi-vector cyberattacks.")
    add_numbered_item(doc, "2.", "", "Develop a real-time network analytics engine that extracts sliding-window traffic statistics, information-theoretic entropy measures, switch resource utilization, and adaptive anomaly scores without relying on packet payload inspection.")
    add_numbered_item(doc, "3.", "", "Design and train adaptive reinforcement learning models capable of selecting graduated traffic-control and mitigation policies, and evaluate their performance against conventional rule-based and static baselines.")
    add_numbered_item(doc, "4.", "", "Build an interactive, explainable Human-in-the-Loop Decision Support System that visualizes live network conditions, presents the key telemetry factors driving each recommendation, and allows operators to approve or override critical enforcement actions.")

    add_section_heading(doc, "1.4 Scope and Delimitations")
    add_body_paragraph(
        doc,
        "This study focuses on flow-level anomaly analytics and adaptive OpenFlow policy selection inside a centralized SDN architecture. "
        "The simulation engine evaluates six distinct attack profiles—SYN_FLOOD, UDP_AMPLIFICATION, HTTP_FLOOD, PORT_SCAN, BOTNET_LATERAL, "
        "and SLOWLORIS_STEALTH—alongside normal baseline traffic and legitimate flash crowds. Both Double DQN and PPO agents are trained "
        "offline using PyTorch across randomized multi-attack episodes and served through a 1 Hz WebSocket telemetry loop."
    )
    add_body_paragraph(
        doc,
        "As a delimitation, the interactive prototype runs on a custom Python SDN environment on Windows rather than physical OpenFlow "
        "hardware switches, though standalone Mininet topologies are included for Ryu and OpenDaylight testing on Linux. Furthermore, the "
        "analytics engine intentionally avoids deep packet payload inspection; all decisions rely strictly on flow metadata, transport-flag "
        "ratios, switch resource counters, and statistical entropy so the system remains lightweight and compatible with encrypted traffic."
    )

    add_section_heading(doc, "1.5 Significance of the Study")
    add_body_paragraph(
        doc,
        "For network administrators and SOC teams, this project offers a practical middle ground between slow manual response and risky full "
        "automation. Operators receive a live decision-support view that explains why a policy is recommended, reduces collateral packet drops "
        "during benign surges, and requires explicit confirmation before executing high-impact subnet blocks. For researchers and students, "
        "it provides a reproducible testbed showing how multi-objective reward shaping guides RL agents toward measured, QoS-aware defenses."
    )

    add_section_heading(doc, "1.6 Definition of Terms")
    add_body_paragraph(
        doc,
        "To clarify how technical terms are applied operationally throughout this manuscript, the following definitions are adopted in the context of this study:",
        indent=False,
    )
    terms = [
        ("Software-Defined Networking (SDN):", "In this study, SDN refers to the simulated programmable fabric where centralized FastAPI control logic reads 1 Hz flow and switch telemetry and applies OpenFlow-modeled forwarding, metering, rerouting, quarantine, and drop rules across multi-tier testbeds."),
        ("Ternary Content-Addressable Memory (TCAM):", "Operationally, TCAM represents the bounded flow-table capacity (4,000 aggregate flow entries in the simulator and per-switch capacity budgets in the topology graph) consumed by active connections and installed mitigation rules."),
        ("Shannon Entropy (H):", "In the analytics module, Shannon entropy denotes the normalized spread of Source IP addresses and Destination Ports computed across a 5-tick sliding flow window to help separate distributed floods from port-scanning probes."),
        ("Exponentially Weighted Moving Average (EWMA):", "In this prototype, EWMA refers to the rolling normal-traffic mean and variance tracker (smoothing factor 0.08) that updates only while anomaly_score < 0.38 so ongoing attacks cannot distort baseline Z-scores."),
        ("Double DQN:", "Operationally, Double DQN is the value-based reinforcement learning model trained with a 30,000-entry replay buffer and soft target updates to estimate expected returns across the six mitigation actions."),
        ("Proximal Policy Optimization (PPO):", "In this study, PPO denotes the actor-critic reinforcement learning agent trained with Generalized Advantage Estimation and a 0.2 clipped surrogate objective to output action probabilities and state values."),
        ("Human-in-the-Loop (HITL):", "In the Decision Support System, HITL is the selectable supervision mode in which high-impact policies (QUARANTINE_SUSPECT and BLOCK_ATTACKER_SUBNET) pause for operator approval or manual override before enforcement."),
    ]
    for term, desc in terms:
        add_body_paragraph(doc, desc, indent=True, bold_prefix=f"{term} ")

    doc.add_page_break()

    # ---------------- CHAPTER 2 ----------------
    add_chapter_heading(doc, "Chapter 2", "Review of Related Literature and Studies")

    add_section_heading(doc, "2.1 Security Vulnerabilities in Software-Defined Networks")
    add_body_paragraph(
        doc,
        "Early SDN research centered primarily on routing flexibility, yet researchers soon observed that centralizing network intelligence "
        "alters how networks behave under cyberattack. Kreutz et al. (2015) demonstrated that flooding an OpenFlow network with unmatched "
        "packets can saturate both the switch-to-controller channel and the controller's processing queue. Similarly, Benton et al. (2013) "
        "noted that switch TCAM tables hold far fewer entries than general-purpose memory, exposing OpenFlow switches to flow-table exhaustion. "
        "These findings underscore that SDN defenses cannot stop at perimeter firewalls; switches themselves require adaptive flow policing."
    )

    add_section_heading(doc, "2.2 Entropy and Statistical Analytics for Real-Time Detection")
    add_body_paragraph(
        doc,
        "Because inspecting every packet payload at line rate is costly and ineffective on encrypted traffic, many SDN defense mechanisms rely "
        "on flow metadata and distribution shifts. Lakhina et al. (2005) showed that changes in feature entropy cleanly expose anomalies that "
        "volume counters alone miss—for example, a port scan scatters packets across thousands of destination ports without necessarily saturating "
        "link bandwidth. Building on this principle in SDN, Mousavi and St-Hilaire (2015) computed Shannon entropy inside the controller for early "
        "DDoS detection, while Giotis et al. (2014) combined OpenFlow flow sampling with entropy checks to reduce controller overhead."
    )
    add_body_paragraph(
        doc,
        "Still, static entropy cutoffs share a common limitation: normal traffic varies over time, and legitimate flash crowds can alter traffic "
        "distributions enough to trigger false alarms. To keep baselines responsive without letting attackers gradually corrupt them, this study "
        "updates its EWMA baseline statistics only when the composite anomaly score remains below a safe normal threshold (0.38)."
    )

    add_section_heading(doc, "2.3 Reinforcement Learning for Adaptive Mitigation")
    add_body_paragraph(
        doc,
        "To move beyond rigid if-else rules, recent security studies frame mitigation as a sequential decision-making task. Deep Q-Networks "
        "(Mnih et al., 2015) and Double DQN (van Hasselt et al., 2016) allow an agent to estimate the long-term utility of candidate actions "
        "from continuous telemetry vectors while avoiding maximization bias. On the policy-gradient side, Schulman et al. (2017) introduced PPO, "
        "combining clipped policy updates with Generalized Advantage Estimation (GAE) for stable learning under non-stationary conditions."
    )
    add_body_paragraph(
        doc,
        "In SDN defense, applying RL lets the controller move past binary allow/drop switches. Instead, the agent learns from experience when a "
        "soft rate-limit or clean-path reroute suffices to protect user latency, and when a severe attack genuinely requires quarantine or subnet blocking."
    )

    add_section_heading(doc, "2.4 Explainable AI and Decision Support in Security Operations")
    add_body_paragraph(
        doc,
        "Even accurate deep neural networks face resistance in security operations when analysts cannot inspect what triggered an alert. "
        "As Arrieta et al. (2020) emphasized in their survey on Explainable AI, operational domains require transparent reasoning so experts "
        "can verify edge cases and retain accountability. Gradient-based saliency methods (Simonyan et al., 2014) provide a direct way to quantify "
        "how strongly each input feature influences a model's decision. Pairing feature saliency with an interactive DSS bridges automated RL "
        "inference and human analyst judgment."
    )

    add_section_heading(doc, "2.5 Synthesis")
    add_body_paragraph(
        doc,
        "Across existing studies, three capabilities are typically built in isolation: lightweight entropy/EWMA telemetry, adaptive RL mitigation, "
        "and human-readable explanations. Most prototypes also evaluate only a single fixed topology and use binary block actions. This project "
        "unifies all three into one coherent system: gated streaming analytics feeding Double DQN and PPO agents across six graduated OpenFlow "
        "actions, evaluated over five network testbeds, and presented through an explainable Human-in-the-Loop dashboard."
    )

    doc.add_page_break()

    # ---------------- CHAPTER 3 ----------------
    add_chapter_heading(doc, "Chapter 3", "Methodology and System Design")

    add_section_heading(doc, "3.1 Research Design and Development Approach")
    add_body_paragraph(
        doc,
        "This study employs an experimental, prototype-driven methodology organized into four stages. First, the adaptive SDN defense task was "
        "formalized as a Markov Decision Process so telemetry, mitigation policies, and quality-of-service trade-offs could be evaluated rigorously. "
        "Second, a stateful SDN simulator and streaming analytics engine were implemented in Python to reproduce normal traffic, benign flash "
        "crowds, and six attack vectors across five network architectures. Third, Double DQN and PPO agents were trained in PyTorch and "
        "benchmarked against threshold-based and static baselines under identical random seeds. Finally, an interactive FastAPI and Next.js "
        "Decision Support System was constructed and validated via automated tests and live browser runs."
    )

    add_section_heading(doc, "3.2 Overall System Architecture")
    add_body_paragraph(
        doc,
        "The prototype separates responsibilities across five connected modules, illustrated in Figure 3.1. At the data plane, the SDN simulator "
        "(backend/app/sdn/) models five selectable network layouts—General 3-Tier Enterprise, Data Center Spine-Leaf, ISP/Multi-Region WAN, "
        "Industrial/IoT Edge, and University Campus—each equipped with primary core switches, redundant clean failover links, edge switches, "
        "link capacities, and TCAM limits. Every 1-second tick, the traffic generator produces realistic benign flows alongside any active attack or flash crowd."
    )

    # Embed Figure 3.1
    fig_p = doc.add_paragraph()
    fig_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fig_p.paragraph_format.space_before = Pt(6)
    fig_p.paragraph_format.space_after = Pt(4)
    fig_p.add_run().add_picture(str(ARCH_PNG), width=Inches(6.0))

    fig_cap = doc.add_paragraph()
    fig_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fig_cap.paragraph_format.space_after = Pt(10)
    rfc = fig_cap.add_run("Figure 3.1: High-Level Architecture of the Adaptive SDN Security Decision Support System")
    rfc.italic = True
    rfc.bold = True
    rfc.font.name = "Times New Roman"
    rfc.font.size = Pt(10.5)

    add_body_paragraph(
        doc,
        "Raw flow records enter the Real-Time Analytics Engine (backend/app/analytics/feature_extractor.py), which maintains a 5-tick sliding "
        "window to compute packet and byte rates, TCP SYN/ACK asymmetry, Source IP and Destination Port Shannon entropies, average packet size, "
        "active TCAM flow occupancy, and average flow duration. Six key indicators are compared against a gated EWMA baseline (alpha = 0.08) "
        "that updates only when anomaly_score < 0.38, producing a composite Z-score and sigmoid anomaly score in [0, 1]."
    )
    add_body_paragraph(
        doc,
        "The resulting 12-dimensional normalized state vector feeds the RL Decision Engine (backend/app/rl/). Two PyTorch models were built: "
        "(1) Double DQN using a 3-layer network (12 -> 128 -> 128 -> 6) with LayerNorm, a 30,000-step replay buffer, Smooth L1 loss, and soft "
        "target updates (tau = 0.015; 0.02 during training); and (2) PPO using separate 3-layer actor and critic networks (12 -> 128 -> 128) "
        "trained with GAE (gamma = 0.95, lambda = 0.95) and a 0.2 clip threshold. Above the RL engine, the Explainable DSS module computes "
        "input-gradient saliency to rank the top four telemetry drivers, synthesizes the OpenFlow command, and enforces Human-in-the-Loop gating "
        "over a 1 Hz WebSocket stream to the Next.js dashboard."
    )

    add_section_heading(doc, "3.3 Markov Decision Process (MDP) Formulation")
    add_body_paragraph(
        doc,
        "At each control interval t, network analytics are summarized into a 12-dimensional normalized state vector covering packet rate, "
        "byte throughput, TCP SYN/ACK asymmetry, Source IP entropy, Destination Port entropy, average packet size, switch TCAM flow occupancy, "
        "average flow duration, peak link utilization, packet drop rate, composite EWMA anomaly score, and previous mitigation posture. Based on "
        "this state, the agent selects one of six graduated OpenFlow policies summarized in Table 3.1."
    )

    add_styled_table(
        doc,
        "Table 3.1: Graduated OpenFlow Mitigation Action Space",
        ["ID", "Action Key", "OpenFlow Control Effect", "HITL Gate"],
        [
            ["0", "ALLOW_MONITOR", "Standard OpenFlow forwarding with passive telemetry", "Auto"],
            ["1", "RATE_LIMIT_LOW", "Soft OpenFlow meter capping suspicious ingress at 60%", "Auto"],
            ["2", "RATE_LIMIT_HIGH", "Strict meter policing capping suspicious ingress at 25%", "Auto"],
            ["3", "REROUTE_CLEAN_PATH", "Group-table steering of critical benign flows to clean backup core", "Auto"],
            ["4", "QUARANTINE_SUSPECT", "Redirects anomalous flows to scrubbing/quarantine sink", "Approval"],
            ["5", "BLOCK_ATTACKER_SUBNET", "Installs hard OpenFlow DROP rules on top offending prefixes", "Approval"],
        ],
    )

    add_body_paragraph(
        doc,
        "To ensure the agent protects legitimate traffic alongside blocking attacks, the multi-objective reward combines attack mitigation (M_t), "
        "benign packet survival (B_t), false-positive benign drops (FP_t), normalized latency (L_t), TCAM overflow above 72% (T_t), and policy "
        "oscillation, along with an inaction penalty if attacks go unmitigated at action 0 and a clean-state bonus (+0.45) during normal intervals. "
        "Table 3.2 lists the calibrated reward weights."
    )

    add_styled_table(
        doc,
        "Table 3.2: Multi-Objective Reward Function Weights",
        ["Reward Component", "Symbol", "Weight / Value", "Design Purpose"],
        [
            ["Attack Mitigation", "w_mit", "+2.0", "Rewards suppressing malicious packet volume during active attacks"],
            ["Benign Delivery", "w_ben", "+1.5", "Rewards preserving legitimate user throughput"],
            ["False-Positive Drop", "w_fp", "-3.0", "Heavily penalizes blocking or dropping normal user traffic"],
            ["Latency Overhead", "w_lat", "-0.6", "Encourages low-delay paths and clean-path rerouting"],
            ["TCAM Exhaustion", "w_tcam", "-0.8", "Penalizes switch flow-table occupancy exceeding 72%"],
            ["Rule Oscillation", "w_osc", "-0.05", "Discourages unnecessary OpenFlow rule flapping"],
            ["Inaction / Clean Bonus", "r_inact / r_clean", "-1.5*int / +0.45", "Penalizes ignoring active attacks; rewards calm normal state"],
        ],
    )

    add_section_heading(doc, "3.4 Training and Evaluation Procedure")
    add_body_paragraph(
        doc,
        "Both Double DQN and PPO were trained for 220 episodes of 120 steps each (26,400 simulated control ticks) over randomized sequences "
        "of normal traffic, benign flash crowds, and all six attack vectors (backend/experiments/train_and_evaluate.py). After training, the "
        "weights were frozen and benchmarked alongside Threshold Rule IDS, Static Forwarding, and Random baselines across 12 unseen mixed-attack "
        "test episodes (seeds 2000-2011) as well as per-attack stress runs. Evaluation tracked average episode reward, attack mitigation "
        "percentage, benign delivery percentage, benign false-positive rate, average end-to-end latency, and TCAM occupancy. System behavior was "
        "further verified through automated pytest unit and FastAPI integration tests and a Next.js production build."
    )

    doc.add_page_break()

    # ---------------- REFERENCES ----------------
    add_chapter_heading(doc, "References", "")
    refs = [
        "Arrieta, A. B., Diaz-Rodriguez, N., Del Ser, J., Bennetot, A., Tabik, S., Barbado, A., Garcia, S., Gil-Lopez, S., Molina, D., Benjamins, R., Chatila, R., & Herrera, F. (2020). Explainable Artificial Intelligence (XAI): Concepts, taxonomies, opportunities and challenges toward responsible AI. Information Fusion, 58, 82-115.",
        "Benton, K., Camp, L. J., & Small, C. (2013). OpenFlow vulnerability assessment. Proceedings of the Second ACM SIGCOMM Workshop on Hot Topics in Software Defined Networking (HotSDN), 151-152.",
        "Giotis, K., Argyropoulos, C., Androulidakis, G., Kalogeras, D., & Maglaris, V. (2014). Combining OpenFlow and sFlow for an effective and scalable anomaly detection and mitigation mechanism on SDN environments. Computer Networks, 62, 122-136.",
        "Kreutz, D., Ramos, F. M. V., Verissimo, P. E., Rothenberg, C. E., Azodolmolky, S., & Uhlig, S. (2015). Software-Defined Networking: A comprehensive survey. Proceedings of the IEEE, 103(1), 14-76.",
        "Lakhina, A., Crovella, M., & Diot, C. (2005). Mining anomalies using traffic feature distributions. ACM SIGCOMM Computer Communication Review, 35(4), 217-228.",
        "Mnih, V., Kavukcuoglu, K., Silver, D., Rusu, A. A., Veness, J., Bellemare, M. G., Graves, A., Riedmiller, M., Fidjeland, A. K., Ostrovski, G., Petersen, S., Beattie, C., Sadik, A., Antonoglou, I., King, H., Kumaran, D., Wierstra, D., Legg, S., & Hassabis, D. (2015). Human-level control through deep reinforcement learning. Nature, 518(7540), 529-533.",
        "Mousavi, S. M., & St-Hilaire, M. (2015). Early detection of DDoS attacks against SDN controllers. International Conference on Computing, Networking and Communications (ICNC), 77-81.",
        "Schulman, J., Wolski, F., Dhariwal, P., Radford, A., & Klimov, O. (2017). Proximal Policy Optimization algorithms. arXiv preprint arXiv:1707.06347.",
        "Simonyan, K., Vedaldi, A., & Zisserman, A. (2014). Deep inside convolutional networks: Visualising image classification models and saliency maps. ICLR Workshop.",
        "van Hasselt, H., Guez, A., & Silver, D. (2016). Deep reinforcement learning with double Q-learning. Proceedings of the AAAI Conference on Artificial Intelligence, 30(1), 2094-2100.",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf = p.paragraph_format
        pf.line_spacing = 1.5
        pf.space_after = Pt(6)
        pf.left_indent = Inches(0.5)
        pf.first_line_indent = Inches(-0.5)
        r = p.add_run(ref)
        r.font.name = "Times New Roman"
        r.font.size = Pt(12)

    doc.save(OUT_DOCX)
    print(f"Saved thesis Word document: {OUT_DOCX} ({OUT_DOCX.stat().st_size} bytes)")


if __name__ == "__main__":
    build_docx()
