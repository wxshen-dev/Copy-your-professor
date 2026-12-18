import { useLanguage } from "./Language";
export function Locator({ kind, index }: { kind: string; index: number }) {
  const { t } = useLanguage();
  return (
    <span className="source-locator">
      {kind === "pdf_page"
        ? `${t("PDF viewer page", "PDF 页")} ${index}`
        : kind === "html_block"
          ? `${t("Canvas block", "Canvas 段落")} ${index}`
          : kind === "transcript_time"
            ? `${t("Transcript segment", "转写片段")} ${index}`
            : `${t("Paragraph", "段落")} ${index}`}
    </span>
  );
}
