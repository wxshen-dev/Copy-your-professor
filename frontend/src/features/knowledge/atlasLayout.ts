import type { GraphNode, GraphRelation } from "../../shared/api";
export type MapLane = {
  tone?: number;
  id: number | null;
  name: string;
  translatedName?: string;
  description?: string;
  subtitle?: string | null;
  nodes: GraphNode[];
};

export type Point = { x: number; y: number };
type Region = Point & { w: number; h: number; index: number; lane: MapLane };
export type Station = Point & {
  region: Region;
  node: GraphNode;
  degree: number;
};
export type Arc = {
  edge: GraphRelation;
  a: Station;
  b: Station;
  bridge: boolean;
  d: string;
  distance: number;
  captionY?: number;
};

const length = (a: Point, b: Point) => Math.hypot(a.x - b.x, a.y - b.y);
const orientation = (a: Point, b: Point, c: Point) =>
  (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);
function crosses(a: Point, b: Point, c: Point, d: Point) {
  return (
    orientation(a, b, c) * orientation(a, b, d) < 0 &&
    orientation(c, d, a) * orientation(c, d, b) < 0
  );
}

// Rotate and reflect a winding course sequence. The order and IDs from the course never change.
function positions(region: Region, variant: number) {
  const { x, y, w, h, lane, index } = region;
  const count = lane.nodes.length;
  const cols = Math.min(count, Math.ceil(Math.sqrt((count * w) / (h - 48))));
  const rows = Math.ceil(count / cols);
  return lane.nodes.map((_, i) => {
    const j = variant & 4 ? count - 1 - i : i;
    const row = Math.floor(j / cols);
    const countInRow = Math.min(cols, count - row * cols);
    const xIndex =
      (row % 2 === 0) !== !!(variant & 1)
        ? j % cols
        : countInRow - 1 - (j % cols);
    const yIndex = variant & 2 ? rows - 1 - row : row;
    const u = (xIndex + 0.5) / countInRow;
    const v = (yIndex + 0.5) / rows;
    const phase = index * 2.4 + j * 2.1;
    return {
      x: x + w * (0.035 + 0.93 * u + (0.095 * Math.sin(phase)) / cols),
      y: y + 43 + (h - 62) * (v + (0.17 * Math.sin(phase + 1.5)) / rows),
    };
  });
}

// Minimize crossings and detours using only real links. Bound the review budget on dense graphs.
function place(
  region: Region,
  edges: GraphRelation[],
  placed: Map<number, Station>,
) {
  const items = region.lane.nodes;
  const index = new Map(items.map((n, i) => [n.id, i]));
  const relevant = edges.filter(
    (e) => index.has(e.source_id) || index.has(e.target_id),
  );
  const sample = relevant.slice(0, 100);
  const degrees = new Map<number, number>();
  for (const edge of relevant)
    for (const id of [edge.source_id, edge.target_id])
      degrees.set(id, (degrees.get(id) || 0) + 1);
  let best: Point[] = [],
    lowest = Infinity;
  for (let v = 0; v < 8; v++) {
    const candidate = positions(region, v);
    const point = (id: number) =>
      index.has(id) ? candidate[index.get(id)!] : placed.get(id);
    const lines: [Point, Point][] = [];
    let cost = 0;
    for (const edge of sample) {
      const a = point(edge.source_id),
        b = point(edge.target_id);
      if (!a || !b) continue;
      cost += length(a, b);
      for (const [c, d] of lines) if (crosses(a, b, c, d)) cost += 230;
      lines.push([a, b]);
    }
    if (cost < lowest) {
      lowest = cost;
      best = candidate;
    }
  }
  items.forEach((node, i) =>
    placed.set(node.id, {
      ...best[i],
      region,
      node,
      degree: degrees.get(node.id) || 0,
    }),
  );
}

