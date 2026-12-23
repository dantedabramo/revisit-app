#!/usr/bin/env python3
"""Builds the Revisit website in every language the app ships.

    python3 tools/build.py

Text lives in i18n/<code>.json (en.json is the master). Screenshots live in
assets/img/shots/<code>/. English is written to the site root, every other
language to its own folder (fr/, de/, ja/, ...), plus 404.html, sitemap.xml and
robots.txt. Never edit the generated .html files by hand: change this script or
the JSON and rebuild.
"""
import html
import json
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------------------
# Configuration. These are the only values to change when the site goes live.
# ---------------------------------------------------------------------------

# The public address of the site, with a trailing slash. It is only used where a
# URL must be absolute: canonical and hreflang links, og:url, og:image,
# sitemap.xml and robots.txt. Every link inside the site is relative, so the
# site works from any address. This default is where GitHub Pages serves the
# repository; change it when a custom domain is set (and add a CNAME file then).
SITE = 'https://dantedabramo.github.io/revisit-app/'

# Revisit isn't on the App Store yet. When it is, set APP_ID (the number in the
# App Store link) and every "Coming soon" button becomes an App Store link.
APP_ID = ''
APP_URL = 'https://apps.apple.com/app/id' + APP_ID if APP_ID else ''

# The beta sign-up and the support form post here. It is the app's own relay
# (Relay/worker.js, POST /feedback), which stores the note for the developer.
FEEDBACK_URL = 'https://revisit-relay.dantedabramo.workers.dev/feedback'

# Prices come from the app's StoreKit configuration
# (Revisit/Features/Pro/Product.storekit), in US dollars.
PRICES = {
    'plus_month': 3.99, 'plus_year': 29.99,
    'pro_month': 7.99, 'pro_year': 59.99,
    'lifetime': 199.00,
    'pack_250': 2.99, 'pack_1000': 7.99,
}

UPDATED = '2026-12-22'  # date shown on the privacy policy and terms

# code, folder, <html lang>, og:locale, native name, writing direction
LANGS = [
    ('en', '', 'en', 'en_US', 'English', 'ltr'),
    ('fr-CA', 'fr-ca/', 'fr-CA', 'fr_CA', 'Français (Canada)', 'ltr'),
    ('fr', 'fr/', 'fr', 'fr_FR', 'Français (France)', 'ltr'),
    ('es', 'es/', 'es', 'es_ES', 'Español (España)', 'ltr'),
    ('es-419', 'es-419/', 'es-419', 'es_MX', 'Español (Latinoamérica)', 'ltr'),
    ('pt-BR', 'pt-br/', 'pt-BR', 'pt_BR', 'Português (Brasil)', 'ltr'),
    ('de', 'de/', 'de', 'de_DE', 'Deutsch', 'ltr'),
    ('it', 'it/', 'it', 'it_IT', 'Italiano', 'ltr'),
    ('nl', 'nl/', 'nl', 'nl_NL', 'Nederlands', 'ltr'),
    ('sv', 'sv/', 'sv', 'sv_SE', 'Svenska', 'ltr'),
    ('pl', 'pl/', 'pl', 'pl_PL', 'Polski', 'ltr'),
    ('tr', 'tr/', 'tr', 'tr_TR', 'Türkçe', 'ltr'),
    ('ru', 'ru/', 'ru', 'ru_RU', 'Русский', 'ltr'),
    ('id', 'id/', 'id', 'id_ID', 'Bahasa Indonesia', 'ltr'),
    ('hi', 'hi/', 'hi', 'hi_IN', 'हिन्दी', 'ltr'),
    ('ar', 'ar/', 'ar', 'ar_AR', 'العربية', 'rtl'),
    ('ja', 'ja/', 'ja', 'ja_JP', '日本語', 'ltr'),
    ('ko', 'ko/', 'ko', 'ko_KR', '한국어', 'ltr'),
    ('zh-Hans', 'zh-hans/', 'zh-Hans', 'zh_CN', '简体中文', 'ltr'),
    ('zh-Hant', 'zh-hant/', 'zh-Hant', 'zh_TW', '繁體中文', 'ltr'),
]
CJK = ('ja', 'zh-Hans', 'zh-Hant')
PAGES = ['index.html', 'support.html', 'privacy.html', 'terms.html']

# How each language writes a US-dollar price. {n} is the number.
USD = {
    'en': ('$%s', '.'), 'fr-CA': ('%s $ US', ','), 'fr': ('%s $ US', ','), 'es': ('%s US$', ','),
    'es-419': ('US$%s', '.'), 'pt-BR': ('US$ %s', ','), 'de': ('%s US$', ','), 'it': ('%s USD', ','),
    'nl': ('US$ %s', ','), 'sv': ('%s US$', ','), 'pl': ('%s USD', ','), 'tr': ('%s ABD$', ','),
    'ru': ('%s $', ','), 'id': ('US$%s', ','), 'hi': ('$%s', '.'), 'ar': ('%s دولار أمريكي', '.'),
    'ja': ('US$%s', '.'), 'ko': ('US$%s', '.'), 'zh-Hans': ('US$%s', '.'), 'zh-Hant': ('US$%s', '.'),
}
# Western digits everywhere, as the App Store shows them in these regions.
THOUSANDS = {'en': ',', 'fr-CA': '\u202f', 'fr': '\u202f', 'es': '.', 'es-419': ',', 'pt-BR': '.', 'de': '.',
             'it': '.', 'nl': '.', 'sv': '\u00a0', 'pl': '\u00a0', 'tr': '.', 'ru': '\u00a0', 'id': '.',
             'hi': ',', 'ar': ',', 'ja': ',', 'ko': ',', 'zh-Hans': ',', 'zh-Hant': ','}

# Screens taken from the app. A language without its own copy of a screen uses
# the English one, so a missing file never breaks a page.
# Dates shown inside the demos: the recap's week, the Lock Screen's date and the Mac's menu bar clock.
DATES = {
    'en': ('Dec 11', 'Dec 17', 'Friday, December 18', 'Fri 9:41 AM'),
    'fr-CA': ('11 déc.', '17 déc.', 'vendredi 18 décembre', 'ven. 09 h 41'),
    'fr': ('11 déc.', '17 déc.', 'vendredi 18 décembre', 'ven. 09:41'),
    'es': ('11 dic', '17 dic', 'viernes, 18 de diciembre', 'vie 9:41'),
    'es-419': ('11 dic', '17 dic', 'viernes, 18 de diciembre', 'vie 9:41 a.m.'),
    'pt-BR': ('11 de dez.', '17 de dez.', 'sexta-feira, 18 de dezembro', 'sex. 09:41'),
    'de': ('11. Dez.', '17. Dez.', 'Freitag, 18. Dezember', 'Fr. 09:41'),
    'it': ('11 dic', '17 dic', 'venerdì 18 dicembre', 'ven 09:41'),
    'nl': ('11 dec', '17 dec', 'vrijdag 18 december', 'vr 09:41'),
    'sv': ('11 dec.', '17 dec.', 'fredag 18 december', 'fre 09:41'),
    'pl': ('11 gru', '17 gru', 'piątek, 18 grudnia', 'pt. 09:41'),
    'tr': ('11 Ara', '17 Ara', '18 Aralık Cuma', 'Cum 09:41'),
    'ru': ('11 дек.', '17 дек.', 'пятница, 18 декабря', 'пт 09:41'),
    'id': ('11 Des', '17 Des', 'Jumat, 18 Desember', 'Jum 09.41'),
    'hi': ('11 दिस॰', '17 दिस॰', 'शुक्रवार, 18 दिसंबर', 'शुक्र 9:41 am'),
    'ar': ('11 ديسمبر', '17 ديسمبر', 'الجمعة، 18 ديسمبر', 'الجمعة 9:41 ص'),
    'ja': ('12月11日', '12月17日', '12月18日 金曜日', '12月18日(金) 9:41'),
    'ko': ('12월 11일', '12월 17일', '12월 18일 금요일', '12월 18일 (금) 오전 9:41'),
    'zh-Hans': ('12月11日', '12月17日', '12月18日 星期五', '12月18日 周五 上午9:41'),
    'zh-Hant': ('12月11日', '12月17日', '12月18日 星期五', '12月18日 週五 上午9:41'),
}

# What tools/images.py made: {'shots': {language: {name: [width, height, [widths], source hash]}}, 'photos': {...}}.
with open(os.path.join(ROOT, 'assets/img/index.json'), encoding='utf-8') as _f:
    IMAGES = json.load(_f)

# The clips tools/video.py made: {language: {name: {w, h, s, mp4, av1}}}.
CLIPS = {}
if os.path.exists(os.path.join(ROOT, 'assets/video/index.json')):
    with open(os.path.join(ROOT, 'assets/video/index.json'), encoding='utf-8') as _f:
        CLIPS = json.load(_f)

# Pages of this site are fetched ahead when a link is hovered or touched, so the next page
# opens at once. Browsers that don't know speculation rules ignore the block.
SPECULATION = json.dumps({'prefetch': [{'where': {'and': [
    {'href_matches': '/*'}, {'not': {'selector_matches': '[href^="#"]'}}]}, 'eagerness': 'moderate'}]}, separators=(',', ':'))

# The photo on each of the search demo's saves, in the order of home.search_demo.items.
SD_PHOTOS = ['pourover', 'ramen', 'winter', '', 'nata', 'pasta', '', '', '']

# The dark section shows the tools in dark mode. home.tools.items names each tool's screen. A
# language that has the light screen but not the dark one shows its own light screen, since the
# right language matters more than the right appearance.
TOOL_SHOTS = {'ask': ('ask-dark', 'ask'), 'brief': ('brief',), 'garden': ('garden-dark', 'garden'),
              'trip': ('trip-dark', 'trip')}


# ---------------------------------------------------------------------------
# Icons (SF Symbol look-alikes, drawn for the web)
# ---------------------------------------------------------------------------
def svg(path, extra=''):
    return '<svg viewBox="0 0 24 24" aria-hidden="true"%s>%s</svg>' % (extra, path)


