// Which parts of each line across a drawing a filled outline covers. Exact along the line, so
// a few hundred lines tell whether two ways of filling a drawing look the same.

const STEPS = 12;   // straight pieces per curve: enough to compare fills, not to draw

/** The outline as straight edges [x0, y0, x1, y1], every subpath closed as a fill closes it. */
export function edges(segs) {
  const out = [];
  let start = null; let at = null;
  const to = (next) => { if (at[1] !== next[1]) out.push([...at, ...next]); at = next; };
  for (const { op, pts } of segs) {
    if (op === 'M') { if (start) to(start); [start] = pts; at = start; }
    else if (op === 'Z') { if (start) to(start); }
    else if (op === 'L') to(pts[0]);
    else {
      const from = at;
      for (let n = 1; n <= STEPS; n += 1) {
        const t = n / STEPS; const u = 1 - t;
        to([0, 1].map((k) => u * u * u * from[k] + 3 * u * u * t * pts[0][k] + 3 * u * t * t * pts[1][k] + t * t * t * pts[2][k]));
      }
    }
  }
  if (start) to(start);
  return out;
}

/** The [from, to] stretches of the line at height y that the edges fill under this rule. */
export function spans(lines, y, rule) {
  const hits = [];
  for (const [x0, y0, x1, y1] of lines) {
    if ((y0 <= y) !== (y1 <= y)) hits.push([x0 + ((y - y0) / (y1 - y0)) * (x1 - x0), y1 > y0 ? 1 : -1]);
  }
  hits.sort((a, b) => a[0] - b[0]);
  const out = [];
  let turns = 0; let crossed = 0;
  for (let n = 0; n + 1 < hits.length; n += 1) {
    turns += hits[n][1]; crossed += 1;
    if (rule === 'evenodd' ? crossed % 2 : turns) out.push([hits[n][0], hits[n + 1][0]]);
  }
  return out;
}

export const length = (list) => list.reduce((sum, [a, b]) => sum + b - a, 0);

/** The length two lists of stretches share. */
export const shared = (one, two) => one.reduce((sum, [a, b]) => sum
  + two.reduce((part, [c, d]) => part + Math.max(0, Math.min(b, d) - Math.max(a, c)), 0), 0);
