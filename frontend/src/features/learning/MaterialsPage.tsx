import { useLanguage } from "../../shared/ui/Language";
import { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router";
import { Tags, Upload, ListChecks, RefreshCw } from "lucide-react";
import {
  api,
  type CanvasSummary,
  type Course,
  type LibraryPage,
  type LibraryQuery,
  type LibrarySource,
  type Material,
} from "../../shared/api";
import { Heading, CourseNeeded } from "./components";
import { MaterialsMetrics } from "./MaterialsMetrics";
import { SourceInventory } from "./SourceInventory";
import { MaterialInspector } from "./MaterialInspector";
import { sourceKey } from "./libraryLabels";
import { CategoryDialog, type CategoryPanel } from "./CategoryDialog";
import { clearFacets, MaterialFilters } from "./MaterialFilters";
import "./learning.css";
import "./library.css";
import "./categories.css";

const initial: LibraryQuery = {
  view: "category",
  week_offset: 0,
  detail: 0,
  group: "",
  search: "",
  ...clearFacets,
  sort: "course",
  offset: 0,
  group_offset: 0,
};
const small = window.matchMedia("(max-width: 939px)");

function linkedSource(m: Material): LibrarySource {
  return {
    source_key: null,
    resource_type: null,
    file_format: null,
    purpose_id: null,
    purpose: null,
    purpose_origin: null,
    purpose_locked: false,
    family_only: null,
    family: null,
    family_label: null,
    pending_review: false,
    material_id: m.id,
    resource_id: null,
    item_id: null,
    title: m.title,
    source_kind: m.source_kind,
    status: m.status,
    origin: m.source_kind === "lecture_transcript" ? "classroom" : m.origin,
    category: m.origin === "canvas" ? "Canvas HTML" : "Local source",
    modules: m.canvas_modules,
    html_url: m.canvas_url,
    locked: false,
    file_count: 0,
    activity_kind: null,
    submission_rule: null,
    grading_type: null,
    grading_note: null,
    grade_recorded: null,
    instruction_excerpt: null,
    points_possible: null,
    related_url: null,
    related_locked: false,
    submission_types: null,
    submission_state: null,
    submitted_at: null,
    checked_at: null,
    submission_late: null,
    submission_locked: null,
    due_at: null,
    byte_size: m.byte_size,
    error: m.processing_error,
  };
}

export function MaterialsPage({ course }: { course: Course | null }) {
  const { t } = useLanguage();

  if (!course)
    return (
      <>
        <Heading title={t("Materials", "课程资料")} />
        <CourseNeeded />
      </>
    );
  return <Library course={course} />;
}

function Library({ course }: { course: Course }) {
  const { t } = useLanguage();

  const viewKey = "saidtwice-library-view-" + course.id;
  const [params, setParams] = useSearchParams();
  const requested = Number(params.get("material")) || null;
  const anchor = Number(params.get("passage")) || null;
  const [panel, setPanel] = useState<CategoryPanel | "filters" | null>(null);
  const [page, setPage] = useState<LibraryPage | null>(null);
  const [query, setQuery] = useState<LibraryQuery>(() => {
    const view =
      params.get("view") ??
      sessionStorage.getItem(viewKey) ??
      sessionStorage.getItem("cyp-library-view-" + course.id);
    if (view === "work" || view === "week")
      return { ...initial, view, sort: "due" };
    // Old source-directory links and saved views now open the full inventory.
    if (view === "source" || view === "type")
      return { ...initial, view: "all" };
    return view === "module" || view === "all" ? { ...initial, view } : initial;
  });
  const [summary, setSummary] = useState<CanvasSummary | null>(null);
  const [selected, setSelected] = useState<LibrarySource | null>(null);
  const [compact, setCompact] = useState(small.matches);
  const [showDetails, setShowDetails] = useState(!!requested);
  const [revision, setRevision] = useState(0);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<"sync" | "save" | "check" | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const file = useRef<HTMLInputElement>(null);
  const id = course.id;
  const activeGroup = page?.groups.find((group) => group.key === page.active);

  useEffect(() => {
    const resize = () => setCompact(small.matches);
    small.addEventListener("change", resize);
    return () => small.removeEventListener("change", resize);
  }, []);
  useEffect(() => {
    let live = true;
    api
      .canvasSummary(id)
      .then((result) => live && setSummary(result))
      .catch((e) => live && setError(e.message));
    return () => {
      live = false;
    };
  }, [id, revision]);
  useEffect(() => {
    const controller = new AbortController();
    const signal = controller.signal;
    setLoading(true);
    api
      .library(
        id,
        requested ? { ...query, focus_id: requested } : query,
        signal,
      )
      .then(async (result) => {
        if (signal.aborted) return;
        if (query.view === "module" && !result.module_count) {
          sessionStorage.removeItem(viewKey);
          setQuery({
            ...query,
            view: "category",
            group: "",
            offset: 0,
            group_offset: 0,
          });
          return;
        }
        setPage(result);
        let source = result.items[0] ?? null;
        if (requested) {
          source =
            result.items.find((item) => item.material_id === requested) ??
            result.focused ??
            linkedSource(await api.material(id, requested));
        }
        if (!signal.aborted)
          setSelected((current) =>
            !requested && current
              ? (result.items.find(
                  (row) => sourceKey(row) === sourceKey(current),
                ) ?? source)
              : source,
          );
      })
      .catch((e) => {
        if (!signal.aborted) {
          setError(e.message);
          setSelected(null);
          setPage(null);
        }
      })
      .finally(() => {
        if (!signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [id, query, revision, requested, viewKey]);

  const change = useCallback(
    (patch: Partial<LibraryQuery>) => {
      if (patch.view) sessionStorage.setItem(viewKey, patch.view);
      if (requested || (patch.view && params.has("view")))
        setParams({}, { replace: true });
      setError("");
      setNotice("");
      setShowDetails(false);
      setQuery((prev) => ({
        ...prev,
        ...(patch.view ? { week_offset: 0 } : {}),
        // Deadline applies to both views. Never leave invisible filters active.
        ...(patch.view && (patch.view === "work") !== (prev.view === "work")
          ? { ...clearFacets, deadline: prev.deadline }
          : {}),
        offset: 0,
        group_offset: 0,
        group: "",
        detail: 0,
        ...patch,
      }));
    },
    [requested, params, setParams, viewKey],
  );

  function select(item: LibrarySource) {
    setSelected(item);
    setShowDetails(true);
  }

  async function importSource(upload: File) {
    setBusy("save");
    setError("");
    setNotice("");
    try {
      const m = await api.uploadMaterial(id, upload);
      setQuery({ ...initial, view: "all", sort: "recent" });
      setParams({ material: String(m.id) }, { replace: true });
      setShowDetails(true);
      setNotice(
        m.status === "ready" || m.status === "saved" || m.source_kind === "pdf"
          ? "Added to your materials."
          : "Saved. Preview unavailable.",
      );
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(null);
    }
  }

  async function checkSubmissions() {
    setBusy("check");
    setError("");
    setNotice("");
    try {
      await api.refreshSubmissions(id);
      setQuery((current) => ({ ...current }));
    } catch {
      setError(
        t(
          "Couldn’t check submissions. Check Canvas for your latest status.",
          "无法核对提交情况，请查看 Canvas。",
        ),
      );
    } finally {
      setBusy(null);
    }
  }

  async function sync() {
    setBusy("sync");
    setError("");
    setNotice("");
    try {
      await api.canvasSync(id);
      setRevision((n) => n + 1);
    } catch {
      setError(
        t(
          "Couldn’t sync materials. Check the Canvas connection in Settings and try again.",
          "同步失败，请在设置里检查 Canvas 连接后重试。",
        ),
      );
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="source-library motion-fade">
      <Heading
        course={course}
        title={t("Materials", "课程资料")}
        subtitle={
          <MaterialsMetrics
            page={page}
            summary={summary}
            work={query.view === "work"}
          />
        }
        action={
          <div className="heading-actions">
            {!!page?.review_count && (
              <button
                className="link-button"
                disabled={!!busy}
                onClick={() => setPanel("review")}
              >
                <Tags size={14} /> {t("Review suggestions (", "复核建议（")}
                {page.review_count})
              </button>
            )}
            {query.view === "work" && summary?.linked ? (
              <button
                className="primary"
                disabled={!!busy}
                onClick={() => void checkSubmissions()}
              >
                <ListChecks size={14} />
                {busy === "check"
                  ? t("Checking...", "检查中…")
                  : t("Check submissions", "检查提交情况")}
              </button>
            ) : (
              <>
                <input
                  type="file"
                  hidden
                  ref={file}
                  accept=".pdf,.txt,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.csv,.tsv,.odt,.ods,.odp,.jpg,.png,.gif,.jpeg"
                  onChange={(e) => {
                    const chosen = e.target.files?.[0];
                    e.target.value = "";
                    if (chosen) void importSource(chosen);
                  }}
                />
                <button
                  className="link-button"
                  disabled={!!busy}
                  onClick={() => file.current?.click()}
                >
                  <Upload size={14} />
                  {t("Upload files", "上传文件")}
                </button>
              </>
            )}
            {summary?.linked && query.view !== "work" && (
              <button
                className="primary"
                disabled={!!busy}
                onClick={() => void sync()}
              >
                <RefreshCw size={14} />
                {busy === "sync"
                  ? t("Syncing…", "同步中…")
                  : t("Sync Canvas", "同步 Canvas")}
              </button>
            )}
          </div>
        }
      />
      {!error &&
        !busy &&
        query.view !== "work" &&
        summary?.last_sync?.sync_failed && (
          <div className="error-banner" role="alert">
            {t(
              "Canvas couldn’t finish syncing. Try Sync Canvas again.",
              "Canvas 同步中断，请重试。",
            )}
          </div>
        )}
      {error && (
        <div className="error-banner" role="alert">
          {error}
          {!page && (
            <button onClick={() => change(initial)}>
              {t("Reset view", "重置视图")}
            </button>
          )}
        </div>
      )}
      {notice && (
        <div className="learning-notice" role="status">
          {notice}
        </div>
      )}
      <div className="materials-layout panel">
        <SourceInventory
          page={page}
          query={query}
          loading={loading}
          selected={selected}
          onSelect={select}
          onFilters={() => setPanel("filters")}
          onManage={setPanel}
          onQuery={change}
          onReset={() => change({ ...clearFacets, search: "" })}
        />
        {selected && (!compact || showDetails) ? (
          <MaterialInspector
            key={sourceKey(selected) + ":" + (anchor ?? "") + ":" + revision}
            courseId={id}
            onCategory={() => setPanel("assign")}
            source={selected}
            visibleModule={
              !compact &&
              selected.item_id &&
              activeGroup &&
              activeGroup.count > 1
                ? activeGroup.title
                : undefined
            }
            onSaved={() =>
              setQuery((prev) => ({
                ...prev,
                group: page?.active ?? prev.group,
              }))
            }
            anchor={selected.material_id === requested ? anchor : null}
            compact={compact}
            onClose={() => {
              if (anchor) setParams({}, { replace: true });
              setShowDetails(false);
            }}
          />
        ) : (
          !compact &&
          !!page?.matched && (
            <aside className="library-empty">
              {loading
                ? t("Loading details…", "加载详情中…")
                : t("Choose a material to preview.", "选择一份资料预览。")}
            </aside>
          )
        )}
      </div>
      {panel === "filters" && page && (
        <MaterialFilters
          query={query}
          page={page}
          apply={change}
          onClose={() => setPanel(null)}
        />
      )}
      {panel && panel !== "filters" && page && (
        <CategoryDialog
          courseId={id}
          panel={panel}
          source={selected}
          onClose={() => setPanel(null)}
          onUpdate={(assigned) => {
            if (assigned && compact && !requested) setShowDetails(false);
            setQuery((prev) => ({ ...prev }));
          }}
        />
      )}
    </div>
  );
}
