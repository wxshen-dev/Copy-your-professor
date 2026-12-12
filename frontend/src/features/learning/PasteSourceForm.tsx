import type { FormEvent } from "react";

type Props = {
  title: string;
  body: string;
  saving: boolean;
  onTitleChange: (value: string) => void;
  onBodyChange: (value: string) => void;
  onCancel: () => void;
  onSubmit: (event: FormEvent) => void;
};

export function PasteSourceForm({
  title,
  body,
  saving,
  onTitleChange,
  onBodyChange,
  onCancel,
  onSubmit,
}: Props) {
  return (
    <form className="panel paste-form" onSubmit={onSubmit}>
      <h3>Add text source</h3>
      <label>
        Title
        <input
          required
          maxLength={240}
          value={title}
          onChange={(event) => onTitleChange(event.target.value)}
        />
      </label>
      <label>
        Source text
        <textarea
          required
          rows={6}
          value={body}
          onChange={(event) => onBodyChange(event.target.value)}
          placeholder="Paste course material here. Blank lines separate paragraphs."
        />
      </label>
      <div className="heading-actions">
        <button type="button" onClick={() => onCancel()}>
          Cancel
        </button>
        <button
          className="primary"
          disabled={saving || !title.trim() || !body.trim()}
        >
          Save source
        </button>
      </div>
    </form>
  );
}
