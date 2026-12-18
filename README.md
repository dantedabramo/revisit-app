# Revisit website

The marketing site for Revisit, the read-it-later and idea app for iPhone, iPad and Mac. It has a home page, support with a contact form, a privacy policy, terms of use and a 404 page, in the same 20 languages as the app.

The home page runs like a morning in the app:

- **Hero.** A big headline over a lit-up Today screen, with things people save (a photo, a place, a voice note, an idea) floating around it. As you scroll they're pulled into the phone; with a mouse, the phone turns toward the pointer.
- **How it works.** A pinned scroll story: the phone stays put while one article is saved from the share sheet, gets sorted, waits (2 days, then a week, then 3 weeks, from the app's resurfacing ladder) and comes back on Today.
- **Save.** Capture from any app.
- **Today.** A deck you can actually swipe, with Keep, Snooze, Let go and Do it. Cards follow your finger, tilt up to 12° like the app's, fly off at the speed you throw them, or spring back.
- **Sorted for you.** Intents and when things come back.
- **Search.** A search box that works: type, or tap a sample query, and it shows best matches and saves that are close in meaning.
- **Every save.** What a saved item looks like.
- **Everywhere.** A Lock Screen you can use: the Live Activity's Keep, Snooze and Let go work, the Dynamic Island opens when you tap it, and the clock shows your time. Then widgets, Control Center and Siri.
- **The Sunday recap.** The five recap screens play like stories, with your week's numbers counting up. Tap to go forward or back; Pause stops it.
- **Plus and Pro tools.** Ask Revisit, Morning brief, Idea garden and Trip mode.
- **Devices.** A Mac, iPad and iPhone lineup. The Mac shows the menu bar's Today panel.
- **Privacy.**
- **Pricing.** A yearly/monthly switch, and an estimator: move the sliders for questions, briefs, deep summaries and trip plans, and it adds up the credits and names the plan that covers them.
- **FAQ and early access.** Followed by the early-access sign-up.

The demo screens in the story, search, Lock Screen, recap and Mac are drawn in HTML, not screenshots, so they're in every language and never show an empty frame. With reduced motion turned on, nothing moves: the story still changes step as you scroll, the recap waits for a tap, and the search shows its results straight away.

The design comes from the app's design handoff: paper `#F2F2EF`, ink `#111`, and the lime marker `#E2F24A`, used like a highlighter. The icon is the Marker app icon.

## Build

Every page is generated. Don't edit the `.html` files by hand. Change the text or the builder, then rebuild:

```sh
python3 tools/build.py
```

It needs nothing but Python 3. It writes 4 pages × 20 languages, `404.html`, `sitemap.xml` and `robots.txt`, and it stops with an error if a translation is missing a key, a `{placeholder}` or an HTML tag. `python3 tools/build.py --force` builds anyway, with English standing in for missing strings, which helps while a new string waits for its translations.

To preview, serve the folder and open http://localhost:8000:

```sh
python3 -m http.server 8000
```

The forms show "This form works once the site is online" when a page is opened from disk (`file://`).

## Before launch

All settings are at the top of `tools/build.py`. Rebuild after changing them.

| Setting | Now | What to do |
| --- | --- | --- |
| `SITE` | `https://dantedabramo.github.io/revisit-app/` | The public address. It's only used where a URL must be absolute (canonical, hreflang, og:image, sitemap, robots, and the 404 page's assets). Every other link is relative. With a custom domain, change this and add a `CNAME` file. |
| `APP_ID` | empty | When Revisit is on the App Store, put its ID here. Every "Coming soon" / "Get early access" button then becomes an App Store link, and the early-access section can be dropped. |
| `FEEDBACK_URL` | the relay's `/feedback` | Both forms post here (see below). |
| `PRICES` | from `Product.storekit` | Update if the StoreKit prices change. |
| `UPDATED` | 2026-12-18 | The date on the privacy policy and terms. |

- **Hosting.** GitHub Pages serves the site as is (from the root of the branch). `.nojekyll` is there so the folders are served untouched.
- **The app's links.** In-app links to `https://revisit-relay.dantedabramo.workers.dev/privacy` (and terms or support) could point to this site's `privacy.html`, `terms.html` and `support.html` once it's live. The app wasn't changed.

## Forms

The early-access sign-up and the support form post to the app's relay, `POST /feedback` (`Relay/worker.js`). Each post is form-encoded with `message`, `reply` (the email) and `app` (`website · beta · <lang>` or `website · support · <lang>`), and the relay keeps it in KV for a year.

