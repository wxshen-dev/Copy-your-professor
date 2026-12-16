import { useEffect, useState } from "react";
import { Download, ExternalLink, FileText, X } from "lucide-react";
import { api, type LibrarySource } from "../../shared/api";
import { safeExternalUrl } from "./externalUrl";
import { origins, formatOf, categoryIcons } from "./libraryLabels";
import { referenceApi } from "../../shared/api/references";

type FileRef = { courseId: number; materialId: number };

export function OpenLocalOriginal({
  courseId,
  materialId,
  page,
  extension = "pdf",
}: FileRef & { page?: number; extension?: string }) {
  const [opening, setOpening] = useState(false);
  const [failed, setFailed] = useState(false);
  const href = referenceApi.original(courseId, materialId, page);
  if ((extension === "ppt" || extension === "pptx") && !failed) {
    return (
      <button
        type="button"
        className="link-button primary"
        disabled={opening}
        onClick={async () => {
          setOpening(true);
          try {
            await referenceApi.slides(courseId, materialId);
          } catch {
            setFailed(true);
          } finally {
            setOpening(false);
          }
        }}
      >
        {opening ? "Opening…" : "Open PPT"}{" "}
        <ExternalLink size={14} aria-hidden />
      </button>
    );
  }
  if (extension !== "pdf")
    return (
      <>
        {failed && <small role="alert">Could not open the presentation.</small>}
        <a className="link-button primary" download href={href}>
          <Download size={14} aria-hidden /> Download {extension.toUpperCase()}
        </a>
      </>
    );
  return (
    <a
      className="link-button primary"
      href={href}
      target="_blank"
      rel="noreferrer"
    >
      Open PDF
      <ExternalLink size={14} aria-hidden />
    </a>
  );
}

export function LocalOriginal({
  courseId,
  materialId,
  source,
  anchor,
  onClose,
  categoryControl,
}: FileRef & {
  categoryControl: React.ReactNode;
  source: LibrarySource;
  anchor: number | null;
  onClose?: () => void;
}) {
  const [page, setPage] = useState<number | null>();
  const Icon = categoryIcons[source.category] ?? FileText;
  const url = safeExternalUrl(source.html_url);
  const bytes = source.byte_size;
  const size =
    bytes == null
      ? ""
      : bytes < 1_000_000
        ? `${Math.ceil(bytes / 1000)} KB`
        : `${(bytes / 1_000_000).toFixed(1)} MB`;

  useEffect(() => {
    if (!anchor) return;
    const controller = new AbortController();
    const { signal } = controller;
    api
      .passage(courseId, anchor, signal)
      .then((citation) => {
        if (signal.aborted) return;
        setPage(
          citation.material_id === materialId &&
            citation.locator_kind === "pdf_page"
            ? citation.locator_index
            : null,
        );
      })
      .catch(() => {
        if (!signal.aborted) setPage(null);
      });
    return () => controller.abort();
  }, [courseId, materialId, anchor]);

  return (
    <section className="file-summary local-pdf">
      {onClose && (
        <button aria-label="Close details" onClick={onClose}>
          <X size={18} />
        </button>
      )}
      <Icon size={42} strokeWidth={1.5} aria-hidden />
      <h2>{source.title}</h2>
      {categoryControl}
      <p>
        {url ? (
          <a
            href={url}
            target="_blank"
            rel="noreferrer"
            aria-label="Open in Canvas"
          >
            Canvas <ExternalLink size={12} aria-hidden />
          </a>
        ) : (
          origins[source.origin]
        )}
        {" · "}
        {formatOf(source)}
        {size && " · " + size}
      </p>
      {source.status === "failed" && (
        <p role="alert">The PDF was saved, but its text could not be read.</p>
      )}
      {page === null && (
        <p role="alert">The cited page could not be located.</p>
      )}
      {anchor && page === undefined ? (
        <p role="status">Locating cited page…</p>
      ) : (
        <OpenLocalOriginal
          courseId={courseId}
          materialId={materialId}
          extension={
            source.source_kind === "pdf"
              ? "pdf"
              : source.file_format || formatOf(source).toLowerCase()
          }
          page={page ?? undefined}
        />
      )}
    </section>
  );
}
