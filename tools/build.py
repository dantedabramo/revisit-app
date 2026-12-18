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

UPDATED = '2026-12-18'  # date shown on the privacy policy and terms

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

SHOTS = ['today', 'capture', 'library', 'themes', 'item', 'ask', 'brief', 'garden', 'trip', 'ipad']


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

    def shot_src(self, name):
        own = os.path.join(ROOT, 'assets/img/shots', self.code, name + '.webp')
        code = self.code if os.path.exists(own) else 'en'
        return self.asset('img/shots/%s/%s.webp' % (code, name))

    def phone(self, name, alt, cls='', lazy=True):
        load = 'loading="lazy"' if lazy else 'fetchpriority="high"'
        return ('<figure class="phone %s"><div class="phone-screen"><img src="%s" alt="%s" width="780" height="1696" %s decoding="async"></div></figure>'
                % (cls, self.shot_src(name), attr(alt), load))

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
        og = 'og-%s.png' % self.code.lower()
        if not os.path.exists(os.path.join(ROOT, 'assets/img/og', og)):
            og = 'og-en.png'
        return f'''<!doctype html>
<html lang="{self.lang}" dir="{self.dir}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="color-scheme" content="light">
<meta name="theme-color" content="#F2F2EF">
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
<script>document.documentElement.classList.add('js')</script>{ld}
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
        links = ''.join('<a href="%s#%s" data-nav="%s">%s</a>' % (pre, k, k, esc(c['nav_' + k])) for k in ('features', 'privacy', 'pricing', 'faq'))
        cta = c['get'] if APP_URL else c['cta_short']
        return f'''<a class="skip" href="#main">{esc(c['skip'])}</a>
<header class="bar" id="bar">
  <div class="bar-in">
    <a class="brand" href="{'#top' if home else 'index.html'}" aria-label="{attr(c['home_label'])}"><img src="{self.asset('img/icon.svg')}" alt="" width="30" height="30"><span>Revisit</span></a>
    <nav class="nav" aria-label="{attr(c['sections'])}">{links}<a href="support.html"{' aria-current="page"' if self.page == 'support.html' else ''}>{esc(c['nav_support'])}</a></nav>
    {self.lang_menu()}
    <a class="btn btn-ink btn-sm bar-cta" href="{self.cta_href()}">{esc(cta)}</a>
    <button class="menu-btn" type="button" aria-expanded="false" aria-controls="menu" aria-label="{attr(c['menu'])}"><i></i><i></i></button>
  </div>
  <div class="menu" id="menu" hidden>
    <nav aria-label="{attr(c['menu'])}">{links}<a href="support.html">{esc(c['nav_support'])}</a></nav>
    <a class="btn btn-ink" href="{self.cta_href()}">{esc(cta)}</a>
  </div>