ICONS = {
    'globe': svg('<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.6 2.6 3.8 5.6 3.8 9s-1.2 6.4-3.8 9c-2.6-2.6-3.8-5.6-3.8-9S9.4 5.6 12 3Z"/>'),
    'chev': svg('<path d="M6 9l6 6 6-6"/>'),
    'arrow': svg('<path d="M5 12h14M13 6l6 6-6 6"/>', ' class="flip"'),
    'back': svg('<path d="M15 6l-6 6 6 6"/>', ' class="flip"'),
    'check': svg('<path d="M5 12.5 10 17l9-10"/>'),
    'dash': svg('<path d="M7 12h10"/>'),
    'bolt': svg('<path d="M13 2 4.5 13.5H11L10 22l8.5-11.5H12L13 2Z" fill="currentColor" stroke="none"/>'),
    'spark': svg('<path d="M12 3.5 14 10l6.5 2-6.5 2-2 6.5-2-6.5-6.5-2L10 10Z"/><path d="M19 3v3M17.5 4.5h3"/>'),
    'share': svg('<path d="M12 3v12M7.5 7.5 12 3l4.5 4.5"/><path d="M6 11H5a1 1 0 0 0-1 1v8a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-8a1 1 0 0 0-1-1h-1"/>'),
    'plus': svg('<path d="M12 5v14M5 12h14"/>'),
    'mic': svg('<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21"/>'),
    'photo': svg('<rect x="3" y="5" width="18" height="14" rx="3"/><circle cx="9" cy="10" r="1.6"/><path d="m4 17 5-5 4 4 3-3 4 4"/>'),
    'import': svg('<path d="M12 3v11M7.5 9.5 12 14l4.5-4.5"/><path d="M4 15v3a3 3 0 0 0 3 3h10a3 3 0 0 0 3-3v-3"/>'),
    'copy': svg('<rect x="8" y="8" width="12" height="12" rx="3"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>'),
    'book': svg('<path d="M12 6.5C10.3 5.2 7.9 4.6 4 4.8v13c3.9-.2 6.3.4 8 1.7 1.7-1.3 4.1-1.9 8-1.7v-13c-3.9-.2-6.3.4-8 1.7Z"/><path d="M12 6.5v13"/>'),
    'pin': svg('<path d="M12 21s-6-5.4-6-10a6 6 0 0 1 12 0c0 4.6-6 10-6 10Z"/><circle cx="12" cy="11" r="2.2"/>'),
    'bag': svg('<path d="M5 8h14l-1 12H6L5 8Z"/><path d="M9 8V6.5a3 3 0 0 1 6 0V8"/>'),
    'bulb': svg('<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3Z"/>'),
    'bookmark': svg('<path d="M7 3.5h10v17l-5-3.6-5 3.6Z"/>'),
    'clock': svg('<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>'),
    'loop': svg('<path d="M20 12a8 8 0 1 1-2.3-5.6"/><path d="M20 4.5v4h-4"/>'),
    'zz': svg('<path d="M14 4h5l-5 5h5M4.5 13a7.5 7.5 0 1 0 10.5 6.9A6 6 0 0 1 4.5 13Z"/>'),
    'wave': svg('<path d="M7 11V6.5a1.5 1.5 0 0 1 3 0V11M10 10V4.5a1.5 1.5 0 0 1 3 0V10M13 10V5.5a1.5 1.5 0 0 1 3 0V12M7 11a1.5 1.5 0 0 0-3 0v2.5C4 18 7 21 11.5 21c3.6 0 5.8-2.2 6.4-5.1L19.5 10a1.5 1.5 0 0 0-3-.5"/>'),
    'search': svg('<circle cx="10.5" cy="10.5" r="6"/><path d="m15 15 5 5"/>'),
    'text': svg('<path d="M5 6h14M5 10h14M5 14h9M5 18h6"/>'),
    'lock': svg('<rect x="5" y="10.5" width="14" height="10" rx="2.5"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.5"/>'),
    'bell': svg('<path d="M6 16V11a6 6 0 0 1 12 0v5l1.5 2h-15L6 16Z"/><path d="M10 20.5a2 2 0 0 0 4 0"/>'),
    'widget': svg('<rect x="3.5" y="3.5" width="7.5" height="7.5" rx="2"/><rect x="13" y="3.5" width="7.5" height="7.5" rx="2"/><rect x="3.5" y="13" width="17" height="7.5" rx="2"/>'),
    'island': svg('<rect x="2.5" y="8" width="19" height="8" rx="4"/><circle cx="17" cy="12" r="1.5" fill="currentColor"/>'),
    'switch': svg('<rect x="3" y="7" width="18" height="10" rx="5"/><circle cx="16" cy="12" r="3"/>'),
    'siri': svg('<circle cx="12" cy="12" r="8.5"/><path d="M6 12c1.5-3 3-3 4 0s2.5 3 4 0 2.5-3 4 0"/>'),
    'map': svg('<path d="M9 4 3.5 6v14L9 18l6 2 5.5-2V4L15 6 9 4Z"/><path d="M9 4v14M15 6v14"/>'),
    'quote': svg('<path d="M5 6h14v10H9l-4 3.5V6Z"/>'),
    'cloud': svg('<path d="M7 18h10.5a4 4 0 0 0 .5-8 6 6 0 0 0-11.6 1.4A3.4 3.4 0 0 0 7 18Z"/>'),
    'shield': svg('<path d="M12 3 5 6v5.5c0 4.4 3 8 7 9.5 4-1.5 7-5.1 7-9.5V6l-7-3Z"/><path d="m9 12 2 2 4-4"/>'),
    'device': svg('<rect x="6.5" y="2.5" width="11" height="19" rx="2.5"/><path d="M10.5 5h3"/>'),
    'eye': svg('<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="3"/>', ''),
    'trash': svg('<path d="M4.5 7h15M9.5 7V4.5h5V7M6.5 7l1 13h9l1-13"/>'),
    'mail': svg('<rect x="3" y="5.5" width="18" height="13" rx="2.5"/><path d="m4 7 8 6 8-6"/>'),
    'headphones': svg('<path d="M4 15v-3a8 8 0 0 1 16 0v3"/><rect x="3.5" y="14" width="4" height="6.5" rx="1.5"/><rect x="16.5" y="14" width="4" height="6.5" rx="1.5"/>'),
    'leaf': svg('<path d="M5 19c0-8 5-14 15-14 0 10-6 15-14 15"/><path d="M5 19c3-4 6-6.5 9.5-8"/>'),
    'plane': svg('<path d="M21 4 3 11l6 2.5L11.5 20 15 15l4 3L21 4Z"/><path d="m9 13.5 6-5"/>'),
    'people': svg('<circle cx="9" cy="8.5" r="3.2"/><path d="M3 19.5c.6-3.3 3-5.2 6-5.2s5.4 1.9 6 5.2"/><circle cx="16.5" cy="9" r="2.6"/><path d="M16.2 14.3c2.6.2 4.3 1.9 4.8 4.7"/>'),
    'menu_bar': svg('<rect x="3" y="4" width="18" height="16" rx="2.5"/><path d="M3 8h18M15 6h3"/>'),
    'pause': svg('<path d="M8.5 5.5v13M15.5 5.5v13" stroke-width="2.6"/>'),
    'play': svg('<path d="M7.5 5v14l11-7Z" fill="currentColor"/>'),
    'keyboard': svg('<rect x="2.5" y="6" width="19" height="12" rx="2.5"/><path d="M6 10h.01M9 10h.01M12 10h.01M15 10h.01M18 10h.01M8 14h8"/>'),
    'help': svg('<circle cx="12" cy="12" r="9"/><path d="M9.4 9.4a2.7 2.7 0 1 1 3.9 2.4c-.8.4-1.3 1-1.3 1.9"/><path d="M12 17h.01"/>'),
    'doc': svg('<path d="M7 3h7l4.5 4.5V20a1 1 0 0 1-1 1h-10a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1Z"/><path d="M14 3v4.5h4.5M9.5 12.5h5M9.5 16.5h5"/>'),
    'printer': svg('<path d="M7 9V4h10v5"/><rect x="3.5" y="9" width="17" height="8" rx="2"/><rect x="7" y="14" width="10" height="6.5" rx="1"/>'),
    'link': svg('<path d="M10.5 13.5a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1.2 1.2"/><path d="M13.5 10.5a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1.2-1.2"/>'),
    'nope': svg('<circle cx="12" cy="12" r="8.5"/><path d="m6 6 12 12"/>'),
    'alert': svg('<path d="M12 4 2.8 19.5h18.4L12 4Z"/><path d="M12 10v4.5M12 17.2h.01"/>'),
    'tag': svg('<path d="M3.5 12.5v-8h8l9 9-8 8-9-9Z"/><circle cx="8" cy="9" r="1.3"/>'),
    'devices': svg('<rect x="2.5" y="5" width="13" height="9.5" rx="1.6"/><path d="M1 17.5h11.5"/><rect x="15.5" y="9" width="6.5" height="12" rx="1.7"/>'),
    'relay': svg('<path d="M4 8h13M13.5 4.5 17 8l-3.5 3.5"/><path d="M20 16H7M10.500 12.500 7 16l3.500 3.500"/>', ' class="flip"'),
}

INTENT_ICON = {'read': 'book', 'try': 'pin', 'buy': 'bag', 'idea': 'bulb', 'reference': 'bookmark'}


def esc(s):
    return html.escape(s, quote=False)


def attr(s):
    """Plain text for an attribute: drop tags, escape quotes."""
    return html.escape(re.sub(r'<[^>]+>', '', s), quote=True)


def load(code):
    with open(os.path.join(ROOT, 'i18n', code + '.json'), encoding='utf-8') as f:
        return json.load(f)


def pretty(page):
    return page[:-len('index.html')] if page.endswith('index.html') else page


def money(code, amount):
    fmt, dec = USD[code]
    whole, cents = ('%.2f' % amount).split('.')
    groups = []
    while len(whole) > 3:
        groups.insert(0, whole[-3:])
        whole = whole[:-3]
    groups.insert(0, whole)
    n = THOUSANDS[code].join(groups) + dec + cents
    return fmt % n


def number(code, n):
    s = str(n)
    if len(s) <= 3 or (code in ('es', 'pl') and len(s) == 4):  # Spanish and Polish leave four-digit numbers ungrouped
        return s
    groups = []
    while len(s) > 3:
        groups.insert(0, s[-3:])
        s = s[:-3]
    groups.insert(0, s)
    return THOUSANDS[code].join(groups)


