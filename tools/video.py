#!/usr/bin/env python3
"""Turns Simulator screen recordings into the short clips that play inside the device frames.

    python3 tools/video.py --clips /path/to/video

--clips is a folder of <language>/<name>.mp4 (or .mov) masters, for example en/today-sort.mp4,
with a manifest.json beside the language folders. A clip is used only when the manifest
marks it clean (pass --unchecked once you have watched the others yourself, and
--skip lang/name for any that are broken). Each one becomes

    assets/video/<language>/<name>.mp4       H.264, 660 px wide, plays everywhere
    assets/video/<language>/<name>.av1.mp4   AV1, 660 px, kept when it is at least 10% smaller
    assets/video/<language>/<name>-480.mp4   H.264, 480 px, for screens up to 600 px wide

    assets/video/<language>/<name>-poster-<width>.avif and .webp   the clip's first frame

at 30 frames a second, without sound. The poster is the still the page shows under the
clip, so nothing jumps when the clip starts. The page shows the device at 180 to 400 px, so
660 px is sharp on a desktop without the weight of the 1206 px master, and a phone, where
the frame is at most 250 px wide, gets a file about half that size.
The script then writes assets/video/index.json, which tools/build.py reads: a frame gets a
clip only when its language has one, and keeps its screenshot otherwise. Run tools/build.py
afterwards.

It needs ffmpeg. This Mac has none installed, so use the copy that comes with the
ffmpeg-static npm package, kept out of the repository in .context/:

    cd .context && npm install ffmpeg-static && cd ..
    python3 tools/video.py --clips /path/to/video

The script looks for ffmpeg in --ffmpeg, then $FFMPEG, then
.context/node_modules/ffmpeg-static/ffmpeg, then on the PATH. ffmpeg is only needed to
convert clips; building the pages still needs nothing but Python 3.

Only the clips the site shows are converted (SITE_CLIPS below); add a name there when
tools/build.py starts using a new one, or pass --all. Nothing is converted twice: the
script remembers each master's hash in the index. --prune removes converted clips whose
master is gone or no longer clean. --no-av1 skips the AV1 file (it takes a few minutes a
clip).
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets/video')
INDEX = os.path.join(OUT, 'index.json')

# The clips tools/build.py puts on a page. Anything else in --clips is left alone.
SITE_CLIPS = {'today-sort', 'capture',                     # the scroll story
              'search',                                    # the search card
              'recap', 'brief', 'garden-dark', 'trip-dark',  # the dark panel
              'ipad-today'}                                # the device lineup
# A converted clip that stays although its master no longer qualifies. The capture master was
# replaced by a take with a longer hitch (the manifest now marks it not clean); the file here was
# made from the earlier take, which the manifest marked clean at the time. --prune leaves it.
KEPT = {'en/capture'}

# Where a clip is cut, in seconds of the master. Nothing else about a clip is edited.
#   start:  the clip begins here instead of at 0 (the master opens on Today before it reaches
#           the screen the section is about).
#   rotate: for a clip that loops (its last frame matches its first), the loop begins here
#           instead of at 0, so its first frame, which is also its still, shows the feature.
# Check these again when a master is re-recorded: pick a moment where the screen is at rest.
CUTS = {
    'capture': {'rotate': 8.9},          # the note is typed, Save not yet tapped
    'search': {'start': 4.4},            # the Search tab is open and at rest, a second before typing
}
POSTER_WIDTHS = [400, 640, 960]      # the still under each clip, as AVIF and WebP

WIDTH = 660          # pixels; the height follows the master's shape
SMALL = 480          # for phones
WIDE = {'ipad-today': 880}     # a landscape iPad recording is shown wider than a phone
FPS = 30
# -crf: lower is sharper and heavier. These were chosen by eye on the Today clip: text stays
# crisp and photos keep their grain at about 60 KB a second (H.264) and 50 KB (AV1).
H264 = ['-c:v', 'libx264', '-profile:v', 'high', '-level', '4.0', '-pix_fmt', 'yuv420p',
        '-crf', '28', '-preset', 'veryslow', '-tune', 'animation', '-g', '90']
AV1 = ['-c:v', 'libsvtav1', '-preset', '6', '-crf', '44', '-svtav1-params', 'tune=0:scm=1',
       '-pix_fmt', 'yuv420p', '-g', '90']


# From the manifest: whether a clip's last frame matches its first, so it can loop without a cut.
LOOPS = {}


def find_ffmpeg(given):
    for c in (given, os.environ.get('FFMPEG'),
              os.path.join(ROOT, '.context/node_modules/ffmpeg-static/ffmpeg'), shutil.which('ffmpeg')):
        if c and os.path.exists(c):
            return c
    sys.exit('ffmpeg not found. See the top of tools/video.py.')


def clean_names(folder):
    """Reads manifest.json. Returns {(lang, name): True/False} for the clips it mentions, or
    None when there is no manifest. The manifest may be a list of entries or an object holding
    lists; an entry names its language ("lang"/"language"), its file or name
    ("name"/"file"/"path") and whether it is clean ("clean")."""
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
        out[(lang, name)] = bool(e.get('clean'))
        LOOPS[(lang, name)] = bool(e.get('loops', True))
    return out


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()[:16]


def probe(ffmpeg, path):
    """Width, height and length in seconds, read from ffmpeg's own description of the file."""
    text = subprocess.run([ffmpeg, '-hide_banner', '-i', path], capture_output=True, text=True).stderr
    size = re.search(r'Video:.*?(\d{2,5})x(\d{2,5})', text)
    dur = re.search(r'Duration: (\d+):(\d+):([\d.]+)', text)
    if not size or not dur:
        sys.exit('cannot read ' + path)
    h, m, s = dur.groups()
    return int(size.group(1)), int(size.group(2)), round(int(h) * 3600 + int(m) * 60 + float(s), 2)


