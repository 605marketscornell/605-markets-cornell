# 6:05 Markets at Cornell — website

The Cornell chapter's site. Plain HTML and CSS, no build step.

```
site/        everything that gets published (pages, styles.css, photos/, share/)
scripts/     tools that run on your machine or in GitHub Actions; never published
.github/     the daily update-and-publish job (switched off until launch)
```

## Everyday commands

Preview locally, then open http://localhost:8605:

```bash
python3 -m http.server 8605 --directory site
```

Refresh the prediction tracker with the latest FRED data:

```bash
python3 scripts/update_predictions.py
```

Rebuild link-preview images after adding or retitling a report:

```bash
python3 scripts/make_share_images.py
```

To add a prediction for a new report, add one entry to `CLAIMS` at the top of
`scripts/update_predictions.py` and put `<!--live:ID:...--><!--/live-->`
markers where the chart and status should go (copy an existing report).

## Status

On hold until Cornell registers the club. Until then: repo private, Pages off,
no domain, daily job off. The live artifact on claude.ai is still the shared copy.

## Launch checklist (after Cornell approval)

1. Decide the domain: `cornell.605-markets.com` (ask the UChicago founders) or our own.
2. Create the club GitHub account/org with the shared club email; push this repo.
3. Set `SITE_URL` in `scripts/make_share_images.py`, run it, commit.
4. Fix remaining placeholders: the "Written [date]" on *Who Buys the Long End?*,
   its Draft label, the Contact email and LinkedIn, the newsletter form.
5. Make the repo public; Settings → Pages → Source: GitHub Actions.
6. Settings → Pages → Custom domain; add the DNS records GitHub shows; tick Enforce HTTPS.
7. Uncomment the schedule in `.github/workflows/publish.yml`; run it once by hand.