class Page:
    def __init__(self, lang, page, all_text):
        self.code, self.folder, self.lang, self.locale, self.native, self.dir = lang
        self.page = page
        self.t = all_text[self.code]
        self.en = all_text['en']
        self.up = '../' if self.folder else ''   # from this page to the site root

    # ---------- helpers ----------
    def fill(self, s):
        links = {'support': 'support.html', 'privacy': 'privacy.html', 'terms': 'terms.html',
                 'home': 'index.html', 'en_page': self.up + self.page, 'beta': 'index.html#beta',
                 'pricing': 'index.html#pricing'}
        for k, v in links.items():
            s = s.replace('{' + k + '}', v)
        for k, v in PRICES.items():
            s = s.replace('{price_' + k + '}', money(self.code, v))
        return s

    def asset(self, path):
        return self.up + 'assets/' + path

    def has_shot(self, name):
        """True when this language, or English, has the screenshot."""
        shots = IMAGES['shots']
        return name in shots.get(self.code, {}) or name in shots.get('en', {})

    def own_shot(self, name):
        return name in IMAGES['shots'].get(self.code, {})

    def tool_shot(self, key):
        names = TOOL_SHOTS[key]
        return next((n for n in names if self.own_shot(n)), names[0])

    def picture(self, folder, name, meta, alt, sizes, lazy=True, cls='', dark=None):
        """A <picture> with AVIF first and WebP behind it, at every width the image has. dark is
        (name, meta) of the same picture in the dark appearance, shown when the system is dark."""
        w, h, widths = meta[:3]
        path = lambda n: self.asset(('%s/%s' if folder.startswith('video/') else 'img/%s/%s') % (folder, n))
        srcset = lambda n, ws, ext: ', '.join('%s-%d.%s %dw' % (path(n), x, ext, x) for x in ws)
        mid = widths[min(1, len(widths) - 1)]
        load = 'loading="lazy"' if lazy else 'fetchpriority="high"'
        night = ''.join('<source media="screen and (prefers-color-scheme:dark)" type="image/%s" srcset="%s" sizes="%s">'
                        % (ext, srcset(dark[0], dark[1][2], ext), sizes) for ext in ('avif', 'webp')) if dark else ''
        return ('<picture%s>%s<source type="image/avif" srcset="%s" sizes="%s">'
                '<img src="%s-%d.webp" srcset="%s" sizes="%s" alt="%s" width="%d" height="%d" %s decoding="async"></picture>'
                % (' class="%s"' % cls if cls else '', night, srcset(name, widths, 'avif'), sizes, path(name), mid,
                   srcset(name, widths, 'webp'), sizes, attr(alt), w, h, load))

    def shot_meta(self, name):
        code = self.code if self.own_shot(name) else 'en'
        if name not in IMAGES['shots'].get(code, {}):
            sys.exit('No "%s" screenshot in assets/img/shots/en/. Add it to SITE_SHOTS in tools/images.py and run that script.' % name)
        return code, IMAGES['shots'][code][name]

    def shot(self, name, alt, sizes, lazy=True, cls='', dark=None):
        """A real app screenshot. A language without its own copy shows the English one. dark names
        the same screen in the dark appearance; it is used only when that language has it too."""
        code, meta = self.shot_meta(name)
        night = IMAGES['shots'][code].get(dark) if dark else None
        return self.picture('shots/' + code, name, meta, alt, sizes, lazy, cls, dark=(dark, night) if night else None)

    def photo(self, name, sizes, alt='', lazy=True):
        return self.picture('photos', name, IMAGES['photos'][name], alt, sizes, lazy)

    def clip(self, name):
        """A real screen recording that plays over its screenshot, when this language has one.
        A recording shows the app's own text, so a language without its own clip keeps its
        translated screenshot rather than showing the English recording. Nothing is fetched
        until assets/js/clips.js decides the clip should play."""
        m = CLIPS.get(self.code, {}).get(name)
        if not m:
            return ''
        base = self.asset('video/%s/%s' % (self.code, name))
        av1 = '<source data-src="%s.av1.mp4" type=\'video/mp4; codecs="av01.0.08M.08"\'>' % base if m.get('av1') else ''
        # A phone shows the frame at 250 px at most, so it gets the smaller file.
        small = '<source media="(max-width:600px)" data-src="%s-%d.mp4" type="video/mp4">' % (base, m['sw']) if m.get('small') else ''
        # A clip whose end doesn't match its start plays through, returns to the screenshot, and starts again.
        once = '' if m.get('loop', True) else ' data-once'
        return ('<video class="clip" data-clip' + once + ' muted playsinline loop preload="none" width="%d" height="%d" '
                'disableremoteplayback disablepictureinpicture tabindex="-1" aria-hidden="true">%s%s<source data-src="%s.mp4" type="video/mp4"></video>'
                % (m['w'], m['h'], small, av1, base))

    def clip_button(self, *clips):
        """Pause and play for the clips beside it (those inside its parent element). It appears
        only once clips.js is running. Returns nothing when none of the named clips exists."""
        if clips and not any(self.has_clip(c) for c in clips):
            return ''
        R = self.t['home']['recap_demo']
        return ('<button type="button" class="clip-btn" hidden data-pause="%s" data-play="%s" aria-label="%s">'
                '<span class="cb-pause">%s</span><span class="cb-play">%s</span></button>'
                % (attr(R['pause']), attr(R['play']), attr(R['pause']), self.icon('pause'), self.icon('play')))

    def has_clip(self, name):
        return bool(name) and name in CLIPS.get(self.code, {})

    def film(self, clip, shot, alt, sizes, lazy=True, dark=None):
        """What a device frame shows: the screenshot, or, when this language has the clip, the
        clip's own first frame with the clip over it, so nothing jumps when the clip starts."""
        if not self.has_clip(clip):
            return self.shot(shot, alt, sizes, lazy, dark=dark)
        m = CLIPS[self.code][clip]
        return self.picture('video/' + self.code, clip + '-poster', m['poster'], alt, sizes, lazy) + self.clip(clip)

    def phone(self, name, alt, cls='', sizes='(min-width:900px) 320px, 70vw', lazy=True, clip=None, dark=None):
        return ('<figure class="phone %s"><div class="phone-screen">%s</div></figure>'
                % (cls, self.film(clip, name, alt, sizes, lazy, dark)))

    def url(self, folder, page):
        return SITE + folder + pretty(page)

    def icon(self, name):
        return ICONS[name]

    # ---------- shared chrome ----------
    def head(self, title, desc):
        alts = ''.join('<link rel="alternate" hreflang="%s" href="%s">' % (l[2], self.url(l[1], self.page)) for l in LANGS)
        alts += '<link rel="alternate" hreflang="x-default" href="%s">' % self.url('', self.page)
        ld = ''
        if self.page == 'index.html':
            ld = '\n<script type="application/ld+json">%s</script>' % json.dumps({
                '@context': 'https://schema.org', '@type': 'SoftwareApplication', 'name': 'Revisit',
                'operatingSystem': 'iOS 17, iPadOS 17, macOS 14 or later', 'applicationCategory': 'ProductivityApplication',
                'inLanguage': self.lang, 'description': self.t['meta']['ld_description'],
                'author': {'@type': 'Person', 'name': 'Dante D’Abramo'},
                'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD'}}, ensure_ascii=False)
            # The hero screenshot is preloaded. Its <picture> shows the dark capture when the system
            # is dark, so each appearance preloads only the image it will show.
            code, meta = self.shot_meta('today')
            night = IMAGES['shots'][code].get('today-dark')
            dark_media = 'screen and (prefers-color-scheme:dark)'      # the same query as picture()'s dark <source>
            for name, m, media in [('today', meta, 'not ' + dark_media if night else ''), ('today-dark', night, dark_media)]:
                if not m:
                    continue
                base = self.asset('img/shots/%s/%s' % (code, name))
                ld += '\n<link rel="preload" as="image" type="image/avif"%s imagesrcset="%s" imagesizes="(min-width:1600px) 440px, (min-width:900px) 400px, 76vw" fetchpriority="high">' % (
                    ' media="%s"' % media if media else '', ', '.join('%s-%d.avif %dw' % (base, x, x) for x in m[2]))
        og = 'og-%s.png' % self.code.lower()
        if not os.path.exists(os.path.join(ROOT, 'assets/img/og', og)):
            og = 'og-en.png'
        return f'''<!doctype html>
<html lang="{self.lang}" dir="{self.dir}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#F2F2EF" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0B0B0B" media="(prefers-color-scheme: dark)">
<title>{esc(title)}</title>
<meta name="description" content="{attr(desc)}">
<link rel="canonical" href="{self.url(self.folder, self.page)}">
{alts}
<meta property="og:title" content="{attr(title)}">
<meta property="og:description" content="{attr(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{self.url(self.folder, self.page)}">
<meta property="og:site_name" content="Revisit">
<meta property="og:locale" content="{self.locale}">
<meta property="og:image" content="{SITE}assets/img/og/{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{attr(self.t['meta']['og_alt'])}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{self.asset('img/favicon.svg')}" type="image/svg+xml">
<link rel="icon" href="{self.asset('img/favicon-64.png')}" sizes="64x64" type="image/png">
<link rel="apple-touch-icon" href="{self.asset('img/touch-icon.png')}">
<link rel="stylesheet" href="{self.asset('css/site.css')}">
<script>document.documentElement.classList.add('js')</script>
<script type="speculationrules">{SPECULATION}</script>{ld}
</head>'''

    def lang_links(self):
        items = []
        for code, folder, lang, _, native, _d in LANGS:
            cur = ' aria-current="true"' if code == self.code else ''
            items.append('<li><a href="%s%s%s" hreflang="%s" lang="%s" data-lang="%s"%s>%s</a></li>'
                         % (self.up, folder, pretty(self.page) or 'index.html', lang, lang, code, cur, esc(native)))
        return ''.join(items)

    def lang_menu(self):
        c = self.t['common']
        return ('<details class="lang"><summary aria-label="%s">%s<span>%s</span>%s</summary>'
                '<div class="lang-pop"><p>%s</p><ul>%s</ul></div></details>'
                % (attr(c['language'] + ': ' + self.native), self.icon('globe'), esc(self.native), self.icon('chev'),
                   esc(c['language']), self.lang_links()))

    def cta_href(self):
        return APP_URL if APP_URL else ('#beta' if self.page == 'index.html' else 'index.html#beta')

    def bar(self):
        c, home = self.t['common'], self.page == 'index.html'
        pre = '' if home else 'index.html'
        keys = ('features', 'privacy', 'pricing', 'faq')
        links = ''.join('<a href="%s#%s" data-nav="%s">%s</a>' % (pre, k, k, esc(c['nav_' + k])) for k in keys)
        cta = c['get'] if APP_URL else c['cta_short']
        big = c['get'] if APP_URL else c['cta']
        items = [('%s#%s' % (pre, k), c['nav_' + k]) for k in keys] + [('support.html', c['nav_support'])]
        menu = ''.join('<li><a href="%s"><span class="mi">%s</span></a></li>' % (href, esc(label)) for href, label in items)
        # The phone menu is React Bits' Staggered Menu: two colour layers sweep in, then the
        # panel, then the links rise one after another.
        return f'''<a class="skip" href="#main">{esc(c['skip'])}</a>
<header class="bar" id="bar">
  <div class="bar-in">
    <a class="brand" href="{'#top' if home else 'index.html'}" aria-label="{attr(c['home_label'])}"><img src="{self.asset('img/icon.svg')}" alt="" width="28" height="28"><span>Revisit</span></a>
    <nav class="nav" aria-label="{attr(c['sections'])}">{links}<a href="support.html"{' aria-current="page"' if self.page == 'support.html' else ''}>{esc(c['nav_support'])}</a></nav>
    {self.lang_menu()}
    <a class="btn btn-ink btn-sm bar-cta" href="{self.cta_href()}"><span>{esc(cta)}</span></a>
    <button class="menu-btn" type="button" aria-expanded="false" aria-controls="menu" aria-label="{attr(c['menu'])}"><span class="mb-icon" aria-hidden="true"><i></i><i></i></span></button>
  </div>
</header>
<div class="menu" id="menu" hidden>
  <div class="menu-layers" aria-hidden="true"><i></i><i></i></div>
  <div class="menu-panel">
    <nav aria-label="{attr(c['menu'])}"><ol>{menu}</ol></nav>
    <div class="menu-foot"><a class="btn btn-ink" href="{self.cta_href()}">{esc(big)}</a></div>
  </div>
</div>'''

    def foot(self, scripts):
        c = self.t['common']
        pre = '' if self.page == 'index.html' else 'index.html'
        js = ''.join('<script src="%s" defer></script>\n' % self.asset('js/' + s) for s in scripts)
        return f'''<footer class="foot">
  <div class="foot-top wrap">
    <div class="foot-brand">
      <img src="{self.asset('img/icon.svg')}" alt="" width="44" height="44">
      <p class="foot-tag">{c['foot_tagline']}</p>
    </div>
    <nav class="foot-nav" aria-label="{attr(c['foot_nav'])}">
      <a href="{pre}#features">{esc(c['nav_features'])}</a><a href="{pre}#privacy">{esc(c['nav_privacy'])}</a><a href="{pre}#pricing">{esc(c['nav_pricing'])}</a><a href="{pre}#faq">{esc(c['nav_faq'])}</a><a href="{pre}#beta">{esc(c['foot_beta'])}</a><a href="support.html">{esc(c['nav_support'])}</a><a href="privacy.html">{esc(c['foot_privacy'])}</a><a href="terms.html">{esc(c['foot_terms'])}</a>
    </nav>
  </div>
  <nav class="foot-langs wrap" aria-label="{attr(c['language'])}"><h2>{self.icon('globe')}{esc(c['language'])}</h2><ul>{self.lang_links()}</ul></nav>
  <div class="foot-legal wrap">
    <p>© <span data-year>2026</span> Dante D’Abramo. {c['rights']}</p>
    <p>{c['trademarks']}</p>
  </div>
</footer>
{js}</body>
</html>
'''

    # ---------- home ----------
    def status_bar(self):
        return ('<div class="sb" aria-hidden="true"><b>9:41</b><span>'
                '<svg viewBox="0 0 18 12"><path d="M1 9h2v2H1zM5 7h2v4H5zM9 5h2v6H9zM13 2h2v9h-2z" fill="currentColor" stroke="none"/></svg>'
                '<svg viewBox="0 0 16 12"><path d="M8 10.5 9.6 8.8a2.3 2.3 0 0 0-3.2 0Z" fill="currentColor" stroke="none"/><path d="M3.9 6.6a5.8 5.8 0 0 1 8.2 0M1.5 4.2a9.2 9.2 0 0 1 13 0" stroke-width="1.6"/></svg>'
                '<i></i></span></div>')

    def thumb(self, img, intent):
        if img:
            return self.photo(img, '64px')
        return '<span class="ti intent-%s">%s</span>' % (intent, self.icon(INTENT_ICON[intent]))

    def intent_tag(self, key):
        return '<span class="intent intent-%s">%s<span>%s</span></span>' % (key, self.icon(INTENT_ICON[key]), esc(self.t['home']['intents'][key]))

    def mock_phone(self, inner, cls='', extra=''):
        return '<figure class="phone mock %s"%s><div class="phone-screen">%s%s</div></figure>' % (cls, extra, self.status_bar(), inner)

    def ring(self, p):
        return '<span class="ring" style="--p:%s"><svg viewBox="0 0 36 36"><circle cx="18" cy="18" r="15"/><circle class="rp" cx="18" cy="18" r="15" pathLength="100"/></svg></span>' % p

    def sec_head(self, kicker, title, lede='', hid='', cls='center'):
        k = '<p class="kicker">%s</p>' % esc(kicker) if kicker else ''
        l = '<p class="lede">%s</p>' % lede if lede else ''
        return '<header class="sec-head %s">%s<h2%s data-split>%s</h2>%s</header>' % (cls, k, ' id="%s"' % hid if hid else '', title, l)

    @staticmethod
    def sd_match(q, items):
        """The search demo's matcher, mirrored in home.js: a save's own words are best matches,
        related words are close in meaning."""
        q = q.lower()
        toks = [t for t in re.split(r'[\s,.;:!?¿¡、。，]+', q) if len(t) >= 3]

        def hit(words):
            for w in words.lower().split():
                if w in q or any(w.startswith(t) for t in toks):
                    return True
            return False
        best = [i for i, it in enumerate(items) if hit(it['words'])]
        close = [i for i, it in enumerate(items) if i not in best and hit(it['near'])]
        return best, close

    def words(self, text):
        """Wraps each word of a heading (each phrase in Japanese and Chinese) so the words can
        arrive one after another. Tags such as <mark> stay where they are."""
        n = [0]

        def wrap(tok):
            n[0] += 1
            return '<span class="bw" style="--i:%d">%s</span>' % (n[0] - 1, tok)

        def text_node(m):
            t = m.group(0)
            if self.code in CJK:
                return ''.join(wrap(x) for x in re.split(r'(?<=[、。，！？：])', t) if x)
            return re.sub(r'\S+', lambda w: wrap(w.group(0)), t)
        return re.sub(r'[^<>]+(?=<|$)', text_node, text)

    def save_card(self, i, cls=''):
        """One of the search demo's saves as a small card: its photo (or its intent's icon), title and intent."""
        it = self.t['home']['search_demo']['items'][i]
        return ('<span class="sv %s"><span class="sv-t">%s</span><span class="sv-b"><b>%s</b>%s</span></span>'
                % (cls, self.thumb(SD_PHOTOS[i], it['intent']), esc(it['title']), self.intent_tag(it['intent'])))

    def hero(self):
        h, c = self.t['home'], self.t['common']
        I = self.icon
        cards, items = h['deck']['cards'], h['search_demo']['items']
        chips = ''.join('<li class="chip chip-%d"><span class="mk">%s%s</span></li>' % (i, I(ic), esc(t))
                        for i, (ic, t) in enumerate(zip(['clock', 'pin', 'loop'], h['hero_chips'])))
        facts = ''.join('<li>%s<span>%s</span></li>' % (I('check'), esc(f)) for f in h['hero_facts'])
        bars = ''.join('<i style="--h:%d"></i>' % v for v in (30, 62, 44, 88, 52, 70, 36, 80, 58, 40, 66, 28, 50, 74, 34))
        P = lambda n, s='(min-width:900px) 260px, 34vw': self.photo(n, s, lazy=False)
        floats = f'''<ul class="floats" aria-hidden="true">
        <li class="fl fl-1" data-speed="-.9"><div class="fc fc-photo">{P('ramen')}<p>{self.intent_tag('try')}<b>{esc(cards[1]['title'])}</b></p></div></li>
        <li class="fl fl-2" data-speed="-.45"><div class="fc fc-tall">{P('lisbon')}</div></li>
        <li class="fl fl-3" data-speed="-1.3"><div class="fc fc-voice"><span class="fv-mic">{I('mic')}</span><div><b>{esc(h['hero_voice'])} · 0:12</b><span class="wave">{bars}</span><p>“{esc(h['hero_voice_text'])}”</p></div></div></li>
        <li class="fl fl-4" data-speed="-1.1"><div class="fc fc-idea">{self.intent_tag('idea')}<p>{esc(cards[2]['title'])}</p></div></li>
        <li class="fl fl-5" data-speed="-.6"><div class="fc fc-photo">{P('nata')}<p>{self.intent_tag('try')}<b>{esc(items[4]['title'])}</b></p></div></li>
        <li class="fl fl-6" data-speed="-1.6"><div class="fc fc-photo">{P('pourover')}<p>{self.intent_tag('buy')}<b>{esc(items[0]['title'])}</b></p></div></li>
      </ul>'''
        cta_label = c['get'] if APP_URL else c['cta']
        return f'''<section class="hero" aria-labelledby="hero-h">
    <div class="hero-glow" aria-hidden="true"><i></i><i></i><i></i></div>
    <div class="hero-copy wrap">
      <p class="eyebrow"><span class="live-dot"></span>{esc(h['eyebrow'])}</p>
      <h1 class="hero-title" id="hero-h">{self.words(h['title'])}</h1>
      <p class="lede">{h['lede']}</p>
      <div class="acts">
        <a class="btn btn-ink" href="{self.cta_href()}">{esc(cta_label)}</a>
        <a class="btn btn-quiet" href="#how">{esc(h['how_link'])}{I('arrow')}</a>
      </div>
    </div>
    <div class="hero-stage" id="hero-stage">
      {floats}
      <div class="hs-phone">{self.phone('today', h['alt']['today'], 'hero-phone', sizes='(min-width:1600px) 440px, (min-width:900px) 400px, 76vw', lazy=False, dark='today-dark')}<ul class="chips" aria-hidden="true">{chips}</ul></div>
    </div>
    <ul class="facts wrap">{facts}</ul>
  </section>'''

    def marquee(self):
        """Two rows of the things people save, drifting in opposite directions and picking up
        speed with the scroll (React Bits' Scroll Velocity)."""
        rows = [[1, 0, 3, 4, 6], [2, 5, 7, 8, 1]]
        out = ''
        for r, row in enumerate(rows):
            cards = ''.join(self.save_card(i) for i in row)
            out += '<div class="mq-row" data-velocity="%d"><div class="mq-track"><div class="mq-copy">%s</div></div></div>' % (-46 if r else 46, cards)
        return '<div class="mq" id="mq" aria-hidden="true">%s</div>' % out

    def story(self):
        h = self.t['home']
        S, I, card = h['story'], self.icon, h['deck']['cards'][0]
        steps = [h['steps'][0], h['steps'][1], S['wait'], h['steps'][2]]
        items = ''.join('<li class="ss" data-s="%d"><span class="ss-n">%d</span><h3>%s</h3><p>%s</p></li>' % (i, i + 1, s['title'], s['text'])
                        for i, s in enumerate(steps))
        sz = '(min-width:900px) 340px, 62vw'
        rows = ''
        for i, t in enumerate(S['timeline']):
            tag = esc(S['comes_back']) if i == 0 else esc(S['back']) + ('' if i == 3 else ' · <b>%s</b>' % esc(S['kept']))
            rows += '<li style="--i:%d"><span class="dot"></span><p><b>%s</b><span>%s</span></p></li>' % (i, esc(t), tag)
        wait = f'''<div class="wait"><div class="tl-card">{self.photo('winter', '80px')}<div>{self.intent_tag('read')}<b>{esc(card['title'])}</b></div></div><ol class="tl">{rows}</ol></div>'''
        button = self.clip_button('capture', 'today-sort')
        screens = (
            '<div class="sshot ss-0">%s</div>' % self.film('capture', 'capture', '', sz)
            + '<div class="sshot ss-1">%s</div>' % self.shot('item', '', sz)
            + '<div class="sshot ss-2">%s%s</div>' % (self.shot('item', '', sz), wait)
            + '<div class="sshot ss-3">%s</div>' % self.film('today-sort', 'today', '', sz))
        return f'''<section class="story" id="how" aria-labelledby="story-h">
    {self.sec_head(S['kicker'], S['title'], hid='story-h', cls='center wrap')}
    <div class="story-track" id="story">
      <div class="story-pin">
        <div class="story-inner wrap">
          <ol class="story-steps">{items}</ol>
          <div class="story-stage" aria-hidden="true">
            <figure class="phone story-phone" data-s="3"><div class="phone-screen">{screens}</div>{button}</figure>
            <div class="story-bar"><i style="--i:0"></i><i style="--i:1"></i><i style="--i:2"></i><i style="--i:3"></i></div>
          </div>
        </div>
      </div>
    </div>
  </section>'''

    def search_demo(self):
        D, I = self.t['home']['search_demo'], self.icon
        best, close = self.sd_match(D['queries'][0], D['items'])
        lis = []
        for i, it in enumerate(D['items']):
            lis.append('<li class="sd-item" data-i="%d"%s><span class="sd-thumb">%s</span><div><b>%s</b><p>%s<span>%s</span></p></div></li>'
                       % (i, '' if i in best + close else ' hidden', self.thumb(SD_PHOTOS[i], it['intent']), esc(it['title']), self.intent_tag(it['intent']), esc(it['note'])))
        order = best + close + [i for i in range(len(lis)) if i not in best + close]
        best_html = ''.join(lis[i] for i in best)
        close_html = ''.join(lis[i] for i in order if i not in best)
        words = json.dumps([[it['words'], it['near']] for it in D['items']], ensure_ascii=False)
        chips = ''.join('<button type="button" class="sd-chip" aria-pressed="%s">%s</button>' % ('true' if i == 0 else 'false', esc(q)) for i, q in enumerate(D['queries']))
        return f'''<div class="sdemo" id="sdemo" data-words="{attr(words)}">
        <div class="sd-field">{I('search')}<label class="sr" for="sd-q">{esc(D['placeholder'])}</label><input id="sd-q" type="search" value="{attr(D['queries'][0])}" placeholder="{attr(D['placeholder'])}" autocomplete="off" spellcheck="false" maxlength="60">{I('mic')}</div>
        <div class="sd-chips" role="group" aria-label="{attr(D['label'])}">{chips}</div>
        <div class="sd-res" aria-live="polite">
          <h4 class="sd-h sd-hb"{'' if best else ' hidden'}>{esc(D['best'])}</h4><ul class="sd-list sd-best">{best_html}</ul>
          <h4 class="sd-h sd-hc"{'' if close else ' hidden'}>{I('spark')}{esc(D['close'])}</h4><ul class="sd-list sd-close">{close_html}</ul>
          <p class="sd-none" hidden>{esc(D['none'])}</p>
        </div>
      </div>'''

    def lock_demo(self):
        h, I = self.t['home'], self.icon
        L, dk, ev = h['lock_demo'], h['deck'], h['everywhere']
        cards = dk['cards']
        data = json.dumps([{'t': c['title'], 'w': c['why'], 'k': c['kept']} for c in cards], ensure_ascii=False)
        c0 = cards[0]
        why_icons = ''.join('<span class="wi wi-%d">%s</span>' % (i, I(c['why_icon'])) for i, c in enumerate(cards))
        why = '<span class="why-i">%s</span><span class="why-t">%s</span>' % (why_icons, esc(c0['why']))
        thumbs = ''.join('<span class="lt lt-%d">%s</span>' % (i, self.thumb(c.get('img', ''), c['intent'])) for i, c in enumerate(cards))
        icons = ''.join('<span class="ii ii-%d">%s</span>' % (i, I(INTENT_ICON[c['intent']])) for i, c in enumerate(cards))
        return f'''<div class="lockdemo" id="lockdemo" data-n="0" data-cards="{attr(data)}" data-snoozed="{attr(dk['toast_snooze'])}" data-letgo="{attr(dk['toast_letgo'])}">
        <figure class="phone mock lock-phone"><div class="phone-screen lock-screen"><span class="lk-wall">{self.photo('trail', '(min-width:900px) 320px, 78vw')}</span>
          {self.status_bar()}
          <div class="island" data-n="0">
            <button type="button" class="is-toggle" aria-expanded="false" aria-controls="is-x" aria-label="{attr(L['island'])}"><span class="is-c"><span class="is-icons">{icons}<span class="ii ii-done">{I('check')}</span></span>{self.ring(0)}</span></button>
            <div class="is-x" id="is-x" hidden>
              <div class="is-top"><span class="la-thumb">{thumbs}</span><div class="is-head"><b class="la-title">{esc(c0['title'])}</b><p class="la-why">{why}</p></div>{self.ring(0)}</div>
              <div class="is-acts"><button type="button" class="la-b on" data-a="keep">{I('bookmark')}<span>{esc(dk['keep'])}</span></button><button type="button" class="la-b" data-a="snooze">{I('zz')}<span>{esc(dk['snooze'])}</span></button><span class="la-more" title="{attr(L['more'])}">•••</span></div>
            </div>
          </div>
          <p class="lk-date" data-date>{esc(DATES[self.code][2])}</p>
          <p class="lk-time" data-time>9:41</p>
          <div class="la">
            <div class="la-card">
              <div class="la-top"><span class="la-thumb">{thumbs}</span><div><b class="la-title">{esc(c0['title'])}</b><p class="la-why">{why}</p></div>{self.ring(0)}</div>
              <div class="la-acts"><button type="button" class="la-b on" data-a="keep">{I('bookmark')}<span>{esc(dk['keep'])}</span></button><button type="button" class="la-b" data-a="snooze">{I('zz')}<span>{esc(dk['snooze'])}</span></button><button type="button" class="la-b" data-a="letgo">{I('wave')}<span>{esc(dk['letgo'])}</span></button></div>
            </div>
            <div class="la-done" hidden><span class="done-check">{I('check')}</span><div><b>{esc(L['done'])}</b><p>{esc(L['done_line'])}</p></div><button type="button" class="la-again">{I('loop')}<span class="sr">{esc(dk['again'])}</span></button></div>
          </div>
          <p class="lk-bottom" aria-hidden="true"><span>{I('bolt')}</span><span>{I('photo')}</span></p>
        </div></figure>
        <p class="demo-hint">{esc(L['hint'])}</p>
        <p class="sr" role="status" aria-live="polite"></p>
      </div>'''

    def lineup(self):
        h, I = self.t['home'], self.icon
        M, dk = h['mac'], h['deck']
        cards = ''.join(f'''<li><span class="mc-t">{self.thumb(c.get('img', ''), c['intent'])}</span><div><b>{esc(c['title'])}</b><p><span>{esc(dk['keep'])}</span><span>{esc(dk['snooze'])}</span><span>{esc(dk['letgo'])}</span></p></div></li>''' for c in dk['cards'])
        ipad = 'ipad-today' if self.has_shot('ipad-today') else 'ipad'
        # In the dark appearance the three devices go dark together. A clip is recorded in light, so
        # where the iPad plays one, the lineup stays light in both appearances.
        night = not self.has_clip('ipad-today')
        return f'''<figure class="lineup{' can-dark' if night else ''}" id="lineup">
        <div class="mac" aria-hidden="true"><div class="mac-lid"><div class="mac-screen">
          <div class="mb"><span class="mb-l"><b>Revisit</b></span><span class="mb-r"><span class="mb-app">{I('loop')}</span>{I('search')}<span class="mb-time">{esc(DATES[self.code][3])}</span></span></div>
          <div class="mpop">
            <p class="mp-h"><b>{esc(self.t['home']['story']['today'])}</b><span>{esc(M['left'].replace('{n}', '3'))}</span></p>
            <ul>{cards}</ul>
            <p class="mp-btns"><span>{I('plus')}{esc(M['quick'])}</span><span>{esc(M['open'])}</span></p>
            <p class="mp-hint">{esc(M['hint'])}</p>
          </div>
        </div></div><div class="mac-base"></div></div>
        <div class="tablet lu-ipad"><div class="tablet-screen">{self.film('ipad-today', ipad, h['alt']['ipad'], '(min-width:1100px) 340px, 31vw', dark=ipad + '-dark' if night else None)}</div></div>{self.clip_button('ipad-today')}
        {self.phone('today', h['alt']['today'], 'lu-phone', sizes='(min-width:1100px) 170px, 16vw', dark='today-dark' if night else None)}
        <figcaption class="sr">{esc(M['alt'])}</figcaption>
      </figure>'''

    def recap_demo(self):
        R, I = self.t['home']['recap_demo'], self.icon
        a, b = DATES[self.code][0], DATES[self.code][1]
        sent = esc(R['sentence'])
        for k, n in (('{a}', 12), ('{b}', 9), ('{c}', 4)):
            sent = sent.replace(k, '<b class="num" data-n="%d">%s</b>' % (n, n))
        idea = esc(self.t['home']['deck']['cards'][2]['title'])
        ph = lambda n: self.photo(n, '(min-width:900px) 200px, 40vw')
        pages = [
            f'<p class="rc-k">{esc(R["week"].replace("{a}", a).replace("{b}", b))}</p><p class="rc-big">{sent}</p><p class="rc-s">{esc(R["mood"])}</p>',
            f'<p class="rc-k">{esc(R["theme"])}</p><p class="rc-big">{esc(R["theme_name"])}</p><div class="rc-grid">{ph("lisbon")}{ph("nata")}</div><p class="rc-s">{esc(R["theme_count"])}</p>',
            f'<p class="rc-k">{esc(R["vault"])}</p><div class="rc-vault">{ph("ramen")}<b>{esc(self.t["home"]["deck"]["cards"][1]["title"])}</b><p>{I("clock")}{esc(R["vault_when"])}</p></div>',
            f'<p class="rc-k">{esc(R["ideas"])}</p><p class="rc-big">{esc(R["stale"].replace("{a}", "3"))}</p><div class="rc-idea">{I("bulb")}<span>{idea}</span></div>',
            f'<span class="rc-mark"><img src="{self.asset("img/icon.svg")}" alt="" width="64" height="64"></span><p class="rc-big">{esc(R["bye"])}</p>',
        ]
        html = ''.join('<div class="rc-page rp-%d%s">%s</div>' % (i, ' on' if i == 0 else '', p) for i, p in enumerate(pages))
        bars = ''.join('<i><b></b></i>' for _ in pages)
        side = '(min-width:900px) 240px, 44vw'
        if self.has_clip('recap'):
            # The real recap, recorded, in place of the drawn one.
            alt = re.sub(r'<[^>]+>', '', self.t['home']['recap']['title'])
            return f'''<div class="recap-demo recap-film">
        <div class="rc-sides" aria-hidden="true">{self.phone('recap-2', '', 'on-night rc-side rc-side-a', sizes=side)}{self.phone('recap-3', '', 'on-night rc-side rc-side-b', sizes=side)}</div>
        {self.phone('recap-2', alt, 'on-night rc-phone', sizes='(min-width:900px) 300px, 66vw', clip='recap')}{self.clip_button('recap')}
      </div>'''
        return f'''<div class="recap-demo" id="recap-demo">
        <div class="rc-sides" aria-hidden="true">{self.phone('recap-2', '', 'on-night rc-side rc-side-a', sizes=side)}{self.phone('recap-3', '', 'on-night rc-side rc-side-b', sizes=side)}</div>
        <figure class="phone mock on-night rc-phone"><div class="phone-screen rc-screen">
          {self.status_bar()}
          <div class="rc-bars" aria-hidden="true">{bars}</div>
          <div class="rc-pages" aria-hidden="true">{html}<span class="rc-x">{I('plus')}</span><span class="rc-go">{I('arrow')}</span></div>
          <button type="button" class="rc-tap rc-prev" aria-label="{attr(R['prev'])}"></button><button type="button" class="rc-tap rc-next" aria-label="{attr(R['next'])}"></button>
        </div></figure>
        <button type="button" class="rc-pause" aria-pressed="false" data-pause="{attr(R['pause'])}" data-play="{attr(R['play'])}"><span class="rp-i">{I('pause')}</span><span class="rp-l">{esc(R['pause'])}</span></button>
      </div>'''

    def deck(self):
        h, I = self.t['home'], self.icon
        deck_cards = []
        for i, d in enumerate(h['deck']['cards']):
            media = ('<div class="dc-media">%s</div>' % self.photo(d['img'], '(min-width:900px) 420px, 88vw')
                     if d.get('img') else '<div class="dc-media dc-idea"><p>%s</p></div>' % esc(d['title']))
            title = '' if not d.get('img') else '<h3>%s</h3>' % esc(d['title'])
            deck_cards.append(f'''<article class="dcard" data-i="{i}" data-keep="{attr(d['kept'])}" aria-label="{attr(d['title'])}">
            {media}
            <div class="dc-body"><span class="intent intent-{d['intent']}">{I(INTENT_ICON[d['intent']])}<span>{esc(h['intents'][d['intent']])}</span></span>{title}<p class="dc-sum">{esc(d['summary'])}</p>
            <p class="why">{I(d['why_icon'])}<mark>{esc(d['why'])}</mark></p></div>
          </article>''')
        dk = h['deck']
        return f'''<div class="deck" id="deck" data-snoozed="{attr(dk['toast_snooze'])}" data-letgo="{attr(dk['toast_letgo'])}" data-done="{attr(dk['toast_done'])}" data-left="{attr(dk['left'])}">
          <div class="deck-head"><p class="deck-count" aria-live="polite">{esc(dk['count'])}</p><span class="dashes" aria-hidden="true"><i></i><i></i><i></i></span></div>
          <div class="deck-cards">{''.join(deck_cards)}
            <div class="deck-done" hidden><span class="done-check">{I('check')}</span><h3>{esc(dk['done_title'])}</h3><p>{esc(dk['done_text'])}</p><button type="button" class="link-btn deck-again">{esc(dk['again'])}</button></div>
          </div>
          <div class="deck-acts">
            <button type="button" class="da da-do" data-act="do">{esc(dk['do'])}</button>
            <button type="button" class="da" data-act="keep">{I('bookmark')}<span>{esc(dk['keep'])}</span></button>
            <button type="button" class="da" data-act="snooze">{I('zz')}<span>{esc(dk['snooze'])}</span></button>
            <button type="button" class="da" data-act="letgo">{I('wave')}<span>{esc(dk['letgo'])}</span></button>
          </div>
          <p class="deck-toast" role="status" aria-live="polite"></p>
          <p class="deck-hint">{esc(dk['hint'])}</p>
        </div>'''

    def bento(self):
        """The feature grid: how saves are filed, search, and four smaller cards. Saving and when
        things come back are told by the scroll story above, so they aren't repeated here."""
        h, I = self.t['home'], self.icon
        sv, so, se, de = h['save'], h['sorted'], h['search'], h['detail']
        sz = '(min-width:1000px) 300px, 62vw'

        def card(cls, title, text, art='', kicker='', tag='h3'):
            k = '<p class="bc-k">%s</p>' % esc(kicker) if kicker else ''
            return ('<li class="bc %s" data-spot><div class="bc-copy">%s<%s>%s</%s><p>%s</p></div>%s</li>'
                    % (cls, k, tag, title, tag, self.fill(text), '<div class="bc-art">%s</div>' % art if art else ''))

        intents = ''.join('<li class="intent intent-%s">%s<span>%s</span></li>' % (k, I(INTENT_ICON[k]), esc(h['intents'][k]))
                          for k in ('read', 'try', 'buy', 'idea', 'reference'))
        sorted_ = ('<li class="bc bc-sorted" data-spot><div class="bc-copy"><p class="bc-k">%s</p><h3>%s</h3><p>%s</p><ul class="intents">%s</ul></div><div class="bc-art">%s</div></li>'
                   % (esc(so['kicker']), so['title'], so['lede'], intents,
                      self.phone('library', h['alt']['library'], sizes=sz)))

        search = ('<li class="bc bc-search" data-spot><div class="bc-copy"><p class="bc-k">%s</p><h3>%s</h3><p>%s</p></div><div class="bc-art">%s%s</div>%s</li>'
                  % (esc(se['kicker']), se['title'], se['lede'],
                     self.phone('search', h['search_demo']['placeholder'], 'sd-phone', sizes=sz, clip='search'), self.search_demo(), self.clip_button('search')))

        bars = ''.join('<i style="--h:%d"></i>' % v for v in (30, 62, 44, 88, 52, 70, 36, 80, 58, 40, 66, 28, 50, 74, 34, 60, 42, 78, 54, 32))
        voice_art = ('<div class="voice"><span class="fv-mic">%s</span><span class="wave">%s</span><p>“%s”</p></div>'
                     % (I('mic'), bars, esc(h['hero_voice_text'])))
        ph = lambda n: self.photo(n, '(min-width:1000px) 220px, 44vw')
        fan = '<div class="fan">%s%s%s</div>' % (ph('trail'), ph('pasta'), ph('headphones'))
        extras = (
            card('bc-item', de['points'][0]['title'], de['points'][0]['text'], self.phone('item', h['alt']['item'], sizes=sz))
            + card('bc-place', de['points'][2]['title'], de['points'][2]['text'], self.phone('item-place', h['deck']['cards'][1]['title'], sizes=sz))
            + card('bc-voice', sv['points'][2]['title'], sv['points'][2]['text'], voice_art)
            + card('bc-photos', sv['points'][3]['title'], sv['points'][3]['text'], fan))
        return f'''<section class="bento-sec" id="features" aria-labelledby="feat-h">
    <div class="wrap">
      {self.sec_head(self.t['common']['nav_features'], de['title'], hid='feat-h')}
      <div class="bento">
        <ul class="bento-main">{sorted_}{search}</ul>
        <ul class="bento-more snap" tabindex="0" aria-label="{attr(self.t['common']['nav_features'])}">{extras}</ul>
      </div>
    </div>
  </section>'''

    def home(self):
        h, c, m = self.t['home'], self.t['common'], self.t['meta']
        I = self.icon

        def points(items, icons, cls=''):
            return ''.join('<li class="%s">%s<div><h3>%s</h3><p>%s</p></div></li>' % (cls, '<span class="pi">%s</span>' % I(ic), p['title'], self.fill(p['text']))
                           for p, ic in zip(items, icons))

        ev = h['everywhere']
        widget_visual = f'''<div class="widgets" aria-hidden="true">
            <div class="w w-small"><p class="w-k">{esc(ev['w_today'])}</p><p class="w-big">{esc(ev['w_count'])}</p><div class="w-img">{self.photo('winter', '120px')}</div><p class="w-t">{esc(h['deck']['cards'][0]['title'])}</p><img class="w-badge" src="{self.asset('img/icon.svg')}" alt="" width="20" height="20"></div>
            <div class="w w-save"><span class="w-plus">{I('plus')}</span><p>{esc(ev['w_save'])}</p></div>
          </div>'''

        if self.own_shot('widgets'):
            # A real Home Screen, where this language has the capture: the part with the two widgets.
            widget_visual = '<div class="w-real">%s</div>' % self.shot('widgets', '', '264px', dark='widgets-dark')

        def tile(t, ic, visual=''):
            return '<li class="tile" data-spot><span class="pi">%s</span><h3>%s</h3><p>%s</p>%s</li>' % (I(ic), t['title'], self.fill(t['text']), visual)
        c0 = h['deck']['cards'][0]
        icon_img = '<img src="%s" alt="" width="36" height="36">' % self.asset('img/icon.svg')
        visuals = [
            '<div class="tv tv-lock" aria-hidden="true"><span>%s</span><div><b>%s</b><p>%s</p></div></div>' % (I('clock'), esc(ev['w_count']), esc(c0['title'])),
            '<div class="tv tv-island" aria-hidden="true"><span class="tvi">%s</span><i></i>%s</div>' % (I(INTENT_ICON[c0['intent']]), self.ring(.34)),
            '<div class="tv tv-note" aria-hidden="true">%s<div><b>Revisit</b><p>%s</p></div><span>9:41</span></div>' % (icon_img, esc(h['deck']['count'])),
            '<div class="tv tv-cc" aria-hidden="true">%s</div>' % ''.join('<span>%s</span>' % I(x) for x in ('plus', 'mic', 'copy', 'arrow')),
            '<div class="tv tv-siri" aria-hidden="true"><i></i><i></i><i></i></div>',
        ]
        # The Lock Screen and the Dynamic Island are shown by the working demo in the middle, so
        # they have no tile of their own.
        tiles = [tile(ev['items'][0], 'widget', widget_visual)] + [tile(t, ic, v) for t, ic, v in list(zip(ev['items'][1:], ['lock', 'island', 'bell', 'switch', 'siri'], visuals))[2:]]

        def tool_clip(key):
            # Only the recording of the screen this language shows, so the still and the clip match.
            shot = self.tool_shot(key)
            return shot if self.has_clip(shot) else None
        tools = ''.join(f'''<li class="tool">
            {self.phone(self.tool_shot(t['shot']), t['alt'], 'on-night', sizes='(min-width:1060px) 240px, 58vw', clip=tool_clip(t['shot']))}{self.clip_button(tool_clip(t['shot'])) if tool_clip(t['shot']) else ''}
            <div class="tool-copy"><p class="tool-k"><span class="pill pill-{t['plan'].lower()}">{esc(t['plan_label'])}</span>{I(t['icon'])}</p><h3>{t['title']}</h3><p>{t['text']}</p></div>
          </li>''' for t in h['tools']['items'])

        # Each of these lists is shorter than its text in i18n: what the section's heading, the
        # story or the privacy page already says is left out.
        devices = points(h['devices']['points'][:3], ['device', 'menu_bar', 'keyboard'])

        P = h['pricing']

        def plan_card(key, featured=False):
            p = P['plans'][key]
            feats = ''.join('<li class="%s">%s<span>%s</span></li>' % ('quiet' if f.startswith('~') else '', I('check'), esc(f.lstrip('~'))) for f in p['features'])
            if key == 'free':
                price = '<p class="price"><b>%s</b></p><p class="per">%s</p>' % (USD[self.code][0] % '0', esc(P['free_per']))
            elif key == 'lifetime':
                price = '<p class="price"><b>%s</b> <span>%s</span></p><p class="per">%s</p>' % (money(self.code, PRICES['lifetime']), esc(P['once']), esc(P['lifetime_per']))
            else:
                y, mo = PRICES[key + '_year'], PRICES[key + '_month']
                price = ('<p class="price"><b data-y="{y}" data-m="{m}">{y}</b> <span data-y="{yl}" data-m="{ml}">{yl}</span></p>'
                         '<p class="per" data-y="{yn}" data-m="{mn}">{yn}</p>').format(
                    y=money(self.code, y), m=money(self.code, mo), yl=attr(P['per_year']), ml=attr(P['per_month']),
                    yn=attr(P['billed_yearly'].replace('{monthly}', money(self.code, round(y / 12, 2)))), mn=attr(P['billed_monthly']))
            credits = ('<p class="credits">%s<span>%s</span></p>' % (I('bolt'), esc(p['credits'])))
            badge = '<span class="badge">%s</span>' % esc(P['popular']) if featured else ''
            trial = '<p class="trial">%s</p>' % esc(P['trial']) if key == 'pro' else ''
            return f'''<li class="plan plan-{key}{' featured' if featured else ''}"><header><h3>{esc(p['name'])}</h3>{badge}</header>{price}{trial}{credits}<ul>{feats}</ul></li>'''
        plans = plan_card('free') + plan_card('plus') + plan_card('pro', True) + plan_card('lifetime')

        # The credit estimator: one slider per thing that uses credits. Starts at a month of
        # 40 questions, 20 briefs, 10 deep summaries and a trip plan.
        ranges = [(1500, 10, 40), (31, 1, 20), (200, 5, 10), (20, 1, 1)]
        total = sum(int(r['cost']) * rg[2] for r, rg in zip(P['costs'], ranges))
        costs = ''.join(f'''<li>{I(ic)}<div><b>{esc(r['title'])}</b><span>{esc(r['text'])}</span></div><span class="cost">{I('bolt')}{r['cost']}</span>
            <label class="est-row"><span class="sr">{esc(r['title'])}</span><input type="range" min="0" max="{rg[0]}" step="{rg[1]}" value="{rg[2]}" data-cost="{r['cost']}"><output>{esc(P['est_count'].replace('{n}', number(self.code, rg[2])))}</output></label></li>'''
                        for r, ic, rg in zip(P['costs'], ['spark', 'headphones', 'text', 'plane'], ranges))
        fit = 'free' if total <= 10 else 'plus' if total <= 300 else 'pro' if total <= 1500 else 'more'
        ticks = ''.join('<span class="tick" style="--at:%s"><b>%s</b>%s</span>' % (round(math.log10(n + 1) / math.log10(3001), 4), esc(P['plans'][k]['name']), number(self.code, n))
                        for k, n in (('free', 10), ('plus', 300), ('pro', 1500)))
        packs = P['packs'].replace('{pack_250}', money(self.code, PRICES['pack_250'])).replace('{pack_1000}', money(self.code, PRICES['pack_1000']))
        packs = packs.replace('{n250}', number(self.code, 250)).replace('{n1000}', number(self.code, 1000))
        est = f'''<div class="est" id="est" data-total="{attr(P['est_total'])}" data-count="{attr(P['est_count'])}" data-free="{attr(P['est_free'])}" data-plus="{attr(P['est_plus'])}" data-pro="{attr(P['est_pro'])}" data-more="{attr(P['est_more'])}" data-sep="{attr(THOUSANDS[self.code])}" data-group="{'0' if self.code in ('es', 'pl') else '1'}">
          <h3>{esc(P['est_title'])}</h3><p class="est-lede">{esc(P['est_lede'])}</p>
          <ul class="costs">{costs}</ul>
          <div class="est-out"><p class="est-total">{I('bolt')}<span data-total="{total}">{esc(P['est_total'].replace('{n}', number(self.code, total)))}</span></p>
            <div class="meter" aria-hidden="true"><i style="--at:{round(math.log10(total + 1) / math.log10(3001), 4)}"></i>{ticks}</div>
            <p class="est-fit" aria-live="polite">{esc(P['est_' + fit])}</p></div>
        </div>'''

        faq = ''.join('<details class="qa"><summary><span>%s</span>%s</summary><div class="ans"><p>%s</p></div></details>' % (q['q'], I('chev'), self.fill(q['a'])) for q in h['faq']['items'])
        B = h['beta']
        pv = h['privacy']

        body = f'''<body data-page="home" data-lang="{self.code}">
{self.bar()}
<main id="main">
  <span id="top"></span>
  {self.hero()}

  {self.marquee()}

  {self.story()}

  <section class="today-sec" id="today" aria-labelledby="today-h">
    <div class="wrap today-grid">
      <div class="today-copy">
        {self.sec_head(h['today']['kicker'], h['today']['title'], h['today']['lede'], hid='today-h', cls='')}
      </div>
      <div class="deck-wrap">{self.deck()}</div>
    </div>
  </section>

  {self.bento()}

  <section class="everywhere" id="everywhere" aria-labelledby="ev-h">
    <div class="wrap">
      {self.sec_head(ev['kicker'], ev['title'], ev['lede'], hid='ev-h')}
      <div class="ev-grid">
        {self.lock_demo()}
        <ul class="tiles snap" tabindex="0" aria-label="{attr(ev['kicker'])}">{''.join(tiles)}</ul>
      </div>
    </div>
  </section>

  <section class="night" id="recap" aria-labelledby="recap-h">
    <div class="night-glow" aria-hidden="true"></div>
    <div class="wrap night-grid">
      <div class="f-visual">{self.recap_demo()}</div>
      {self.sec_head(h['recap']['kicker'], h['recap']['title'], h['recap']['lede'], hid='recap-h', cls='')}
    </div>
    <div class="tools-wrap" id="tools">
      {self.sec_head(h['tools']['kicker'], h['tools']['title'], h['tools']['lede'], cls='center wrap')}
      <ul class="tools snap" tabindex="0" aria-label="{attr(h['tools']['title'])}">{tools}</ul>
    </div>
  </section>

  <section class="devices" id="devices" aria-labelledby="dev-h">
    <div class="wrap">
      {self.sec_head(h['devices']['kicker'], h['devices']['title'], h['devices']['lede'], hid='dev-h')}
      {self.lineup()}
      <ul class="points cols4 cols3 snap" tabindex="0" aria-label="{attr(h['devices']['kicker'])}">{devices}</ul>
    </div>
  </section>

  <section class="privacy wrap" id="privacy" aria-labelledby="priv-h">
    <div class="priv-card priv-short">
      <div class="priv-head">
        <span class="priv-icon">{I('shield')}</span>
        <p class="kicker">{esc(pv['kicker'])}</p>
        <h2 id="priv-h" data-split>{pv['title']}</h2>
        <p class="priv-say" data-reveal>{self.fill(pv['lede'])}</p>
        <a class="btn btn-quiet" href="privacy.html">{esc(pv['link'])}{I('arrow')}</a>
      </div>
      <div class="priv-art">{self.phone('onboarding-4', h['hero_facts'][2], sizes='(min-width:900px) 300px, 60vw')}</div>
    </div>
  </section>

  <section class="pricing" id="pricing" aria-labelledby="price-h">
    <div class="wrap">
      <header class="sec-head center">
        <p class="kicker">{esc(P['kicker'])}</p>
        <h2 id="price-h" data-split>{P['title']}</h2>
        <p class="lede">{P['lede']}</p>
        <div class="billing" role="group" aria-label="{attr(P['billing'])}">
          <button type="button" aria-pressed="true" data-bill="y">{esc(P['yearly'])} <span class="save">{esc(P['save'])}</span></button>
          <button type="button" aria-pressed="false" data-bill="m">{esc(P['monthly'])}</button>
        </div>
      </header>
    </div>
    <ul class="plans snap" tabindex="0" aria-label="{attr(P['kicker'])}">{plans}</ul>
    <div class="wrap">
      <div class="credit-box">
        <div class="cb-copy"><h3>{esc(P['credits_title'])}</h3><p>{P['credits_text']}</p><p class="packs">{packs}</p></div>
        {est}
      </div>
      <p class="fine center">{self.fill(P['fine'])}</p>
    </div>
  </section>

  <section class="faq wrap" id="faq" aria-labelledby="faq-h">
    <header class="sec-head center">
      <h2 id="faq-h" data-split>{h['faq']['title']}</h2>
      <p class="lede">{self.fill(h['faq']['lede'])}</p>
    </header>
    <div class="faq-list">{faq}</div>
  </section>

  <section class="beta wrap" id="beta" aria-labelledby="beta-h">
    <div class="beta-card">
      <div class="beta-glow" aria-hidden="true"></div>
      <div class="beta-copy">
        <img src="{self.asset('img/icon.svg')}" alt="" width="72" height="72">
        <h2 id="beta-h" data-split>{B['title']}</h2>
        <p class="lede">{B['lede']}</p>
      </div>
      <form class="beta-form" id="beta-form" action="{FEEDBACK_URL}" method="post" data-sending="{attr(B['sending'])}" data-fail="{attr(B['fail'])}" data-local="{attr(B['local'])}">
        <input type="hidden" name="app" value="website · beta · {self.code}">
        <input type="hidden" name="message" value="Early access sign-up">
        <label for="beta-email">{esc(B['email'])}</label>
        <div class="field-row">
          <input id="beta-email" name="reply" type="email" autocomplete="email" inputmode="email" maxlength="200" required placeholder="{attr(B['placeholder'])}">
          <button class="btn btn-ink" type="submit"><span>{esc(B['button'])}</span></button>
        </div>
        <label for="beta-note">{esc(B['note'])}</label>
        <input id="beta-note" name="note" type="text" maxlength="300" autocomplete="off">
        <p class="form-msg" role="alert"></p>
        <p class="fine">{self.fill(B['fine'])}</p>
      </form>
      <div class="beta-done" id="beta-done" tabindex="-1" hidden><span class="done-check">{I('check')}</span><h3>{esc(B['done_title'])}</h3><p>{esc(B['done_text'])}</p></div>
      <div class="beta-art">{self.phone('onboarding-1', c['foot_tagline'], sizes='(min-width:900px) 280px, 56vw')}</div>
    </div>
  </section>
</main>
{self.foot(['vendor/gsap.min.js', 'vendor/ScrollTrigger.min.js', 'vendor/SplitText.min.js', 'core.js', 'bits.js', 'home.js'] + (['clips.js'] if CLIPS.get(self.code) else []))}'''
        return self.head(m['home_title'], m['home_description']) + '\n' + body

    # ---------- documents ----------
    # Support, the privacy policy and the terms are one family: the same hero with tabs between
    # the three, plain-language cards first, then the full text beside a table of contents that
    # follows the reader.
    DOC_TABS = (('support.html', 'nav_support'), ('privacy.html', 'foot_privacy'), ('terms.html', 'foot_terms'))
    DOC_ICON = {'support': 'help', 'privacy': 'wave', 'terms': 'doc'}

    def doc_hero(self, kind, title, lede, dated):
        c = self.t['common']
        tabs = ''.join('<a href="%s"%s>%s</a>' % (href, ' aria-current="page"' if href == self.page else '', esc(c[key]))
                       for href, key in self.DOC_TABS)
        note = ''
        if dated and self.code != 'en':
            note = '<p class="legal-note">%s</p>' % self.fill(c['legal_note'])
        meta = ''
        if dated:
            # The Print button only appears when the script that makes it work has run.
            meta = ('<div class="dh-meta"><p class="up"><time datetime="%s">%s</time></p>'
                    '<button class="dh-print" type="button" data-print hidden>%s<span>%s</span></button></div>'
                    % (UPDATED, esc(c['updated']), self.icon('printer'), esc(c['print'])))
        # A title with one very long word (Datenschutzerklärung) is sized to fit instead of being cut.
        longest = max((len(w) for w in re.split(r'[\s\-\u00ad]+', re.sub(r'<[^>]+>', '', title))), default=0)
        if self.code == 'ru':
            longest = math.ceil(longest * 1.16)   # Cyrillic letters are wider
        fit = ' style="--w:%d"' % longest if longest >= 11 and self.code not in ('ja', 'ko', 'zh-Hans', 'zh-Hant') else ''
        return f'''<main id="main" class="doc doc-{kind}">
  <header class="dh">
    <div class="wrap dh-in">
      <nav class="dtabs" aria-label="{attr(c['docs'])}">{tabs}</nav>
      <div class="dh-text">
        <h1{fit}>{title}</h1>
        <p class="lede">{lede}</p>
        {meta}{note}
      </div>
      <div class="dh-art" aria-hidden="true"><i></i><i></i><span>{self.icon(self.DOC_ICON[kind])}</span></div>
    </div>
  </header>'''

    def toc(self, label, items):
        """The contents list. On a wide screen it stays beside the text; on a phone the script
        folds it into a slim strip under the bar that names the section being read."""
        rows = ''.join('<li><a href="#%s"><span class="n">%s</span><span>%s</span></a></li>' % (i, n, h) for i, n, h in items)
        return (f'<aside class="dside"><nav class="toc" aria-label="{attr(label)}" data-toc>'
                f'<button class="toc-btn" type="button" aria-expanded="false" aria-controls="toc-list" hidden>'
                f'<span class="toc-cur">{esc(label)}</span>{self.icon("chev")}</button>'
                f'<p class="toc-h">{esc(label)}</p><ol id="toc-list">{rows}</ol>'
                f'<span class="toc-bar" aria-hidden="true"></span></nav></aside>')

    def glance(self, d, icons):
        cards = ''.join('<li class="gcard g%d" data-rv><span class="gi">%s</span><h3>%s</h3><p>%s</p></li>'
                        % (i + 1, self.icon(ic), g['h'], self.fill(g['p'])) for i, (g, ic) in enumerate(zip(d['glance'], icons)))
        return f'''
  <section class="glance wrap" aria-labelledby="glance-h">
    <h2 class="dsec-h" id="glance-h">{d['glance_h']}</h2>
    <ul class="gcards n{len(icons)}">{cards}</ul>
  </section>'''

    def flow(self, f):
        """Where data goes, as a picture made of text: one device, three ways out."""
        def node(key, icon):
            return ('<div class="fnode f-%s"><span class="fi">%s</span><p><b>%s</b><span>%s</span></p></div>'
                    % (key, self.icon(icon), f[key]['h'], f[key]['p']))
        wires = ('M0 43C55 43 45 16.667 100 16.667', 'M0 50H100', 'M0 57C55 57 45 83.333 100 83.333')
        paths = ''.join('<path d="%s"/>' % w for w in wires) + ''.join('<path class="d" d="%s"/>' % w for w in wires)
        return f'''
  <section class="flow wrap" aria-labelledby="flow-h">
    <div class="dsec-head"><h2 class="dsec-h" id="flow-h">{f['h']}</h2><p>{f['p']}</p></div>
    <div class="fmap" data-flow data-rv>
      {node('device', 'devices')}
      <div class="fwires" aria-hidden="true"><svg viewBox="0 0 100 100" preserveAspectRatio="none">{paths}</svg></div>
      <ol class="flanes">
        <li class="flane"><span class="flabel">{f['sync']}</span>{node('icloud', 'cloud')}</li>
        <li class="flane"><span class="flabel">{f['ai']}</span>{node('relay', 'relay')}<i class="fhop" aria-hidden="true"></i>{node('gemini', 'spark')}</li>
        <li class="flane"><span class="flabel">{f['buy']}</span>{node('store', 'bag')}</li>
      </ol>
    </div>
  </section>'''

    def table(self, t):
        cols = t['cols']
        head = ''.join('<th scope="col">%s</th>' % x for x in cols)
        rows = ''.join('<tr><th scope="row">%s</th>%s</tr>' % (r[0], ''.join(
            '<td data-th="%s">%s</td>' % (attr(cols[j + 1]), self.fill(x)) for j, x in enumerate(r[1:]))) for r in t['rows'])
        # A table whose first column is whole phrases, not names, gives that column more room.
        wide = ' wide' if len(cols) == 2 and max(len(r[0]) for r in t['rows']) > 48 else ''
        return '<div class="tbl c%d%s"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (len(cols), wide, head, rows)

    def also(self, kinds):
        c = self.t['common']
        cards = ''.join('<a class="acard" href="%s.html"><span class="gi">%s</span><span class="at"><b>%s</b><span>%s</span></span>%s</a>'
                        % (k, self.icon(self.DOC_ICON[k]), self.t[k]['title'], self.t[k]['lede'], self.icon('arrow')) for k in kinds)
        return '<nav class="also" aria-label="%s"><h2>%s</h2><div class="also-grid">%s</div></nav>' % (attr(c['related']), esc(c['related']), cards)

    def heading(self, sid, n, text):
        c = self.t['common']
        return (f'<h3 id="{sid}-h"><span class="num">{n}</span><span class="ht">{text}</span>'
                f'<a class="anchor" href="#{sid}" aria-label="{attr(c["copy_link"])}" data-copied="{attr(c["copied"])}">{self.icon("link")}</a></h3>')

    def legal(self, kind):
        d, c, m = self.t[kind], self.t['common'], self.t['meta']
        secs = []
        for i, s in enumerate(d['sections']):
            sid = 's%d' % (i + 1)
            parts = [self.heading(sid, i + 1, s['h'])]
            parts += ['<p>%s</p>' % self.fill(p) for p in s.get('p', [])]
            if s.get('ul'):
                parts.append('<ul>%s</ul>' % ''.join('<li>%s</li>' % self.fill(li) for li in s['ul']))
            if s.get('table'):
                parts.append(self.table(s['table']))
            parts += ['<p>%s</p>' % self.fill(p) for p in s.get('p2', [])]
            secs.append('<section id="%s" aria-labelledby="%s-h">%s</section>' % (sid, sid, ''.join(parts)))
        if kind == 'privacy':
            top = self.glance(d, ('device', 'cloud', 'spark', 'nope')) + self.flow(d['flow'])
        else:
            top = self.glance(d, ('tag', 'loop', 'bolt', 'bookmark', 'alert'))
        toc = self.toc(c['on_this_page'], [('s%d' % (i + 1), i + 1, s['h']) for i, s in enumerate(d['sections'])])
        other = 'terms' if kind == 'privacy' else 'privacy'
        body = f'''<body data-page="{kind}" data-lang="{self.code}">
{self.bar()}

{self.doc_hero(kind, d['title'], d['lede'], True)}{top}
  <div class="dgrid wrap">
    {toc}
    <div class="dmain">
      <article class="prose">
        <h2 class="dsec-h" id="full">{d['full_h']}</h2>
        {''.join(secs)}
      </article>
      {self.also((other, 'support'))}
    </div>
  </div>
</main>

{self.foot(['vendor/gsap.min.js', 'core.js', 'doc.js'])}'''
        return self.head(m[kind + '_title'], m[kind + '_description']) + '\n' + body

    def support(self):
        d, m, c = self.t['support'], self.t['meta'], self.t['common']
        F = d['form']
        fixes = ''.join('<section class="fix" id="f%d" aria-labelledby="f%d-h">%s<ol class="steps">%s</ol></section>'
                        % (i + 1, i + 1, self.heading('f%d' % (i + 1), i + 1, f['q']), ''.join('<li>%s</li>' % self.fill(s) for s in f['steps']))
                        for i, f in enumerate(d['fixes']))
        items = [('f%d' % (i + 1), i + 1, f['q']) for i, f in enumerate(d['fixes'])]
        items.append(('contact', self.icon('mail'), F['title']))
        body = f'''<body data-page="support" data-lang="{self.code}">
{self.bar()}

{self.doc_hero('support', d['title'], d['lede'], False)}
  <div class="dgrid wrap">
    {self.toc(d['topics'], items)}
    <div class="dmain">
      <div class="prose fixes">{fixes}</div>
      <section class="contact" id="contact" aria-labelledby="contact-h">
        <h2 id="contact-h">{esc(F['title'])}</h2>
        <p>{self.fill(F['lede'])}</p>
        <form class="note-form" id="note-form" action="{FEEDBACK_URL}" method="post" data-sending="{attr(F['sending'])}" data-fail="{attr(F['fail'])}" data-local="{attr(F['local'])}">
          <input type="hidden" name="app" value="website · support · {self.code}">
          <label for="note-msg">{esc(F['message'])}</label>
          <textarea id="note-msg" name="message" maxlength="4000" required rows="5"></textarea>
          <label for="note-reply">{esc(F['reply'])}</label>
          <input id="note-reply" name="reply" type="email" maxlength="200" autocomplete="email" inputmode="email">
          <button class="btn btn-ink" type="submit"><span>{esc(F['button'])}</span></button>
          <p class="form-msg" role="alert"></p>
          <p class="fine">{self.fill(F['fine'])}</p>
        </form>
        <div class="note-done" id="note-done" tabindex="-1" hidden><span class="done-check">{self.icon('check')}</span><h3>{esc(F['done_title'])}</h3><p>{esc(F['done_text'])}</p></div>
      </section>
      {self.also(('privacy', 'terms'))}
      <div class="more"><a class="btn btn-quiet" href="index.html#faq">{esc(d['more_faq'])}{self.icon('arrow')}</a></div>
    </div>
  </div>
</main>

{self.foot(['vendor/gsap.min.js', 'core.js', 'doc.js'])}'''
        return self.head(m['support_title'], m['support_description']) + '\n' + body

    def render(self):
        if self.page == 'index.html':
            out = self.home()
        elif self.page == 'support.html':
            out = self.support()
        else:
            out = self.legal(self.page[:-5])
        if self.code in CJK:
            out = phrase_headings(out)
        return out


