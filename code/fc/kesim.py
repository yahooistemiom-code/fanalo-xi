"""Bir adamin kafasini ve omuzlarini fotodan saciyla keser, kesimin temiz olup olmadigini soyler.

    k = Kesici('model', S)                      # S = kurallar.json "kesim" bolumu
    r = k.kes(foto_ac('a.jpg'), [x, y, g, y])   # yuz kutusu foto pikselinde, HEP verilir
    r.ok ise r.rgba fotonun r.kutu alanini r.olcek kat buyuk olarak kaplar; degilse r.neden

Ana model BiRefNet_lite (MIT). Ikinci goz MODNet (Apache-2.0): kafanin cevresinde ayrisirlarsa kesime guvenilmez.
Kesimde kalan ikinci kisi: yuzu YuNet (MIT), govdesi YOLOX-tiny (Apache-2.0). Esya aranmaz.
Olcum: arastirma/kesim-model.md, kesim-ana-adam.md, kesim-kor-sinav.md."""
import math
import os
import time
from dataclasses import dataclass, field

import cv2
import numpy as np
import onnxruntime as ort

INSAN, YUZ = 'yolox_tiny.onnx', 'face_detection_yunet_2023mar.onnx'
# Kapinin kurallar.json da olmayan sinirlari. 50 elle bakilmis fotoda secildi, 60 yeni fotoda sinandi.
LIMIT = dict(
    yuz_dolu=.5,          # verilen yuzun kesimde duran payi; azsa kesilen baskasidir
    delik=.12,            # yuzun yari saydam payi
    yan=.25,              # foto kenarinda kesik kafa, kafa boyu
    kendi_yuzu=.30,       # verilen kutuyla ortusme (IoU); altindaki her yuz baskasidir
    giren=.10, kalan=.25, # baskasinin yuzunden kesim karesine giren pay ve girenin kesimde duran payi (158 kesimde: kalmayan <= .14, kalan >= .34)
    kafa_giren=.05, ikinci_kafa=.50,       # butun kafasi (sac dahil) icin ayni iki pay; tek kesimle ret (130 iyi kesimde kalan <= .26, kenarda yarim kalan uc kacakta >= .75)
    ikinci_yuz=.80, ikinci_govde=.03,      # uyari
    kesin_yuz=.88, kesin_govde=.10,        # tek kesimle ret
    on_ust=.15, on_yan=.04,                # kesimden once: yuzun ustunde kalan yer (yuz boyu), kutunun disari tasmasi (yuz eni)
    ilk_satir=.004)       # sac fotonun bu ilk payindaysa kafa kesiktir
ORT, SAPMA = np.float32([.485, .456, .406]), np.float32([.229, .224, .225])


@dataclass
class Kesim:
    ok: bool = False
    neden: list = field(default_factory=list)
    sayi: dict = field(default_factory=dict)
    rgba: np.ndarray = None        # BGRA
    kutu: list = None              # kesimin fotodaki yeri [x0, y0, x1, y1]
    olcek: float = 1.
    kafa: list = None              # gercek sacin ve cenenin kutusu, foto pikseli [x, y, g, y]
    govde_siniri: list = None      # foto 0-1 [sol, ust, sag, alt]

    @property
    def supheli(self):
        return self.neden == ['models_disagree']


def foto_ac(yol):
    """BGR; EXIF donusu uygulanir (IMREAD_UNCHANGED uygulamaz, foto yan yatik kesilir). Yolsuz, yok, bos ya da bozuk dosyada None."""
    try:
        return cv2.imdecode(np.fromfile(yol or '', 'u1'), cv2.IMREAD_COLOR)
    except (OSError, ValueError, cv2.error):
        return None


def kafa_yeri(yuz):
    """yuz kutusu -> (orta x, sacin tepesi, butun kafanin boyu), kaba"""
    x, y, g, b = yuz
    return x + g / 2, y - .40 * b, 1.42 * b


