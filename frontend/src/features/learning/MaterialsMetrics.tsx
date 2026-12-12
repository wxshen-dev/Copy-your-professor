import type { CanvasSummary } from "../../shared/api";

export function MaterialsMetrics({
  ready,
  attention,
  canvasSummary,
}: {
  ready: number;
  attention: number;
  canvasSummary: CanvasSummary | null;
}) {
  return (
    <div className="materials-metrics">
      <div className="panel">
        <small>Ready</small>
        <strong>{ready}</strong>
        <span>Parsed and searchable</span>
      </div>
      <div className="panel">
        <small>Needs attention</small>
        <strong>
          {attention + (canvasSummary?.last_sync?.attention_count ?? 0)}
        </strong>
        <span>Extraction or access needs review</span>
      </div>
      <div className="panel">
        <small>Last sync</small>
        <strong>
          {canvasSummary?.last_sync
            ? new Date(canvasSummary.last_sync.created_at).toLocaleDateString()
            : canvasSummary?.linked
              ? "Not run"
              : "Not connected"}
        </strong>
        <span>
          {canvasSummary?.last_sync
            ? `${canvasSummary.last_sync.status === "completed" ? "Complete" : canvasSummary.last_sync.status === "partial" ? "Partial" : "Metadata only"} · ${canvasSummary.last_sync.resource_count} resources`
            : "Local sources are available now"}
        </span>
      </div>
    </div>
  );
}
