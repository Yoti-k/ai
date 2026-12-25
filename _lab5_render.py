import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from pypdf import PdfReader
from pypdf.generic import ContentStream
from PIL import Image

SRC = sys.argv[1]
OUT = sys.argv[2]
ZOOM = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0

reader = PdfReader(SRC)


def mul(m1, m2):
    a1, b1, c1, d1, e1, f1 = m1
    a2, b2, c2, d2, e2, f2 = m2
    return (a1*a2 + b1*c2, a1*b2 + b1*d2,
            c1*a2 + d1*c2, c1*b2 + d1*d2,
            e1*a2 + f1*c2 + e2, e1*b2 + f1*d2 + f2)


def img_pil(xo):
    w, h = int(xo['/Width']), int(xo['/Height'])
    data = xo.get_data()
    cs = xo.get('/ColorSpace')
    bpc = int(xo.get('/BitsPerComponent', 8))
    if cs is None and '/SMask' in xo:
        return ('mask', xo)
    csname = cs.get_object() if hasattr(cs, 'get_object') else cs
    if isinstance(csname, list) or hasattr(csname, '__getitem__'):
        if str(csname[0]) == '/Indexed':
            base = str(csname[1])
            hival = int(csname[2])
            lookup = csname[3].get_object() if hasattr(csname[3], 'get_object') else csname[3]
            lookup = lookup.original_bytes if hasattr(lookup, 'original_bytes') else bytes(lookup)
            if str(base) == '/DeviceRGB':
                pal = [tuple(lookup[i:i+3]) for i in range(0, (hival+1)*3, 3)]
                if bpc == 1:
                    # unpack packed bits MSB first
                    rowbytes = (w * bpc + 7) // 8
                    idx = bytearray()
                    for y in range(h):
                        row = data[y*rowbytes:(y+1)*rowbytes]
                        for x in range(w):
                            byte = row[x // 8]
                            bit = (byte >> (7 - (x % 8))) & 1
                            idx.append(bit * hival // max(hival, 1))
                    im = Image.frombytes('P', (w, h), bytes(idx))
                else:
                    im = Image.frombytes('P', (w, h), data)
                flat = []
                for rgb in pal:
                    flat.extend(rgb)
                while len(flat) < 768:
                    flat.extend([0, 0, 0])
                im.putpalette(flat[:768])
                return ('indexed', im.convert('RGB'))
    if str(csname) == '/DeviceRGB':
        return ('rgb', Image.frombytes('RGB', (w, h), data))
    if str(csname) == '/DeviceGray':
        return ('gray', Image.frombytes('L', (w, h), data))
    return (None, None)


def mask_from_smask(sm):
    w, h = int(sm['/Width']), int(sm['/Height'])
    bpc = int(sm.get('/BitsPerComponent', 8))
    data = sm.get_data()
    mode = 'L' if bpc == 8 else '1'
    im = Image.frombytes(mode, (w, h), data)
    return im.convert('L')


for pi, page in enumerate(reader.pages):
    pw = float(page.mediabox.width)
    ph = float(page.mediabox.height)
    W, H = int(pw * ZOOM), int(ph * ZOOM)
    canvas = Image.new('RGB', (W, H), (255, 255, 255))
    cs = ContentStream(page.get_contents(), reader)
    ctm = (1, 0, 0, 1, 0, 0)
    stack = []
    fill = (0, 0, 0)
    xobjs = page['/Resources'].get('/XObject', {})
    for operands, op in cs.operations:
        op = op.decode() if isinstance(op, bytes) else op
        if op == 'q':
            stack.append((ctm, fill))
        elif op == 'Q':
            if stack:
                ctm, fill = stack.pop()
        elif op == 'cm':
            m = tuple(float(v) for v in operands)
            ctm = mul(m, ctm)
        elif op == 'rg':
            fill = tuple(int(float(v) * 255) for v in operands)
        elif op == 'g':
            g = int(float(operands[0]) * 255)
            fill = (g, g, g)
        elif op == 'Do':
            name = str(operands[0])
            if name not in xobjs:
                continue
            xo = xobjs[name].get_object()
            kind, im = img_pil(xo)
            a, b, c, d, e, f = ctm
            # rectangle of unit square
            xs = [e, e + a, e + c, e + a + c]
            ys = [f, f + b, f + d, f + b + d]
            x0, x1 = min(xs), max(xs)
            y0, y1 = min(ys), max(ys)
            left = int(round(x0 * ZOOM))
            right = int(round(x1 * ZOOM))
            top = int(round((ph - y1) * ZOOM))
            bottom = int(round((ph - y0) * ZOOM))
            rw, rh = right - left, bottom - top
            if rw <= 0 or rh <= 0:
                continue
            sm = xo.get('/SMask')
            if kind == 'mask':
                continue
            if kind is None or im is None:
                continue
            try:
                if sm is None:
                    resized = im.resize((rw, rh), Image.LANCZOS)
                    canvas.paste(resized, (left, top))
                else:
                    sm = sm.get_object()
                    alpha = mask_from_smask(sm)
                    if im.size != (int(xo['/Width']), int(xo['/Height'])):
                        im = im.resize((alpha.width, alpha.height))
                    rgba = im.convert('RGB')
                    rgba.putalpha(alpha)
                    resized = rgba.resize((rw, rh), Image.LANCZOS)
                    canvas.paste(resized, (left, top), resized)
            except Exception as ex:
                print('ERR', pi, name, ex, file=sys.stderr)
        elif op == 'f*' or op == 'f' or op == 're':
            if op == 're' and len(operands) == 4:
                rx, ry, rw0, rh0 = (float(v) for v in operands)
                # transform rect corners
                a, b, c, d, e, f = ctm
                pts = [(x, y) for x in (rx, rx + rw0) for y in (ry, ry + rh0)]
                tx = [(a*px + c*py + e, b*px + d*py + f) for px, py in pts]
                xs = [p[0] for p in tx]
                ys = [p[1] for p in tx]
                box = (int(min(xs)*ZOOM), int((ph-max(ys))*ZOOM), int(max(xs)*ZOOM), int((ph-min(ys))*ZOOM))
                from PIL import ImageDraw
                ImageDraw.Draw(canvas).rectangle(box, fill=fill)
    out = f'{OUT}\\page{pi+1}.png'
    canvas.save(out)
    print('saved', out, W, H)
    canvas.save(f'{OUT}\\page{pi+1}.jpg', quality=90)