def phrase_headings(doc):
    """Japanese and Chinese have no spaces, and Safari can't break at phrases on its own, so it
    splits words mid-way in big headings. Wrap each phrase (ending in 、。！？) so lines only
    break between phrases."""
    def wrap_text(text):
        parts = [p for p in re.split(r'(?<=[、。，！？：])', text) if p]
        return text if len(parts) < 2 else ''.join('<span class="seg">%s</span>' % p for p in parts)

    def heading(m):
        inner = re.sub(r'(?<=>)([^<]+)(?=<)', lambda t: wrap_text(t.group(1)), '>' + m.group(2) + '<')[1:-1]
        return m.group(1) + inner + m.group(3)
    return re.sub(r'(<h[12][^>]*>)(.*?)(</h[12]>)', heading, doc, flags=re.S)


def not_found(all_text):
    """GitHub Pages serves 404.html for every missing address. It shows the visitor's language
    by reading the folder from the address, falling back to their browser's language."""
    msgs = {}
    for code, folder, lang, _, native, d in LANGS:
        n = all_text[code]['notfound']
        msgs[folder.rstrip('/') or 'en'] = {'lang': lang, 'dir': d, 'title': n['title'], 'text': n['text'], 'home': n['home'], 'folder': folder}
    en = msgs['en']
    data = json.dumps(msgs, ensure_ascii=False)
    return f'''<!doctype html>
<html lang="en" dir="ltr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#F2F2EF" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0B0B0B" media="(prefers-color-scheme: dark)">
<title>Revisit</title>
<link rel="icon" href="{SITE}assets/img/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{SITE}assets/css/site.css">
</head>
<body data-page="404">
<main id="main" class="lost">
  <img src="{SITE}assets/img/icon.svg" alt="" width="72" height="72">
  <h1 id="nf-t">{esc(en['title'])}</h1>
  <p id="nf-x" class="lede">{esc(en['text'])}</p>
  <a id="nf-h" class="btn btn-ink" href="{SITE}">{esc(en['home'])}</a>
</main>
<script>
(function(){{var M={data};
var seg=location.pathname.replace({json.dumps(re.sub(r'^https?://[^/]+', '', SITE))},'/').split('/')[1]||'';
var m=M[seg];
if(!m){{var p=(navigator.languages||[navigator.language||'en']).map(function(x){{return String(x).toLowerCase()}});
for(var i=0;i<p.length&&!m;i++){{var t=p[i],b=t.split('-')[0];
m=M[t]||(t.indexOf('zh')===0?(/hant|tw|hk|mo/.test(t)?M['zh-hant']:M['zh-hans']):(t==='es'||t.indexOf('es-es')===0?M.es:(b==='es'?M['es-419']:(b==='pt'?M['pt-br']:(t==='fr-ca'?M['fr-ca']:M[b])))));}}}}
if(!m)return;var d=document.documentElement;d.lang=m.lang;d.dir=m.dir;
document.getElementById('nf-t').textContent=m.title;document.getElementById('nf-x').textContent=m.text;
var h=document.getElementById('nf-h');h.textContent=m.home;h.href={json.dumps(SITE)}+m.folder;}})();
</script>
</body>
</html>
'''