</header>'''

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
            return '<img src="%s" alt="" width="600" height="450" loading="lazy" decoding="async">' % self.asset('img/deck/%s.webp' % img)
        return '<span class="ti intent-%s">%s</span>' % (intent, self.icon(INTENT_ICON[intent]))

    def intent_tag(self, key):
        return '<span class="intent intent-%s">%s<span>%s</span></span>' % (key, self.icon(INTENT_ICON[key]), esc(self.t['home']['intents'][key]))

    def mock_phone(self, inner, cls='', extra=''):
        return '<figure class="phone mock %s"%s><div class="phone-screen">%s%s</div></figure>' % (cls, extra, self.status_bar(), inner)

    def ring(self, p):
        return '<span class="ring" style="--p:%s"><svg viewBox="0 0 36 36"><circle cx="18" cy="18" r="15"/><circle class="rp" cx="18" cy="18" r="15" pathLength="100"/></svg></span>' % p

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

    def hero(self):
        h, c = self.t['home'], self.t['common']
        I = self.icon
        cards = h['deck']['cards']
        chips = ''.join('<li class="chip chip-%d" style="--i:%d"><span class="mk">%s%s</span></li>' % (i, i, I(ic), esc(t))
                        for i, (ic, t) in enumerate(zip(['clock', 'pin', 'loop'], h['hero_chips'])))
        facts = ''.join('<li>%s<span>%s</span></li>' % (I('check'), esc(f)) for f in h['hero_facts'])
        bars = ''.join('<i style="--h:%d"></i>' % v for v in (30, 62, 44, 88, 52, 70, 36, 80, 58, 40, 66, 28, 50, 74, 34))
        floats = f'''<ul class="floats" aria-hidden="true">
        <li class="fl fl-1"><div class="fc fc-photo"><img src="{self.asset('img/deck/winter.webp')}" alt="" width="600" height="450" decoding="async"><p>{esc(cards[0]['title'])}</p></div></li>
        <li class="fl fl-2"><div class="fc fc-place"><img src="{self.asset('img/deck/ramen.webp')}" alt="" width="600" height="450" decoding="async"><div>{self.intent_tag('try')}<p>{esc(cards[1]['title'])}</p></div></div></li>
        <li class="fl fl-3"><div class="fc fc-voice"><span class="fv-mic">{I('mic')}</span><div><b>{esc(h['hero_voice'])} · 0:12</b><span class="wave">{bars}</span><p>“{esc(h['hero_voice_text'])}”</p></div></div></li>
        <li class="fl fl-4"><div class="fc fc-idea">{self.intent_tag('idea')}<p>{esc(cards[2]['title'])}</p></div></li>
        <li class="fl fl-5"><div class="fc fc-shot"><img src="{self.asset('img/deck/lisbon.webp')}" alt="" width="600" height="450" decoding="async"></div></li>
      </ul>'''
        cta_label = c['get'] if APP_URL else c['cta']
        return f'''<section class="hero" aria-labelledby="hero-h">
    <div class="hero-copy wrap">
      <p class="eyebrow"><span class="live-dot"></span>{esc(h['eyebrow'])}</p>
      <h1 class="hero-title mk-sweep" id="hero-h">{h['title']}</h1>
      <p class="lede">{h['lede']}</p>
      <div class="acts">
        <a class="btn btn-ink" href="{self.cta_href()}">{esc(cta_label)}</a>
        <a class="btn btn-quiet" href="#how">{esc(h['how_link'])}{I('arrow')}</a>
      </div>
      <ul class="facts">{facts}</ul>
    </div>
    <div class="hero-stage" id="hero-stage">
      <div class="hs-light" aria-hidden="true"></div>
      {floats}
      <div class="hs-phone">{self.phone('today', h['alt']['today'], 'hero-phone', lazy=False)}<ul class="chips" aria-hidden="true">{chips}</ul></div>
    </div>
  </section>'''

    def story(self):
        h = self.t['home']
        S, I, card = h['story'], self.icon, h['deck']['cards'][0]
        steps = [h['steps'][0], h['steps'][1], S['wait'], h['steps'][2]]
        items = ''.join('<li class="ss" data-s="%d"><span class="ss-n">%02d</span><h3>%s</h3><p>%s</p></li>' % (i, i + 1, s['title'], s['text'])
                        for i, s in enumerate(steps))
        img = self.asset('img/deck/winter.webp')
        title, summary = esc(card['title']), esc(card['summary'])
        lines = '<i></i><i></i><i class="s"></i><i></i><i class="s"></i>'
        apps = '<span class="app a1"></span><span class="app a2"></span><span class="app rv"><img src="%s" alt="" width="40" height="40"></span><span class="app a3"></span>' % self.asset('img/icon.svg')
        sc0 = f'''<div class="sc sc-0">
            <div class="web"><p class="web-url">{I('lock')}<span></span></p><img src="{img}" alt="" width="600" height="450" loading="lazy" decoding="async"><h4>{title}</h4><p class="lines">{lines}</p></div>
            <div class="sheet"><div class="sheet-head"><img src="{img}" alt="" width="600" height="450" loading="lazy" decoding="async"><b>{title}</b></div><div class="sheet-apps">{apps}</div><p class="sheet-name"><span></span><span></span><b>Revisit</b><span></span></p></div>
            <div class="saved-pop"><span class="sp-check">{I('check')}</span><b>{esc(S['saved'])}</b>{self.intent_tag('read')}<p>{I('clock')}{esc(S['comes_back'])}</p></div>
          </div>'''
        sc1 = f'''<div class="sc sc-1">
            <p class="nav-row">{I('back')}<span></span>{I('share')}</p>
            <img class="sc-hero" src="{img}" alt="" width="600" height="450" loading="lazy" decoding="async">
            <div class="sc-body">{self.intent_tag('read')}<h4>{title}</h4><p class="sum">{summary}</p><p class="when">{I('clock')}<mark>{esc(S['comes_back'])}</mark></p></div>
          </div>'''
        rows = ''
        for i, t in enumerate(S['timeline']):
            tag = esc(S['comes_back']) if i == 0 else esc(S['back']) + ('' if i == 3 else ' · <b>%s</b>' % esc(S['kept']))
            rows += '<li style="--i:%d"><span class="dot"></span><p><b>%s</b><span>%s</span></p></li>' % (i, esc(t), tag)
        sc2 = f'''<div class="sc sc-2">
            <div class="tl-card"><img src="{img}" alt="" width="600" height="450" loading="lazy" decoding="async"><div>{self.intent_tag('read')}<b>{title}</b></div></div>
            <ol class="tl">{rows}</ol>
          </div>'''
        dk = h['deck']
        sc3 = f'''<div class="sc sc-3">
            <p class="tt">{esc(self.t['home']['story']['today'])}</p><p class="ts">{esc(dk['count'])}</p>
            <div class="tcard"><img src="{img}" alt="" width="600" height="450" loading="lazy" decoding="async"><div class="tc-b">{self.intent_tag('read')}<h4>{title}</h4><p class="why">{I('loop')}<mark>{esc(h['deck']['cards'][2]['why'])}</mark></p></div></div>
            <p class="tacts"><span class="go">{esc(dk['do'])}</span><span>{I('bookmark')}</span><span>{I('zz')}</span><span>{I('wave')}</span></p>
          </div>'''
        return f'''<section class="story" id="how" aria-labelledby="story-h">
    <header class="sec-head center wrap">
      <p class="kicker">{esc(S['kicker'])}</p>
      <h2 id="story-h" class="reveal">{S['title']}</h2>
    </header>
    <div class="story-track" id="story">
      <div class="story-pin">
        <div class="story-inner wrap">
          <ol class="story-steps">{items}</ol>
          <div class="story-stage" aria-hidden="true">
            {self.mock_phone(sc0 + sc1 + sc2 + sc3, 'story-phone', ' data-s="0"')}
            <ol class="story-dots"><li></li><li></li><li></li><li></li></ol>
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
                       % (i, '' if i in best + close else ' hidden', self.thumb(it['img'], it['intent']), esc(it['title']), self.intent_tag(it['intent']), esc(it['note'])))
        order = best + close + [i for i in range(len(lis)) if i not in best + close]
        best_html = ''.join(lis[i] for i in best)
        close_html = ''.join(lis[i] for i in order if i not in best)
        words = json.dumps([[it['words'], it['near']] for it in D['items']], ensure_ascii=False)
        chips = ''.join('<button type="button" class="sd-chip" aria-pressed="%s">%s</button>' % ('true' if i == 0 else 'false', esc(q)) for i, q in enumerate(D['queries']))
        return f'''<div class="sdemo reveal" id="sdemo" data-words="{attr(words)}">
        <div class="sd-field">{I('search')}<label class="sr" for="sd-q">{esc(D['placeholder'])}</label><input id="sd-q" type="search" value="{attr(D['queries'][0])}" placeholder="{attr(D['placeholder'])}" autocomplete="off" spellcheck="false" maxlength="60">{I('mic')}</div>
        <div class="sd-chips" role="group" aria-label="{attr(D['label'])}">{chips}</div>
        <div class="sd-res" aria-live="polite">
          <h3 class="sd-h sd-hb"{'' if best else ' hidden'}>{esc(D['best'])}</h3><ul class="sd-list sd-best">{best_html}</ul>
          <h3 class="sd-h sd-hc"{'' if close else ' hidden'}>{I('spark')}{esc(D['close'])}</h3><ul class="sd-list sd-close">{close_html}</ul>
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
        <figure class="phone mock lock-phone"><div class="phone-screen lock-screen">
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
        return f'''<figure class="lineup reveal">
        <div class="mac" aria-hidden="true"><div class="mac-lid"><div class="mac-screen">
          <div class="mb"><span class="mb-l"><b>Revisit</b></span><span class="mb-r"><span class="mb-app">{I('loop')}</span>{I('search')}<span class="mb-time">{esc(DATES[self.code][3])}</span></span></div>
          <div class="mpop">
            <p class="mp-h"><b>{esc(self.t['home']['story']['today'])}</b><span>{esc(M['left'].replace('{n}', '3'))}</span></p>
            <ul>{cards}</ul>
            <p class="mp-btns"><span>{I('plus')}{esc(M['quick'])}</span><span>{esc(M['open'])}</span></p>
            <p class="mp-hint">{esc(M['hint'])}</p>
          </div>
        </div></div><div class="mac-base"></div></div>
        <div class="tablet lu-ipad"><div class="tablet-screen"><img src="{self.shot_src('ipad')}" alt="{attr(h['alt']['ipad'])}" width="1032" height="1376" loading="lazy" decoding="async"></div></div>
        {self.phone('today', h['alt']['today'], 'lu-phone')}
        <figcaption class="sr">{esc(M['alt'])}</figcaption>
      </figure>'''

    def recap_demo(self):
        R, I = self.t['home']['recap_demo'], self.icon
        a, b = DATES[self.code][0], DATES[self.code][1]
        sent = esc(R['sentence'])
        for k, n in (('{a}', 12), ('{b}', 9), ('{c}', 4)):
            sent = sent.replace(k, '<b class="num" data-n="%d">%s</b>' % (n, n))
        idea = esc(self.t['home']['deck']['cards'][2]['title'])
        pages = [
            f'<p class="rc-k">{esc(R["week"].replace("{a}", a).replace("{b}", b))}</p><p class="rc-big">{sent}</p><p class="rc-s">{esc(R["mood"])}</p>',
            f'<p class="rc-k">{esc(R["theme"])}</p><p class="rc-big">{esc(R["theme_name"])}</p><div class="rc-grid"><img src="{self.asset("img/deck/lisbon.webp")}" alt="" width="600" height="450" loading="lazy" decoding="async"><img src="{self.asset("img/deck/pasta.webp")}" alt="" width="600" height="450" loading="lazy" decoding="async"></div><p class="rc-s">{esc(R["theme_count"])}</p>',
            f'<p class="rc-k">{esc(R["vault"])}</p><div class="rc-vault"><img src="{self.asset("img/deck/ramen.webp")}" alt="" width="600" height="450" loading="lazy" decoding="async"><b>{esc(self.t["home"]["deck"]["cards"][1]["title"])}</b><p>{I("clock")}{esc(R["vault_when"])}</p></div>',
            f'<p class="rc-k">{esc(R["ideas"])}</p><p class="rc-big">{esc(R["stale"].replace("{a}", "3"))}</p><div class="rc-idea">{I("bulb")}<span>{idea}</span></div>',
            f'<span class="rc-mark"><img src="{self.asset("img/icon.svg")}" alt="" width="64" height="64"></span><p class="rc-big">{esc(R["bye"])}</p>',
        ]
        html = ''.join('<div class="rc-page rp-%d%s">%s</div>' % (i, ' on' if i == 0 else '', p) for i, p in enumerate(pages))
        bars = ''.join('<i><b></b></i>' for _ in pages)
        return f'''<div class="recap-demo" id="recap-demo">
        <figure class="phone mock on-night rc-phone"><div class="phone-screen rc-screen">
          {self.status_bar()}
          <div class="rc-bars" aria-hidden="true">{bars}</div>
          <div class="rc-pages" aria-hidden="true">{html}<span class="rc-x">{I('plus')}</span><span class="rc-go">{I('arrow')}</span></div>
          <button type="button" class="rc-tap rc-prev" aria-label="{attr(R['prev'])}"></button><button type="button" class="rc-tap rc-next" aria-label="{attr(R['next'])}"></button>
        </div></figure>
        <button type="button" class="rc-pause" aria-pressed="false" data-pause="{attr(R['pause'])}" data-play="{attr(R['play'])}"><span class="rp-i">{I('pause')}</span><span class="rp-l">{esc(R['pause'])}</span></button>
      </div>'''

    def home(self):
        h, c, m = self.t['home'], self.t['common'], self.t['meta']
        I = self.icon

        def points(items, icons):
            return ''.join('<li class="reveal">%s<div><h3>%s</h3><p>%s</p></div></li>' % ('<span class="pi">%s</span>' % I(ic), p['title'], self.fill(p['text']))
                           for p, ic in zip(items, icons))

        intents = ''.join('<li class="intent intent-%s">%s<span>%s</span></li>' % (k, I(INTENT_ICON[k]), esc(h['intents'][k]))
                          for k in ('read', 'try', 'buy', 'idea', 'reference'))
        when = ''.join('<li><span class="intent intent-%s">%s<span>%s</span></span><span class="when-arrow">%s</span><b>%s</b></li>'
                       % (w['intent'], I(INTENT_ICON[w['intent']]), esc(w['what']), I('arrow'), esc(w['when'])) for w in h['sorted']['when'])

        deck_cards = []
        for i, d in enumerate(h['deck']['cards']):
            media = ('<div class="dc-media"><img src="%s" alt="" width="600" height="450" loading="lazy" decoding="async"></div>' % self.asset('img/deck/%s.webp' % d['img'])
                     if d.get('img') else '<div class="dc-media dc-idea"><p>%s</p></div>' % esc(d['title']))
            title = '' if not d.get('img') else '<h3>%s</h3>' % esc(d['title'])
            deck_cards.append(f'''<article class="dcard" data-i="{i}" data-keep="{attr(d['kept'])}" aria-label="{attr(d['title'])}">
            {media}
            <div class="dc-body"><span class="intent intent-{d['intent']}">{I(INTENT_ICON[d['intent']])}<span>{esc(h['intents'][d['intent']])}</span></span>{title}<p class="dc-sum">{esc(d['summary'])}</p>
            <p class="why">{I(d['why_icon'])}<mark>{esc(d['why'])}</mark></p></div>
          </article>''')
        dk = h['deck']
        deck = f'''<div class="deck" id="deck" data-snoozed="{attr(dk['toast_snooze'])}" data-letgo="{attr(dk['toast_letgo'])}" data-done="{attr(dk['toast_done'])}" data-left="{attr(dk['left'])}">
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

        def tile(t, ic, visual=''):
            return '<li class="tile reveal"><span class="pi">%s</span><h3>%s</h3><p>%s</p>%s</li>' % (I(ic), t['title'], self.fill(t['text']), visual)

        ev = h['everywhere']
        widget_visual = f'''<div class="widgets" aria-hidden="true">
            <div class="w w-small"><p class="w-k">{esc(ev['w_today'])}</p><p class="w-big">{esc(ev['w_count'])}</p><div class="w-img"></div><p class="w-t">{esc(h['deck']['cards'][0]['title'])}</p><img class="w-badge" src="{self.asset('img/icon.svg')}" alt="" width="20" height="20"></div>
            <div class="w w-save"><span class="w-plus">{I('plus')}</span><p>{esc(ev['w_save'])}</p></div>
          </div>'''
        tiles = (tile(ev['items'][0], 'widget', widget_visual)
                 + ''.join(tile(t, ic) for t, ic in zip(ev['items'][1:], ['lock', 'island', 'bell', 'switch', 'siri'])))

        tools = ''.join(f'''<li class="tool reveal">
            {self.phone(t['shot'], t['alt'])}
            <div class="tool-copy"><p class="tool-k"><span class="pill pill-{t['plan'].lower()}">{esc(t['plan_label'])}</span>{I(t['icon'])}</p><h3>{t['title']}</h3><p>{t['text']}</p></div>
          </li>''' for t in h['tools']['items'])

        devices = points(h['devices']['points'], ['device', 'menu_bar', 'keyboard', 'cloud'])
        privacy = points(h['privacy']['points'], ['people', 'device', 'cloud', 'trash'])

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
            return f'''<li class="plan plan-{key}{' featured' if featured else ''} reveal"><header><h3>{esc(p['name'])}</h3>{badge}</header>{price}{trial}{credits}<ul>{feats}</ul></li>'''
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
          <div class="est-out"><p class="est-total">{I('bolt')}<span>{esc(P['est_total'].replace('{n}', number(self.code, total)))}</span></p>
            <div class="meter" aria-hidden="true"><i style="--at:{round(math.log10(total + 1) / math.log10(3001), 4)}"></i>{ticks}</div>
            <p class="est-fit" aria-live="polite">{esc(P['est_' + fit])}</p></div>
        </div>'''

        faq = ''.join('<details class="qa"><summary><span>%s</span>%s</summary><div class="ans"><p>%s</p></div></details>' % (q['q'], I('chev'), self.fill(q['a'])) for q in h['faq']['items'])
        B = h['beta']

        body = f'''<body data-page="home" data-lang="{self.code}">
{self.bar()}
<main id="main">
  <span id="top"></span>
  {self.hero()}

  {self.story()}

  <section class="feature wrap" id="features" aria-labelledby="save-h">
    <div class="f-copy">
      <p class="kicker">{esc(h['save']['kicker'])}</p>
      <h2 id="save-h" class="reveal">{h['save']['title']}</h2>
      <p class="lede reveal">{h['save']['lede']}</p>
      <ul class="points">{points(h['save']['points'], ['share', 'plus', 'mic', 'photo', 'import'])}</ul>
    </div>
    <div class="f-visual">{self.phone('capture', h['alt']['capture'], 'tilt-r')}</div>
  </section>

  <section class="today-sec" id="today" aria-labelledby="today-h">
    <div class="wrap today-grid">
      <div class="f-copy">
        <p class="kicker">{esc(h['today']['kicker'])}</p>
        <h2 id="today-h" class="reveal">{h['today']['title']}</h2>
        <p class="lede reveal">{h['today']['lede']}</p>
        <ul class="points">{points(h['today']['points'], ['clock', 'bookmark', 'zz', 'check'])}</ul>
      </div>
      <div class="deck-wrap">{deck}</div>
    </div>
  </section>

  <section class="sorted wrap" id="sorted" aria-labelledby="sorted-h">
    <header class="sec-head">
      <p class="kicker">{esc(h['sorted']['kicker'])}</p>
      <h2 id="sorted-h" class="reveal">{h['sorted']['title']}</h2>
      <p class="lede reveal">{h['sorted']['lede']}</p>
    </header>
    <div class="sorted-grid">
      <div class="sorted-intents reveal">
        <ul class="intents">{intents}</ul>
        <h3>{esc(h['sorted']['when_title'])}</h3>
        <ul class="when">{when}</ul>
        <p class="fine">{h['sorted']['when_note']}</p>
      </div>
      <div class="duo">
        {self.phone('library', h['alt']['library'], 'back')}
        {self.phone('themes', h['alt']['themes'], 'front')}
      </div>
    </div>
    <ul class="points cols3">{points(h['sorted']['points'], ['spark', 'quote', 'loop'])}</ul>
  </section>

  <section class="feature flip wrap search-sec" id="search" aria-labelledby="search-h">
    <div class="f-copy">
      <p class="kicker">{esc(h['search']['kicker'])}</p>
      <h2 id="search-h" class="reveal">{h['search']['title']}</h2>
      <p class="lede reveal">{h['search']['lede']}</p>
      <ul class="points">{points(h['search']['points'], ['search', 'text', 'mic'])}</ul>
    </div>
    <div class="f-visual">{self.search_demo()}</div>
  </section>

  <section class="feature wrap" id="detail" aria-labelledby="detail-h">
    <div class="f-copy">
      <p class="kicker">{esc(h['detail']['kicker'])}</p>
      <h2 id="detail-h" class="reveal">{h['detail']['title']}</h2>
      <p class="lede reveal">{h['detail']['lede']}</p>
      <ul class="points">{points(h['detail']['points'], ['spark', 'copy', 'map', 'bell'])}</ul>
    </div>
    <div class="f-visual">{self.phone('item', h['alt']['item'], 'tilt-r')}</div>
  </section>

  <section class="everywhere" id="everywhere" aria-labelledby="ev-h">
    <div class="wrap">
      <header class="sec-head center">
        <p class="kicker">{esc(ev['kicker'])}</p>
        <h2 id="ev-h" class="reveal">{ev['title']}</h2>
        <p class="lede reveal">{ev['lede']}</p>
      </header>
      <div class="ev-grid">
        {self.lock_demo()}
        <ul class="tiles">{tiles}</ul>
      </div>
    </div>
  </section>

  <section class="night" id="recap" aria-labelledby="recap-h">
    <div class="wrap night-grid">
      <div class="f-visual">{self.recap_demo()}</div>
      <div class="f-copy">
        <p class="kicker">{esc(h['recap']['kicker'])}</p>
        <h2 id="recap-h" class="reveal">{h['recap']['title']}</h2>
        <p class="lede reveal">{h['recap']['lede']}</p>
      </div>
    </div>
    <div class="wrap tools-wrap" id="tools">
      <header class="sec-head center">
        <p class="kicker">{esc(h['tools']['kicker'])}</p>
        <h2 class="reveal">{h['tools']['title']}</h2>
        <p class="lede reveal">{h['tools']['lede']}</p>
      </header>
      <ul class="tools" tabindex="0" aria-label="{attr(h['tools']['title'])}">{tools}</ul>
    </div>
  </section>

  <section class="devices wrap" id="devices" aria-labelledby="dev-h">
    <header class="sec-head center">
      <p class="kicker">{esc(h['devices']['kicker'])}</p>
      <h2 id="dev-h" class="reveal">{h['devices']['title']}</h2>
      <p class="lede reveal">{h['devices']['lede']}</p>
    </header>
    {self.lineup()}
    <ul class="points cols4">{devices}</ul>
  </section>

  <section class="privacy wrap" id="privacy" aria-labelledby="priv-h">
    <div class="priv-card">
      <div class="priv-head">
        <span class="priv-icon">{I('shield')}</span>
        <p class="kicker">{esc(h['privacy']['kicker'])}</p>
        <h2 id="priv-h" class="reveal">{h['privacy']['title']}</h2>
        <p class="lede reveal">{self.fill(h['privacy']['lede'])}</p>
        <a class="btn btn-quiet" href="privacy.html">{esc(h['privacy']['link'])}{I('arrow')}</a>
      </div>
      <ul class="points">{privacy}</ul>
    </div>
  </section>

  <section class="pricing wrap" id="pricing" aria-labelledby="price-h">
    <header class="sec-head center">
      <p class="kicker">{esc(P['kicker'])}</p>
      <h2 id="price-h" class="reveal">{P['title']}</h2>
      <p class="lede reveal">{P['lede']}</p>
      <div class="billing" role="group" aria-label="{attr(P['billing'])}">
        <button type="button" aria-pressed="true" data-bill="y">{esc(P['yearly'])} <span class="save">{esc(P['save'])}</span></button>
        <button type="button" aria-pressed="false" data-bill="m">{esc(P['monthly'])}</button>
      </div>
    </header>
    <ul class="plans">{plans}</ul>
    <div class="credit-box reveal">
      <div class="cb-copy"><h3>{esc(P['credits_title'])}</h3><p>{P['credits_text']}</p><p class="packs">{packs}</p></div>
      {est}
    </div>
    <p class="fine center">{self.fill(P['fine'])}</p>
  </section>

  <section class="faq wrap" id="faq" aria-labelledby="faq-h">
    <header class="sec-head center">
      <h2 id="faq-h" class="reveal">{h['faq']['title']}</h2>
      <p class="lede reveal">{self.fill(h['faq']['lede'])}</p>
    </header>
    <div class="faq-list">{faq}</div>
  </section>

  <section class="beta wrap" id="beta" aria-labelledby="beta-h">
    <div class="beta-card">
      <div class="beta-copy">
        <img src="{self.asset('img/icon.svg')}" alt="" width="64" height="64">
        <h2 id="beta-h">{B['title']}</h2>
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
    </div>
  </section>
