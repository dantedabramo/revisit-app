# Revisit website

The marketing site for Revisit, the read-it-later and idea app for iPhone, iPad and Mac. It has a home page, support with a contact form, a privacy policy, terms of use and a 404 page, in the same 20 languages as the app.

The home page is built like a product page: one idea per screen, large real screenshots in device frames, and motion that follows the scroll.

- **Bar.** A thin translucent strip that stays at the top. On a phone the links move into a full-screen menu.
- **Hero.** The headline, then the Today screen in an iPhone with three short notes pinned to it ("Saved 3 weeks ago", and so on), and the things people save floating around it: demo photos, a place, an idea. As the hero scrolls away they leave their places one after another, curve in and slip behind the phone's glass, as if it had taken them in; scrolling back up lets them out again.
- **A row of saved things.** Two lines of saved items slide past each other and pick up speed with the scroll.
- **How it works.** A pinned scroll story. The phone stays put while one note is saved, sorted, waits (2 days, then a week, then 3 weeks, from the app's resurfacing ladder) and comes back on Today. The screens are real: capture, the saved item, Today. Where the page's language has a screen recording, the first and last steps play it over the screenshot (see [Clips](#clips)).
- **Today.** A deck you can swipe, with Keep, Snooze, Let go and Do it. Cards follow your finger, tilt up to 12° like the app's, fly off at the speed you throw them, or spring back.
- **Features.** Two wide cards, each saying one thing: sorting (the Library screen) and a search box that works (type, or tap a sample query), with the app's Search screen beside it from 1000 px. Under them, four smaller cards: the summary on a saved item, places, voice notes, photos. On a phone the four swipe sideways.
- **Everywhere.** A Lock Screen you can use: the Live Activity's Keep, Snooze and Let go work, the Dynamic Island opens when you tap it, and the clock shows your time. Around it, four tiles: widgets, nudges, Control Center and Siri. The widgets tile shows a real Home Screen capture where the language has one (`widgets`, English today) and the drawn widgets otherwise.
- **The Sunday recap and the Plus and Pro tools.** One dark panel. The recap plays like stories with the week's numbers counting up, between two real recap screens; in a language that has the recording, the app's own recap plays there instead. Below it, Ask Revisit, Morning brief, Idea garden and Trip mode in dark mode, with recordings of the brief, the garden and the trip where the language has them.
- **Devices.** The iPad and iPhone screenshots beside a Mac; the iPad plays its recording where the language has one. The Mac is drawn in HTML and shows the menu bar's Today panel, because there is no Mac screenshot yet.
- **Privacy.** One dark card. The statement sharpens word by word as you scroll through it.
- **Pricing.** A yearly/monthly switch, and an estimator: move the sliders for questions, briefs, deep summaries and trip plans, and it adds up the credits and names the plan that covers them.
- **FAQ and early access.**

What is a screenshot and what is drawn:

- **Screenshots.** Today, capture, the saved item, the place, Library, search, two recap screens, the four tools, two onboarding screens, the iPad, and the Home Screen with its widgets (English). See [Screenshots](#screenshots).
- **Drawn in HTML.** The parts you can use (the Today deck, the search box, the Lock Screen and Dynamic Island, the recap player), the Mac, and the small pictures of widgets (in languages without the Home Screen capture), Control Center and Siri. There is no Lock Screen capture: the Simulator showed no Live Activity, so the Lock Screen stays drawn. They are in every language.

The design comes from the app's design handoff: paper `#F2F2EF`, ink `#111`, and the lime marker `#E2F24A`, used like a highlighter. The icon is the Marker app icon.

## Privacy, terms and support

The three pages share one layout, built by `doc_hero`, `glance`, `flow`, `toc`, `table`, `legal` and `support` in `tools/build.py` and styled in the "Documents" part of `assets/css/site.css`.

- **Top.** Tabs to move between the three pages, a large title, one sentence, the date, and a Print button. The button only appears when `assets/js/doc.js` has run, because it needs it.
- **At a glance.** Large cards in plain words, before the legal text: four on the privacy policy, five on the terms. The text is in `privacy.glance` and `terms.glance`.
- **Where your data goes.** A picture in HTML and SVG (`privacy.flow`): your devices, your private iCloud, Revisit's relay and Google Gemini, and the App Store. It is a tree on a phone, a wiring diagram from 900 px, and mirrored in Arabic. The dots move along the wires only while the picture is on screen and motion is allowed.
- **The full text.** 17 px with numbered sections. A section can carry a `table` (`cols` and `rows`), used for the cloud AI features, what the relay holds, and the permissions. A table becomes a stack of cards under 700 px.
- **Contents.** A sticky list beside the text from 1024 px, with the current section marked as you scroll. On a phone it folds into a strip under the bar that names the section you are in and opens the list. Without JavaScript it is a plain list above the text.
- **Links.** Each section has an address (`privacy.html#s7`); the link button beside a heading copies it. Nothing is hidden or collapsed, so find-in-page and deep links work.
- **Print.** The pages print as a clean document: no bar, no contents, no shadows, the diagram as an indented list, and the address after each outside link.
- **Changing the text.** The text has to match what the app does. Change `i18n/en.json`, make the same change in the other 19 files, and set `UPDATED` in `tools/build.py` to the date of the change. Translations carry a note that the English version applies.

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

## Images

Screenshots and demo photos are converted once, by `tools/images.py`, into AVIF and WebP at a few widths. The pages load the size that fits the screen (`srcset`), the hero screenshot is preloaded, and everything below it loads lazily.

To swap in a new set of screenshots:

```sh
python3 -m venv .context/venv && .context/venv/bin/pip install Pillow    # once
.context/venv/bin/python tools/images.py --shots /path/to/shots --photos ~/Desktop/Revisit/Demo
python3 tools/build.py
```

- **`--shots`** is a folder of `<language>/<name>.png` straight from the simulator, such as `en/today.png`. Each file becomes `assets/img/shots/<language>/<name>-<width>.avif` and `.webp`.
- **`--photos`** is the folder of demo photos. Each becomes `assets/img/photos/<name>-<width>.avif` and `.webp`.
- **The manifest decides.** When the shots folder has a `manifest.json`, a shot is used only if the manifest marks it `clean`. A shot it doesn't list, or lists as "not inspected", waits; the script prints what it left out. `--unchecked` takes those too, and `--skip de/ask` leaves one out by hand.
- **Only what the site shows is converted.** The names are in `SITE_SHOTS` at the top of the script. Add a name there when the builder starts using a new screen.
- **Nothing is converted twice.** The script remembers each source file's hash in `assets/img/index.json` and skips files that haven't changed.
- **Falling back to English.** `tools/build.py` reads `assets/img/index.json`. A language without its own shot of a screen uses the English one. The build stops if a screen has no English shot.
- **Removing shots.** `--prune` deletes the converted shots that the `--shots` folder no longer has or no longer marks clean, for the languages in that folder.

Pillow 11.3 or later is needed, because it writes AVIF. It is only needed to convert images; building the pages still needs nothing but Python 3.

## Clips

Short screen recordings from the Simulator play inside the device frames, over a still of their own first frame. `tools/video.py` converts them:

```sh
cd .context && npm install ffmpeg-static && cd ..          # once; this Mac has no ffmpeg
python3 tools/video.py --clips /path/to/video
python3 tools/build.py
```

- **`--clips`** is a folder of `<language>/<name>.mp4` masters with a `manifest.json`. A clip is used only when the manifest marks it clean. `--unchecked` takes clips the manifest doesn't list (watch them first), and `--skip en/search` leaves one out.
- **What it writes.** `assets/video/<language>/<name>.mp4` (H.264, 660 px wide, 30 frames a second, no sound; 880 px for the landscape iPad, see `WIDE`), `<name>.av1.mp4` when AV1 comes out at least 10% smaller, `<name>-480.mp4` for screens up to 600 px wide, and the clip's first frame as `<name>-poster-<width>.avif` and `.webp`, plus `assets/video/index.json`, which the builder reads. The settings are at the top of the script.
- **The still is the clip's own first frame.** A device frame that plays a clip shows that poster, not the separate screenshot, so the date and the cards don't jump when the clip starts. Both are cropped the same way (`object-fit: cover` from the top), and the clip has the shape of the frame's screen, so it covers it exactly.
- **Only what the site shows is converted.** The names are in `SITE_CLIPS`: `capture` and `today-sort` (steps 1 and 4 of the scroll story), `search` (the search card, from 1000 px, beside the search box you can use), `recap`, `brief`, `garden-dark` and `trip-dark` (the dark panel), and `ipad-today` (the device lineup). A tool plays the recording of the screen it shows, so a language that shows the light Idea garden doesn't get the dark recording over it.
- **Cuts.** `CUTS` holds the only edits: `search` starts at 4.4 s, when the Search tab is open and at rest (the master opens on Today), and `capture`, which loops, begins its loop at 8.9 s so that its first frame shows the typed note. Check them again when a master is re-recorded.
- **`--prune`** removes converted clips whose master is gone or no longer marked clean. `KEPT` lists the exception: the `capture` file was made from a take the manifest marked clean; the master was later replaced by a take with a longer hitch, so the converted file stays and is not made again.
- **Languages.** A recording shows the app's own text, so a page gets a clip only when its language has one. Other languages keep their translated screenshot. To add a language, record the same clips into `<language>/` and run the script again.
- **How a clip plays** (`assets/js/clips.js`). Nothing is fetched until a clip is about to play. It plays muted and inline while its frame is on screen and its step is showing, and it pauses when it scrolls away or the tab is hidden. A round button beside the phone pauses and plays. A clip whose last frame doesn't match its first (`"loops": false` in the manifest) plays through, holds its last frame, fades back to the screenshot and starts again. If the browser refuses to play by itself (Low Power Mode), the screenshot stays and the button offers Play. With reduced motion or Save-Data nothing plays by itself: the screenshot stays and the button offers Play, which plays the clip once. Without JavaScript the frames show their screenshots.
- **No scrubbing.** The clips are not tied to the scroll position. Scrubbing needs a keyframe on every frame, which makes a clip about five times heavier.

## Dark appearance

The site follows the system setting. There is no switch.

- **Colours.** The dark colours are the app's own (`Revisit/Resources/Assets.xcassets/Colors` in the app): paper `#0B0B0B`, card `#1C1C1E`, ink `#F2F2EF`, the same lime. They are set in one block near the end of `assets/css/site.css` ("Dark appearance"), which changes the colour tokens and then the few places that need more than a token: the bar, the glows (turned down, so they don't read as neon), the cards with a tint, the featured plan (a lime hairline instead of a black card), form fields.
- **Tokens that exist for this.** `--on-inv` is the text on an ink-coloured button (white in light, ink-dark in dark, because the button turns light). `--on-mark` is the text on the lime marker and stays dark in both. `--panel` and `--on-panel` are the panels that are dark in both appearances (the voice note, the estimator's result, "Your devices" in the diagram). `--well` is a recess inside a card: paper in light, a step lighter than the card in dark. `--ring` is the hairline around floating things.
- **Screens.** A screenshot or clip inside a device frame stays as it was captured; a light screen in a frame on a dark page is normal. The colour tokens are restated on `.phone-screen` and `.tablet-screen`, so the parts drawn in HTML inside a frame (the Lock Screen, the timeline in the story) keep their look too. Where the dark capture exists in all 20 languages, the page asks for it with `<source media="screen and (prefers-color-scheme:dark)">`: Today in the hero and in the device lineup (`today-dark`, `ipad-today-dark`) and the Home Screen in the widgets tile (`widgets-dark`); the names are in `SITE_SHOTS` in `tools/images.py`. Clips are light recordings and stay light; the dark `today-sort-dark` recording exists but is not used. In the lineup the drawn Mac goes dark with them. If the iPad plays a clip (recorded in light), the lineup stays light in both appearances so the three devices match.
- **Browser chrome.** `<meta name="color-scheme" content="light dark">`, and two `theme-color` tags, one per appearance. The favicon gets a light rim on a dark tab bar.
- **Print stays light.** The dark block is `@media screen and (prefers-color-scheme:dark)`, so a page printed from a dark system is the same document as from a light one.
- **Checking contrast.** `.context/contrast.mjs` (not committed) walked every text node on the five page types in both appearances and compared it with what is behind it. Dark has no text under WCAG AA on privacy, terms, support and the 404 page; on the home page what is under AA is the same in both appearances and deliberate (the story's steps that aren't current, and the cards waiting under the top card of the deck).

## Motion

- **What moves.** Only `transform`, `opacity`, and in a few places `filter` or `clip-path`.
- **Scrolling is the browser's own.** Nothing takes over the scroll or smooths it. The pinned story uses `position: sticky` and `svh` units, and it doesn't pin on a screen shorter than 560 px.
- **Nothing depends on an animation to be visible.** An element gets its starting state only at the moment it is about to animate. Without JavaScript, before it loads, when printing, and with reduced motion, every section shows as it is: the story is a plain list beside the Today screen, the recap waits for a tap, and the search shows its results straight away.
- **Each script stands on its own.** If one of them doesn't arrive (a dropped request on a poor connection), the others still run and nothing is left hidden or pinned. The story pins only once `home.js`, the script that drives it, is running; without GSAP or `bits.js` the page works without the effects.
- **Between pages.** Going from one page to another cross-fades, and the bar (and the tabs on support, privacy and terms) holds still. This is the browser's cross-document view transition (`@view-transition` in the stylesheet): it is off under reduced motion, and a browser that doesn't know it just loads the page. A `speculationrules` block in each page's head prefetches a page of the site when its link is hovered or touched.
- **Wide screens.** From 1600 px the page uses a 1360 px column with larger headings, text and devices (the "Wide screens" block in the stylesheet).
- **Libraries.** GSAP 3.15.1 with ScrollTrigger and SplitText, in `assets/js/vendor/`. They are served from the site. Nothing loads from a CDN. GSAP is under its standard licence, which is free for sites like this one (https://gsap.com/standard-license).

### React Bits

Seven effects are ported from [React Bits](https://reactbits.dev) ([github.com/DavidHDev/react-bits](https://github.com/DavidHDev/react-bits)) by David Haz. The site has no React, so each one was rewritten as plain JavaScript or CSS from the component's source, keeping its behaviour and numbers.

| Component | Where it is used | Where the port lives |
| --- | --- | --- |
| Blur Text | The hero headline: words arrive one after another out of a blur | `assets/css/site.css` (`.hero-title .bw`), words wrapped by `words()` in `tools/build.py` |
| Split Text | Section headings rise line by line | `Bits.splitText` in `assets/js/bits.js` |
| Scroll Reveal | The privacy statement sharpens word by word | `Bits.scrollReveal` in `assets/js/bits.js` |
| Scroll Velocity | The two rows of saved things | `Bits.scrollVelocity` in `assets/js/bits.js` |
| Spotlight Card | A soft light follows the pointer across the feature cards (mouse only) | `Bits.spotlight` in `assets/js/bits.js` |
| Count Up | The recap's numbers and the estimator's total | `Bits.countUp` in `assets/js/bits.js` |
| Staggered Menu | The phone menu: two colour layers sweep in, then the links rise one by one | `assets/js/core.js` |

React Bits is Copyright (c) 2026 David Haz, under the MIT + Commons Clause licence. It may be used in a website, including a commercial one. The components themselves, including ported versions, may not be sold or redistributed on their own.

## Before launch

All settings are at the top of `tools/build.py`. Rebuild after changing them.

| Setting | Now | What to do |
| --- | --- | --- |
| `SITE` | `https://dantedabramo.github.io/revisit-app/` | The public address. It's only used where a URL must be absolute (canonical, hreflang, og:image, sitemap, robots, and the 404 page's assets). Every other link is relative. With a custom domain, change this and add a `CNAME` file. |
| `APP_ID` | empty | When Revisit is on the App Store, put its ID here. Every "Coming soon" / "Get early access" button then becomes an App Store link, and the early-access section can be dropped. |
| `FEEDBACK_URL` | the relay's `/feedback` | Both forms post here (see below). |
| `PRICES` | from `Product.storekit` | Update if the StoreKit prices change. |
| `UPDATED` | 2026-12-21 | The date on the privacy policy and terms. Change it whenever their text changes. |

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
| `assets/js/core.js` | Every page: the bar, the phone menu, languages and forms |
| `assets/js/bits.js` | Home page: the effects ported from React Bits |
| `assets/js/home.js` | Home page: hero, scroll story, deck, search, Lock Screen, recap, price switch and credit estimator |
| `assets/js/vendor/` | GSAP, ScrollTrigger and SplitText |
| `assets/js/doc.js` | Support and legal pages: jumping to a section |
| `tools/images.py` | Converts screenshots and photos (see [Images](#images)) |
| `assets/img/shots/<lang>/` | App screenshots, as `<name>-<width>.avif` and `.webp`. A language without its own shot uses `en/` |
| `assets/img/photos/` | The demo photos, same naming |
| `assets/img/index.json` | Written by `tools/images.py`: every image, its size and widths. `tools/build.py` reads it |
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
- **The Sunday recap.** The site says "five quick screens". `RecapView.swift` builds up to five pages: the week, the top theme, one save from the vault, ideas to check in on, and a closing page. The three in the middle appear only when the week has them. The demo content has no ideas to check in on, so its recap has four pages.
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

The screenshots come from the iOS Simulator: iPhone 18 Pro and iPad Pro 13-inch (M5) on iOS 27.3, with the app's demo content and the status bar set to 9:41. They are used as they came out of the simulator. The site draws the device frame and the Dynamic Island around them. Morning brief and Ask Revisit show what the model wrote on that run.

| Shot | Screen | Where it is on the home page |
| --- | --- | --- |
| `today` | Today, with a card's reason and its buttons | Hero, how it works, devices |
| `capture` | Quick capture with a note being typed | How it works, features |
| `item` | A saved article | How it works, features |
| `item-place` | A saved place | Features |
| `library` | Library by intent | Features |
| `themes` | Library themes (Lisbon trip, Gifts for Sam) | Features |
| `search` | Search results | Features, behind the search box |
| `recap-2`, `recap-3` | Two screens of the Sunday recap | Beside the recap player |
| `ask-dark`, `brief`, `garden-dark`, `trip-dark` | Ask Revisit, Morning brief, Idea garden, Trip mode | Plus and Pro tools |
| `onboarding-4` | Onboarding: your library stays in iCloud | Privacy |
| `onboarding-1` | Onboarding: welcome | Early access |
| `ipad-today` | Today on iPad | Devices |

**Which language has which shot.** `assets/img/index.json` is the record. A page uses its own language's shot when there is one and the English shot otherwise. For the tools, a language with the light screen but not the dark one shows its own light screen.

The folder of new screenshots has a `manifest.json` that says, shot by shot, whether it is clean, and only clean shots are converted. With the final manifest (371 shots, every one looked at, 34 not clean):

- **English** has every shot in the table.
- **The other 19 languages** have their own Today, capture, saved item, Library, themes, one recap screen (`recap-3`), Idea garden and Trip mode. Most also have search, Morning brief and Ask Revisit.
- **English stands in** for these:
  - `recap-2` in every other language: the theme's name, "Home", comes out in English.
  - `search` in Japanese, Swedish and both Spanish versions: a result has an English title.
  - Ask Revisit in Hindi, Russian, Arabic, Polish, Indonesian, Italian, Traditional Chinese and both Spanish versions: the answer came back as the fallback line or in English.
  - Morning brief in French (Canada): the heading and the paragraph are about different saves.
  - The saved place, the two onboarding screens and the iPad, which were only taken in English.
- **Light screens in the dark panel.** Ask Revisit, Idea garden and Trip mode were taken in dark mode only in English. Other languages show their own light screens there.

There is no screenshot of the Mac app, so the Mac in the devices section is drawn in HTML. The iPad screenshot is only ever shown in the iPad.

The demo photos (pour-over, ramen, the winter road and the others) are public-domain (CC0) photos from the app's demo content.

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