def check_keys(all_text):
    """Every language must have exactly the keys English has, so a missing string fails the
    build instead of a page."""
    def walk(a, b, path):
        errs = []
        if isinstance(a, dict):
            if not isinstance(b, dict):
                return ['%s: expected an object' % path]
            for k in a:
                if k not in b:
                    errs.append('%s.%s: missing' % (path, k))
                else:
                    errs += walk(a[k], b[k], path + '.' + k)
            for k in b:
                if k not in a:
                    errs.append('%s.%s: not in English' % (path, k))
        elif isinstance(a, list):
            if not isinstance(b, list) or len(a) != len(b):
                return ['%s: list length %s vs %s' % (path, len(a), len(b) if isinstance(b, list) else '-')]
            for i, (x, y) in enumerate(zip(a, b)):
                errs += walk(x, y, '%s[%d]' % (path, i))
        elif isinstance(a, str):
            if not isinstance(b, str):
                return ['%s: expected text' % path]
            for ph in set(re.findall(r'\{[a-z_0-9]+\}', a)):
                if ph not in b:
                    errs.append('%s: placeholder %s missing' % (path, ph))
            if a.count('<') != b.count('<') and not path.endswith(('.cost',)):
                errs.append('%s: HTML tags differ' % path)
        return errs
    problems = []
    for code in all_text:
        if code != 'en':
            problems += ['%s %s' % (code, e) for e in walk(all_text['en'], all_text[code], '')]
    return problems


