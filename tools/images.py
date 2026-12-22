#!/usr/bin/env python3
"""Turns source screenshots and photos into the responsive images the site uses.

    python3 tools/images.py --shots /path/to/shots --photos ~/Desktop/Revisit/Demo

Needs Pillow 11.3 or later (it writes AVIF and WebP):

    python3 -m venv .context/venv && .context/venv/bin/pip install Pillow
    .context/venv/bin/python tools/images.py --shots ... --photos ...

--shots is a folder of <language>/<name>.png (or .webp, .jpg) straight from the simulator,
for example en/today.png. When it has a manifest.json, only the shots it marks clean are
used; one the manifest doesn't list, or lists as "not inspected", waits until it does (or
pass --unchecked once you have looked at them yourself, and --skip lang/name for any that
are broken). Each one becomes assets/img/shots/<language>/<name>-<width>.avif and .webp at a few
widths. --photos is a folder of the demo photos; each becomes
assets/img/photos/<name>-<width>.avif and .webp.

The script then lists everything in assets/img/shots/ and assets/img/photos/ in
assets/img/index.json, which tools/build.py reads to write srcset and to fall back to the
English shot when a language has none of its own. Run tools/build.py afterwards.

Only the screenshots the site shows are converted (SITE_SHOTS below); add a name there when
tools/build.py starts using a new one, or pass --all. When a shot is converted, older sizes
of the same shot are removed, so a sharper source replaces a smaller one cleanly. Nothing
else is deleted unless you pass --prune, which removes the shots of a language/name pair
that the given --shots folder no longer has (or no longer marks clean).
"""
import argparse
import hashlib
import json
import os
import re
import sys

try:
    from PIL import Image, features
except ImportError:
    sys.exit('Pillow is missing. See the top of tools/images.py.')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS_OUT = os.path.join(ROOT, 'assets/img/shots')
PHOTOS_OUT = os.path.join(ROOT, 'assets/img/photos')
INDEX = os.path.join(ROOT, 'assets/img/index.json')

# The screenshots tools/build.py puts on a page. Anything else in --shots is left alone.
SITE_SHOTS = {
    'today', 'capture', 'item', 'item-place', 'library', 'themes', 'search',   # hero, story, features
    'recap-2', 'recap-3', 'ask-dark', 'brief', 'garden-dark', 'trip-dark',     # the dark section
    'onboarding-1', 'onboarding-4',                                           # early access, privacy
    'ipad-today', 'ipad',                                                     # devices
    'widgets',                                                                # the Home Screen, in Everywhere
    'today-dark', 'ipad-today-dark', 'widgets-dark',                          # the same, when the visitor's system is dark
}
# The light version of a tool's screen, used only for a language that has no dark one.
STAND_INS = {'ask': 'ask-dark', 'garden': 'garden-dark', 'trip': 'trip-dark'}

# Widths in CSS pixels × device pixel ratio. A phone is shown 180 to 400 px wide.
PHONE_WIDTHS = [400, 640, 960]
WIDE_WIDTHS = [640, 1024, 1600]      # iPad shots
PHOTO_WIDTHS = [320, 640, 1200]
FORMATS = [('avif', {'quality': 62, 'speed': 6}), ('webp', {'quality': 80, 'method': 6})]
PHOTO_FORMATS = [('avif', {'quality': 55, 'speed': 6}), ('webp', {'quality': 76, 'method': 6})]
SOURCE_EXT = ('.png', '.webp', '.jpg', '.jpeg')
OUT_RE = re.compile(r'^(?P<name>.+)-(?P<w>\d+)\.(?P<ext>avif|webp)$')


def widths_for(im, ladder):
    """The ladder's widths that the source can fill, always ending with one at or near full size."""
    out = [w for w in ladder if w <= im.width]
    if not out or (im.width < ladder[-1] and im.width > out[-1] * 1.15):
        out.append(im.width)
    return out


SOURCES = {}     # 'shots/en/today' -> a short hash of the source file it was made from


