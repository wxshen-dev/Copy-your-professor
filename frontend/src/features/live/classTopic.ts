// Keep the source wording. A teaching week and a module number can differ.
export function classTopic(name: string, week?: number) {
  const title = name.trim();
  const module =
    /^((?:module|week|session|unit|lecture|lesson|class|wk\.?|M)\s*#?\s*(\d+))\s*[:|：–—-]\s*(.+)$/i.exec(
      title,
    );
  if (!module) return title;
  const [, label, number, body] = module;
  const topics = body
    .split(/[;；]/)
    .map((part) => part.trim())
    .filter(Boolean);
  const lead = topics
    .slice(0, 2)
    .join(" · ")
    .replace(/^1\.\s+/, "");
  return lead ? (Number(number) === week ? lead : label + " · " + lead) : title;
}
