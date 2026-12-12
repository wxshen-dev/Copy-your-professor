import type { CanvasResource, Material } from "../../shared/api";

type Props = {
  items: Material[];
  total: number;
  selected: number | null;
  canvasResources: CanvasResource[];
  canvasResourceTotal: number;
  selectedCanvasResource: number | null;
  unavailableResources: CanvasResource[];
  loading: boolean;
  status: string;
  searchInput: string;
  onStatusChange: (value: string) => void;
  onSearchInputChange: (value: string) => void;
  onSelectMaterial: (id: number) => void;
  onSelectCanvasResource: (id: number) => void;
  onLoadMoreMaterials: () => Promise<void>;
  onLoadMoreCanvasResources: () => Promise<void>;
};

export function SourceInventory({
  items,
  total,
  selected,
  canvasResources,
  canvasResourceTotal,
  selectedCanvasResource,
  unavailableResources,
  loading,
  status,
  searchInput,
  onStatusChange,
  onSearchInputChange,
  onSelectMaterial,
  onSelectCanvasResource,
  onLoadMoreMaterials,
  onLoadMoreCanvasResources,
}: Props) {
  return (
    <section className="panel inventory">
      <div className="inventory-header">
        <h3>Source inventory</h3>
        <select
          aria-label="Filter by status"
          value={status}
          onChange={(event) => onStatusChange(event.target.value)}
        >
          <option value="">All</option>
          <option value="ready">Ready</option>
          <option value="needs_access">Needs access</option>
          <option value="discovered">Discovered</option>
          <option value="needs_ocr">Needs OCR</option>
          <option value="failed">Failed</option>
        </select>
      </div>
      <input
        aria-label="Find material or module"
        placeholder="Find material or module"
        value={searchInput}
        onChange={(event) => onSearchInputChange(event.target.value)}
      />
      <div className="inventory-head">
        <span>Material / module</span>
        <span>Origin</span>
        <span>Status</span>
      </div>
      {loading ? (
        <div className="empty-state">Loading sources…</div>
      ) : (
        <>
          {status !== "needs_access" &&
            status !== "discovered" &&
            items.map((item) => (
              <button
                key={`material-${item.id}`}
                className={`inventory-row ${selected === item.id ? "selected" : ""}`}
                onClick={() => {
                  onSelectMaterial(item.id);
                }}
              >
                <span>
                  <strong>{item.title}</strong>
                  <small>
                    {item.source_kind === "pdf"
                      ? "PDF"
                      : item.source_kind === "canvas_html"
                        ? "Canvas HTML"
                        : "Text"}{" "}
                    ·{" "}
                    {canvasResources
                      .find((resource) => resource.material_id === item.id)
                      ?.modules.join(" · ") ||
                      item.original_name ||
                      "Manual"}
                  </small>
                </span>
                <span>{item.origin === "canvas" ? "Canvas" : "Manual"}</span>
                <span className={`status-chip ${item.status}`}>
                  {item.status === "needs_ocr"
                    ? "Needs OCR"
                    : item.status === "failed"
                      ? "Failed"
                      : "Ready"}
                </span>
              </button>
            ))}
          {unavailableResources.map((item) => (
            <button
              key={`canvas-${item.id}`}
              className={`inventory-row ${selectedCanvasResource === item.id ? "selected" : ""}`}
              onClick={() => {
                onSelectCanvasResource(item.id);
              }}
            >
              <span>
                <strong>{item.title}</strong>
                <small>
                  {item.resource_type} ·{" "}
                  {item.modules.join(" · ") || "No module"}
                </small>
              </span>
              <span>Canvas</span>
              <span className={`status-chip ${item.status}`}>
                {item.status === "needs_access"
                  ? "Needs access"
                  : item.status === "discovered"
                    ? "Discovered"
                    : item.status}
              </span>
            </button>
          ))}
          {(!items.length ||
            status === "needs_access" ||
            status === "discovered") &&
            !unavailableResources.length && (
              <div className="empty-state">
                No sources match this view. Upload a PDF or text file, or paste
                course text.
              </div>
            )}
        </>
      )}
      {total > items.length &&
        status !== "needs_access" &&
        status !== "discovered" && (
          <div className="inventory-foot">
            <button onClick={() => void onLoadMoreMaterials()}>
              Load more sources ({items.length} of {total})
            </button>
          </div>
        )}
      {canvasResourceTotal > canvasResources.length && (
        <div className="inventory-foot">
          <button onClick={() => void onLoadMoreCanvasResources()}>
            Load more Canvas sources ({canvasResources.length} of{" "}
            {canvasResourceTotal})
          </button>
        </div>
      )}
    </section>
  );
}