</main>
{self.foot(['core.js', 'home.js'])}'''
        return self.head(m['home_title'], m['home_description']) + '\n' + body

    # ---------- documents ----------
    def doc_hero(self, kind, title, lede, dated):
        c = self.t['common']
        note = ''
        if dated and self.code != 'en':
            note = '<p class="legal-note">%s</p>' % self.fill(c['legal_note'])
        up = '<p class="up">%s</p>' % esc(c['updated']) if dated else ''
        return f'''<main id="main" class="doc doc-{kind}">
  <header class="doc-hero read">
    <a class="back" href="index.html">{self.icon('back')}<span>{esc(c['back'])}</span></a>
    <h1>{title}</h1>
    <p class="lede">{lede}</p>
    {up}{note}
  </header>'''

    def legal(self, kind):
        d, c, m = self.t[kind], self.t['common'], self.t['meta']
        toc = ''.join('<li><a href="#s%d">%s</a></li>' % (i + 1, s['h']) for i, s in enumerate(d['sections']))
        secs = []
        for i, s in enumerate(d['sections']):
            parts = ['<h2>%s</h2>' % s['h']]
            parts += ['<p>%s</p>' % self.fill(p) for p in s.get('p', [])]
            if s.get('ul'):
                parts.append('<ul>%s</ul>' % ''.join('<li>%s</li>' % self.fill(li) for li in s['ul']))
            parts += ['<p>%s</p>' % self.fill(p) for p in s.get('p2', [])]
            secs.append('<section id="s%d">%s</section>' % (i + 1, ''.join(parts)))
        summary = ''
        if d.get('summary'):
            summary = '<ul class="tldr">%s</ul>' % ''.join('<li>%s<span>%s</span></li>' % (self.icon('check'), self.fill(x)) for x in d['summary'])
        body = f'''<body data-page="{kind}" data-lang="{self.code}">
{self.bar()}

