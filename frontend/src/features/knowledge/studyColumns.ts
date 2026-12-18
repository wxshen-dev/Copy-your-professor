import type { GraphRelation } from "../../shared/api";
import type { MapLane, Station, Arc } from "./atlasLayout";

// Leave corridors between rows and columns. No concept IDs or lesson-specific positions.
export function studyColumns(
  lanes: MapLane[],
  edges: GraphRelation[],
  w: number,
  h: number,
) {
  const count = Math.max(lanes.length, 1);
  const pitch = Math.min(340, Math.max(202, Math.floor((w - 10) / count)));
  const width = pitch * count + 10;
  const rows = Math.max(1, ...lanes.map((l) => l.nodes.length));
  const header = lanes.some((l) => !!l.subtitle) ? 118 : 78;
  const step = Math.max(
    82,
    Math.min(124, Math.floor((h - header - 14) / rows)),
  );
  const height = Math.max(h, rows * step + header + 14);
  const regions = lanes.map((lane, index) => ({
    lane,
    index,
    x: index * pitch + 18,
    y: 10,
    w: pitch - 26,
    h: height - 20,
  }));
  const stations = new Map<number, Station>();
  for (const region of regions)
    region.lane.nodes.forEach((node, i) => {
      stations.set(node.id, {
        node,
        region,
        degree: 0,
        x: region.x + region.w / 2,
        y:
          header +
          step *
            (region.lane.nodes.length === 1
              ? Math.floor((rows - 1) / 2) + 0.5
              : Math.round((i * (rows - 1)) / (region.lane.nodes.length - 1)) +
                0.5),
      });
    });
  const arcs: Arc[] = [];
  const channels = new Map<number, number>();
  for (const edge of edges) {
    const a = stations.get(edge.source_id),
      b = stations.get(edge.target_id);
    if (!a || !b || a === b) continue;
    a.degree++;
    b.degree++;
    const bridge = a.region !== b.region;
    const sign = Math.sign(b.x - a.x) || (b.y > a.y ? 1 : -1);
    const side = (pitch - 44) / 2;
    const x = a.x + sign * side,
      end = b.x + (bridge ? -sign : sign) * side;
    const y = a.y,
      to = b.y;
    let d: string;
    let captionY = (y + to) / 2;
    if (!bridge && Math.abs(to - y) <= step) {
      d = `M${a.x} ${y + 30 * sign} L${b.x} ${to - 30 * sign}`;
    } else if (!bridge) {
      const elbow = x + sign * 18;
      d = `M${x} ${y} C${elbow} ${y} ${elbow} ${y} ${elbow} ${(y + to) / 2} S${elbow} ${to} ${end} ${to}`;
    } else if (Math.abs(b.region.index - a.region.index) === 1) {
      const mid = (x + end) / 2;
      d = `M${x} ${y} C${mid} ${y} ${mid} ${to} ${end} ${to}`;
    } else {
      const row = y + ((to < y ? -1 : 1) * step) / 2;
      const used = channels.get(row) ?? 0;
      channels.set(row, used + 1);
      const track =
        row +
        (used % 2 ? -1 : 1) *
          Math.min((step - 66) / 2, Math.ceil(used / 2) * 2);
      captionY = track;
      const from = x + 22 * sign,
        dest = end - 22 * sign;
      d = `M${x} ${y} C${from} ${y} ${from - 8 * sign} ${track} ${from + 10 * sign} ${track} H${dest - 10 * sign} C${dest + 8 * sign} ${track} ${dest} ${to} ${end} ${to}`;
    }
    arcs.push({
      a,
      b,
      edge,
      bridge,
      d,
      captionY,
      distance: Math.hypot(b.x - a.x, b.y - a.y),
    });
  }
  return {
    width,
    height,
    regions,
    stations: [...stations.values()],
    arcs,
    primary: arcs,
  };
}