def convert(src, out_dir, name, ladder, formats, force):
    """Writes every size of one image. It is skipped when the source is byte for byte the one
    the existing files were made from (index.json remembers its hash)."""
    key = os.path.relpath(os.path.join(out_dir, name), os.path.join(ROOT, 'assets/img')).replace(os.sep, '/')
    with open(src, 'rb') as f:
        digest = hashlib.sha1(f.read()).hexdigest()[:12]
    same = SOURCES.get(key) == digest
    SOURCES[key] = digest
    im = Image.open(src)
    im = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') and 'transparency' in im.info or im.mode == 'RGBA' else 'RGB')
    if im.mode == 'RGBA' and im.getextrema()[3][0] == 255:
        im = im.convert('RGB')
    os.makedirs(out_dir, exist_ok=True)
    made = 0
    widths = widths_for(im, ladder)
    for fn in os.listdir(out_dir):          # sizes left over from an earlier, smaller source
        m = OUT_RE.match(fn)
        if m and m.group('name') == name and int(m.group('w')) not in widths:
            os.remove(os.path.join(out_dir, fn))
    for w in widths:
        h = round(im.height * w / im.width)
        small = None
        for ext, opts in formats:
            dst = os.path.join(out_dir, '%s-%d.%s' % (name, w, ext))
            if same and not force and os.path.exists(dst):
                continue
            if small is None:
                small = im if w == im.width else im.resize((w, h), Image.LANCZOS)
            small.save(dst, **opts)
            made += 1
    return made


def clean_names(folder):
    """Reads manifest.json when there is one. Returns {(lang, name): True/False} for the shots it
    mentions (None for one it marks clean but "not inspected"), or None when the folder has no
    manifest. The manifest may be a list of entries
    or an object with a list under "shots"; an entry names its language ("lang"/"language"), its
    file or name ("name"/"file"/"path") and whether it is clean ("clean")."""
    path = os.path.join(folder, 'manifest.json')
    if not os.path.exists(path):
        return None
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    entries = []

    def walk(node, lang=None):
        if isinstance(node, list):
            for n in node:
                walk(n, lang)
        elif isinstance(node, dict):
            if 'clean' in node and any(k in node for k in ('name', 'file', 'path')):
                entries.append((lang, node))
                return
            for k, v in node.items():
                walk(v, k if isinstance(v, (dict, list)) and os.path.isdir(os.path.join(folder, k)) else lang)
    walk(data)
    out = {}
    for lang, e in entries:
        ref = str(e.get('path') or e.get('file') or e.get('name'))
        parts = ref.replace('\\', '/').split('/')
        name = os.path.splitext(parts[-1])[0]
        lang = e.get('lang') or e.get('language') or (parts[-2] if len(parts) > 1 else lang) or 'en'
        if not e.get('clean'):
            out[(lang, name)] = False
        elif str(e.get('inspected', '')).strip().lower() in ('not inspected', 'no', 'false'):
            out[(lang, name)] = None        # marked clean by default, but nobody has looked at it
        else:
            out[(lang, name)] = True
    return out


def do_shots(folder, only, force, prune, everything, unchecked, skip):
    """Converts the shots the site uses. With a manifest in the folder, a shot is taken only when
    the manifest marks it clean and inspected; one it doesn't mention, or that nobody has looked
    at yet, waits (or pass --unchecked once you have looked yourself, with --skip for the bad ones)."""
    clean = clean_names(folder)
    seen, made, skipped, waiting = set(), 0, [], []

    def usable(lang, name):
        if '%s/%s' % (lang, name) in skip:
            return False
        if clean is None:
            return True
        ok = clean.get((lang, name))
        return unchecked if ok is None else ok
    for lang in sorted(os.listdir(folder)):
        d = os.path.join(folder, lang)
        if not os.path.isdir(d) or lang.startswith('.') or (only and lang not in only):
            continue
        for fn in sorted(os.listdir(d)):
            name, ext = os.path.splitext(fn)
            if ext.lower() not in SOURCE_EXT or OUT_RE.match(fn):
                continue
            if name in STAND_INS and not everything:
                dark = STAND_INS[name]
                if any(os.path.exists(os.path.join(d, dark + e)) for e in SOURCE_EXT) and usable(lang, dark):
                    continue
            elif not (everything or name in SITE_SHOTS):
                continue
            if not usable(lang, name):
                ref = '%s/%s' % (lang, name)
                (skipped if ref in skip or clean.get((lang, name)) is False else waiting).append(ref)
                continue
            src = os.path.join(d, fn)
            with Image.open(src) as im:
                ladder = PHONE_WIDTHS if im.width < im.height * .6 else WIDE_WIDTHS
            made += convert(src, os.path.join(SHOTS_OUT, lang), name, ladder, FORMATS, force)
            seen.add((lang, name))
    if skipped:
        print('not clean, left out: ' + ', '.join(skipped))
    if waiting:
        print('not listed or not inspected in the manifest yet, left out (see --unchecked): ' + ', '.join(waiting))
    if prune:
        for lang in os.listdir(SHOTS_OUT):
            d = os.path.join(SHOTS_OUT, lang)
            if not os.path.isdir(d) or (only and lang not in only) or not os.path.isdir(os.path.join(folder, lang)):
                continue
            for fn in os.listdir(d):
                m = OUT_RE.match(fn)
                if m and (lang, m.group('name')) not in seen:
                    os.remove(os.path.join(d, fn))
    return made


