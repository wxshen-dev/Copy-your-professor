// Keep the modal and its focus boundary mounted until its exit finishes.
export function dismiss(element: HTMLElement | null, close: () => void) {
  if (!element) return close();
  if (element.hasAttribute("data-closing")) return;
  element.setAttribute("data-closing", "");
  const exit = element
    .getAnimations()
    .find(
      (animation) =>
        animation instanceof CSSAnimation &&
        ["saidtwice-close", "saidtwice-out"].includes(animation.animationName),
    );
  if (!exit) return close();
  const finish = () => {
    if (element.isConnected) close();
  };
  void exit.finished.then(finish, finish);
}
