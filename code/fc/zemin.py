"""Empty ground: the photo without the man, so a blurred ground never shows a bright ghost of him around his own cut-out.
usage: zemin.py photo cutout out.jpg [photo cutout out.jpg ...]   (opencv + numpy)"""
import sys
import cv2
import numpy as np
def ground(photo, cut, out, W=1200):
    im = cv2.imread(photo); H = round(im.shape[0] * W / im.shape[1]); im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)
    a = cv2.resize(cv2.imread(cut, cv2.IMREAD_UNCHANGED)[..., 3], (W, H), interpolation=cv2.INTER_AREA)
    a = cv2.GaussianBlur(cv2.dilate(a, np.ones((21, 21), np.uint8)), (0, 0), 4).astype(np.float32) / 255
    w = np.clip((1 - a) * 1.4 - .2, 0, 1)[..., None]
    q = 4; sm = lambda z: cv2.resize(z, (W // q, H // q), interpolation=cv2.INTER_AREA)   # the fill is smooth: a quarter size is enough
    ws, xs = sm(w[..., 0])[..., None], sm(im * w)
    fill = np.ones_like(xs) * (xs.sum((0, 1)) / max(ws.sum(), 1))
    for s in (80, 40, 20, 10, 5):                            # far colours first, near ones on top
        bw = cv2.GaussianBlur(ws[..., 0], (0, 0), s)[..., None]; k = np.clip(bw * 6, 0, 1)
        fill = fill * (1 - k) + k * cv2.GaussianBlur(xs, (0, 0), s) / np.maximum(bw, 1e-3)
    fill = cv2.resize(fill, (W, H), interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(out, np.clip(im * w + fill * (1 - w), 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 88])
if __name__ == '__main__':
    v = sys.argv[1:]
    for i in range(0, len(v), 3): ground(*v[i:i + 3])