def do_photos(folder, force):
    made = 0
    for fn in sorted(os.listdir(folder)):
        name, ext = os.path.splitext(fn)
        if ext.lower() in SOURCE_EXT:
            made += convert(os.path.join(folder, fn), PHOTOS_OUT, name, PHOTO_WIDTHS, PHOTO_FORMATS, force)
    return made


def scan(folder):
    """{name: [width, height, [widths], source hash]} for the images in one output folder. Width
    and height are those of the largest file. Only widths that exist in every format are listed."""
    found = {}
    if not os.path.isdir(folder):
        return found
    for fn in os.listdir(folder):
        m = OUT_RE.match(fn)
        if m:
            found.setdefault(m.group('name'), {}).setdefault(int(m.group('w')), set()).add(m.group('ext'))
    out = {}
    for name, by_w in sorted(found.items()):
        ws = sorted(w for w, exts in by_w.items() if exts >= {'avif', 'webp'})
        if not ws:
            continue
        key = os.path.relpath(os.path.join(folder, name), os.path.join(ROOT, 'assets/img')).replace(os.sep, '/')
        with Image.open(os.path.join(folder, '%s-%d.webp' % (name, ws[-1]))) as im:
            out[name] = [im.width, im.height, ws, SOURCES.get(key, '')]
    return out


def write_index():
    index = {'shots': {}, 'photos': scan(PHOTOS_OUT)}
    if os.path.isdir(SHOTS_OUT):
        for lang in sorted(os.listdir(SHOTS_OUT)):
            got = scan(os.path.join(SHOTS_OUT, lang))
            if got:
                index['shots'][lang] = got
    with open(INDEX, 'w', encoding='utf-8') as f:
        json.dump(index, f, indent=1, sort_keys=True)
        f.write('\n')
    return index


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--shots', help='folder of <language>/<name>.png screenshots')
    ap.add_argument('--photos', help='folder of demo photos')
    ap.add_argument('--only', nargs='*', help='languages to convert (default: all in --shots)')
    ap.add_argument('--all', action='store_true', help='convert every shot, not only the ones the site shows')
    ap.add_argument('--force', action='store_true', help='convert again even when the source has not changed')
    ap.add_argument('--prune', action='store_true', help='delete shots that --shots no longer has')
    ap.add_argument('--unchecked', action='store_true',
                    help="also take shots manifest.json doesn't list or marks 'not inspected' (look at them first)")
    ap.add_argument('--skip', nargs='*', default=[], metavar='LANG/NAME',
                    help='shots to leave out whatever the manifest says, for example de/ask')
    a = ap.parse_args()
    if not (features.check('avif') and features.check('webp')):
        sys.exit('This Pillow cannot write AVIF and WebP. Install Pillow 11.3 or later.')
    if os.path.exists(INDEX):          # the sources the existing files were made from
        with open(INDEX, encoding='utf-8') as f:
            old = json.load(f)
        for name, meta in old.get('photos', {}).items():
            SOURCES['photos/' + name] = (meta + [''])[3]
        for lang, shots in old.get('shots', {}).items():
            for name, meta in shots.items():
                SOURCES['shots/%s/%s' % (lang, name)] = (meta + [''])[3]
    made = 0
    if a.shots:
        made += do_shots(os.path.expanduser(a.shots), a.only, a.force, a.prune, a.all, a.unchecked, set(a.skip))
    if a.photos:
        made += do_photos(os.path.expanduser(a.photos), a.force)
    index = write_index()
    n = sum(len(v) for v in index['shots'].values())
    print('wrote %d files; index lists %d shots in %d languages and %d photos'
          % (made, n, len(index['shots']), len(index['photos'])))


if __name__ == '__main__':
    main()