The forms first post with CORS and read the relay's answer, so a refusal (no message, too many notes) shows an error. This works once the relay sends `Access-Control-Allow-Origin` for `https://dantedabramo.github.io` on `/feedback`; for posts from the site's script it answers with JSON (`{"ok":true}`) instead of its thank-you page.

When the relay doesn't allow the site yet, the browser still delivers the post but hides the answer. The form doesn't post again, since that would make a duplicate. It loads the relay's front page in `no-cors` mode instead: if the relay can be reached, the note got there too and the form shows "sent", as it always did. If the device is offline, the form shows the error.

## Languages

| Language | Folder | Text |
| --- | --- | --- |
| English | `/` (site root) | `i18n/en.json` (the master) |
| French (Canada) | `fr-ca/` | `i18n/fr-CA.json` |
| French (France) | `fr/` | `i18n/fr.json` |
| Spanish (Spain) | `es/` | `i18n/es.json` |
| Spanish (Latin America) | `es-419/` | `i18n/es-419.json` |
| Portuguese (Brazil) | `pt-br/` | `i18n/pt-BR.json` |
| German | `de/` | `i18n/de.json` |
| Italian | `it/` | `i18n/it.json` |
| Dutch | `nl/` | `i18n/nl.json` |
| Swedish | `sv/` | `i18n/sv.json` |
| Polish | `pl/` | `i18n/pl.json` |
| Turkish | `tr/` | `i18n/tr.json` |
| Russian | `ru/` | `i18n/ru.json` |
| Indonesian | `id/` | `i18n/id.json` |
| Hindi | `hi/` | `i18n/hi.json` |
| Arabic (right to left) | `ar/` | `i18n/ar.json` |
| Japanese | `ja/` | `i18n/ja.json` |
| Korean | `ko/` | `i18n/ko.json` |
| Chinese (Simplified) | `zh-hans/` | `i18n/zh-Hans.json` |
| Chinese (Traditional) | `zh-hant/` | `i18n/zh-Hant.json` |

- **Changing text.** Change `i18n/en.json`, then make the same change in the other files. Every file has the same keys in the same order. Keep HTML tags and the `{support}`, `{privacy}`, `{terms}`, `{beta}`, `{en_page}` and `{n}` placeholders as they are.
- **Terms.** The translations use the app's own words from `Localizable.xcstrings`, such as Keep, Snooze, Let go, Ask Revisit, Morning brief, Idea garden and Trip mode, and the Settings labels. That way the support steps match what people see. Plan names (Free, Plus, Pro, Lifetime) stay in English, as in the app.
- **Prices.** Prices are shown in US dollars, formatted for each language (`$7.99`, `7,99 $`, `7,99 US$` and so on).
- **Choosing a language.**
  - Visitors pick a language from the globe menu in the bar or the footer, and the choice is remembered in `localStorage`.
  - The first time someone opens an English page and their browser prefers another of the 20 languages, they're sent to that version once.
  - Every page lists the others with `hreflang`, and so does `sitemap.xml`.
- **Legal pages.** The translated privacy policy and terms say that the English version applies if they differ.
- **Arabic** is laid out right to left, including the deck's swipe direction. Japanese and Chinese headings break only between phrases.

## Files

| Path | What it is |
| --- | --- |
| `tools/build.py` | Builds every page from the templates in this file and the text in `i18n/` |
| `i18n/*.json` | All text, one file per language |
| `index.html`, `support.html`, `privacy.html`, `terms.html` (and the same in each language folder) | Generated pages |
| `404.html` | One page for every language; it picks the language from the address or the browser |
| `sitemap.xml`, `robots.txt` | Generated |
| `assets/css/site.css` | All styles |
| `assets/js/core.js` | Every page: the bar, the phone menu, languages, forms and reveals |
| `assets/js/home.js` | The home page's motion and demos: hero, scroll story, deck, search, Lock Screen, recap, price switch and credit estimator |
| `assets/js/doc.js` | Support and legal pages: jumping to a section |
| `assets/img/shots/<lang>/` | Real app screenshots (WebP). A language without its own file uses `en/` |
| `assets/img/deck/` | Photos on the demo deck cards |
| `assets/img/og/og-<lang>.png` | Link preview image for each language (1200 × 630) |
| `assets/img/icon.svg`, `favicon.svg`, `favicon-64.png`, `touch-icon.png` | The Marker app icon |

