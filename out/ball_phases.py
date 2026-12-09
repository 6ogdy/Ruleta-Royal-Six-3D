# Ball radius over time from out/wheel_bounds.mjs (world units, outside rim = 1.0): one line per second,
# then the radius histogram. py out/ball_phases.py <json>
import json, sys, math, collections
rows = json.load(open(sys.argv[1]))['rows']
ok = [x for x in rows if all(v == v for v in x[1:4])]
print('frames', len(rows), 'valid', len(ok))
sec = collections.defaultdict(list)
for t, x, y, z in ok: sec[int(t // 1000)].append((math.hypot(x, z), y))
for s in sorted(sec):
    rs = [a for a, _ in sec[s]]; ys = [b for _, b in sec[s]]
    print('%3ds  r %.3f..%.3f  y %.3f..%.3f' % (s, min(rs), max(rs), min(ys), max(ys)))
h = collections.Counter(round(math.hypot(x, z), 2) for t, x, y, z in ok)
print(sorted(h.items()))