def yuz_var(en, boy, yuz):
    """yuz kutusu dort gercek sayi, alani var, ortasi fotonun icinde"""
    if not isinstance(yuz, (list, tuple)) or len(yuz) != 4 or not all(isinstance(v, (int, float)) and math.isfinite(v) for v in yuz):
        return False
    x, y, g, b = yuz
    return g > 0 and b > 0 and 0 <= x + g / 2 <= en and 0 <= y + b / 2 <= boy


def onden_ele(en, boy, yuz):
    """Yuz kutusu bozuksa ya da kafa foto kenarinda kesikse sebebi, yoksa None. Model acilmadan sorulur."""
    if not yuz_var(en, boy, yuz):
        return 'no_face'
    x, y, g, b = yuz
    if y < LIMIT['on_ust'] * b:
        return 'head_cut_by_photo_top'
    if x < -LIMIT['on_yan'] * g or x + g > en + LIMIT['on_yan'] * g:
        return 'head_cut_by_photo_side'
    return None


# --- kapi: yalniz sayilar ---

def uyarilar(n, S):
    return [ad for ad, var in (
        ('no_face', n['yuz_dolu'] < LIMIT['yuz_dolu']),
        ('second_person', n['ikinci_kafa'] >= LIMIT['ikinci_kafa'] or n['ikinci_yuz'] >= LIMIT['ikinci_yuz'] or n['ikinci_govde'] > LIMIT['ikinci_govde']),
        ('hole_in_face', n['delik'] > LIMIT['delik']),
        ('head_cut_by_photo_top', n['ust'] > S['kapi']['top_en_cok']),
        ('head_cut_by_photo_side', n['yan'] > LIMIT['yan'])) if var]


def kapi(sayilar, S, tek=False):
    """[ilk kesim] ya da [ilk, kucuk kutu, buyuk kutu] -> sebepler; [] = temiz, None = iki kutu daha gerek.
    tek: sure yok, ikinci tur istenmez."""
    k, n = S['kapi'], sayilar[0]
    uy = uyarilar(n, S)
    if len(sayilar) > 1:
        coklu = [uyarilar(m, S) for m in sayilar]
        ayrilik = float(np.mean([m['ayrilik'] for m in sayilar])) > k['orta_ret']
        cogunluk = 2 * sum(map(bool, coklu)) > len(sayilar)
        return (sorted({u for c in coklu for u in c}) if cogunluk else []) + ['models_disagree'] * ayrilik
    kesin = set(uy) - {'second_person'} or n['ikinci_govde'] > LIMIT['kesin_govde'] or n['ikinci_yuz'] > LIMIT['kesin_yuz'] or n['ikinci_kafa'] >= LIMIT['ikinci_kafa']
    if kesin or n['ayrilik'] >= k['ret_en_az']:
        return uy + ['models_disagree'] * (n['ayrilik'] >= k['ret_en_az'])
    if not uy and n['ayrilik'] <= k['gecer_en_cok']:
        return []
    return uy + ['models_disagree'] * (n['ayrilik'] > k['tek_kutu_ret']) if tek else None


# --- alfa isleri ---

def boyla(a, k):
    return cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)


YUZ_ICI, BUTUN_KAFA = (.22, .32, .55), (.42, .52, .50)       # elips: yari en, yari boy, ortasi (kafa boyu)


def _elips(bicim, kafa, olcu=YUZ_ICI):
    (hx, ust, hb), (en, boy, orta) = kafa, olcu
    yy, xx = np.mgrid[0:bicim[0], 0:bicim[1]]
    return ((xx - hx) / (en * hb)) ** 2 + ((yy - ust - orta * hb) / (boy * hb)) ** 2 < 1


def ortusme(a, b):
    """iki kutunun [x, y, g, y] ortak alani / birlesik alani"""
    en, boy = [max(0., min(a[i] + a[i + 2], b[i] + b[i + 2]) - max(a[i], b[i])) for i in (0, 1)]
    return en * boy / (a[2] * a[3] + b[2] * b[3] - en * boy)


