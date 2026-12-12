import { useEffect, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router";
import { api, type Attempt, type CanvasModule, type CanvasModuleItem, type CanvasResource, type CanvasSummary, type Concept, type Course, type Material, type Passage } from "./api";
import "./learning.css";

function Heading({ eyebrow, title, subtitle, action }: { eyebrow: string; title: string; subtitle: string; action?: React.ReactNode }) {
  return <div className="page-heading"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{subtitle}</p></div>{action}</div>;
}

function CourseNeeded() {
  return <section className="panel learning-empty"><h2>Choose a course first</h2><p>Materials, concepts and study records belong to a specific course.</p><Link className="link-button" to="/courses">Open courses</Link></section>;
}

function Locator({ kind, index }: {kind: string; index: number}) {
  return <span className="source-locator">{kind === "pdf_page" ? `PDF viewer page ${index}` : `Paragraph ${index}`}</span>;
}

export function MaterialsPage({course}: {course: Course | null}) {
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
  const [canvasSummary, setCanvasSummary] = useState<CanvasSummary | null>(null);
  const [canvasResources, setCanvasResources] = useState<CanvasResource[]>([]);
  const [canvasResourceTotal, setCanvasResourceTotal] = useState(0);
  const [selectedCanvasResource, setSelectedCanvasResource] = useState<number | null>(null);
  const selectedMaterial = items.find(item => item.id === selected) ?? null;
  const selectedResource = canvasResources.find(item => item.id === selectedCanvasResource) ?? null;
  const materialResource = canvasResources.find(item => item.material_id === selected) ?? null;
  const unavailableResources = canvasResources.filter(item => !item.material_id && (!search || item.title.toLowerCase().includes(search.toLowerCase())) && (!status || status === item.status));

  useEffect(() => { const timer = window.setTimeout(() => setSearch(searchInput.trim()), 250); return () => window.clearTimeout(timer); }, [searchInput]);

  useEffect(() => {
    if (!course) return;
    let live = true;
    setLoading(true); setError("");
    api.materials(course.id, search, status === "needs_access" || status === "discovered" ? "" : status).then(page => {
      if (!live) return;
      setItems(page.items); setTotal(page.total); setReady(page.ready); setAttention(page.needs_attention);
      setSelected(current => page.items.some(item => item.id === current) ? current : (page.items[0]?.id ?? null));
    }).catch(issue => live && setError((issue as Error).message)).finally(() => live && setLoading(false));
    return () => { live = false; };
  }, [course?.id, search, status, revision]);
  useEffect(() => {
    if (!course || !selected) { setPassages([]); setPassageTotal(0); return; }
    let live = true;
    api.passages(course.id, selected).then(page => { if (live) { setPassages(page.items); setPassageTotal(page.total); setPassageId(page.items[0]?.id ?? null); } }).catch(issue => live && setError((issue as Error).message));
    return () => { live = false; };
  }, [course?.id, selected, revision]);
  useEffect(() => { if (!course) return; let live = true; api.canvasSummary(course.id).then(value => live && setCanvasSummary(value)).catch(issue => live && setError((issue as Error).message)); api.canvasResources(course.id, 0, 100).then(page => {if (live) {setCanvasResources(page.items); setCanvasResourceTotal(page.total);}}).catch(issue => live && setError((issue as Error).message)); return () => {live = false;}; }, [course?.id, revision]);

  async function upload(file?: File) {
    if (!course || !file) return;
    setSaving(true); setError(""); setNotice("");
    try { const material = await api.uploadMaterial(course.id, file); setSearch(""); setSearchInput(""); setStatus(""); setSelected(material.id); setRevision(n => n + 1); setNotice(material.status === "ready" ? "Source imported. Open a passage to create a concept." : `Import needs attention: ${material.processing_error ?? material.status}`); }
    catch (issue) { setError((issue as Error).message); }
    finally { setSaving(false); }
  }
  async function paste(event: FormEvent) {
    event.preventDefault(); if (!course) return;
    setSaving(true); setError(""); setNotice("");
    try { const material = await api.createTextMaterial(course.id, title, body); setPasteOpen(false); setTitle(""); setBody(""); setSearch(""); setSearchInput(""); setStatus(""); setSelected(material.id); setRevision(n => n + 1); setNotice("Text imported with paragraph anchors."); }
    catch (issue) { setError((issue as Error).message); }
    finally { setSaving(false); }
  }
  async function createConcept(event: FormEvent) {
    event.preventDefault(); if (!course || !passageId) return;
    setSaving(true); setError(""); setNotice("");
    try { const concept = await api.createConcept(course.id, {title: conceptTitle, summary: conceptSummary, source_passage_id: passageId}); setConceptTitle(""); setConceptSummary(""); setNotice(`Concept “${concept.title}” saved with its source. A recall task is now on Today.`); }
    catch (issue) { setError((issue as Error).message); }
    finally { setSaving(false); }
  }
  async function loadMoreMaterials() { if (!course) return; setError(""); try { const page = await api.materials(course.id, search, status === "needs_access" || status === "discovered" ? "" : status, items.length); setItems(current => [...current, ...page.items]); } catch (issue) {setError((issue as Error).message);} }
  async function loadMoreCanvasResources() { if (!course) return; setError(""); try {const page = await api.canvasResources(course.id, canvasResources.length, 100); setCanvasResources(current => [...current, ...page.items]);} catch (issue) {setError((issue as Error).message);} }
  async function syncCanvas() {if (!course) return; setSyncing(true); setError(""); setNotice(""); try {const run = await api.canvasSync(course.id); setNotice(`Canvas sync ${run.status === "completed" ? "completed" : "finished with attention needed"}. ${run.ready_count} ready; ${run.attention_count} need attention.`); setRevision(value => value + 1);} catch (issue) {setError((issue as Error).message);} finally {setSyncing(false);}}
  async function loadMorePassages() { if (!course || !selected) return; setError(""); try {const page = await api.passages(course.id, selected, passages.length); setPassages(current => [...current, ...page.items]);} catch (issue) {setError((issue as Error).message);} }
  return <>
    <Heading eyebrow={`${course?.code || "COURSE"} / SOURCE LIBRARY`} title="Materials" subtitle="Canvas and local sources, organized by course module." action={course && <div className="heading-actions"><label className="link-button file-action">Upload files<input type="file" accept=".pdf,.txt,application/pdf,text/plain" disabled={saving} onChange={event => { void upload(event.target.files?.[0]); event.target.value = ""; }} /></label><button onClick={() => setPasteOpen(!pasteOpen)}>Paste text</button>{canvasSummary?.linked && <button className="primary" disabled={syncing} onClick={() => void syncCanvas()}>{syncing ? "Syncing…" : "Sync Canvas"}</button>}</div>} />
    {!course ? <CourseNeeded /> : <>
      {error && <div className="error-banner" role="alert">{error} <button onClick={() => setRevision(n => n + 1)}>Retry</button></div>}
      {notice && <div className="learning-notice" role="status">{notice}</div>}
      {pasteOpen && <form className="panel paste-form" onSubmit={event => void paste(event)}><h3>Add text source</h3><label>Title<input required maxLength={240} value={title} onChange={event => setTitle(event.target.value)} /></label><label>Source text<textarea required rows={6} value={body} onChange={event => setBody(event.target.value)} placeholder="Paste course material here. Blank lines separate paragraphs." /></label><div className="heading-actions"><button type="button" onClick={() => setPasteOpen(false)}>Cancel</button><button className="primary" disabled={saving || !title.trim() || !body.trim()}>Save source</button></div></form>}
      <div className="materials-metrics"><div className="panel"><small>Ready</small><strong>{ready}</strong><span>Parsed and searchable</span></div><div className="panel"><small>Needs attention</small><strong>{attention + (canvasSummary?.last_sync?.attention_count ?? 0)}</strong><span>Extraction or access needs review</span></div><div className="panel"><small>Last sync</small><strong>{canvasSummary?.last_sync ? new Date(canvasSummary.last_sync.created_at).toLocaleDateString() : canvasSummary?.linked ? "Not run" : "Not connected"}</strong><span>{canvasSummary?.last_sync ? `${canvasSummary.last_sync.status === "completed" ? "Complete" : canvasSummary.last_sync.status === "partial" ? "Partial" : "Metadata only"} · ${canvasSummary.last_sync.resource_count} resources` : "Local sources are available now"}</span></div></div>
      <div className="materials-layout"><section className="panel inventory"><div className="inventory-header"><h3>Source inventory</h3><select aria-label="Filter by status" value={status} onChange={event => setStatus(event.target.value)}><option value="">All</option><option value="ready">Ready</option><option value="needs_access">Needs access</option><option value="discovered">Discovered</option><option value="needs_ocr">Needs OCR</option><option value="failed">Failed</option></select></div><input aria-label="Find material or module" placeholder="Find material or module" value={searchInput} onChange={event => setSearchInput(event.target.value)} /><div className="inventory-head"><span>Material / module</span><span>Origin</span><span>Status</span></div>
      {loading ? <div className="empty-state">Loading sources…</div> : <>
        {status !== "needs_access" && status !== "discovered" && items.map(item => <button key={`material-${item.id}`} className={`inventory-row ${selected === item.id ? "selected" : ""}`} onClick={() => {setSelected(item.id); setSelectedCanvasResource(null);}}><span><strong>{item.title}</strong><small>{item.source_kind === "pdf" ? "PDF" : item.source_kind === "canvas_html" ? "Canvas HTML" : "Text"} · {canvasResources.find(resource => resource.material_id === item.id)?.modules.join(" · ") || item.original_name || "Manual"}</small></span><span>{item.origin === "canvas" ? "Canvas" : "Manual"}</span><span className={`status-chip ${item.status}`}>{item.status === "needs_ocr" ? "Needs OCR" : item.status === "failed" ? "Failed" : "Ready"}</span></button>)}
        {unavailableResources.map(item => <button key={`canvas-${item.id}`} className={`inventory-row ${selectedCanvasResource === item.id ? "selected" : ""}`} onClick={() => {setSelected(null); setSelectedCanvasResource(item.id);}}><span><strong>{item.title}</strong><small>{item.resource_type} · {item.modules.join(" · ") || "No module"}</small></span><span>Canvas</span><span className={`status-chip ${item.status}`}>{item.status === "needs_access" ? "Needs access" : item.status === "discovered" ? "Discovered" : item.status}</span></button>)}
        {(!items.length || status === "needs_access" || status === "discovered") && !unavailableResources.length && <div className="empty-state">No sources match this view. Upload a PDF or text file, or paste course text.</div>}
      </>}
      {total > items.length && status !== "needs_access" && status !== "discovered" && <div className="inventory-foot"><button onClick={() => void loadMoreMaterials()}>Load more sources ({items.length} of {total})</button></div>}
      {canvasResourceTotal > canvasResources.length && <div className="inventory-foot"><button onClick={() => void loadMoreCanvasResources()}>Load more Canvas sources ({canvasResources.length} of {canvasResourceTotal})</button></div>}</section>
      <aside className="material-inspector"><section className="panel"><div className="eyebrow">MATERIAL DETAILS</div>{selectedMaterial ? <><h3>{selectedMaterial.title}</h3><span className={`status-chip ${selectedMaterial.status}`}>{selectedMaterial.status}</span><hr /><p><b>Source:</b> {selectedMaterial.origin === "canvas" ? "Canvas" : "Manual"}</p><p><b>Type:</b> {selectedMaterial.source_kind === "pdf" ? "PDF" : selectedMaterial.source_kind === "canvas_html" ? "Canvas HTML" : "Text"}</p>{materialResource?.modules.length ? <p><b>Module:</b> {materialResource.modules.join(" · ")}</p> : null}<p><b>Size:</b> {selectedMaterial.byte_size.toLocaleString()} bytes</p>{selectedMaterial.processing_error && <p className="form-error">{selectedMaterial.processing_error}</p>}<hr /><h3>Extraction preview</h3><p>{passages.length ? `${passageTotal} anchored passage${passageTotal === 1 ? "" : "s"}.` : "No extractable text. A scanned PDF requires OCR before concepts can be anchored."}</p><a className="link-button" href={`/api/courses/${course.id}/materials/${selectedMaterial.id}/original`} target="_blank" rel="noreferrer">Open original</a>{safeExternalUrl(materialResource?.html_url ?? null) && <a className="link-button" href={safeExternalUrl(materialResource?.html_url ?? null)!} target="_blank" rel="noreferrer">Open in Canvas</a>}</> : selectedResource ? <><h3>{selectedResource.title}</h3><span className={`status-chip ${selectedResource.status}`}>{selectedResource.status === "needs_access" ? "Needs access" : selectedResource.status}</span><hr /><p><b>Source:</b> Canvas</p><p><b>Type:</b> {selectedResource.resource_type}</p><p><b>Module:</b> {selectedResource.modules.join(" · ") || "No module"}</p>{selectedResource.error && <p className="form-error">{selectedResource.error}</p>}<hr /><p>This source is not available for local reading. Use the original Canvas link if you have access.</p>{safeExternalUrl(selectedResource.html_url) && <a className="link-button" href={safeExternalUrl(selectedResource.html_url)!} target="_blank" rel="noreferrer">Open in Canvas</a>}</> : <p>Select a source to inspect it.</p>}</section>
      {selectedMaterial?.status === "ready" && <section className="panel"><h3>Source passages</h3>{passages.map(passage => <button key={passage.id} className={`passage-row ${passageId === passage.id ? "selected" : ""}`} onClick={() => setPassageId(passage.id)}><Locator kind={passage.locator_kind} index={passage.locator_index} /><span>{passage.text.slice(0, 180)}{passage.text.length > 180 ? "…" : ""}</span></button>)}{passageTotal > passages.length && <button onClick={() => void loadMorePassages()}>Load more passages ({passages.length} of {passageTotal})</button>}</section>}
      {selectedMaterial?.status === "ready" && passageId && <form className="panel concept-form" onSubmit={event => void createConcept(event)}><h3>Create source based concept</h3><p>This is your own course interpretation. The selected passage remains linked as evidence.</p><label>Concept title<input required maxLength={240} value={conceptTitle} onChange={event => setConceptTitle(event.target.value)} /></label><label>What it means<textarea required maxLength={4000} rows={3} value={conceptSummary} onChange={event => setConceptSummary(event.target.value)} /></label><button className="primary" disabled={saving || !conceptTitle.trim() || !conceptSummary.trim()}>Save concept</button></form>}
      </aside></div>
      {canvasSummary?.linked && <CanvasModulesPanel key={`${course.id}-${revision}`} courseId={course.id} />}
    </>}
  </>;
}

function safeExternalUrl(value: string | null): string | null { if (!value) return null; try {const url = new URL(value); return url.protocol === "https:" ? url.href : null;} catch {return null;} }

function CanvasModulesPanel({courseId}: {courseId: number}) {
  const [modules, setModules] = useState<CanvasModule[]>([]);
  const [moduleTotal, setModuleTotal] = useState(0);
  const [selected, setSelected] = useState<number | null>(null);
  const [items, setItems] = useState<CanvasModuleItem[]>([]);
  const [itemTotal, setItemTotal] = useState(0);
  const [error, setError] = useState("");
  useEffect(() => {let live = true; api.canvasModules(courseId).then(page => {if (live) {setModules(page.items); setModuleTotal(page.total); setSelected(page.items[0]?.id ?? null);}}).catch(issue => live && setError((issue as Error).message)); return () => {live = false;};}, [courseId]);
  useEffect(() => {if (!selected) return; let live = true; api.canvasModuleItems(courseId, selected).then(page => {if (live) {setItems(page.items); setItemTotal(page.total);}}).catch(issue => live && setError((issue as Error).message)); return () => {live = false;};}, [courseId, selected]);
  async function moreModules() {try {const page = await api.canvasModules(courseId, modules.length); setModules(current => [...current, ...page.items]);} catch (issue) {setError((issue as Error).message);} }
  async function moreItems() {if (!selected) return; try {const page = await api.canvasModuleItems(courseId, selected, items.length); setItems(current => [...current, ...page.items]);} catch (issue) {setError((issue as Error).message);} }
  return <section className="panel canvas-modules-panel"><h3>Canvas modules</h3>{error && <p className="form-error" role="alert">{error}</p>}{modules.length ? <div className="canvas-module-layout"><div>{modules.map(module => <button className={selected === module.id ? "selected" : ""} onClick={() => setSelected(module.id)} key={module.id}>{module.position}. {module.title}</button>)}{moduleTotal > modules.length && <button onClick={() => void moreModules()}>Load more modules</button>}</div><div>{items.map(item => <div className="canvas-module-item" key={item.id}><strong>{item.title}</strong><small>{item.item_type} · {item.status}{item.locked ? " · locked" : ""}</small>{item.material_id && <a href={`/api/courses/${courseId}/materials/${item.material_id}/original`} target="_blank" rel="noreferrer">Open local original ↗</a>}{safeExternalUrl(item.html_url) && <a href={safeExternalUrl(item.html_url)!} target="_blank" rel="noreferrer">Open in Canvas ↗</a>}</div>)}{itemTotal > items.length && <button onClick={() => void moreItems()}>Load more items</button>}</div></div> : <p>No modules were imported. A course can still contain files and assignments outside modules.</p>}</section>;
}

export function KnowledgePage({course}: {course: Course | null}) {
  const [items, setItems] = useState<Concept[]>([]);
  const [selected, setSelected] = useState<number | null>(null);
  const [detail, setDetail] = useState<Concept | null>(null);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(false);
  const [draftTitle, setDraftTitle] = useState("");
  const [draftSummary, setDraftSummary] = useState("");
  useEffect(() => { if (!course) return; let live = true; api.concepts(course.id).then(page => { if (live) {setItems(page.items); setSelected(current => page.items.some(item => item.id === current) ? current : page.items[0]?.id ?? null);} }).catch(issue => live && setError((issue as Error).message)); return () => {live = false;}; }, [course?.id]);
  useEffect(() => { if (!course || !selected) {setDetail(null); return;} let live = true; setEditing(false); api.concept(course.id, selected).then(value => live && setDetail(value)).catch(issue => live && setError((issue as Error).message)); return () => {live = false;}; }, [course?.id, selected]);
  async function saveEdit(event: FormEvent) { event.preventDefault(); if (!course || !detail) return; setError(""); try { const value = await api.updateConcept(course.id, detail.id, {title: draftTitle, summary: draftSummary}); setDetail(value); setItems(current => current.map(item => item.id === value.id ? value : item)); setEditing(false); } catch (issue) {setError((issue as Error).message);} }
  return <><Heading eyebrow={`${course?.code || "COURSE"} / COURSE MODEL`} title="Knowledge" subtitle="Source grounded concepts for this course." action={<Link className="link-button" to="/materials">Add source or concept</Link>} />{!course ? <CourseNeeded /> : <>{error && <div className="error-banner" role="alert">{error}</div>}<div className="learning-notice">Phase 1 concept view. The full map, routes and instructor signal model arrive in Phase 3.</div><div className="knowledge-layout"><section className="panel"><div className="panel-title"><h3>Concepts</h3><span>{items.length}</span></div>{items.length ? items.map(item => <button className={`concept-row ${item.id === selected ? "selected" : ""}`} key={item.id} onClick={() => setSelected(item.id)}><strong>{item.title}</strong><small>{item.source_title} · <Locator kind={item.locator_kind} index={item.locator_index} /></small></button>) : <div className="empty-state">No concepts yet. Add a source and create a concept from a real passage.</div>}</section><section className="panel concept-inspector"><div className="eyebrow">CONCEPT INSPECTOR</div>{detail ? <>{editing ? <form className="concept-form" onSubmit={event => void saveEdit(event)}><h3>Correct your concept</h3><label>Title<input required maxLength={240} value={draftTitle} onChange={event => setDraftTitle(event.target.value)} /></label><label>Summary<textarea required maxLength={4000} rows={5} value={draftSummary} onChange={event => setDraftSummary(event.target.value)} /></label><div className="heading-actions"><button type="button" onClick={() => setEditing(false)}>Cancel</button><button className="primary" disabled={!draftTitle.trim() || !draftSummary.trim()}>Save changes</button></div></form> : <><h2>{detail.title}</h2><div className="eyebrow">USER AUTHORED INTERPRETATION</div><p>{detail.summary}</p><button onClick={() => {setDraftTitle(detail.title); setDraftSummary(detail.summary); setEditing(true);}}>Edit concept</button></>}<hr /><div className="eyebrow">LINKED SOURCE</div><p><strong>{detail.source_title}</strong> · <Locator kind={detail.locator_kind} index={detail.locator_index} /></p><blockquote>{detail.source_text}</blockquote><Link className="link-button primary" to={`/study?concept=${detail.id}`}>Study this concept</Link></> : <p>Select a concept to inspect its source.</p>}</section></div></>}</>;
}

export function StudyPage({course, mode = "study"}: {course: Course | null; mode?: "study" | "practice"}) {
  const [params, setParams] = useSearchParams();
  const conceptId = Number(params.get("concept"));
  const [concepts, setConcepts] = useState<Concept[]>([]);
  const [detail, setDetail] = useState<Concept | null>(null);
  const [attempts, setAttempts] = useState<Attempt[]>([]);
  const [answer, setAnswer] = useState("");
  const [rating, setRating] = useState<Attempt["self_rating"]>("unsure");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  useEffect(() => { if (!course) return; let live = true; api.concepts(course.id).then(page => { if (live) {setConcepts(page.items); if (!conceptId && page.items[0]) setParams({concept: String(page.items[0].id)}, {replace: true});} }).catch(issue => live && setError((issue as Error).message)); return () => {live = false;}; }, [course?.id]);
  useEffect(() => { if (!course || !conceptId) return; let live = true; Promise.all([api.concept(course.id, conceptId), api.attempts(course.id, conceptId)]).then(([value, history]) => {if (live) {setDetail(value); setAttempts(history.items);}}).catch(issue => live && setError((issue as Error).message)); return () => {live = false;}; }, [course?.id, conceptId]);
  async function save(event: FormEvent) { event.preventDefault(); if (!course || !detail) return; setSaving(true); setError(""); setNotice(""); try {await api.createAttempt(course.id, {concept_id: detail.id, answer_text: answer, self_rating: rating}); const history = await api.attempts(course.id, detail.id); setAttempts(history.items); setAnswer(""); setNotice("Your recall was saved. Self rating is separate from assessed mastery.");} catch (issue) {setError((issue as Error).message);} finally {setSaving(false);} }
  return <><Heading eyebrow={`${course?.code || "COURSE"} / ${mode === "study" ? "GUIDED STUDY" : "RECALL PRACTICE"}`} title={mode === "study" ? "Study" : "Practice"} subtitle={mode === "study" ? "Understand the concept, its source, and how to express it in your own words." : "Test your recall against a source grounded course concept."} action={<Link className="link-button" to="/knowledge">Knowledge concepts</Link>} />{!course ? <CourseNeeded /> : <>{error && <div className="error-banner" role="alert">{error}</div>}{notice && <div className="learning-notice" role="status">{notice}</div>}<div className="learning-notice">Phase 1 source based recall. Instructor context, generated explanations and scored mastery are scheduled for later phases.</div><div className="study-layout"><div><section className="panel study-card"><label className="eyebrow" htmlFor="study-concept">CHOOSE CONCEPT</label><select id="study-concept" value={conceptId || ""} onChange={event => setParams({concept: event.target.value})}>{concepts.length ? concepts.map(item => <option value={item.id} key={item.id}>{item.title}</option>) : <option value="">No concepts</option>}</select>{detail ? <><h2>{detail.title}</h2><div className="eyebrow">YOUR COURSE INTERPRETATION</div><p>{detail.summary}</p><hr /><div className="eyebrow">ORIGINAL SOURCE · {detail.source_title}</div><p><Locator kind={detail.locator_kind} index={detail.locator_index} /></p><blockquote>{detail.source_text}</blockquote></> : <p>Create a concept from an anchored passage in Materials.</p>}</section>{detail && <form className="panel recall-form" onSubmit={event => void save(event)}><h3>Active recall</h3><p>Explain this concept without copying the source. Your response is saved as student work.</p><label>Your answer<textarea required rows={6} maxLength={10000} value={answer} onChange={event => setAnswer(event.target.value)} /></label><label>Your confidence<select value={rating} onChange={event => setRating(event.target.value as Attempt["self_rating"])}><option value="unsure">Unsure</option><option value="partial">Partly confident</option><option value="confident">Confident</option></select></label><button className="primary" disabled={saving || !answer.trim()}>Save recall</button></form>}</div><aside><section className="panel"><h3>Course source</h3>{detail ? <><p>{detail.source_title}</p><Locator kind={detail.locator_kind} index={detail.locator_index} /></> : <p>No source selected.</p>}</section><section className="panel"><h3>Your evidence of learning</h3>{attempts.length ? attempts.map(item => <div className="attempt-row" key={item.id}><small>{new Date(item.created_at).toLocaleString()} · Self rated {item.self_rating}</small><p>{item.answer_text}</p></div>) : <p>Not assessed. Reading a source does not count as mastery.</p>}</section></aside></div></>}</>;
}
