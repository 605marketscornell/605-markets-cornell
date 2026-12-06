# 6:05 Markets at Cornell — website

The Cornell chapter's site. Plain HTML and CSS, no build step.

```
site/        everything that gets published (pages, styles.css, photos/, share/)
scripts/     tools that run on your machine or in GitHub Actions; never published
.github/     the update-and-publish job: runs on every push to main and every Monday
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

**Prediction deadlines:** the writer picks the deadline. If they don't pick one,
it's 8 weeks from the day the report is written.

## Status

Getting ready to launch. Cornell did not register the club as a student
organization, so the site launches on its own domain, `605marketscu.com`.
Until launch: repo private, Pages off, weekly job off.

## Launch checklist

1. Buy `605marketscu.com` under the club email (605markets.cornell@gmail.com),
   with WHOIS privacy on.
2. Create the club GitHub account/org with the shared club email; push this repo.
3. Set `SITE_URL = "https://605marketscu.com"` in `scripts/make_share_images.py`,
   run it, commit.
4. Hook up the newsletter: fill in `FORM_ID` and `ENTRY` in the `index.html`
   script from the Google Form's pre-filled link (or hide the section).
5. Make the repo public; Settings → Pages → Source: GitHub Actions.
6. Settings → Pages → Custom domain; add the DNS records GitHub shows; tick Enforce HTTPS.
7. Uncomment the schedule in `.github/workflows/publish.yml`; run it once by hand.
