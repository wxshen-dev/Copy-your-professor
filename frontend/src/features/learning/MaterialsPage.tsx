import { useEffect, useState, type FormEvent } from "react";
import {
  api,
  type CanvasResource,
  type CanvasSummary,
  type Course,
  type Material,
  type Passage,
} from "../../shared/api";
import { Heading, CourseNeeded } from "./components";
import { CanvasModulesPanel } from "./CanvasModulesPanel";
import { PasteSourceForm } from "./PasteSourceForm";
import { MaterialsMetrics } from "./MaterialsMetrics";
import { SourceInventory } from "./SourceInventory";
import { MaterialInspector } from "./MaterialInspector";
import "./learning.css";

export function MaterialsPage({ course }: { course: Course | null }) {
  const [items, setItems] = useState<Material[]>([]);
  const [total, setTotal] = useState(0);
  const [ready, setReady] = useState(0);
  const [attention, setAttention] = useState(0);
  const [selected, setSelected] = useState<number | null>(null);
  const [passages, setPassages] = useState<Passage[]>([]);
  const [passageTotal, setPassageTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [searchInput, setSearchInput] = useState("");
  const [status, setStatus] = useState("");
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [conceptTitle, setConceptTitle] = useState("");
  const [conceptSummary, setConceptSummary] = useState("");
  const [passageId, setPassageId] = useState<number | null>(null);
  const [pasteOpen, setPasteOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [revision, setRevision] = useState(0);
  const [canvasSummary, setCanvasSummary] = useState<CanvasSummary | null>(
    null,
  );
  const [canvasResources, setCanvasResources] = useState<CanvasResource[]>([]);
  const [canvasResourceTotal, setCanvasResourceTotal] = useState(0);
  const [selectedCanvasResource, setSelectedCanvasResource] = useState<
    number | null
  >(null);
  const selectedMaterial = items.find((item) => item.id === selected) ?? null;
  const selectedResource =
    canvasResources.find((item) => item.id === selectedCanvasResource) ?? null;
  const materialResource =
    canvasResources.find((item) => item.material_id === selected) ?? null;
  const unavailableResources = canvasResources.filter(
    (item) =>
      !item.material_id &&
      (!search || item.title.toLowerCase().includes(search.toLowerCase())) &&
      (!status || status === item.status),
  );

  useEffect(() => {
    const timer = window.setTimeout(() => setSearch(searchInput.trim()), 250);
    return () => window.clearTimeout(timer);
  }, [searchInput]);

  useEffect(() => {
    if (!course) return;
    let live = true;
    setLoading(true);
    setError("");
    api
      .materials(
        course.id,
        search,
        status === "needs_access" || status === "discovered" ? "" : status,
      )
      .then((page) => {
        if (!live) return;
        setItems(page.items);
        setTotal(page.total);
        setReady(page.ready);
        setAttention(page.needs_attention);
        setSelected((current) =>
          page.items.some((item) => item.id === current)
            ? current
            : (page.items[0]?.id ?? null),
        );
      })
      .catch((issue) => live && setError((issue as Error).message))
      .finally(() => live && setLoading(false));
    return () => {
      live = false;
    };
  }, [course?.id, search, status, revision]);
  useEffect(() => {
    if (!course || !selected) {
      setPassages([]);
      setPassageTotal(0);
      return;
    }
    let live = true;
    api
      .passages(course.id, selected)
      .then((page) => {
        if (live) {
          setPassages(page.items);
          setPassageTotal(page.total);
          setPassageId(page.items[0]?.id ?? null);
        }
      })
      .catch((issue) => live && setError((issue as Error).message));
    return () => {
      live = false;
    };
  }, [course?.id, selected, revision]);
  useEffect(() => {
    if (!course) return;
    let live = true;
    api
      .canvasSummary(course.id)
      .then((value) => live && setCanvasSummary(value))
      .catch((issue) => live && setError((issue as Error).message));
    api
      .canvasResources(course.id, 0, 100)
      .then((page) => {
        if (live) {
          setCanvasResources(page.items);
          setCanvasResourceTotal(page.total);
        }
      })
      .catch((issue) => live && setError((issue as Error).message));
    return () => {
      live = false;
    };
  }, [course?.id, revision]);

  async function upload(file?: File) {
    if (!course || !file) return;
    setSaving(true);
    setError("");
    setNotice("");
    try {
      const material = await api.uploadMaterial(course.id, file);
      setSearch("");
      setSearchInput("");
      setStatus("");
      setSelected(material.id);
      setRevision((n) => n + 1);
      setNotice(
        material.status === "ready"
          ? "Source imported. Open a passage to create a concept."
          : `Import needs attention: ${material.processing_error ?? material.status}`,
      );
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setSaving(false);
    }
  }
  async function paste(event: FormEvent) {
    event.preventDefault();
    if (!course) return;
    setSaving(true);
    setError("");
    setNotice("");
    try {
      const material = await api.createTextMaterial(course.id, title, body);
      setPasteOpen(false);
      setTitle("");
      setBody("");
      setSearch("");
      setSearchInput("");
      setStatus("");
      setSelected(material.id);
      setRevision((n) => n + 1);
      setNotice("Text imported with paragraph anchors.");
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setSaving(false);
    }
  }
  async function createConcept(event: FormEvent) {
    event.preventDefault();
    if (!course || !passageId) return;
    setSaving(true);
    setError("");
    setNotice("");
    try {
      const concept = await api.createConcept(course.id, {
        title: conceptTitle,
        summary: conceptSummary,
        source_passage_id: passageId,
      });
      setConceptTitle("");
      setConceptSummary("");
      setNotice(
        `Concept “${concept.title}” saved with its source. A recall task is now on Today.`,
      );
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setSaving(false);
    }
  }
  async function loadMoreMaterials() {
    if (!course) return;
    setError("");
    try {
      const page = await api.materials(
        course.id,
        search,
        status === "needs_access" || status === "discovered" ? "" : status,
        items.length,
      );
      setItems((current) => [...current, ...page.items]);
    } catch (issue) {
      setError((issue as Error).message);
    }
  }
  async function loadMoreCanvasResources() {
    if (!course) return;
    setError("");
    try {
      const page = await api.canvasResources(
        course.id,
        canvasResources.length,
        100,
      );
      setCanvasResources((current) => [...current, ...page.items]);
    } catch (issue) {
      setError((issue as Error).message);
    }
  }
  async function syncCanvas() {
    if (!course) return;
    setSyncing(true);
    setError("");
    setNotice("");
    try {
      const run = await api.canvasSync(course.id);
      setNotice(
        `Canvas sync ${run.status === "completed" ? "completed" : "finished with attention needed"}. ${run.ready_count} ready; ${run.attention_count} need attention.`,
      );
      setRevision((value) => value + 1);
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setSyncing(false);
    }
  }
  async function loadMorePassages() {
    if (!course || !selected) return;
    setError("");
    try {
      const page = await api.passages(course.id, selected, passages.length);
      setPassages((current) => [...current, ...page.items]);
    } catch (issue) {
      setError((issue as Error).message);
    }
  }
  return (
    <>
      <Heading
        eyebrow={`${course?.code || "COURSE"} / SOURCE LIBRARY`}
        title="Materials"
        subtitle="Canvas and local sources, organized by course module."
        action={
          course && (
            <div className="heading-actions">
              <label className="link-button file-action">
                Upload files
                <input
                  type="file"
                  accept=".pdf,.txt,application/pdf,text/plain"
                  disabled={saving}
                  onChange={(event) => {
                    void upload(event.target.files?.[0]);
                    event.target.value = "";
                  }}
                />
              </label>
              <button onClick={() => setPasteOpen(!pasteOpen)}>
                Paste text
              </button>
              {canvasSummary?.linked && (
                <button
                  className="primary"
                  disabled={syncing}
                  onClick={() => void syncCanvas()}
                >
                  {syncing ? "Syncing…" : "Sync Canvas"}
                </button>
              )}
            </div>
          )
        }
      />
      {!course ? (
        <CourseNeeded />
      ) : (
        <>
          {error && (
            <div className="error-banner" role="alert">
              {error}{" "}
              <button onClick={() => setRevision((n) => n + 1)}>Retry</button>
            </div>
          )}
          {notice && (
            <div className="learning-notice" role="status">
              {notice}
            </div>
          )}
          {pasteOpen && (
            <PasteSourceForm
              title={title}
              body={body}
              saving={saving}
              onTitleChange={setTitle}
              onBodyChange={setBody}
              onCancel={() => setPasteOpen(false)}
              onSubmit={(event) => void paste(event)}
            />
          )}
          <MaterialsMetrics
            ready={ready}
            attention={attention}
            canvasSummary={canvasSummary}
          />
          <div className="materials-layout">
            <SourceInventory
              items={items}
              total={total}
              selected={selected}
              canvasResources={canvasResources}
              canvasResourceTotal={canvasResourceTotal}
              selectedCanvasResource={selectedCanvasResource}
              unavailableResources={unavailableResources}
              loading={loading}
              status={status}
              searchInput={searchInput}
              onStatusChange={setStatus}
              onSearchInputChange={setSearchInput}
              onSelectMaterial={(id) => {
                setSelected(id);
                setSelectedCanvasResource(null);
              }}
              onSelectCanvasResource={(id) => {
                setSelected(null);
                setSelectedCanvasResource(id);
              }}
              onLoadMoreMaterials={loadMoreMaterials}
              onLoadMoreCanvasResources={loadMoreCanvasResources}
            />
            <MaterialInspector
              courseId={course.id}
              selectedMaterial={selectedMaterial}
              selectedResource={selectedResource}
              materialResource={materialResource}
              passages={passages}
              passageTotal={passageTotal}
              passageId={passageId}
              conceptTitle={conceptTitle}
              conceptSummary={conceptSummary}
              saving={saving}
              onPassageSelect={setPassageId}
              onLoadMorePassages={loadMorePassages}
              onConceptTitleChange={setConceptTitle}
              onConceptSummaryChange={setConceptSummary}
              onCreateConcept={(event) => void createConcept(event)}
            />
          </div>
          {canvasSummary?.linked && (
            <CanvasModulesPanel
              key={`${course.id}-${revision}`}
              courseId={course.id}
            />
          )}
        </>
      )}
    </>
  );
}
