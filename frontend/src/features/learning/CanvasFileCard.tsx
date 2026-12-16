import { useState } from "react";
import { Download, FileText } from "lucide-react";
import { api, type CanvasFile } from "../../shared/api";
import { OpenLocalOriginal } from "./LocalOriginal";

type Props = {
  file: CanvasFile;
  courseId: number;
  materialId: number;
  onSaved: (result: CanvasFile) => void;
};

export function CanvasFileCard({ file, courseId, materialId, onSaved }: Props) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function save() {
    setBusy(true);
    setError("");
    try {
      onSaved(await api.saveCanvasPDF(courseId, materialId, file.file_id));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="attachment-row">
      <FileText size={23} aria-hidden />
      <div>
        <strong>{file.name}</strong>
        <small>
          {file.extension.toUpperCase()}{" "}
          {file.material_id ? " · Saved on this device" : " · Canvas link"}
        </small>
      </div>
      {file.material_id ? (
        <OpenLocalOriginal
          extension={file.extension}
          courseId={courseId}
          materialId={file.material_id}
        />
      ) : file.extension !== "pdf" ? (
        <small>Sync to restore</small>
      ) : (
        <button className="link-button" disabled={busy} onClick={save}>
          <Download size={14} />
          {busy ? "Saving…" : "Save PDF"}
        </button>
      )}
      {error && !file.material_id && <p role="alert">{error}</p>}
    </div>
  );
}
