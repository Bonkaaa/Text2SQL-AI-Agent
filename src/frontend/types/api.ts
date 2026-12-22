export type UserRole = "Analyst" | "Admin" | "BusinessUser";

export interface AskQueryRequest {
  question: string;
  session_id: string;
  turn_id: string;
  reference_turn_id?: string | null;
  reference_analysis_id?: string | null;
}

export interface ApprovalPreview {
  session_id: string;
  turn_id: string;
  approval_id: string;
  task_id?: string;
  reason?: string | null;
  sql_preview: string;
  estimated_bytes?: number | null;
  estimated_rows?: number | null;
  expires_at: string;
}

export interface ApprovalRequest {
  session_id: string;
  turn_id: string;
  task_id?: string;
  approval_id: string;
  session_token?: string;
  approved: boolean;
  rejection_reason?: string;
}

export interface ApprovalResponse {
  turn_id?: string | null;
  task_id?: string | null;
  turn?: QueryResponse | null;
  session_id: string;
  approval_id?: string;
  approved: boolean;
  status: string;
  message: string;
  session_token?: string;
  data?: Record<string, any>[];
  columns?: string[];
}

export interface TraceEvent {
  event_id: number;
  stage: string;
  status: "running" | "completed" | "retrying" | "waiting" | "blocked" | "failed" | "skipped";
  message: string;
  task_id?: string | null;
  task_description?: string | null;
  attempt?: number | null;
  max_attempts?: number | null;
  duration_ms?: number | null;
  created_at: string;
  terminal?: boolean;
}

export interface KpiArtifact {
  type: "kpi";
  task_id?: string | null;
  fact_id?: string | null;
  title: string;
  value: number | string;
  unit?: string;
  delta?: number;
  delta_type?: "increase" | "decrease" | "neutral";
}

export interface ChartArtifact {
  task_id?: string | null;
  type: "chart";
  chart_type: "bar" | "line" | "area" | "pie" | "composed";
  title: string;
  x_key: string;
  y_keys: string[];
  series_labels?: Record<string, string>;
  data: Record<string, any>[];
}

export interface ColumnTypeMeta {
  type: string;
  precision?: number;
  scale?: number;
  raw_type?: string;
}

export interface TableArtifact {
  task_id?: string | null;
  type: "table";
  title: string;
  columns: string[];
  column_labels?: Record<string, string>;
  column_formats?: Record<string, string>;
  rows: Record<string, any>[];
  total_row_count?: number;
  data_schema_version?: number | null;
  data_encoding?: string | null;
  column_types?: Record<string, ColumnTypeMeta> | null;
}

export interface EvidenceArtifact {
  type: "evidence";
  task_id: string;
  claim: string;
  supporting_sql: string;
  sample_values?: Record<string, any>[];
}

export interface CalloutArtifact {
  type: "callout";
  variant: "info" | "warning" | "error" | "no_data";
  message: string;
}

export interface FileArtifact {
  type: "file";
  file_name: string;
  file_type: string;
  download_url: string;
}

export type ArtifactItem =
  | KpiArtifact
  | ChartArtifact
  | TableArtifact
  | EvidenceArtifact
  | CalloutArtifact
  | FileArtifact;

export interface ResponsePackage {
  status?: "COMPLETED" | "PARTIAL" | "FAILED";
  response_type?: "answer" | "partial" | "insufficient_data" | "clarify" | "blocked" | "error" | null;
  session_id?: string;
  direct_answer?: string;
  detailed_insight?: string[];
  layout?: "focus" | "stacked" | "dashboard_grid";
  artifacts: ArtifactItem[];
  executed_queries?: { task_id: string; sql: string }[];
  total_execution_time_ms?: number;
  verification?: Record<string, unknown> | null;
}

export interface QueryArtifact {
  artifact_id: string;
  task_id: string;
  attempt_id?: string | null;
  sql_hash?: string | null;
  sql: string;
  dialect: string;
  explanation?: string;
  tables_used?: string[];
  columns_used?: string[];
  status: string;
  data?: Record<string, any>[];
  columns?: string[];
  data_schema_version?: number | null;
  data_encoding?: string | null;
  column_types?: Record<string, ColumnTypeMeta> | null;
  row_count?: number;
  execution_time_ms?: number;
  error_message?: string;
}

export interface AnalysisTask {
  task_id: string;
  description: string;
  status: string;
  query_artifact?: QueryArtifact;
  retry_count?: number;
  skip_reason?: string | null;
  execution_status?: string | null;
}

export interface QueryResponse {
  session_id: string;
  turn_id?: string;
  approval_id?: string | null;
  approval?: ApprovalPreview | null;
  is_partial?: boolean;
  status:
    | "COMPLETED"
    | "PARTIAL"
    | "SUCCESS"
    | "CLARIFICATION_REQUIRED"
    | "SECURITY_BLOCKED"
    | "PENDING_APPROVAL"
    | "PROCESSING_APPROVAL"
    | "CANCELLED"
    | "EXPIRED"
    | "ERROR";
  question: string;
  final_answer?: string;
  response_package?: ResponsePackage;
  output_artifacts?: ArtifactItem[];
  sql?: string;
  data?: Record<string, any>[];
  columns?: string[];
  data_schema_version?: number | null;
  data_encoding?: string | null;
  column_types?: Record<string, ColumnTypeMeta> | null;
  recharts_config?: any;
  insight?: any;
  visualization?: any;
  is_safe?: boolean;
  safety_category?: string;
  refusal_reason?: string;
  is_ambiguous?: boolean;
  clarification_question?: string;
  suggested_options?: string[];
  tasks?: AnalysisTask[];
  artifacts?: QueryArtifact[];
  trace_events?: TraceEvent[];
  requires_hitl?: boolean;
  estimated_cost_bytes?: number;
  execution_time_ms?: number;
  error?: string;
  analysis_context?: Record<string, unknown> | null;
  response_type?: "answer" | "partial" | "insufficient_data" | "clarify" | "blocked" | "error" | null;
  verification?: Record<string, unknown> | null;
  metadata?: Record<string, unknown>;
  session_token?: string;
}

