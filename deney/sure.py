import os, sys, time, json, urllib.request
S = time.time() * 1e3; import cv2, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import kesim
t = time.time(); c = kesim.Cutter(sys.argv[1]); load = time.time() - t
u = 'https://raw.githubusercontent.com/scikit-image/scikit-image/v0.24.0/skimage/data/astronaut.png'   # NASA portrait, public domain
b = np.frombuffer(urllib.request.urlopen(u, timeout=20).read(), np.uint8); im = cv2.resize(cv2.imdecode(b, 1), None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC); o = []
for i in range(4):
    t = time.time(); r = c.cut(im); o.append(dict(s=round(time.time() - t, 2), ok=r.ok, why=r.why, **r.num.get('ms', {})))
import resource
print('::notice title=kesim %s::venv_cache=%s prep_ms=%d venv_ms=%d load_s=%.2f cuts=%s peak_mb=%d cpu=%d all_ms=%d' % (sys.argv[2], sys.argv[3], int(os.environ['T1']) - int(os.environ['T0']), S - int(os.environ['T1']), load, json.dumps(o), resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, os.cpu_count(), time.time() * 1e3 - int(os.environ['T0'])))
