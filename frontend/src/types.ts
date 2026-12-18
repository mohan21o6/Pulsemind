export type WorkspaceType = "startup" | "agency" | "creator" | "enterprise" | string;
export type CommentStatus = "new" | "drafted" | "decided";
export type DraftDecision = "pending" | "approved" | "edited" | "rejected";
export type FollowerReaction = "positive" | "neutral" | "negative" | "none";

export interface Brand {
  id: string;
  name: string;
  workspace_type: WorkspaceType;
  tone: string;
  approval_mode: string;
}

export interface Follower {
  id: string;
  brand_id: string;
  handle: string;
  display_name: string;
}

export interface MemoryItem {
  id?: string;
  text: string;
  type?: string | null;
  context?: string | null;
  occurred_start?: string | null;
  occurred_end?: string | null;
  mentioned_at?: string | null;
  entities?: unknown;
  metadata?: Record<string, string> | null;
  scores?: Record<string, number> | null;
}

export interface DraftResponse {
  draft_id: number;
  comment_id: string;
  brand_id: string;
  draft_text: string;
  why: string;
  memory_refs: number[];
  referenced_memories: string[];
  used_memory: boolean;
  memory_requested: boolean;
  memory_unavailable: boolean;
  memories_used: MemoryItem[];
  voice_lessons_used: string[];
  voice_unavailable?: boolean;
  model: string;
  fallback_used: boolean;
  decided_by?: string;
  edit_distance?: number | null;
  voice_lesson?: string | null;
  created_at: string;
}

export interface LatestDraft {
  draft_id: number;
  draft_text: string;
  why?: string;
  memory_refs?: number[];
  referenced_memories?: string[];
  used_memory: boolean;
  memories_used: MemoryItem[];
  model: string;
  decision: DraftDecision;
  final_text: string | null;
  follower_reaction: FollowerReaction | null;
  decided_by?: string;
  edit_distance?: number | null;
  voice_lesson?: string | null;
  created_at: string;
  decided_at: string | null;
}

export interface InboxComment {
  comment_id: string;
  platform: string;
  text: string;
  created_at: string;
  status: CommentStatus;
  follower: {
    id: string;
    handle: string;
    display_name: string;
  } | null;
  latest_draft: LatestDraft | null;
}

export interface InboxResponse {
  brand: Brand;
  total_comments: number;
  comments: InboxComment[];
}

export interface CompareResponse {
  comment_id: string;
  brand_id: string;
  follower: {
    id: string;
    handle: string;
    display_name: string;
  };
  comment_text: string;
  without_memory: DraftResponse;
  with_memory: DraftResponse;
  memories_used: MemoryItem[];
  memory_unavailable: boolean;
}

export interface DecisionRequest {
  decision: "approved" | "edited" | "rejected";
  final_text?: string;
  follower_reaction: FollowerReaction;
}

export interface DecisionResponse {
  draft_id: number;
  comment_id: string;
  brand_id: string;
  decision: DraftDecision;
  final_text: string | null;
  follower_reaction: FollowerReaction;
  decided_at: string;
  memory_retained: boolean;
  memory_unavailable: boolean;
  retained_fact: string | null;
  edit_distance?: number | null;
  voice_lesson?: string | null;
  voice_lesson_category?: string | null;
  voice_lesson_applies_to?: string | null;
  voice_lesson_status?: string | null;
}

export interface LedgerBatch {
  batch: number;
  count: number;
  approved: number;
  edited: number;
  rejected: number;
  approval_rate: number;
  edit_rate: number;
}

export interface LedgerGroupSummary {
  total: number;
  pending: number;
  decided: number;
  approved: number;
  edited: number;
  rejected: number;
  approval_rate: number;
  edit_rate: number;
}

export interface LedgerStatsResponse {
  brand_id: string;
  source?: string;
  total_decisions: number;
  batches: LedgerBatch[];
  with_memory: LedgerGroupSummary;
  without_memory: LedgerGroupSummary;
  simulated?: {
    source: string;
    total_decisions: number;
    arm_a: LedgerGroupSummary;
    arm_b: LedgerGroupSummary;
  };
}

export interface MemorySearchResponse {
  brand_id: string;
  bank_id: string;
  query: string;
  results: MemoryItem[];
}

export interface ExperimentRoundArmStats {
  count: number;
  approved: number;
  edited: number;
  rejected: number;
  approval_rate: number;
  edit_rate: number;
  avg_edit_distance?: number | null;
}

export interface ExperimentRoundRow {
  round: number;
  arm_a: ExperimentRoundArmStats;
  arm_b: ExperimentRoundArmStats;
}

export interface ArmModelUsage {
  draft_models: Record<string, number>;
  judge_models: Record<string, number>;
}

export interface ExperimentResults {
  source?: string;
  label?: string;
  quick_mode?: boolean;
  brand_id?: string;
  arm_b_bank_id?: string;
  runtime_seconds?: number;
  rate_limit_hits?: number;
  primary_model?: string;
  mixed_models?: boolean;
  fairness_warning?: string | null;
  non_primary_models_used?: string[];
  model_usage?: {
    arm_a?: ArmModelUsage;
    arm_b?: ArmModelUsage;
  };
  rounds?: ExperimentRoundRow[];
  held_out?: {
    size?: number;
    arm_a?: {
      before?: ExperimentRoundArmStats | null;
      after?: ExperimentRoundArmStats | null;
    };
    arm_b?: {
      before?: ExperimentRoundArmStats | null;
      after?: ExperimentRoundArmStats | null;
    };
  };
  arm_b_examples?: Record<
    string,
    {
      comment_id: string;
      follower: string;
      draft_text: string;
      why: string;
      memory_refs: number[];
      referenced_memories: string[];
      memories_recalled: number;
      decision: string;
      reason: string;
    }
  >;
  caveats?: string[];
}

export interface ExperimentStartResponse {
  run_id: string;
  brand_id: string;
  status: string;
  rounds: number;
  comments_per_round: number;
  progress_total: number;
  label: string;
}

export interface ExperimentStatusResponse {
  run_id: string;
  brand_id: string;
  status: "queued" | "running" | "completed" | "failed" | string;
  rounds_configured: number;
  comments_per_round: number;
  current_round: number;
  progress_current: number;
  progress_total: number;
  created_at: string;
  completed_at: string | null;
  error: string | null;
  results: ExperimentResults;
  caveats: string[];
}

export interface VoiceBatch {
  batch: number;
  count: number;
  edited: number;
  edit_rate: number;
  avg_edit_distance: number | null;
}

export interface VoiceGroupSummary {
  decided: number;
  edited: number;
  edit_rate: number;
  avg_edit_distance: number | null;
  batches: VoiceBatch[];
}

export interface VoiceStatsResponse {
  brand_id: string;
  total_lessons_learned: number;
  human: {
    source: string;
    lessons_learned: number;
    with_memory: VoiceGroupSummary;
    without_memory: VoiceGroupSummary;
    all: VoiceGroupSummary;
  };
  simulated: {
    source: string;
    lessons_learned: number;
    with_memory: VoiceGroupSummary;
    without_memory: VoiceGroupSummary;
    arm_a: VoiceGroupSummary;
    arm_b: VoiceGroupSummary;
  };
}

export interface VoiceLessonItem {
  id?: string;
  text: string;
  category?: string | null;
  applies_to?: string | null;
  occurred_start?: string | null;
}

export interface VoiceLessonsResponse {
  brand_id: string;
  bank_id: string;
  voice_unavailable: boolean;
  error?: string;
  lessons: VoiceLessonItem[];
}
