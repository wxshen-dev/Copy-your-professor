import {
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  useSyncExternalStore,
} from "react";
import { activitySummary, SubmissionBadge } from "./SubmissionDetails";
import { WeekNavigator } from "./WeekNavigator";
import { weeklyAction, weeklyTiming } from "./weeklyAction";
import { canFilter, clearFacets, countFacets } from "./MaterialFilters";
import {
  CategoryMenu,
  type CategoryAction,
  PurposeDetails,
} from "./PurposeDetails";
import { FullName } from "../../shared/ui/FullName";
import {
  ArrowLeft,
  SlidersHorizontal,
  ChevronRight,
  File,
  Folder,
  Search,
  X,
  ArrowDownAZ,
  LockKeyhole,
} from "lucide-react";
import type {
  LibraryPage,
  LibraryQuery,
  LibrarySource,
} from "../../shared/api";
import {
  categoryIcons,
  childPurposeLabel,
  formatOf,
  origins,
  sourceKey,
  statuses,
} from "./libraryLabels";

const views = {
  week: ["This week", "Week"],
  category: ["By purpose", "Purpose"],
  module: ["By module", "Module"],
  work: ["Submissions", "Work"],
  all: ["All materials", "All"],
} as const;

const wideDirectory = window.matchMedia("(min-width: 1320px)");
function subscribeDirectory(listener: () => void) {
  wideDirectory.addEventListener("change", listener);
  return () => wideDirectory.removeEventListener("change", listener);
}

type Props = {
  page: LibraryPage | null;
  query: LibraryQuery;
  loading: boolean;
  selected: LibrarySource | null;
  onQuery: (patch: Partial<LibraryQuery>) => void;
  onSelect: (source: LibrarySource) => void;
  onReset: () => void;
  onFilters: () => void;
  onManage: (action: CategoryAction) => void;
};

function hasSubgroups(group: LibraryPage["groups"][number]) {
  return group.children.length > 1;
}

function Pager({
  offset,
  limit,
  total,
  onMove,
}: {
  offset: number;
  limit: number;
  total: number;
  onMove: (offset: number) => void;
}) {
  if (total <= limit) return null;
  return (
    <div className="library-pages">
      <button
        disabled={!offset}
        onClick={() => onMove(Math.max(0, offset - limit))}
      >
        Previous
      </button>
      <span>
        {offset + 1}–{Math.min(offset + limit, total)} of {total}
      </span>
      <button
        disabled={offset + limit >= total}
        onClick={() => onMove(offset + limit)}
      >
        Next
      </button>
    </div>
  );
}

