# Techzei TRMNL Dashboard

A TRMNL private plugin showing the newest Techzei story and four recent headlines. The full view includes two readable article paragraphs and a QR code linking to the full story. Full, half-horizontal, half-vertical and quadrant layouts are included; refresh remains **every 60 minutes**.

![Dashboard design preview](preview.png)

## Compact QR readability update

Following trmy’s December 30 review, compact QR codes are visible on X only. OG retains the full-view QR and uses the recovered space for headlines. Vertical spacing and headline clamps are adjusted for X. Full and half-horizontal layouts are unchanged.

## Responsive layout update

Addresses trmy's December 30 review. The layouts use TRMNL framework 3.4 typography and responsive classes with line clamps. Horizontal stories stack on X portrait, the full view stacks its sidebar on X portrait, and compact views use more of the available space for headlines and dates. The vertical view shows four stories on OG and five on X. The quadrant shows two stories. Redundant labels were removed.

The Serverless feed, article URLs, lead excerpts, QR and hourly refresh settings remain unchanged. Update the existing plugin by copying the four files in `plugin/` into their corresponding Edit Markup tabs, then save and refresh. Request another trmy review from Publish plugin before submitting. A fresh import can use the rebuilt ZIP.

## v0.2.1: complete headline lines

The first Serverless build could squeeze headline boxes shorter than their text line height. This patch prevents those boxes and publication dates from shrinking, gives sidebar rows enough space for three complete headline lines, and uses complete-line ellipses for long article excerpts. It retains both excerpt fields, the 96-pixel QR, original links, four layouts and hourly Serverless refresh. The lead title is 23px and sidebar titles are 15px to fit the 800 × 480 screen reliably.

Each excerpt displays up to three complete lines with an ellipsis when needed. The JSON still contains the original 280/185-character excerpts; this is a presentation change, not a feed/content reduction.

## Fix for “Large payload received … should be less than 100kb”

The old ZIP polled the complete RSS feed. That response can exceed TRMNL's 100 KB polling limit **before Liquid runs**. Limiting a Liquid loop cannot solve that failure.

This build leaves the ordinary **Polling URL blank**. Instead, `transform.py` fetches `https://techzei.com/feed/` inside **TRMNL Serverless (Python)**, parses RSS with the standard XML parser, and returns only:

```json
{"items":[{"title":"Article title","link":"https://techzei.com/article/","pubDate":"RSS date","paragraphs":["First paragraph","Second paragraph"]}]}
```

There are at most five items. Only the lead item includes paragraphs; their visible limits remain 280 and 185 characters. The other four retain title, link and publication date. No images, styles, full article bodies, old merge variables or RSS metadata enter the Liquid payload. Article order and exact URLs are preserved. Missing article content falls back to the RSS description. The existing logo and TRMNL `qr_code` filter are unchanged.

The function identifies itself as `Techzei-TRMNL` and requests RSS explicitly (the default Python requests headers returned HTTP 406 in testing). It has bounded download/time budgets and rejects malformed or empty feeds rather than returning a misleading blank success. A conservative JSON size check rejects output at 90,000 bytes, below the reported 100 KB limit.

## Install / migrate

### Update the existing plugin (keeps its playlist entry)

1. Download [`techzei-trmnl-dashboard.zip`](techzei-trmnl-dashboard.zip), **not** GitHub's “Download ZIP” source archive.
2. Open **Techzei Latest Articles** in TRMNL. Use its import/archive replacement control if available to upload this ZIP.
3. Verify **Strategy: Polling**, **Polling URL: blank**, and **Refresh interval: 60 minutes**. Remove the old `https://techzei.com/feed/` polling URL if it remains.
4. In **Edit Markup → Serverless**, verify **Python** is selected and the code from [`plugin/transform.py`](plugin/transform.py) is present. The ZIP includes `transform.py` at its root, following the format used by TRMNL's official `trmnlp` uploader.
5. If your import UI does not restore the function, select Python, paste the entire `transform.py`, and save. Update all four layouts from `plugin/` as well: they now read `items` and the lead's `paragraphs`.
6. Save settings, choose **Force Refresh**, and wait for processing. Check that the preview contains current headlines, two lead paragraphs and a QR; the playlist should show a rendered image rather than “Not rendered yet.” Check current logs for a successful run and absence of a new size/runtime error. Historical size-error logs may remain.

### Fresh import

Use **Plugins → Private Plugin → Import new** and upload the rebuilt ZIP. Perform checks 3–6 above, then add the new plugin to your playlist. Importing a second plugin does not repair the old playlist entry; replace that entry if you choose this route.

No API keys, external hosting, WordPress changes or scheduled GitHub jobs are required. See [TRMNL Serverless documentation](https://help.trmnl.com/en/articles/14130649-serverless) for its `run(input)` contract and runtime limits.

## Build and verification

```sh
python3 -m pip install -r requirements-dev.txt
npm ci --ignore-scripts
npm test
```

`npm test` builds a deterministic flat ZIP, tests oversized RSS reduction, content/URL preservation, HTML cleanup, Unicode size bounds, malformed/empty feeds, network failures and archive/source parity, then renders all four layouts through LiquidJS with normal and long-headline fixtures. Local HTML outputs go to ignored `test-output/`. The local QR renderer checks the exact URL passed to the filter; hosted TRMNL rendering remains a separate acceptance check.

Build only: `python3 scripts/build_zip.py` (Python standard library, no npm required).

### Verification status for this fix

- Live RSS sample: **317,930 bytes → 1,355 bytes** of JSON, five articles and two lead paragraphs retained.
- Live `run({})` with explicit RSS headers: **1.946 seconds** locally, within the documented five-second VM budget. Network/runtime conditions in TRMNL may differ.
- The user's v0.2.0 screenshot confirms that the Serverless build imports, refreshes and renders on TRMNL; it exposed the headline clipping addressed in v0.2.1.
- v0.2.1 was visually checked locally at **800 × 480**, using the same current headlines and a stress fixture with a three-line lead and four three-line sidebar titles. Browser geometry checks found no partial headline lines, headline/date overlap, or excerpt/footer overlap. QR remained **96 × 96**.
- Hosted v0.2.1 rendering and degradation logs still need confirmation after importing the new ZIP. The static preview above is not a hosted acceptance-test screenshot.

## Files

- `plugin/`: settings, Serverless function and four Liquid layouts.
- `scripts/build_zip.py`: reproducible import ZIP builder.
- `tests/`: payload regression tests and local Liquid rendering checks.
- `techzei-trmnl-dashboard.zip`: flat TRMNL import package.
- `preview.png`: original static design preview (29 September 2026), not a hosted acceptance-test screenshot.
- `assets/techzei-logo.png`: original logo preview asset.

GitHub prereleases are available for private-plugin testing. This is not a published TRMNL Recipe.
