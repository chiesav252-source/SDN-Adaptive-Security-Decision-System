export interface SDNNode {
  id: string;
  label: string;
  role: "core" | "aggregation" | "edge" | "server" | "host" | "external";
  tier: number;
  x: number;
  y: number;
  tcam_capacity: number;
  tcam_used: number;
  cpu_load: number;
  status: "healthy" | "elevated" | "congested" | "compromised" | "isolated";
}

export interface SDNLink {
  id: string;
  source: string;
  target: string;
  capacity_mbps: number;
  base_latency_ms: number;
  is_backup: boolean;
  utilization: number;
  status: "active" | "congested" | "throttled" | "rerouted";
}

export interface ActionBreakdownItem {
  id: number;
  key: string;
  label: string;
  risk_level: string;
  probability: number;
  q_value: number;
  is_recommended: boolean;
  is_enforced: boolean;
}

export interface DriverFeature {
  feature: string;
  label: string;
  value: number;
  importance: number;
}

export interface AuditLogEntry {
  timestamp: string;
  event_type: string;
  step?: number;
  agent?: string;
  action_id: number;
  action_key: string;
  action_label: string;
  recommended_label?: string;
  suspected_vector?: string;
  anomaly_score?: number;
  openflow_rule: string;
  note: string;
}

export interface PendingRecommendation {
  step: number;
  agent: string;
  recommended_action: number;
  action_key: string;
  action_label: string;
  risk_level: string;
  confidence: number;
  suspected_vector: string;
  anomaly_score: number;
  openflow_rule: string;
  top_offenders: string[];
}

export interface HistoryPoint {
  step: number;
  benign_pps: number;
  attack_pps: number;
  throughput_mbps: number;
  anomaly_score: number;
  src_ip_entropy: number;
  dst_port_entropy: number;
  mitigation_rate: number;
  benign_survival_rate: number;
  latency_ms: number;
  tcam_ratio: number;
  reward: number;
  action: number;
}

export type TopologyPresetId =
  | "ENTERPRISE_3TIER"
  | "DATA_CENTER_SPINE_LEAF"
  | "ISP_BACKBONE_WAN"
  | "IOT_INDUSTRIAL_EDGE"
  | "CAMPUS_NETWORK"
  | "CUSTOM_TOPOLOGY";

export interface TopologyPresetInfo {
  id: TopologyPresetId;
  name: string;
  description: string;
}

export interface TelemetryPayload {
  simulation: {
    running: boolean;
    step: number;
    scenario_mode: string;
    topology_id?: TopologyPresetId;
    available_topologies?: TopologyPresetInfo[];
    active_attack: string;
    attack_intensity: number;
    benign_burst: boolean;
    tick_interval_ms: number;
    cumulative_reward: number;
    checkpoints_loaded: Record<string, boolean>;
  };
  metrics: {
    packet_rate: number;
    byte_rate_mbps: number;
    benign_pps: number;
    attack_pps: number;
    throughput_mbps: number;
    mitigation_rate: number;
    benign_survival_rate: number;
    false_positive_rate: number;
    latency_ms: number;
    tcam_ratio: number;
    dropped_attack_pps: number;
    dropped_benign_pps: number;
    reward: number;
    reward_breakdown: Record<string, number>;
  };
  analytics: {
    anomaly_score: number;
    ewma_zscore: number;
    syn_ack_ratio: number;
    src_ip_entropy: number;
    dst_port_entropy: number;
    avg_packet_size: number;
    active_flows: number;
    avg_flow_duration: number;
    suspected_vector: string;
    top_offenders: string[];
  };
  dss: {
    agent: string;
    decision_mode: "AUTO_RL" | "HUMAN_IN_THE_LOOP";
    status: string;
    recommended_action: number;
    recommended_label: string;
    enforced_action: number;
    enforced_label: string;
    risk_level: string;
    confidence: number;
    openflow_rule: string;
    rationale: string;
    top_drivers: DriverFeature[];
    action_breakdown: ActionBreakdownItem[];
    pending_recommendation: PendingRecommendation | null;
    audit_log: AuditLogEntry[];
  };
  topology: {
    id?: TopologyPresetId;
    name?: string;
    description?: string;
    tier_labels?: string[];
    nodes: SDNNode[];
    links: SDNLink[];
  };
  history: HistoryPoint[];
}

export interface EvaluationSummary {
  available: boolean;
  message?: string;
  training?: {
    episodes: number;
    episode_length: number;
    dqn_rewards: number[];
    ppo_rewards: number[];
  };
  overall_comparison?: Array<{
    agent: string;
    avg_episode_reward: number;
    std_episode_reward: number;
    attack_mitigation_pct: number;
    benign_survival_pct: number;
    benign_false_positive_pct: number;
    avg_latency_ms: number;
    avg_tcam_pct: number;
    action_distribution_pct: number[];
  }>;
  per_attack_breakdown?: Record<
    string,
    Record<
      string,
      {
        avg_reward: number;
        mitigation_pct: number;
        benign_survival_pct: number;
        false_positive_pct: number;
        latency_ms: number;
      }
    >
  >;
  action_labels?: string[];
}
