"""Put the four model files in a folder and check their sha256.  python fetch_models.py FOLDER [URL_OF_MAIN_MODEL]
Files that are already there and correct (GitHub cache) are not downloaded again. A wrong file stops the job."""
import hashlib, json, os, sys, urllib.request

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        while b := f.read(1 << 20): h.update(b)
    return h.hexdigest()

def fetch(folder, main_url=''):
    L = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'models.json'))); os.makedirs(folder, exist_ok=True)
    for name, m in L.items():
        p = os.path.join(folder, name); url = m['url'] or main_url
        if os.path.exists(p) and sha(p) == m['sha256']: continue
        if not url: sys.exit(name + ' is missing and has no address')
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'FanaloMatchDesk/1.0'}), timeout=120) as r, open(p + '.part', 'wb') as f:
            while b := r.read(1 << 20): f.write(b)
        if sha(p + '.part') != m['sha256']: os.remove(p + '.part'); sys.exit('wrong sha256: ' + name)
        os.replace(p + '.part', p); print('got', name, m['bytes'])

if __name__ == '__main__': fetch(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '')
