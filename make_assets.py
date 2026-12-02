"""Builds Android app icons (from icon.png) and native splash screens (from splash.jpg).
Runs inside the GitHub build, after `npx cap add android`."""
import glob
import json
import os

from PIL import Image, ImageDraw, ImageFilter, ImageOps

RES = 'android/app/src/main/res'
DENS = {'mdpi': 1, 'hdpi': 1.5, 'xhdpi': 2, 'xxhdpi': 3, 'xxxhdpi': 4}


def make_icons():
    src = Image.open('icon.png').convert('RGBA')

    def rim(fx, fy):
        w, h = src.size
        cx, cy = int(w * fx), int(h * fy)
        px = [src.getpixel((cx + dx, cy + dy))[:3] for dx in range(-4, 5, 2) for dy in range(-4, 5, 2)]
        return tuple(sum(p[i] for p in px) // len(px) for i in range(3))

    def backdrop(size):
        # smooth gradient made from the icon's own border colours (top, bottom, left, right)
        t, b, l, r = rim(.5, .02), rim(.5, .98), rim(.02, .5), rim(.98, .5)
        gh = Image.linear_gradient('L').rotate(90).resize((size, size))
        gv = Image.linear_gradient('L').resize((size, size))
        hor = Image.composite(Image.new('RGB', (size, size), r), Image.new('RGB', (size, size), l), gh)
        ver = Image.composite(Image.new('RGB', (size, size), b), Image.new('RGB', (size, size), t), gv)
        return Image.blend(hor, ver, .5)

    def circle_mask(size):
        m = Image.new('L', (size * 4, size * 4), 0)
        ImageDraw.Draw(m).ellipse([0, 0, size * 4 - 1, size * 4 - 1], fill=255)
        return m.resize((size, size), Image.LANCZOS)

    # remove old launcher icons so there are no duplicate resources
    for d in glob.glob(RES + '/mipmap-*'):
        for f in glob.glob(d + '/ic_launcher*'):
            os.remove(f)

    for name, k in DENS.items():
        d = RES + '/mipmap-' + name
        os.makedirs(d, exist_ok=True)
        s = int(round(48 * k))
        src.resize((s, s), Image.LANCZOS).save(d + '/ic_launcher.png')
        rd = backdrop(s).convert('RGBA')
        inner = int(s * 0.80)
        rd.alpha_composite(src.resize((inner, inner), Image.LANCZOS), ((s - inner) // 2, (s - inner) // 2))
        rd.putalpha(circle_mask(s))
        rd.save(d + '/ic_launcher_round.png')
        L = int(round(108 * k))
        fg = Image.new('RGBA', (L, L), (0, 0, 0, 0))
        a = int(L * 0.66)
        fg.alpha_composite(src.resize((a, a), Image.LANCZOS), ((L - a) // 2, (L - a) // 2))
        fg.save(d + '/ic_launcher_foreground.png')
        backdrop(L).save(d + '/ic_launcher_background.png')

    xml = ('<?xml version="1.0" encoding="utf-8"?>\n'
           '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
           '    <background android:drawable="@mipmap/ic_launcher_background"/>\n'
           '    <foreground android:drawable="@mipmap/ic_launcher_foreground"/>\n'
           '</adaptive-icon>\n')
    os.makedirs(RES + '/mipmap-anydpi-v26', exist_ok=True)
    for n in ('ic_launcher.xml', 'ic_launcher_round.xml'):
        open(RES + '/mipmap-anydpi-v26/' + n, 'w').write(xml)
    print('icons ready')


def make_splash():
    src = Image.open('splash.jpg').convert('RGB')
    # remove the old default splash images (any format) so there are no duplicates
    for d in glob.glob(RES + '/drawable*'):
        for f in glob.glob(d + '/splash.*'):
            os.remove(f)
    PORT = {'mdpi': (360, 780), 'hdpi': (540, 1170), 'xhdpi': (720, 1560), 'xxhdpi': (1080, 2340), 'xxxhdpi': (1440, 3120)}
    LAND = {'mdpi': (480, 320), 'hdpi': (800, 480), 'xhdpi': (1280, 720), 'xxhdpi': (1600, 960), 'xxxhdpi': (1920, 1280)}
    bar = src.getpixel((src.width // 2, src.height - 6))

    def port(sz):
        return ImageOps.fit(src, sz, Image.LANCZOS)

    def land(sz):
        bg = Image.new('RGB', sz, bar)
        h = sz[1]
        w = int(src.width * h / src.height)
        bg.paste(src.resize((w, h), Image.LANCZOS), ((sz[0] - w) // 2, 0))
        return bg

    os.makedirs(RES + '/drawable', exist_ok=True)
    port(PORT['xhdpi']).save(RES + '/drawable/splash.jpg', quality=85)
    for n, sz in PORT.items():
        d = RES + '/drawable-port-' + n
        os.makedirs(d, exist_ok=True)
        port(sz).save(d + '/splash.jpg', quality=85)
    for n, sz in LAND.items():
        d = RES + '/drawable-land-' + n
        os.makedirs(d, exist_ok=True)
        land(sz).save(d + '/splash.jpg', quality=85)
    # dark background behind the app, so there is no white flash while it starts
    cfg = 'capacitor.config.json'
    if os.path.exists(cfg):
        c = json.load(open(cfg))
        c['backgroundColor'] = '#061330'
        json.dump(c, open(cfg, 'w'), indent=2)
    print('splash ready')


if os.path.exists('icon.png'):
    make_icons()
else:
    print('WARNING: icon.png not found, default icon will be used')
if os.path.exists('splash.jpg'):
    make_splash()
else:
    print('WARNING: splash.jpg not found, default splash will be used')
