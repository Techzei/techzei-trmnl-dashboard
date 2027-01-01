# Techzei TRMNL Dashboard

A private TRMNL plugin showing the latest five Techzei stories. Full view includes a lead excerpt and QR link. Half-horizontal, half-vertical and quadrant layouts are also included.

## Screenshots

TRMNL X previews rendered from the current Liquid templates and the Techzei feed.

### Full

![Techzei Full layout on TRMNL X](screenshots/trmnl-x-full.png)

### Half Horizontal

![Techzei Half Horizontal layout on TRMNL X](screenshots/trmnl-x-half_horizontal.png)

### Half Vertical

![Techzei Half Vertical layout on TRMNL X](screenshots/trmnl-x-half_vertical.png)

### Quadrant

![Techzei Quadrant layout on TRMNL X](screenshots/trmnl-x-quadrant.png)

## Install or update

Download `techzei-trmnl-dashboard.zip` from the GitHub release. Import it as a private plugin, or update the existing **Techzei Latest Articles** plugin to preserve its playlist entry.

For a manual update, set **Strategy** to **Polling**, **Refresh interval** to **60 minutes**, and **Polling URL** to

`https://raw.githubusercontent.com/Techzei/techzei-trmnl-dashboard/master/data/latest.json`

Clear the old Serverless code and paste the four corresponding files from `plugin/` into Edit Markup. Save and force refresh. Check all four previews and scan a QR before requesting review. The ZIP contains the settings and markup without a Serverless function.

## Feed updates

The **Refresh TRMNL feed** GitHub Actions workflow fetches the public Techzei RSS feed every four hours and commits a compact JSON object to `data/latest.json` on the default branch. TRMNL polls that file directly. No network request runs inside TRMNL Serverless. Custom CSS has been replaced with TRMNL framework utilities.

GitHub Actions must be enabled and allowed to write repository contents. Scheduled runs can be delayed by GitHub. If a fetch fails, the previous JSON remains in place. Check the workflow run history if headlines stop updating. The workflow can also be run manually.

The generated payload contains five titles, links and publication dates, plus up to two short lead paragraphs. The feed builder rejects invalid data and enforces a 90 KB output budget.

## Local verification

```sh
python3 -m pip install -r requirements-dev.txt
npm ci --ignore-scripts
npm test
```

`npm test` builds the flat import ZIP, tests feed processing and archive parity, and renders all layouts with normal and long headlines. To refresh the JSON locally, run `python3 scripts/feed.py`.

See [TRMNL framework documentation](https://trmnl.com/framework/docs/3.4/) and [Serverless documentation](https://help.trmnl.com/en/articles/14130649-serverless) for platform details.
