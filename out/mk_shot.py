# Temporary page docs/_shot.html: joc.html with the three.js devtools hook and every UI layer hidden (delete after use).
s = open('docs/joc.html', encoding='utf-8').read()
hook = '''<script>window.__THREE_DEVTOOLS__ = new EventTarget(); window.__obs = new Set();
window.__THREE_DEVTOOLS__.addEventListener('observe', e => window.__obs.add(e.detail));</script>
<style>.App > :not(.MainVisual), .MainVisual > :not(:first-child) { visibility: hidden !important; }</style>
'''
i = s.index('<script>')
open('docs/_shot.html', 'w', encoding='utf-8').write(s[:i] + hook + s[i:])
print('ok')
