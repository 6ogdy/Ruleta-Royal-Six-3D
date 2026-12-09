# Usage: python3 out/glb_images.py docs/img/roulette.glb <out_dir>
# Writes every image embedded in a GLB as <index>.png or <index>.jpg (out/mahogany.py reads 0.png and 2.png).
import json, os, struct, sys
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
b = open(src, 'rb').read()
n = struct.unpack('<I', b[12:16])[0]
j = json.loads(b[20:20 + n])
bin0 = 20 + n + 8
for i, im in enumerate(j['images']):
    bv = j['bufferViews'][im['bufferView']]
    o = bin0 + bv.get('byteOffset', 0)
    ext = 'png' if 'png' in im['mimeType'] else 'jpg'
    open(f'{out}/{i}.{ext}', 'wb').write(b[o:o + bv['byteLength']])
    print(f'{out}/{i}.{ext}')
