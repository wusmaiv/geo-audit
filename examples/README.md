# Example reports

Two reports produced with `geo-audit`, committed as-is:

- `stripe-com.md` — 70/100. Ships an `llms.txt` and complete JSON-LD.
- `anthropic-com.md` — 30/100. A JavaScript-rendered marketing page with neither.

The gap between the two sits almost entirely in `llms_txt` and
`structured_data`, which is the point: the score discriminates on the signals
that actually decide whether an answer engine can use a page.

Regenerate them with:

    geo-audit https://www.stripe.com/ --format markdown --output examples/stripe-com.md
    geo-audit https://www.anthropic.com/ --format markdown --output examples/anthropic-com.md

Only public sites are audited here. No client site, no credentials, no private
data. Scores reflect the pages as served on 2026-08-03 and will drift as those
sites change.
