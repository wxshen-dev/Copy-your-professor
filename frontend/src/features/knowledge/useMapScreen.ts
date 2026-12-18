import { useEffect, useRef, useState } from "react";

// Keep the toolbar, map and inspector mounted together, including on browsers without native fullscreen.
export function useMapScreen() {
  const stage = useRef<HTMLDivElement>(null);
  const [screen, setScreen] = useState(false);
  useEffect(() => {
    function sync() {
      setScreen(document.fullscreenElement === stage.current);
    }
    function escape(e: KeyboardEvent) {
      if (
        e.key === "Escape" &&
        !document.fullscreenElement &&
        !document.querySelector(".concept-focus,.week-sheet,dialog[open]")
      )
        setScreen(false);
    }
    document.addEventListener("fullscreenchange", sync);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("fullscreenchange", sync);
      document.removeEventListener("keydown", escape);
    };
  }, []);
  async function toggle() {
    const root = stage.current;
    if (!root) return;
    if (document.fullscreenElement === root) {
      await document.exitFullscreen();
      return;
    }
    if (screen) {
      setScreen(false);
      return;
    }
    try {
      await root.requestFullscreen();
    } catch {
      setScreen(true);
    }
  }
  return { stage, screen, toggle };
}