export interface SavedAnalysisCreateRequest {
  conversation_id: string;
  turn_id: string;
  title: string;
}

export interface SavedAnalysisUpdateRequest {
  title?: string;
  pinned?: boolean;
}

export interface SavedAnalysisSnapshot {
  schema_version: 1;
  source_conversation_id: string;
  source_turn_id: string;
  source_title?: string | null;
  source_created_at: string;
  response: SavedAnalysisTurnResponse;
}

export type SavedAnalysisTurnResponse = Omit<
  Partial<QueryResponse>,
  | "session_id"
  | "turn_id"
  | "status"
  | "question"
  | "final_answer"
  | "sql"
  | "data"
  | "columns"
  | "data_schema_version"
  | "data_encoding"
  | "column_types"
  | "response_package"
  | "output_artifacts"
  | "artifacts"
  | "verification"
  | "analysis_context"
  | "estimated_cost_bytes"
  | "execution_time_ms"
  | "error"
  | "is_partial"
  | "requires_hitl"
  | "metadata"
> & {
  session_id?: string | null;
  turn_id?: string | null;
  status?: QueryResponse["status"] | null;
  question?: string | null;
  final_answer?: string | null;
  sql?: string | null;
  data?: Record<string, any>[] | null;
  columns?: string[] | null;
  data_schema_version?: number | null;
  data_encoding?: string | null;
  column_types?: Record<string, ColumnTypeMeta> | null;
  response_package?: Record<string, unknown> | null;
  output_artifacts?: Record<string, unknown>[] | null;
  artifacts?: Record<string, unknown>[] | null;
  verification?: Record<string, unknown> | null;
  analysis_context?: Record<string, unknown> | null;
  estimated_cost_bytes?: number | null;
  execution_time_ms?: number | null;
  error?: string | null;
  is_partial?: boolean | null;
  requires_hitl?: boolean | null;
  metadata?: Record<string, unknown> | null;
  [key: string]: unknown;
};

export interface SavedAnalysis {
  id: string;
  title: string;
  source_conversation_id?: string | null;
  source_turn_id?: string | null;
  schema_version: number;
  snapshot?: SavedAnalysisSnapshot | null;
  export_artifacts?: SavedAnalysisExportArtifact[];
  pinned: boolean;
  restricted: boolean;
  created_at: string;
  updated_at: string;
}

export interface SavedAnalysisExportArtifact {
  artifact_key: string;
  task_id: string;
  title: string;
  columns: string[];
  row_count: number;
  total_row_count: number;
  truncated: boolean;
}

export interface SavedAnalysisListResponse {
  items: SavedAnalysis[];
  total: number;
  offset: number;
  limit: number;
}

export type QueryHistoryStatus = "SUCCESS" | "PARTIAL" | "BLOCKED" | "ERROR" | "PENDING";
export type QueryResponseType = "answer" | "partial" | "insufficient_data" | "clarify" | "blocked" | "error";

export interface QueryHistoryItem {
  id: string;
  source: "chat" | "sql";
  conversation_id?: string | null;
  turn_id?: string | null;
  sql_run_id?: string | null;
  question: string;
  sql?: string | null;
  status: QueryHistoryStatus;
  operation_status?: string | null;
  response_type?: QueryResponseType | null;
  verification?: Record<string, unknown> | null;
  row_count?: number | null;
  execution_time_ms?: number | null;
  timestamp: string;
  actor_id?: string | null;
  actor_name?: string | null;
  actor_email?: string | null;
}

export interface QueryHistoryResponse {
  items: QueryHistoryItem[];
  total: number;
  offset: number;
  limit: number;
  counts: Record<QueryHistoryStatus, number>;
}

export interface AdminQueryHistoryResponse extends QueryHistoryResponse {
  items: (QueryHistoryItem & {
    actor_id: string | null;
    actor_name: string | null;
    actor_email: string | null;
  })[];
}

export type SQLRunStatus =
  | "RUNNING"
  | "PENDING_APPROVAL"
  | "SUCCESS"
  | "BLOCKED_AST"
  | "BLOCKED_RBAC"
  | "BLOCKED_COST"
  | "DB_ERROR"
  | "TIMEOUT"
  | "CANCELLED"
  | "EXPIRED";

export interface SQLRunResponse {
  id: string;
  request_id: string;
  sql: string;
  status: SQLRunStatus;
  data: Record<string, unknown>[];
  columns: string[];
  data_schema_version?: number | null;
  data_encoding?: string | null;
  column_types?: Record<string, ColumnTypeMeta> | null;
  row_count: number;
  execution_time_ms: number;
  estimated_bytes: number;
  estimated_rows?: number | null;
  tables_used: string[];
  columns_used: string[];
  error_code?: string | null;
  error_message?: string | null;
  expires_at?: string | null;
  created_at: string;
  updated_at: string;
}
