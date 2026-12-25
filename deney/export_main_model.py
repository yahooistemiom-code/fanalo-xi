"""Rebuild birefnet-lite-1024.onnx from the official BiRefNet_lite weights (MIT). Only needed if the model ever changes.

    pip install torch==2.16.0 torchvision==0.29.2 onnx==1.24.0 onnxscript==0.7.2 onnx-ir==1.2.0 safetensors==0.8.0 transformers==5.27.1 einops==0.8.2 kornia==0.9.2 timm==1.0.32
    python export_main_model.py WORK_FOLDER OUT.onnx [SIZE]

Downloads three files of one fixed version of https://huggingface.co/ZhengPeng7/BiRefNet_lite , checks their sha256,
exports with the native DeformConv operator (opset 20; the older public ONNX files unroll it and are about 5x slower)
and stores the weights as float16 with a cast back to float32: half the file, same float32 maths.
Needs about 3 GB of memory and 1 minute on an M2."""
import hashlib, importlib.util, os, sys, types, urllib.request

REV = '2ae66b9b0d60c56f52edeb37328a1fa5e425bfcc'
SHA = {'model.safetensors': '4417d89795250e698c3cb0ae8df15743810065f646f48a694fdfa7ca052d0815',
       'birefnet.py': 'af8568b5be406bf4d2a68a7ed6d72e40f73b37a1fb6fc9ebd71b5b3cbcd069c9',
       'BiRefNet_config.py': 'e7b8c2a74f6cea6a59553d517f71d47f2c1d90e670a13416af17c25fe2f3dc52'}


def fetch(folder):
    os.makedirs(folder, exist_ok=True)
    for n, want in SHA.items():
        p = os.path.join(folder, n)
        if not os.path.exists(p):
            q = urllib.request.Request('https://huggingface.co/ZhengPeng7/BiRefNet_lite/resolve/%s/%s' % (REV, n), headers={'User-Agent': 'FanaloMatchDesk/1.0'})
            with urllib.request.urlopen(q, timeout=120) as r, open(p, 'wb') as f:
                while b := r.read(1 << 20): f.write(b)
        if hashlib.sha256(open(p, 'rb').read()).hexdigest() != want: sys.exit('wrong sha256: ' + n)


def load_net(folder):
    import torch
    from safetensors.torch import load_file
    pk = types.ModuleType('bn'); pk.__path__ = [folder]; sys.modules['bn'] = pk
    for n in ('BiRefNet_config', 'birefnet'):
        sp = importlib.util.spec_from_file_location('bn.' + n, os.path.join(folder, n + '.py')); m = importlib.util.module_from_spec(sp); sys.modules['bn.' + n] = m; sp.loader.exec_module(m)
    net = m.BiRefNet(bb_pretrained=False, config=sys.modules['bn.BiRefNet_config'].BiRefNetConfig())
    net.load_state_dict({k: v.float() for k, v in load_file(os.path.join(folder, 'model.safetensors')).items()})
    class Alpha(torch.nn.Module):
        def __init__(self): super().__init__(); self.net = net
        def forward(self, x):
            y = self.net(x); y = y[-1] if isinstance(y, (list, tuple)) else y
            return torch.sigmoid(y)
    return Alpha().eval().float()


def halve(src, dst):
    import numpy as np, onnx
    from onnx import TensorProto as T, helper as h, numpy_helper as nh
    m = onnx.load(src); g = m.graph; casts, keep = [], []
    for i in g.initializer:
        if i.data_type == T.FLOAT and np.prod(i.dims) >= 256:
            b = nh.to_array(i).astype(np.float32).astype(np.float16)
            if np.isfinite(b).all():
                keep.append(nh.from_array(b, i.name + '_h')); casts.append(h.make_node('Cast', [i.name + '_h'], [i.name], name='up_%d' % len(casts), to=T.FLOAT)); continue
        keep.append(i)
    nodes = casts + list(g.node); del g.initializer[:]; g.initializer.extend(keep); del g.node[:]; g.node.extend(nodes); onnx.save(m, dst)


if __name__ == '__main__':
    import torch
    folder, out, size = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 1024
    fetch(folder); net = load_net(folder)
    with torch.no_grad():
        p = torch.onnx.export(net, (torch.zeros(1, 3, size, size),), dynamo=True, opset_version=20, input_names=['input'], output_names=['alpha'])
        p.optimize(); p.save(out + '.full', external_data=False)
    halve(out + '.full', out); os.remove(out + '.full')
    print(out, os.path.getsize(out), hashlib.sha256(open(out, 'rb').read()).hexdigest())