def encode(ffmpeg, src, dst, codec, width=WIDTH, cut=None):
    tmp = dst + '.part.mp4'
    cut = cut or {}
    size = 'fps=%d,scale=%d:-2:flags=lanczos' % (FPS, width)
    cmd = [ffmpeg, '-hide_banner', '-loglevel', 'error', '-y']
    if cut.get('start'):
        cmd += ['-ss', str(cut['start'])]
    cmd += ['-i', src, '-an']
    if cut.get('rotate'):
        t = cut['rotate']
        cmd += ['-filter_complex',
                '[0:v]%s,split[x][y];[x]trim=start=%s,setpts=PTS-STARTPTS[a];[y]trim=end=%s,setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1'
                % (size, t, t)]
    else:
        cmd += ['-vf', size]
    cmd += codec + ['-movflags', '+faststart', tmp]
    r = subprocess.run(cmd, capture_output=True, text=True)      # the AV1 encoder is chatty
    if r.returncode != 0:
        if os.path.exists(tmp):
            os.remove(tmp)
        sys.exit('ffmpeg failed on %s\n%s' % (src, r.stderr[-2000:]))
    os.replace(tmp, dst)


def posters(ffmpeg, src, base, cut):
    """The clip's first frame as a still, sharp enough for a 3x phone. Returns [w, h, widths]."""
    at = (cut or {}).get('start') or (cut or {}).get('rotate') or 0
    w = h = 0
    for width in POSTER_WIDTHS:
        for ext, opts in (('webp', ['-c:v', 'libwebp', '-quality', '82', '-compression_level', '6']),
                          ('avif', ['-c:v', 'libaom-av1', '-still-picture', '1', '-crf', '30', '-cpu-used', '4'])):
            dst = '%s-poster-%d.%s' % (base, width, ext)
            r = subprocess.run([ffmpeg, '-hide_banner', '-loglevel', 'error', '-y', '-ss', str(at), '-i', src, '-frames:v', '1',
                                '-vf', 'scale=%d:-2:flags=lanczos' % width, '-pix_fmt', 'yuv420p'] + opts + [dst],
                               capture_output=True, text=True)
            if r.returncode != 0:
                sys.exit('ffmpeg failed on the poster of %s\n%s' % (src, r.stderr[-1500:]))
    sw, sh, _ = probe(ffmpeg, src)
    return [sw, sh, POSTER_WIDTHS]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--clips', required=True, help='folder of <language>/<name>.mp4 masters with a manifest.json')
    ap.add_argument('--ffmpeg', help='path to ffmpeg')
    ap.add_argument('--only', nargs='*', help='languages to convert (default: all in --clips)')
    ap.add_argument('--all', action='store_true', help='convert every clip, not only the ones the site shows')
    ap.add_argument('--force', action='store_true', help='convert again even when the master has not changed')
    ap.add_argument('--prune', action='store_true', help='delete converted clips whose master is gone or not clean')
    ap.add_argument('--unchecked', action='store_true', help="also take clips manifest.json doesn't list (watch them first)")
    ap.add_argument('--skip', nargs='*', default=[], metavar='LANG/NAME', help='clips to leave out, for example en/search')
    ap.add_argument('--no-av1', action='store_true', help='write only the H.264 file')
    a = ap.parse_args()
    ffmpeg = find_ffmpeg(a.ffmpeg)
    folder = os.path.expanduser(a.clips)
    clean = clean_names(folder)
    if clean is None and not a.unchecked:
        sys.exit('No manifest.json in %s. Pass --unchecked to convert clips you have watched yourself.' % folder)
    index = {}
    if os.path.exists(INDEX):
        with open(INDEX, encoding='utf-8') as f:
            index = json.load(f)
    made, waiting, seen = 0, [], set()
    langs = sorted(d for d in os.listdir(folder) if os.path.isdir(os.path.join(folder, d)))
    for lang in langs:
        if a.only and lang not in a.only:
            continue
        for fn in sorted(os.listdir(os.path.join(folder, lang))):
            name, ext = os.path.splitext(fn)
            if ext.lower() not in ('.mp4', '.mov', '.m4v') or (name not in SITE_CLIPS and not a.all):
                continue
            key = '%s/%s' % (lang, name)
            state = (clean or {}).get((lang, name))
            if key in a.skip or state is False:
                continue
            if state is None and not a.unchecked:
                waiting.append(key)
                continue
            seen.add(key)
            src = os.path.join(folder, lang, fn)
            cut = CUTS.get(name)
            digest = sha(src) + ('+' + json.dumps(cut, sort_keys=True) if cut else '') + '+p'
            old = index.get(lang, {}).get(name, {})
            dst = os.path.join(OUT, lang, name + '.mp4')
            av1 = os.path.join(OUT, lang, name + '.av1.mp4')
            small = os.path.join(OUT, lang, '%s-%d.mp4' % (name, SMALL))
            want_av1 = not a.no_av1
            if (not a.force and old.get('src') == digest and os.path.exists(dst) and os.path.exists(small)
                    and (os.path.exists(av1) or not want_av1 or not old.get('av1'))):
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            w, h, seconds = probe(ffmpeg, src)
            print('converting %s (%dx%d, %.1f s)' % (key, w, h, seconds), flush=True)
            width = WIDE.get(name, WIDTH)
            encode(ffmpeg, src, dst, H264, width, cut)
            encode(ffmpeg, src, small, H264, SMALL, cut)
            poster = posters(ffmpeg, src, os.path.join(OUT, lang, name), cut)
            made += 2 + 2 * len(POSTER_WIDTHS)
            if want_av1:
                encode(ffmpeg, src, av1, AV1, width, cut)
                made += 1
                if os.path.getsize(av1) > os.path.getsize(dst) * .9:   # under 10% smaller: keep one file
                    os.remove(av1)
            elif os.path.exists(av1):
                os.remove(av1)
            ow, oh, seconds = probe(ffmpeg, dst)
            index.setdefault(lang, {})[name] = {
                'w': ow, 'h': oh, 's': seconds, 'src': digest,
                'mp4': os.path.getsize(dst), 'av1': os.path.getsize(av1) if os.path.exists(av1) else 0,
                'small': os.path.getsize(small), 'sw': SMALL, 'loop': LOOPS.get((lang, name), True), 'poster': poster}
    if a.prune:
        for lang in [l for l in index if l in langs and (not a.only or l in a.only)]:
            for name in list(index[lang]):
                if '%s/%s' % (lang, name) not in seen and '%s/%s' % (lang, name) not in KEPT:
                    for f in ([name + '.mp4', name + '.av1.mp4', '%s-%d.mp4' % (name, SMALL)]
                              + ['%s-poster-%d.%s' % (name, w, e) for w in POSTER_WIDTHS for e in ('webp', 'avif')]):
                        p = os.path.join(OUT, lang, f)
                        if os.path.exists(p):
                            os.remove(p)
                    del index[lang][name]
                    print('removed %s/%s' % (lang, name))
    index = {l: dict(sorted(v.items())) for l, v in sorted(index.items()) if v}
    os.makedirs(OUT, exist_ok=True)
    with open(INDEX, 'w', encoding='utf-8') as f:
        json.dump(index, f, indent=1, sort_keys=True)
        f.write('\n')
    if waiting:
        print('not in the manifest yet, left out (see --unchecked): ' + ', '.join(waiting))
    total = sum(m['mp4'] for v in index.values() for m in v.values())
    print('wrote %d files; index lists %d clips in %d languages (%d KB of H.264)'
          % (made, sum(len(v) for v in index.values()), len(index), total // 1024))


if __name__ == '__main__':
    main()