def fill_missing(en, other):
    if isinstance(en, dict) and isinstance(other, dict):
        return {k: fill_missing(v, other[k]) if k in other else v for k, v in en.items()}
    if isinstance(en, list) and isinstance(other, list) and len(en) == len(other):
        return [fill_missing(a, b) for a, b in zip(en, other)]
    return other


def main():
    all_text = {}
    for lang in LANGS:
        path = os.path.join(ROOT, 'i18n', lang[0] + '.json')
        if os.path.exists(path):
            all_text[lang[0]] = load(lang[0])
    missing = [l[0] for l in LANGS if l[0] not in all_text]
    if missing:
        print('no text yet for: ' + ', '.join(missing) + ' (they use English for now)')
        for code in missing:
            all_text[code] = all_text['en']
    problems = check_keys({k: v for k, v in all_text.items() if k == 'en' or k not in missing})
    if problems:
        print('\n'.join(problems[:60]))
        print('%d problems' % len(problems))
        if '--force' not in sys.argv:
            sys.exit(1)
        # --force builds anyway, with English standing in for missing strings.
        for code in all_text:
            all_text[code] = fill_missing(all_text['en'], all_text[code])

    built = []
    for lang in LANGS:
        folder = lang[1]
        os.makedirs(os.path.join(ROOT, folder or '.'), exist_ok=True)
        for page in PAGES:
            with open(os.path.join(ROOT, folder, page), 'w', encoding='utf-8') as f:
                f.write(Page(lang, page, all_text).render())
            built.append((folder, page))
    with open(os.path.join(ROOT, '404.html'), 'w', encoding='utf-8') as f:
        f.write(not_found(all_text))

    urls = []
    for folder, page in built:
        p = pretty(page)
        alts = ''.join('<xhtml:link rel="alternate" hreflang="%s" href="%s%s%s"/>' % (l[2], SITE, l[1], p) for l in LANGS)
        alts += '<xhtml:link rel="alternate" hreflang="x-default" href="%s%s"/>' % (SITE, p)
        urls.append('<url><loc>%s%s%s</loc><lastmod>%s</lastmod>%s</url>' % (SITE, folder, p, UPDATED, alts))
    with open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n%s\n</urlset>\n' % '\n'.join(urls))
    with open(os.path.join(ROOT, 'robots.txt'), 'w', encoding='utf-8') as f:
        f.write('User-agent: *\nAllow: /\n\nSitemap: %ssitemap.xml\n' % SITE)
    print('built %d pages in %d languages' % (len(built), len(LANGS)))


if __name__ == '__main__':
    main()
