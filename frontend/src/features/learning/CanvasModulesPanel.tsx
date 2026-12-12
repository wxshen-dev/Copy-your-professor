import { useEffect, useState } from "react";
import {
  api,
  type CanvasModule,
  type CanvasModuleItem,
} from "../../shared/api";
import { safeExternalUrl } from "./externalUrl";

export function CanvasModulesPanel({ courseId }: { courseId: number }) {
  const [modules, setModules] = useState<CanvasModule[]>([]);
  const [moduleTotal, setModuleTotal] = useState(0);
  const [selected, setSelected] = useState<number | null>(null);
  const [items, setItems] = useState<CanvasModuleItem[]>([]);
  const [itemTotal, setItemTotal] = useState(0);
  const [error, setError] = useState("");
  useEffect(() => {
    let live = true;
    api
      .canvasModules(courseId)
      .then((page) => {
        if (live) {
          setModules(page.items);
          setModuleTotal(page.total);
          setSelected(page.items[0]?.id ?? null);
        }
      })
      .catch((issue) => live && setError((issue as Error).message));
    return () => {
      live = false;
    };
  }, [courseId]);
  useEffect(() => {
    if (!selected) return;
    let live = true;
    api
      .canvasModuleItems(courseId, selected)
      .then((page) => {
        if (live) {
          setItems(page.items);
          setItemTotal(page.total);
        }
      })
      .catch((issue) => live && setError((issue as Error).message));
    return () => {
      live = false;
    };
  }, [courseId, selected]);
  async function moreModules() {
    try {
      const page = await api.canvasModules(courseId, modules.length);
      setModules((current) => [...current, ...page.items]);
    } catch (issue) {
      setError((issue as Error).message);
    }
  }
  async function moreItems() {
    if (!selected) return;
    try {
      const page = await api.canvasModuleItems(
        courseId,
        selected,
        items.length,
      );
      setItems((current) => [...current, ...page.items]);
    } catch (issue) {
      setError((issue as Error).message);
    }
  }
  return (
    <section className="panel canvas-modules-panel">
      <h3>Canvas modules</h3>
      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}
      {modules.length ? (
        <div className="canvas-module-layout">
          <div>
            {modules.map((module) => (
              <button
                className={selected === module.id ? "selected" : ""}
                onClick={() => setSelected(module.id)}
                key={module.id}
              >
                {module.position}. {module.title}
              </button>
            ))}
            {moduleTotal > modules.length && (
              <button onClick={() => void moreModules()}>
                Load more modules
              </button>
            )}
          </div>
          <div>
            {items.map((item) => (
              <div className="canvas-module-item" key={item.id}>
                <strong>{item.title}</strong>
                <small>
                  {item.item_type} · {item.status}
                  {item.locked ? " · locked" : ""}
                </small>
                {item.material_id && (
                  <a
                    href={`/api/courses/${courseId}/materials/${item.material_id}/original`}
                    target="_blank"
                    rel="noreferrer"
                  >
                    Open local original ↗
                  </a>
                )}
                {safeExternalUrl(item.html_url) && (
                  <a
                    href={safeExternalUrl(item.html_url)!}
                    target="_blank"
                    rel="noreferrer"
                  >
                    Open in Canvas ↗
                  </a>
                )}
              </div>
            ))}
            {itemTotal > items.length && (
              <button onClick={() => void moreItems()}>Load more items</button>
            )}
          </div>
        </div>
      ) : (
        <p>
          No modules were imported. A course can still contain files and
          assignments outside modules.
        </p>
      )}
    </section>
  );
}