## What the site claims

Everything on the site was checked against the app's code (`~/Desktop/Revisit`):

- **Features.** Only features that are built in the app are listed. Shared spaces are built (`SharedSpaces.swift`, `SharedSpacesView.swift`) and are part of the Pro plan in the app's own paywall. The site mentions them only in the Pro plan and in the terms.
- **Plans, credits and costs.** These come from `Credits.swift`, and the prices come from `Product.storekit`:
  - Free: 10 credits a month plus 50 to start
  - Plus: 300 credits a month
  - Pro: 1,500 credits a month, rolling over up to 3,000, with a 7-day trial and 100 credits
  - Lifetime: 1,000 credits a month, rolling over up to 2,000
  - Credit costs: Ask 1, deep summary 2, Morning brief 3, trip plan 5
- **Privacy policy.** This was written from what the code does:
  - SwiftData with CloudKit sync
  - App Group sharing with the widgets and share extension
  - Apple's on-device models first, and Gemini through the relay
  - What the relay stores: the credit ledger under an anonymous key made from the receipt, cached replies for idempotency, and a short-lived IP rate limit
  - Link fetching
  - The permission prompts
  - Feedback kept for a year
  - No analytics or tracking

## Screenshots

The screenshots come from the iOS Simulator (iPhone 18 Pro and iPad Pro 13-inch (M5), iOS 27.2). They were taken from a scratch copy of the app with demo data, and the app repository wasn't changed. The status bar shows 9:41 with full signal. AI features ran on the simulator's on-device model.

The scratch copy added a launch argument that loads demo content and opens a given screen. It also fixed one display bug so the shots are clean: Idea garden and Trip mode showed raw `^[n place](inflect: true)` text. The app itself still has that bug. It's listed under "Found in the app" below.

| File | Screen | Languages |
| --- | --- | --- |
| `today.webp` | Today, with a card's reason and its buttons (hero) | all 20 |
| `library.webp` | Library by intent | all 20 |
| `themes.webp` | Library themes (Lisbon trip, Gifts for Sam) | all 20 |
| `item.webp` | A saved article | all 20 |
| `capture.webp` | Quick capture with a note being typed | all 20 |
| `brief.webp` | Morning brief | English, German, Spanish (both), Italian, Polish, Indonesian, Hindi, Arabic, Japanese |
| `ask.webp` | Ask Revisit | English |
| `garden.webp` | Idea garden | English |
| `trip.webp` | Trip mode | English |
| `ipad.webp` | Today on iPad | English |

Search and the Sunday recap aren't screenshots any more: the home page draws them in HTML, in every language. Pages in other languages fall back to the English file for the screens in the last rows. The reasons:

- **Idea garden and Trip mode.** These screens show strings that aren't translated in the app yet, such as "Came back 4 time", "You're in Lissabon" and "Near you".
- **Ask Revisit.** The on-device answer included raw item IDs.
- **iPad.** The sidebar and "Coming up" row show more demo items and tags than were translated.
- **Morning brief.** In French, Portuguese, Dutch, Swedish, Turkish, Russian, Korean and Chinese, the on-device model wrote the brief's opening line in English (and once printed `(itemIds)`). Those pages use the English shot.

The deck photos and demo images are public-domain (CC0) photos found through Openverse and Wikimedia Commons.

## Found in the app

These turned up while taking the screenshots. The app wasn't changed. Most are worth fixing before launch:

- **Raw inflection markup.** Idea garden and Trip mode showed `^[4 place](inflect: true)` instead of "4 places". The string is passed through as plain text, not through `AttributedString(localized:)`. The scratch copy patched this only for the screenshots.
- **Missing translations.** Some strings show in English in every other language, for example:
  - Search: "Has a thought" and "Close in meaning"
  - Idea garden: "Came back 4 time", which also loses its plural
  - Trip mode: "You're in Lissabon", "Trip mode shows the places you saved nearby", "Near you" and "You saved 4 place here"
- **Ask Revisit (on device).** In German, the answer included the raw item IDs it cited, such as `[FBC0C03D-…]`.
- **Morning brief (on device).** In several languages the opening line came out in English, and once (Portuguese) as `(itemIds):..`.
- **Themes with non-Latin tags.** This one is unconfirmed and may come from the demo data. A pinned theme whose tag was in Cyrillic, Devanagari, Arabic, Japanese, Korean or Chinese script didn't appear in Library → Themes, while the same theme with a Latin-script tag did.
