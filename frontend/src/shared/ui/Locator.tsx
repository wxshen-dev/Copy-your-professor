export function Locator({ kind, index }: { kind: string; index: number }) {
  return (
    <span className="source-locator">
      {kind === "pdf_page"
        ? `PDF viewer page ${index}`
        : kind === "html_block"
          ? `Canvas block ${index}`
          : kind === "transcript_time"
            ? `Transcript segment ${index}`
            : `Paragraph ${index}`}
    </span>
  );
}