export function atlasLayout(
  lanes: MapLane[],
  edges: GraphRelation[],
  width: number,
  height: number,
) {
  const count = lanes.length;
  const cols = Math.min(
    Math.max(1, Math.floor(width / 325)),
    Math.ceil(Math.sqrt((count * width) / Math.max(250, height))),
  );
  const rows = Math.ceil(count / cols);
  const rowH = Math.max(286, (height - 14) / rows);
  const regions: Region[] = [];
  const stations = new Map<number, Station>();
  for (let row = 0; row < rows; row++) {
    const start = Math.round((row * count) / rows),
      end = Math.round(((row + 1) * count) / rows);
    const w = (width - 16) / (end - start);
    for (let i = start; i < end; i++) {
      const col = row % 2 ? end - 1 - i : i - start;
      const region = {
        x: 8 + w * col,
        y: 6 + row * rowH,
        w,
        h: rowH,
        index: i,
        lane: lanes[i],
      };
      regions.push(region);
      place(region, edges, stations);
    }
  }
  const arcs: Arc[] = [];
  for (const edge of edges) {
    const a = stations.get(edge.source_id),
      b = stations.get(edge.target_id);
    if (!a || !b) continue;
    const bridge = a.region !== b.region;
    const distance = length(a, b);
    const bend =
      (edge.id % 2 ? 1 : -1) * Math.min(0.18, 42 / Math.max(distance, 1));
    const mx = (a.x + b.x) / 2 + (b.y - a.y) * bend,
      my = (a.y + b.y) / 2 + (a.x - b.x) * bend;
    // Two joined quadratics give each connection a true directional midpoint.
    const d =
      "M" +
      a.x +
      " " +
      a.y +
      " Q" +
      (a.x + mx) / 2 +
      " " +
      (a.y + my) / 2 +
      " " +
      (a.x + 2 * mx + b.x) / 4 +
      " " +
      (a.y + 2 * my + b.y) / 4 +
      " T" +
      b.x +
      " " +
      b.y;
    arcs.push({ a, b, d, edge, bridge, distance });
  }
  arcs.sort((a, b) => a.distance - b.distance || a.edge.id - b.edge.id);
  // At course scale retain short links and a small number of cross-theme bridges.
  const primary: Arc[] = [];
  const pairs = new Set<string>();
  for (const arc of arcs) {
    const { a, b, bridge, distance } = arc;
    if (bridge) {
      const key = [a.region.index, b.region.index].sort().join("/");
      if (pairs.has(key) || distance > 1.28 * Math.max(a.region.w, rowH))
        continue;
      pairs.add(key);
    } else if (distance > Math.max(a.region.w, rowH) * 0.72) continue;
    if (!primary.some((l) => crosses(a, b, l.a, l.b))) primary.push(arc);
  }
  return {
    width,
    height: rows * rowH + 14,
    regions,
    stations: [...stations.values()],
    arcs,
    primary,
  };
}

export function contour(r: Region) {
  const points = Array.from({ length: 32 }, (_, i) => {
    const angle = (i * Math.PI) / 16;
    const radius =
      0.91 +
      0.08 * Math.sin(3 * angle + r.index * 2.6) +
      0.055 * Math.cos(5 * angle + r.index);
    return {
      x: Math.cos(angle) * r.w * 0.51 * radius,
      y: Math.sin(angle) * (r.h - 24) * 0.51 * radius,
    };
  });
  const mid = (a: Point, b: Point) =>
    ((a.x + b.x) / 2).toFixed(1) + " " + ((a.y + b.y) / 2).toFixed(1);
  return (
    "M" +
    mid(points[31], points[0]) +
    points
      .map(
        (p, i) =>
          "Q" +
          p.x.toFixed(1) +
          " " +
          p.y.toFixed(1) +
          " " +
          mid(p, points[(i + 1) % 32]),
      )
      .join("") +
    "Z"
  );
}

type Rect = { x: number; y: number; w: number; h: number };
function intersects(a: Rect, b: Rect) {
  return (
    a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h
  );
}

// Work in screen pixels so labels stay readable while zooming. Prefer above/below, then the sides.
export function labelPositions(
  order: Station[],
  zoom: number,
  metrics: Map<number, { width: number; radius: number }>,
  force: number | null,
) {
  const labels = new Map<number, Rect>();
  const boxes = order.map((p) => {
    const { radius } = metrics.get(p.node.id)!;
    return {
      x: p.x * zoom - radius,
      y: p.y * zoom - radius,
      w: radius * 2,
      h: radius * 2,
    };
  });
  for (const p of order) {
    const r = p.region,
      x = p.x * zoom,
      y = p.y * zoom;
    const { width, radius } = metrics.get(p.node.id)!;
    const w = Math.min(width + 16, 280, r.w * zoom - 12);
    const gap = radius + 3;
    const left = Math.min(
      Math.max(x - w / 2, r.x * zoom + 3),
      (r.x + r.w) * zoom - w - 3,
    );
    const options = [
      { x: left, y: y + gap },
      { x: left, y: y - gap - 21 },
      { x: x + gap, y: y - 10 },
      { x: x - gap - w, y: y - 10 },
    ];
    const possible = options
      .map((q) => ({ ...q, w, h: 21 }))
      .filter(
        (q) =>
          q.x >= r.x * zoom &&
          q.x + w <= (r.x + r.w) * zoom &&
          q.y > r.y * zoom + 30 &&
          q.y + 21 <= (r.y + r.h) * zoom,
      );
    const position =
      possible.find((q) => !boxes.some((b) => intersects(q, b))) ??
      (p.node.id === force ? possible[0] : undefined);
    if (!position) continue;
    boxes.push(position);
    labels.set(p.node.id, position);
  }
  return labels;
}
