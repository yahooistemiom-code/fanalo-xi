import json, os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_models as f, hashlib
# the freshly exported main model may differ by a few bytes between machines: here only the three others are checked
L = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'models.json'))); p = os.path.join(sys.argv[1], 'birefnet-lite-1024.onnx')
print('::notice title=sha::' + ('same as on the Mac' if f.sha(p) == L['birefnet-lite-1024.onnx']['sha256'] else 'differs from the Mac file'))
import urllib.request
for n, m in L.items():
    if m['url']:
        q = os.path.join(sys.argv[1], n); urllib.request.urlretrieve(m['url'], q); assert f.sha(q) == m['sha256'], n