export function SourceInventory({
  page,
  query,
  loading,
  selected,
  onQuery,
  onSelect,
  onReset,
  onFilters,
  onManage,
}: Props) {
  const [input, setInput] = useState(query.search);
  const list = useRef<HTMLDivElement>(null);
  const folders = useRef<HTMLDivElement>(null);
  const previous = useRef<{
    key: string;
    detail: LibraryQuery["detail"];
    scroll: number;
  }>({ key: "", detail: 0, scroll: 0 });
  const [openPurpose, setOpenPurpose] = useState<string | null>(null);
  const [showParents, setShowParents] = useState(false);
  const focus = useRef<"start" | "back" | null>(null);
  const active = page?.groups.find((g) => g.key === page.active);
  const wide = useSyncExternalStore(
    subscribeDirectory,
    () => wideDirectory.matches,
  );
  const categories = query.view === "category";
  const expandedKey = openPurpose ?? (wide ? active?.key : "");
  const facetCount = countFacets(query);
  const filtering = facetCount > 0 || !!query.search;
  const work = query.view === "work";
  const week = query.view === "week";
  const directoryTitle = work
    ? "Submission status"
    : categories
      ? "Purpose groups"
      : "Modules";
  // When a filter leaves one status and the identical online roll-up,
  // present the files directly instead of two links to the same list.
  const sameOnlineGroup =
    work &&
    page?.groups.length === 2 &&
    page.groups[1].key === "All online work" &&
    page.groups[0].count === page.groups[1].count;
  const grouped = categories
    ? !!page &&
      (wide ||
        (page.matched > 0 && !filtering) ||
        page.groups.filter((g) => g.count).length > 1 ||
        page.groups.some(hasSubgroups))
    : query.view !== "all" && !sameOnlineGroup && (page?.group_count ?? 0) > 1;
  const fileSet = page?.items.map(sourceKey).join("-");
  const directory = grouped && (!query.group || (categories && showParents));
  useEffect(() => {
    if (!categories || !grouped) {
      setOpenPurpose(null);
      setShowParents(false);
    }
  }, [categories, grouped]);
  useEffect(() => setInput(query.search), [query.search]);
  useEffect(() => {
    if (input.trim() === query.search) return;
    const id = setTimeout(() => onQuery({ search: input.trim() }), 250);
    return () => clearTimeout(id);
  }, [input, query.search, onQuery]);
  useLayoutEffect(() => {
    if (!showParents) return;
    const nav = folders.current;
    if (!nav) return;
    nav.scrollTop = previous.current.scroll;
    const parent = nav.querySelector<HTMLButtonElement>(
      '.directory-link[data-key="' + previous.current.key + '"]',
    );
    const child = parent?.parentElement?.querySelector<HTMLButtonElement>(
      '[data-detail="' + previous.current.detail + '"]',
    );
    (child ?? parent)?.focus({ preventScroll: true });
  }, [showParents]);
  useEffect(() => {
    if (!page) return;
    if (list.current) list.current.scrollTop = 0;
    const nav = folders.current;
    if (focus.current === "back" && nav) {
      nav.scrollTop = previous.current.scroll;
      Array.from(nav.querySelectorAll<HTMLButtonElement>(".directory-link"))
        .find((el) => el.dataset.key === previous.current.key)
        ?.focus({ preventScroll: true });
    } else if (focus.current === "start") {
      const area = list.current?.offsetWidth ? list.current : null;
      area
        ?.querySelector<HTMLButtonElement>("button:not(:disabled)")
        ?.focus({ preventScroll: true });
    } else if (!query.group && nav) nav.scrollTop = 0;
    focus.current = null;
  }, [page]);
  const detail = active?.children.find((c) => c.id === page?.detail);
  const count = detail?.count ?? active?.count ?? 0;
  function chooseGroup(key: string, id: LibraryQuery["detail"] = 0) {
    previous.current = { key, detail: id, scroll: folders.current!.scrollTop };
    setShowParents(false);
    if (
      categories &&
      key === page?.active &&
      id === page.detail &&
      !loading &&
      (wide || query.group)
    ) {
      if (!wide)
        requestAnimationFrame(() => {
          const rows = list.current;
          (
            rows?.querySelector<HTMLButtonElement>(".selected") ??
            rows?.querySelector<HTMLButtonElement>("button")
          )?.focus();
        });
      return;
    }
    if (!wide) focus.current = "start";
    onQuery({ group: key, detail: id, group_offset: query.group_offset });
  }
  return (
    <section className="inventory" aria-label="Library">
      <div
        className="inventory-header"
        hidden={
          page?.total === 0 &&
          !page.page_asset_count &&
          !page.module_count &&
          !work &&
          !week &&
          !filtering
        }
      >
        <div
          className="library-tabs"
          role="group"
          aria-label="Organize sources"
        >
          {(Object.keys(views) as LibraryQuery["view"][]).map((view) =>
            (view === "module" && !page?.module_count) ||
            (view === "work" && !work && !page?.work_count) ? null : (
              <button
                key={view}
                aria-label={views[view][0]}
                aria-pressed={query.view === view}
                onClick={() =>
                  onQuery(
                    view === "work" || work || view === "week" || week
                      ? {
                          view,
                          sort:
                            view === "work" || view === "week"
                              ? "due"
                              : "course",
                        }
                      : { view },
                  )
                }
              >
                <span>{views[view][0]}</span>
                <span className="short-view">{views[view][1]}</span>
              </button>
            ),
          )}
        </div>
        <div className="library-tools">
          <div className="library-search">
            <Search size={16} aria-hidden />
            <input
              aria-label="Find material or module"
              placeholder="Search"
              title={
                work ? "Find assignment or module" : "Find material or module"
              }
              value={input}
              maxLength={200}
              onChange={(e) => setInput(e.target.value)}
            />
            {input && (
              <button aria-label="Clear search" onClick={() => setInput("")}>
                <X size={15} />
              </button>
            )}
          </div>
          {facetCount > 0 && (
            <button
              className="reset-facets"
              title="Clear filters"
              aria-label="Clear active filters"
              onClick={() => onQuery(clearFacets)}
            >
              <X size={15} />
            </button>
          )}
          {page && canFilter(page, query) && (
            <button
              className="facets-button"
              onClick={onFilters}
              aria-pressed={facetCount > 0}
              aria-haspopup="dialog"
            >
              <SlidersHorizontal size={15} /> Filters
              {facetCount > 0 ? " (" + facetCount + ")" : ""}
            </button>
          )}
          <label
            className="library-sort"
            hidden={page?.total === 1}
            data-custom={query.sort !== (work || week ? "due" : "course")}
            title="Sort sources"
          >
            <ArrowDownAZ size={16} aria-hidden />
            <select
              aria-label="Sort sources"
              value={query.sort}
              onChange={(e) =>
                onQuery({
                  sort: e.target.value as LibraryQuery["sort"],
                  detail: page?.detail ?? 0,
                  group: query.group,
                  group_offset: query.group_offset,
                })
              }
            >
              <option value="due">Due date</option>
              <option value="course">Course order</option>
              <option value="title">Title A–Z</option>
              <option value="recent">Recently added</option>
            </select>
          </label>
        </div>
      </div>
      {grouped && page && (
        <nav
          className={"directory-pane" + (directory ? "" : " in-group")}
          data-view={query.view}
          aria-label={directoryTitle}
        >
          <div className="directory-caption">
            {directoryTitle}
            {categories && <CategoryMenu open={onManage} />}
          </div>
          <div
            className="folder-scroll motion-fade"
            ref={folders}
            key={query.view}
          >
            {page?.groups.map((group, i) => {
              const isModule = group.key.startsWith("module-");
              const expandable = categories && hasSubgroups(group);
              const expanded = expandable && expandedKey === group.key;
              const current = active?.key === group.key;
              const Icon = isModule
                ? Folder
                : (categoryIcons[group.key] ?? Folder);
              return (
                <div key={group.key} className="library-group">
                  {work && group.key === "All online work" && (
                    <div className="unfiled">Across statuses</div>
                  )}
                  {query.view === "module" &&
                    !isModule &&
                    (i === 0 ||
                      page.groups[i - 1].key.startsWith("module-")) && (
                      <div className="unfiled">Outside modules</div>
                    )}
                  <button
                    className="directory-link"
                    title={group.title}
                    aria-current={
                      current && (wide || !categories) ? "true" : undefined
                    }
                    aria-expanded={expandable ? expanded : undefined}
                    aria-controls={
                      expanded ? "purpose-" + group.key : undefined
                    }
                    disabled={!group.count}
                    data-key={group.key}
                    onClick={(event) => {
                      if (categories) {
                        setOpenPurpose(expanded ? "" : group.key);
                        if (expandable) {
                          const branch = event.currentTarget.parentElement!;
                          requestAnimationFrame(() => {
                            const nav = folders.current;
                            if (!nav) return;
                            const box = branch.getBoundingClientRect();
                            const bounds = nav.getBoundingClientRect();
                            nav.scrollTop += Math.min(
                              box.top - bounds.top,
                              Math.max(0, box.bottom - bounds.bottom),
                            );
                          });
                          if (!wide) return;
                        }
                      }
                      chooseGroup(group.key);
                    }}
                  >
                    <Icon size={18} aria-hidden />
                    <strong className="indicator-label">{group.title}</strong>

                    <span>{group.count}</span>
                    <ChevronRight size={16} aria-hidden />
                  </button>
                  {expanded && (
                    <PurposeDetails
                      group={group}
                      detail={current ? page.detail : 0}
                      showAll={!wide}
                      choose={(id) => chooseGroup(group.key, id)}
                    />
                  )}
                </div>
              );
            })}
          </div>
          <Pager
            total={page.group_count}
            offset={query.group_offset}
            limit={100}
            onMove={(group_offset) => {
              onQuery({ group_offset });
            }}
          />
        </nav>
      )}
      <div
        className={"file-pane" + (directory ? " at-root" : "")}
        data-empty={page?.matched === 0 && !selected}
        data-single={
          grouped &&
          !categories &&
          active?.count === 1 &&
          selected &&
          page?.items.some((x) => sourceKey(x) === sourceKey(selected))
            ? "true"
            : undefined
        }
      >
        {week && page?.week_start && (
          <WeekNavigator
            start={page.week_start}
            offset={query.week_offset}
            move={(week_offset) => onQuery({ week_offset })}
          />
        )}
        {!week && query.view !== "all" && active && (
          <div className="directory-path">
            {grouped && (
              <button
                onClick={() => {
                  if (categories) {
                    setShowParents(true);
                    return;
                  }
                  focus.current = "back";
                  onQuery({ group_offset: query.group_offset });
                }}
              >
                <ArrowLeft size={15} />
                {work
                  ? "All statuses"
                  : categories
                    ? "Purposes"
                    : "All modules"}
              </button>
            )}
            <FullName
              key={active.key}
              name={
                detail
                  ? childPurposeLabel(active.title, detail.title)
                  : active.title
              }
            />
            <span>{count}</span>
          </div>
        )}
        <div ref={list} className="library-scroll" aria-busy={loading}>
          {loading && (
            <div className="library-loading" role="status">
              Loading materials…
            </div>
          )}
          {!loading && page && !page.matched && (
            <div className="library-empty">
              <Folder size={25} />
              <strong>
                {filtering
                  ? "No matches"
                  : work
                    ? "No submission records"
                    : week
                      ? query.week_offset === 0
                        ? "No materials scheduled this week"
                        : "No materials scheduled for these dates"
                      : "Your library is empty"}
              </strong>
              {filtering ? (
                <button onClick={onReset}>Clear filters</button>
              ) : week ? (
                <button
                  onClick={() => onQuery({ view: "all", sort: "course" })}
                >
                  Browse all materials
                </button>
              ) : (
                <p>
                  {work
                    ? "Check submissions for this course."
                    : "Upload a file or import a course from Canvas in Settings."}
                </p>
              )}
            </div>
          )}

          <div className="library-group motion-slide" key={fileSet}>
            {page?.items.map((item) => {
              const action = week ? weeklyAction(item) : null;
              const ItemIcon =
                action?.icon ?? categoryIcons[item.category] ?? File;
              const chosen =
                selected && sourceKey(selected) === sourceKey(item);
              const meta =
                query.view === "module"
                  ? item.category
                  : [...new Set(item.modules)].join(" · ") || formatOf(item);
              const showPurpose =
                item.purpose &&
                (query.view === "all" ||
                  (categories &&
                    active &&
                    hasSubgroups(active) &&
                    !detail &&
                    item.purpose !== active.title));
              return (
                <button
                  key={sourceKey(item)}
                  title={item.title}
                  className={"inventory-row" + (chosen ? " selected" : "")}
                  aria-pressed={!!chosen}
                  onClick={() => onSelect(item)}
                >
                  <ItemIcon size={16} aria-hidden />
                  <span className="source-name">
                    <strong>{item.title}</strong>
                    <small>
                      {item.pending_review && (
                        <span className="pending-category">
                          Tag suggested ·{" "}
                        </span>
                      )}
                      {showPurpose &&
                        !item.submission_state &&
                        item.purpose + " \u00b7 "}
                      {action ? (
                        <>
                          <b className="week-action">{action.label}</b>
                          {" · "}
                          {weeklyTiming(item)}
                        </>
                      ) : item.submission_state ? (
                        activitySummary(
                          item,
                          active?.key,
                          showPurpose ? item.purpose : null,
                        )
                      ) : (
                        [origins[item.origin], meta].join(" \u00b7 ")
                      )}
                      {item.file_count > 0 &&
                        " \u00b7 " +
                          item.file_count +
                          (item.file_count === 1 ? " file" : " files")}
                      {item.related_locked && " \u00b7 Restricted link"}
                      {item.locked &&
                      !item.related_locked &&
                      item.status !== "needs_access"
                        ? " · Locked"
                        : ""}
                    </small>
                  </span>
                  {item.submission_state &&
                  (work || item.submission_state !== "no_online") ? (
                    <SubmissionBadge
                      source={item}
                      group={action?.label ?? active?.key}
                    />
                  ) : (
                    item.status !== "ready" &&
                    item.status !== "saved" && (
                      <span className={"status-chip " + item.status}>
                        {item.status === "needs_access" && (
                          <LockKeyhole size={11} />
                        )}
                        {item.status === "discovered" && item.html_url
                          ? "Canvas only"
                          : statuses[item.status]}
                      </span>
                    )
                  )}
                </button>
              );
            })}
          </div>
        </div>
        {page && (
          <Pager
            total={count}
            limit={page.limit}
            offset={page.offset}
            onMove={(offset) => {
              focus.current = "start";
              onQuery({
                offset,
                detail: page.detail,
                group: page.active,
                group_offset: query.group_offset,
              });
            }}
          />
        )}
      </div>
    </section>
  );
}
