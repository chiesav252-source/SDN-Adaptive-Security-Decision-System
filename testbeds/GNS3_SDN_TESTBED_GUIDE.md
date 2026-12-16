# GNS3 Sample SDN Testbed Guide (Open vSwitch + Ryu Controller)

This guide walks you through building a live SDN security testbed inside **GNS3** on your PC using the built-in GNS3 appliances (`Open vSwitch`, `Ubuntu` / `Alpine Linux`, and `VPCS`).

---

## 1. Appliances to Import in GNS3
*(Located on your PC in `C:\Program Files\GNS3\appliances\`)*
1. **`openvswitch.gns3a`** (`Open vSwitch`, 16 ports, bridge `br0` enabled by default)
2. **`ubuntu-docker.gns3a`** (for the **Ryu SDN Controller** and **Attacker / Traffic Generator** nodes)
3. **`VPCS`** (built-in lightweight hosts for benign clients/servers, or `alpine-linux.gns3a` if you want `iperf3` / `python3 -m http.server`)

*(Note: GNS3 Docker appliances require either the **GNS3 VM** or Docker Desktop integrated with GNS3.)*

---

## 2. Sample GNS3 Topology Layout (Campus / Enterprise 3-Tier)

Place these nodes on your GNS3 canvas:
- **Management / Control Switch**: `Ethernet switch` (unmanaged GNS3 switch connecting the controller to each OVS management port—or `eth0` if using a dedicated out-of-band management network, or in-band).
- **SDN Switches (`Open vSwitch`)**:
  - `OF-Core-1`, `OF-Core-2`
  - `OF-Edge-Ingress`, `OF-Edge-Services`
- **Hosts & Controller**:
  - `Ryu-Controller` (`Ubuntu Docker`, IP `192.168.100.10/24`)
  - `Legit-User` (`VPCS` or `Alpine`, IP `10.10.1.10/24`)
  - `Web-Server` (`Alpine` / `Ubuntu`, IP `10.10.1.20/24`)
  - `Attacker-Bot` (`Ubuntu` / `Kali`, IP `10.10.1.99/24`)

### Wiring
1. Connect `OF-Core-1` ↔ `OF-Edge-Ingress` and `OF-Core-1` ↔ `OF-Edge-Services` (plus `OF-Core-2` as the redundant clean path).
2. Connect `OF-Edge-Ingress` ↔ `Attacker-Bot` and `OF-Edge-Ingress` ↔ `Legit-User`.
3. Connect `OF-Edge-Services` ↔ `Web-Server`.
4. Connect `Ryu-Controller` to the management switch (or to `OF-Core-1` with an IP on `br0` so every switch can reach `192.168.100.10:6653`).

---

## 3. Configure Each Open vSwitch Node in GNS3

Open the console of **each** `Open vSwitch` node (`OF-Core-1`, `OF-Core-2`, `OF-Edge-Ingress`, `OF-Edge-Services`) and run (see [setup_gns3_ovs.sh](file:///c:/Users/user/Downloads/capstone/testbeds/setup_gns3_ovs.sh)):

```sh
ovs-vsctl set bridge br0 protocols=OpenFlow13
ovs-vsctl set-fail-mode br0 secure
ovs-vsctl set bridge br0 rstp_enable=true
ovs-vsctl set-controller br0 tcp:192.168.100.10:6653
ovs-vsctl show
```
*(Important: `rstp_enable=true` prevents broadcast loops across the redundant `OF-Core-1` / `OF-Core-2` paths!)*

---

## 4. Start the Ryu Controller + Analytics Bridge

On the `Ryu-Controller` node (copy [ryu_dss_bridge.py](file:///c:/Users/user/Downloads/capstone/testbeds/ryu_dss_bridge.py) onto it):

```bash
# Install Ryu (Python 3.9 venv or os-ken; see Ryu setup notes)
ryu-manager --observe-links --ofp-tcp-listen-port 6653 \
  ryu_dss_bridge.py \
  ryu.app.ofctl_rest
```

You should see log lines for every switch connecting:
`GNS3 OVS switch connected: dpid=...`

---

## 5. Run Benign Traffic & Attack Tests in GNS3

1. **On `Web-Server` (`10.10.1.20`)**:
   ```bash
   python3 -m http.server 80
   ```
2. **On `Legit-User` (`10.10.1.10`)**:
   ```bash
   ping 10.10.1.20
   ```
3. **On `Attacker-Bot` (`10.10.1.99`)** — launch a TCP SYN flood or Port Scan:
   ```bash
   sudo apt update && sudo apt install -y hping3 nmap
   # TCP SYN Flood
   sudo hping3 -S -p 80 --flood 10.10.1.20
   ```
4. **Watch the Controller & OVS Flow Tables**:
   - Ryu logs 1 Hz telemetry (`pkt_in`, `syn/ack`, `H(src)`, `H(port)`) and automatically installs a 30-second priority-500 `DROP` rule on all GNS3 OVS bridges when a flood/scan triggers.
   - Verify the installed OpenFlow 1.3 rule directly inside `OF-Edge-Ingress`:
     ```sh
     ovs-ofctl -O OpenFlow13 dump-flows br0
     ```
