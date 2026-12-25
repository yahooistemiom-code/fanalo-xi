"""Models into FC_MODEL (sha256 checked, a good file is not fetched again), then the nameless portrait gallery.   python model_al.py REPO"""
import glob, hashlib, json, os, sys, urllib.request
KOK = os.path.dirname(os.path.abspath(__file__)); M = os.environ.setdefault('FC_MODEL', KOK + '/model'); os.makedirs(M, exist_ok=True)
ozet = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
for ad, m in json.load(open(KOK + '/modeller.json')).items():
    p = f'{M}/{ad}'
    if os.path.exists(p) and ozet(p) == m['sha256']: continue
    b = urllib.request.urlopen(urllib.request.Request(m['adres'], headers={'User-Agent': 'FanaloMatchDesk/1.0'}), timeout=90).read()
    if hashlib.sha256(b).hexdigest() != m['sha256']: sys.exit(ad + ': sha256 tutmuyor')
    open(p, 'wb').write(b); print(ad, len(b))
if len(sys.argv) > 1 and not os.path.exists(M + '/galeri.npy'):
    sys.path.insert(0, KOK); import foto, numpy as np
    V = []
    for p in sorted(glob.glob(sys.argv[1] + '/*/A/*.png')):
        F = foto.find_faces(foto.open_image(p))
        if len(F) == 1 and 'vec' in F[0]: V.append(F[0]['vec'])
    np.save(M + '/galeri.npy', np.array(V, 'f4').reshape(-1, 128)); print('galeri', len(V))
