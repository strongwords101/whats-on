# What's On (tv-picks)

A tiny phone app: UK and Irish free-to-air TV listings, filtered to programmes featuring a few chosen people (currently Lucy Worsley, Monty Don and Judi Dench).

## How it works

- `build.py` downloads two free XMLTV listings feeds from epgshare01.online (Ireland and UK, refreshed daily, about 3–4 days ahead), keeps the 15 channels in `config.json`, and writes `site/data.json`.
- A programme matches a person if their name is in its title, description or credits, or its title is in their titles list. Generic titles (Macbeth, Cats, Luther) are marked `strict` and need a matching year or the person's name to count. Full rules are in the `_notes` of `config.json`.
- `site/` is a static installable web app (PWA): `index.html`, a service worker for offline use and notifications, a manifest and icons.

## Run locally

```
python build.py
python -m http.server 3017 --directory site
```

## Adding a person

Add an entry to `people` in `config.json` with their name, any aliases, and a titles list. Presenters whose shows carry their name (as Lucy Worsley's do) need no titles at all.

## Hosting and alerts

- Live at https://strongwords101.github.io/whats-on/ (repo `strongwords101/whats-on`, GitHub Pages).
- `.github/workflows/daily.yml` rebuilds every morning (05:17 UTC, with a 06:47 backup that only alerts if the first was missed), redeploys, and runs `notify.py`, which pushes "On today" only when something is on.
- Secrets: `VAPID_PRIVATE_KEY` (local copy in `.secrets/`, never committed) and `PUSH_SUBSCRIPTIONS`, the code the phone shows after "Turn on daily alerts". For more than one phone, store a JSON list of codes.
- Test a notification: `gh workflow run daily.yml -R strongwords101/whats-on -f notify=test`
- If alerts stop (a code expires after reinstalling, for example), the run log says so: get a fresh code from the phone and reset the secret.