def yuz_payi(dolu, yuz, olcu=YUZ_ICI):
    """yuz kutusunun (kesim pikseli) ici ya da butun kafasi -> (kesim karesine giren payi, girenin kesimde duran payi)"""
    kafa = kafa_yeri(yuz)
    ic = _elips(dolu.shape, kafa, olcu)
    return (ic.sum() / (math.pi * olcu[0] * olcu[1] * kafa[2] ** 2), float(dolu[ic].mean())) if ic.any() else (0., 0.)


def kesimde(yuz, kutu, s):
    """foto pikselindeki kutu, kesim pikselinde"""
    return [(yuz[0] - kutu[0]) * s, (yuz[1] - kutu[1]) * s, yuz[2] * s, yuz[3] * s]


def yalniz_o(a, kafa, leke=True):
    """Bu adama bagli olmayan her parca atilir. Bagli olan (kalkan kol) kalir; baskasiysa kapi reddeder."""
    k = 240 / kafa[2]
    m = cv2.morphologyEx((boyla(a, k) > .5).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, parca = cv2.connectedComponents(m)
    sayim = np.bincount(parca[_elips(m.shape, (kafa[0] * k, kafa[1] * k, 240.))], minlength=n)
    sayim[0] = 0
    if not sayim.any():
        return a
    kalan = parca == sayim.argmax()
    atilan = (m > 0) & ~kalan
    uzak = lambda v: cv2.distanceTransform(1 - v.astype(np.uint8), cv2.DIST_L2, 3)
    dk = uzak(kalan)
    w = np.clip((52 - dk) / 12, 0, 1).astype(np.float32) if leke else np.ones(m.shape, np.float32)
    if atilan.any():
        da = uzak(atilan)
        w[(da < 12) & (da < dk)] = 0
    w = cv2.GaussianBlur(w, (0, 0), 1.2)
    w[atilan] = 0
    return a * np.clip(cv2.resize(w, a.shape[1::-1], interpolation=cv2.INTER_LINEAR), 0, 1)


def ayrilik(a, b, kafa):
    """Iki kesimin kafa ve sac cevresinde acikca ayristigi alan, kafa karesinin payi."""
    k = 240 / kafa[2]
    a, b = boyla(a, k), boyla(b, k)
    hx, ust, hb = kafa[0] * k, kafa[1] * k, 240.
    y0, y1, x0, x1 = [int(max(0, v)) for v in (ust - .45 * hb, ust + .95 * hb, hx - 1.15 * hb, hx + 1.15 * hb)]
    p, q = [cv2.GaussianBlur(v[y0:y1, x0:x1], (0, 0), 2.9) for v in (a, b)]
    return float((np.abs(p - q) > .35).sum() / hb ** 2)


def kenar_rengi(rgb, a):
    """Yumusak kenarda adamin kendi rengi: yeni zeminde eski zeminin acik ya da koyu cizgisi kalmaz (blur fusion, Forte 2021)."""
    a3 = a[..., None]

    def tur(F, B, r):
        k = (r, r)
        ba = cv2.blur(a, k)[..., None]
        bF, bB = cv2.blur(F * a3, k) / (ba + 1e-5), cv2.blur(B * (1 - a3), k) / ((1 - ba) + 1e-5)
        return np.clip(bF + a3 * (rgb - a3 * bF - (1 - a3) * bB), 0, 1), np.clip(bB, 0, 1)
    F, B = tur(rgb, rgb, 90)
    return tur(F, B, 6)[0]


def kafa_kutusu(a, kafa, cene):
    """Kafanin gercek kutusu alfadan (kesim pikseli): cenenin ustunde yuze bagli dolu parca; genis sac dahil."""
    m = (a[:max(1, int(cene))] > .5).astype(np.uint8)
    n, parca, bilgi, _ = cv2.connectedComponentsWithStats(m)
    sayim = np.bincount(parca[_elips(a.shape, kafa)[:m.shape[0]]], minlength=n)
    sayim[0] = 0
    return bilgi[sayim.argmax(), :4].tolist() if sayim.any() else None


def rgba_yap(rgb, a):
    return (np.clip(np.dstack([rgb[..., ::-1], a]), 0, 1) * 255 + .5).astype(np.uint8)


class Kesici:
    def __init__(self, klasor, S, is_parcacigi=None):
        self.S = S
        o = ort.SessionOptions()
        o.intra_op_num_threads = is_parcacigi or min(4, os.cpu_count() or 2)
        o.enable_cpu_mem_arena = o.enable_mem_pattern = False      # bellek her fotodan sonra geri verilir
        ac = lambda ad: ort.InferenceSession(os.path.join(klasor, ad), o, providers=['CPUExecutionProvider'])
        self.ana, self.ikinci, self.insan = ac(S['model']), ac(S['ikinci']), ac(INSAN)
        self.yuzcu = cv2.FaceDetectorYN.create(os.path.join(klasor, YUZ), '', (320, 320), .6, .3, 50)

    # --- modeller ---

    def alfa(self, rgb):
        en = self.ana.get_inputs()[0].shape[-1]
        kucuk = cv2.resize(rgb, (en, en), interpolation=cv2.INTER_AREA if max(rgb.shape) > en else cv2.INTER_CUBIC)
        x = ((kucuk - ORT) / SAPMA).transpose(2, 0, 1)[None]
        return np.clip(cv2.resize(self.ana.run(None, {self.ana.get_inputs()[0].name: x})[0][0, 0], rgb.shape[1::-1], interpolation=cv2.INTER_CUBIC), 0, 1)

    def _alfa2(self, rgb, kisa=512):
        k = kisa / min(rgb.shape[:2])
        en, boy = [max(32, int(round(v * k / 32)) * 32) for v in rgb.shape[1::-1]]
        x = (cv2.resize(rgb, (en, boy), interpolation=cv2.INTER_AREA) * 2 - 1).transpose(2, 0, 1)[None]
        return cv2.resize(self.ikinci.run(None, {self.ikinci.get_inputs()[0].name: x})[0][0, 0], rgb.shape[1::-1], interpolation=cv2.INTER_LINEAR)

    def uc_bakis(self, rgb):
        """MODNet tek bakista kararsiz, ucunun ortalamasi durgun."""
        return [self._alfa2(rgb), self._alfa2(rgb, 640), self._alfa2(rgb[:, ::-1])[:, ::-1]]

    def yuzler(self, bgr, kutu, k):
        """fotonun kutu alanindaki yuzler -> [(foto pikselinde [x, y, g, y], guven)]; k: aramadan once buyutme"""
        x0, y0, x1, y1 = kutu
        b = cv2.resize(bgr[y0:y1, x0:x1], None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA)
        self.yuzcu.setInputSize(b.shape[1::-1])
        bulunan = self.yuzcu.detect(b)[1]
        return [([float(f[0] / k + x0), float(f[1] / k + y0), float(f[2] / k), float(f[3] / k)], float(f[14])) for f in (bulunan if bulunan is not None else [])]

    def insanlar(self, bgr, en_az=.40):
        """fotodaki herkesin kutusu [x, y, g, y] (YOLOX cozumu, duz numpy)"""
        giris = self.insan.get_inputs()[0]
        n, (h, w) = giris.shape[-1], bgr.shape[:2]
        r = min(n / h, n / w)
        p = np.full((n, n, 3), 114, np.uint8)
        q = cv2.resize(bgr, (int(w * r), int(h * r)), interpolation=cv2.INTER_AREA)
        p[:q.shape[0], :q.shape[1]] = q
        y = self.insan.run(None, {giris.name: p.transpose(2, 0, 1)[None].astype(np.float32)})[0][0]
        G, E = [], []
        for adim in (8, 16, 32):
            m = n // adim
            xv, yv = np.meshgrid(np.arange(m), np.arange(m))
            G.append(np.stack((xv, yv), 2).reshape(-1, 2))
            E.append(np.full((m * m, 1), adim))
        G, E = np.concatenate(G), np.concatenate(E)
        en_boy, puan = np.exp(y[:, 2:4]) * E, y[:, 4] * y[:, 5]
        k = puan > en_az
        b, puan = np.concatenate([(y[:, :2] + G) * E - en_boy / 2, en_boy], 1)[k] / r, puan[k]
        return [b[i].tolist() for i in np.array(cv2.dnn.NMSBoxes(b.tolist(), puan.tolist(), en_az, .6)).flatten()] if len(b) else []

    # --- bir bakis ---

    def _kirp(self, bgr, yuz, pay):
        """yuzun cevresi 1024-1600 px e boylanir -> (parca bgr, rgb 0-1, kutu, olcek, kafa parcada)"""
        PH, PW = bgr.shape[:2]
        hx, ust, hb = kafa_yeri(yuz)
        cy = ust + hb / 2
        x0, y0, x1, y1 = kutu = [int(v) for v in (max(0, hx - 1.7 * hb * pay), max(0, cy - 1.5 * hb * pay), min(PW, hx + 1.7 * hb * pay), min(PH, cy + 1.9 * hb * pay))]
        c = bgr[y0:y1, x0:x1]
        s = min(max(1., 1024 / max(c.shape[:2])), 1600 / max(c.shape[:2]))
        if s != 1:
            c = cv2.resize(c, None, fx=s, fy=s, interpolation=cv2.INTER_LANCZOS4 if s > 1 else cv2.INTER_AREA)
        return c, c[..., ::-1].astype(np.float32) / 255, kutu, s, ((hx - x0) * s, (ust - y0) * s, hb * s)

    def _bak(self, bgr, yuz, pay):
        """bir kesim ve sayilari -> (rgb, alfa, kutu, olcek, kafa, sayi)"""
        c, rgb, kutu, s, kafa = self._kirp(bgr, yuz, pay)
        ham = self.alfa(rgb)
        a = yalniz_o(ham, kafa)
        hx, ust, hb = kafa
        H, W = a.shape
        yy, xx = np.mgrid[0:H, 0:W]
        # kafadan uzak, atilmis parca icin iki model tartismaz
        atildi = cv2.dilate((ham - a > .3).astype(np.uint8), np.ones((9, 9), np.uint8)) * (((xx - hx) / (.75 * hb)) ** 2 + ((yy - ust - .45 * hb) / (.75 * hb)) ** 2 > 1)
        n = dict(ayrilik=float(np.mean([ayrilik(a, yalniz_o(b * (1 - atildi), kafa, False), kafa) for b in self.uc_bakis(rgb)])))
        ic, dolu = _elips(a.shape, kafa), a > .5
        n['delik'] = float(((a[ic] > .08) & (a[ic] < .92)).mean())
        n['yuz_dolu'] = yuz_payi(dolu, kesimde(yuz, kutu, s))[1]
        n['ikinci_yuz'], n['ikinci_kafa'] = self._ikinci_yuz(bgr, yuz, dolu, kutu, s)
        n['ikinci_govde'] = self._ikinci_govde(c, dolu, kafa, yy, xx)
        serit = slice(max(0, int(hx - .7 * hb)), int(hx + .7 * hb))
        n['ust'] = float(dolu[:3, serit].any(0).sum() / hb) if kutu[1] == 0 else 0.
        satir = slice(int(max(0, ust)), int(max(1, ust + .98 * hb)))
        kenar = [(0, hx)] * (kutu[0] == 0) + [(W - 3, W - hx)] * (kutu[2] == bgr.shape[1])
        n['yan'] = max([float(dolu[satir, k:k + 3].any(1).sum() / hb) for k, bosluk in kenar if bosluk < .6 * hb], default=0.)
        return rgb, a, kutu, s, kafa, {k: round(v, 4 if k == 'ayrilik' else 2 if k in ('ikinci_yuz', 'ikinci_kafa') else 3) for k, v in n.items()}

    def _ikinci_yuz(self, bgr, yuz, dolu, kutu, s):
        """Kesimde kalan baska yuzun guveni ve kesin yuzlerin butun kafasindan kesimde duran pay. Kesimin bir kafa boyu disina da bakilir: kenarda yarim kalan yuz ancak butunuyle taninir."""
        kafa_boyu, (PH, PW) = kafa_yeri(yuz)[2], bgr.shape[:2]
        cevre = [int(v) for v in (max(0, kutu[0] - kafa_boyu), max(0, kutu[1] - kafa_boyu), min(PW, kutu[2] + kafa_boyu), min(PH, kutu[3] + kafa_boyu))]
        en_cok = kafasi = 0.
        for q, guven in self.yuzler(bgr, cevre, s * min(1, 960 / max(dolu.shape))):
            if ortusme(q, yuz) >= LIMIT['kendi_yuzu']:
                continue
            (giren, kalan), (kafa_giren, kafa_kalan) = [yuz_payi(dolu, kesimde(q, kutu, s), olcu) for olcu in (YUZ_ICI, BUTUN_KAFA)]
            if giren > LIMIT['giren'] and kalan > LIMIT['kalan']:
                en_cok = max(en_cok, guven)
            if guven >= LIMIT['ikinci_yuz'] and kafa_giren >= LIMIT['kafa_giren']:
                kafasi = max(kafasi, kafa_kalan)
        return en_cok, kafasi

    def _ikinci_govde(self, c, dolu, kafa, yy, xx):
        """kafanin yaninda kesimde kalan baska insan, kafa karesinin payi"""
        hx, ust, hb = kafa
        cevre = (((xx - hx) / (.50 * hb)) ** 2 + ((yy - ust - .55 * hb) / (.60 * hb)) ** 2 > 1) & (np.abs(xx - hx) < 1.6 * hb) & (yy < ust + .98 * hb)
        en_cok = 0.
        for x, y, g, b in self.insanlar(c):
            if x < hx < x + g and y < ust + .55 * hb < y + b:
                continue
            z = np.zeros(dolu.shape, bool)
            z[int(max(0, y)):int(max(0, y + b)), int(max(0, x)):int(max(0, x + g))] = True
            z &= cevre
            alan, kalan = z.sum() / hb ** 2, (z & dolu).sum() / hb ** 2
            if alan > .01 and kalan / alan > .40:
                en_cok = max(en_cok, float(kalan))
        return en_cok

    # --- disari ---

    def kes(self, bgr, yuz, genis=False, kalan_sn=lambda: float('inf'), yakin=None):
        """kalan_sn: butceden kalan; iki ek kesime yetmiyorsa tek kutuyla karar verilir."""
        PH, PW = bgr.shape[:2]
        neden = onden_ele(PW, PH, yuz)
        if neden:
            return Kesim(neden=[neden], sayi=dict(kesim_adedi=0))
        pay = self.S['genis_sac_payi'] if genis else 1.
        t0 = time.monotonic()
        rgb, a, kutu, s, kafa, n = self._bak(bgr, yuz, pay)
        tek_sn, sayilar = time.monotonic() - t0, [n]
        katlar = self.S['kapi']['kutu_kat']
        sonuc = kapi(sayilar, self.S, tek=kalan_sn() < (len(katlar) + 1) * tek_sn)
        if sonuc is None:
            x, y, g, b = yuz
            sayilar += [self._bak(bgr, [x + g * (1 - k) / 2, y + b * (1 - k) / 2, g * k, b * k], pay)[-1] for k in katlar]
            sonuc = kapi(sayilar, self.S)
        r = Kesim(ok=not sonuc, neden=sonuc, kutu=kutu, olcek=s)
        r.sayi = {**n, 'ayrilik': round(float(np.mean([m['ayrilik'] for m in sayilar])), 4), 'kesim_adedi': len(sayilar), 'tek_sn': round(tek_sn, 1)}
        ys, xs = np.where(a > .5)
        if len(ys):
            r.govde_siniri = [round(float(v), 4) for v in ((kutu[0] + xs.min() / s) / PW, (kutu[1] + ys.min() / s) / PH, (kutu[0] + (xs.max() + 1) / s) / PW, (kutu[1] + (ys.max() + 1) / s) / PH)]
        kk = kafa_kutusu(a, kafa, (yuz[1] + yuz[3] - kutu[1]) * s)
        if kk:
            r.kafa = [round(v, 1) for v in (kutu[0] + kk[0] / s, kutu[1] + kk[1] / s, kk[2] / s, kk[3] / s)]
        if yakin and r.ok:
            r.rgba, r.kutu, r.olcek = self._yakin_bakis(bgr, a, kutu, s, **yakin)
        else:
            r.rgba = rgba_yap(kenar_rengi(rgb, a), a)
        r.sayi['sn'] = round(time.monotonic() - t0, 1)
        return r

    def _yakin_bakis(self, bgr, a, kutu, s, kart, pencere, olcek):
        """Ana adam halkanin ya da armanin onundeyse: kesim kart boyuna cikar, ayni model pencereye bir daha bakar ve YALNIZ
        yari saydam bandi degistirir. kart, pencere: foto pikseli [x0, y0, x1, y1]; olcek: foto pikseli -> kart pikseli (2160 en)."""
        x0, y0, x1, y1 = [int(v) for v in (max(kutu[0], kart[0]), max(kutu[1], kart[1]), min(kutu[2], kart[2]), min(kutu[3], kart[3]))]
        en, boy = round((x1 - x0) * olcek), round((y1 - y0) * olcek)
        rgb = cv2.resize(bgr[y0:y1, x0:x1], (en, boy), interpolation=cv2.INTER_CUBIC if olcek > 1 else cv2.INTER_AREA)[..., ::-1].astype(np.float32) / 255
        k = olcek / s
        T = np.float32([[k, 0, (kutu[0] - x0) * olcek + (k - 1) / 2], [0, k, (kutu[1] - y0) * olcek + (k - 1) / 2]])
        a = np.clip(cv2.warpAffine(a, T, (en, boy), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0, 1)
        p0, q0, p1, q1 = [int(v) for v in (max(0, (pencere[0] - x0) * olcek), max(0, (pencere[1] - y0) * olcek), min(en, (pencere[2] - x0) * olcek), min(boy, (pencere[3] - y0) * olcek))]
        if p1 - p0 > 32 and q1 - q0 > 32:
            w = np.s_[q0:q1, p0:p1]
            a[w] = bandi_yenile(a[w], self.alfa(rgb[w]))
        return rgba_yap(kenar_rengi(rgb, a), a), [x0, y0, x1, y1], olcek

    def kafa_ustu(self, bgr, yuz):
        """Kesimsiz kart: sacin tepesi (MODNet) -> {kafa_ustu: karenin en alt baslayabilecegi satir, kesik}"""
        _, rgb, kutu, s, kafa = self._kirp(bgr, yuz, 1.)
        a = yalniz_o(np.mean(self.uc_bakis(rgb), 0), kafa, False)
        yarim = .275 * kafa[2]
        orta = a[:, int(max(0, kafa[0] - yarim)):int(kafa[0] + yarim)] > .5
        satir = np.flatnonzero(orta.sum(1) >= max(2, .12 * yarim))
        if not len(satir):
            return dict(kafa_ustu=None, kesik=True)
        tepe = kutu[1] + float(satir[0]) / s
        return dict(kafa_ustu=round(max(0., tepe - self.S['kesimsiz_kafa_ustu']['pay'] * yuz[3]), 1), kesik=tepe < LIMIT['ilk_satir'] * bgr.shape[0])


def bandi_yenile(a, yeni):
    """a nin yari saydam bandi (cevresiyle) yeni bakistan gelir; disi ve iki bakisin kabaca ayristigi yer a kalir."""
    bant = cv2.dilate(((a > .03) & (a < .97)).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (45, 45)))
    pay = cv2.GaussianBlur(bant.astype(np.float32), (41, 41), 5)
    uzak = np.abs(cv2.GaussianBlur(yeni, (0, 0), 8) - cv2.GaussianBlur(a, (0, 0), 8))
    pay *= np.clip((.45 - uzak) / .15, 0, 1)
    return a * (1 - pay) + yeni * pay
