# Share of frames where the ball's position is NaN, per ball log (out/ball_probe.mjs).
import sys, json
for f in sys.argv[1:]:
    rows = json.load(open(f))['rows']; n = sum(1 for r in rows if None in r[1:4]); print(f, 'frames', len(rows), 'NaN', n, f'({100 * n / len(rows):.0f}%)')
