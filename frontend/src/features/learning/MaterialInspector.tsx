import type { FormEvent } from "react";
import type { CanvasResource, Material, Passage } from "../../shared/api";
import { Locator } from "./components";
import { safeExternalUrl } from "./externalUrl";

type Props = {
  courseId: number;
  selectedMaterial: Material | null;
  selectedResource: CanvasResource | null;
  materialResource: CanvasResource | null;
  passages: Passage[];
  passageTotal: number;
  passageId: number | null;
  conceptTitle: string;
  conceptSummary: string;
  saving: boolean;
  onPassageSelect: (id: number) => void;
  onLoadMorePassages: () => Promise<void>;
  onConceptTitleChange: (value: string) => void;
  onConceptSummaryChange: (value: string) => void;
  onCreateConcept: (event: FormEvent) => void;
};

export function MaterialInspector({
  courseId,
  selectedMaterial,
  selectedResource,
  materialResource,
  passages,
  passageTotal,
  passageId,
  conceptTitle,
  conceptSummary,
  saving,
  onPassageSelect,
  onLoadMorePassages,
  onConceptTitleChange,
  onConceptSummaryChange,
  onCreateConcept,
}: Props) {
  return (
    <aside className="material-inspector">
      <section className="panel">
        <div className="eyebrow">MATERIAL DETAILS</div>
        {selectedMaterial ? (
          <>
            <h3>{selectedMaterial.title}</h3>
            <span className={`status-chip ${selectedMaterial.status}`}>
              {selectedMaterial.status}
            </span>
            <hr />
            <p>
              <b>Source:</b>{" "}
              {selectedMaterial.origin === "canvas" ? "Canvas" : "Manual"}
            </p>
            <p>
              <b>Type:</b>{" "}
              {selectedMaterial.source_kind === "pdf"
                ? "PDF"
                : selectedMaterial.source_kind === "canvas_html"
                  ? "Canvas HTML"
                  : "Text"}
            </p>
            {materialResource?.modules.length ? (
              <p>
                <b>Module:</b> {materialResource.modules.join(" · ")}
              </p>
            ) : null}
            <p>
              <b>Size:</b> {selectedMaterial.byte_size.toLocaleString()} bytes
            </p>
            {selectedMaterial.processing_error && (
              <p className="form-error">{selectedMaterial.processing_error}</p>
            )}
            <hr />
            <h3>Extraction preview</h3>
            <p>
              {passages.length
                ? `${passageTotal} anchored passage${passageTotal === 1 ? "" : "s"}.`
                : "No extractable text. A scanned PDF requires OCR before concepts can be anchored."}
            </p>
            <a
              className="link-button"
              href={`/api/courses/${courseId}/materials/${selectedMaterial.id}/original`}
              target="_blank"
              rel="noreferrer"
            >
              Open original
            </a>
            {safeExternalUrl(materialResource?.html_url ?? null) && (
              <a
                className="link-button"
                href={safeExternalUrl(materialResource?.html_url ?? null)!}
                target="_blank"
                rel="noreferrer"
              >
                Open in Canvas
              </a>
            )}
          </>
        ) : selectedResource ? (
          <>
            <h3>{selectedResource.title}</h3>
            <span className={`status-chip ${selectedResource.status}`}>
              {selectedResource.status === "needs_access"
                ? "Needs access"
                : selectedResource.status}
            </span>
            <hr />
            <p>
              <b>Source:</b> Canvas
            </p>
            <p>
              <b>Type:</b> {selectedResource.resource_type}
            </p>
            <p>
              <b>Module:</b>{" "}
              {selectedResource.modules.join(" · ") || "No module"}
            </p>
            {selectedResource.error && (
              <p className="form-error">{selectedResource.error}</p>
            )}
            <hr />
            <p>
              This source is not available for local reading. Use the original
              Canvas link if you have access.
            </p>
            {safeExternalUrl(selectedResource.html_url) && (
              <a
                className="link-button"
                href={safeExternalUrl(selectedResource.html_url)!}
                target="_blank"
                rel="noreferrer"
              >
                Open in Canvas
              </a>
            )}
          </>
        ) : (
          <p>Select a source to inspect it.</p>
        )}
      </section>
      {selectedMaterial?.status === "ready" && (
        <section className="panel">
          <h3>Source passages</h3>
          {passages.map((passage) => (
            <button
              key={passage.id}
              className={`passage-row ${passageId === passage.id ? "selected" : ""}`}
              onClick={() => onPassageSelect(passage.id)}
            >
              <Locator
                kind={passage.locator_kind}
                index={passage.locator_index}
              />
              <span>
                {passage.text.slice(0, 180)}
                {passage.text.length > 180 ? "…" : ""}
              </span>
            </button>
          ))}
          {passageTotal > passages.length && (
            <button onClick={() => void onLoadMorePassages()}>
              Load more passages ({passages.length} of {passageTotal})
            </button>
          )}
        </section>
      )}
      {selectedMaterial?.status === "ready" && passageId && (
        <form
          className="panel concept-form"
          onSubmit={(event) => onCreateConcept(event)}
        >
          <h3>Create source based concept</h3>
          <p>
            This is your own course interpretation. The selected passage remains
            linked as evidence.
          </p>
          <label>
            Concept title
            <input
              required
              maxLength={240}
              value={conceptTitle}
              onChange={(event) => onConceptTitleChange(event.target.value)}
            />
          </label>
          <label>
            What it means
            <textarea
              required
              maxLength={4000}
              rows={3}
              value={conceptSummary}
              onChange={(event) => onConceptSummaryChange(event.target.value)}
            />
          </label>
          <button
            className="primary"
            disabled={saving || !conceptTitle.trim() || !conceptSummary.trim()}
          >
            Save concept
          </button>
        </form>
      )}
    </aside>
  );
}
