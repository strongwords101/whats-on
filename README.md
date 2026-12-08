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

## Not done yet

- Hosting over HTTPS (needed before it can go on a phone)
- The daily scheduled build
- Server-sent "on today" notifications (the service worker already handles `push`; the sender needs VAPID keys and her phone's subscription)