{self.doc_hero(kind, d['title'], d['lede'], True)}
  <div class="doc-body read">
    {summary}
    <nav class="toc" aria-label="{attr(c['on_this_page'])}"><p>{esc(c['on_this_page'])}</p><ol>{toc}</ol></nav>
    <article class="prose">{''.join(secs)}</article>
  </div>
</main>

{self.foot(['core.js', 'doc.js'])}'''
        return self.head(m[kind + '_title'], m[kind + '_description']) + '\n' + body

    def support(self):
        d, m = self.t['support'], self.t['meta']
        jump = ''.join('<li><a href="#f%d">%s</a></li>' % (i + 1, f['q']) for i, f in enumerate(d['fixes']))
        fixes = ''.join('<section class="fix" id="f%d"><h2>%s</h2><ol>%s</ol></section>'
                        % (i + 1, f['q'], ''.join('<li>%s</li>' % self.fill(s) for s in f['steps'])) for i, f in enumerate(d['fixes']))
        F = d['form']
        body = f'''<body data-page="support" data-lang="{self.code}">
{self.bar()}

{self.doc_hero('support', d['title'], d['lede'], False)}
  <div class="doc-body read">
    <nav class="jump" aria-label="{attr(d['topics'])}"><ul>{jump}</ul></nav>
    <div class="fixes">{fixes}</div>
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
    <div class="more"><a class="btn btn-quiet" href="index.html#faq">{esc(d['more_faq'])}</a><a class="btn btn-quiet" href="privacy.html">{esc(d['more_privacy'])}</a><a class="btn btn-quiet" href="terms.html">{esc(d['more_terms'])}</a></div>
  </div>
</main>

{self.foot(['core.js', 'doc.js'])}'''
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
<meta name="theme-color" content="#F2F2EF">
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
