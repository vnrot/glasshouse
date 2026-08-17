# osint-self-audit

A local-first, **free, open-source, account-free** command-line tool to audit your
own public digital footprint on Linux (also runs fine on macOS/Windows via Python).

No sign-up. No server. No telemetry. Nothing about you is stored anywhere except
on your own disk, in files you choose to create.

## Why it's built this way

Tools like this are dual-use by nature: the same lookup that helps you find your
own exposure is what a stalker uses to find someone else's. This project makes
that misuse structurally harder rather than relying on a "please don't misuse
this" notice:

- **No free-text "look anyone up" search.** Every command takes exactly the
  identifiers *you* type in — your own username, your own photos, your own
  name. There is no mode that accepts someone else's name and goes hunting for
  their accounts.
- **No account, no login, no central database.** There's nothing to breach and
  nothing that links your queries back to you across sessions, because nothing
  is stored outside your own filesystem.
- **Direct requests only.** When the tool checks a username against a platform,
  the request goes straight from your machine to that platform. Nothing is
  proxied or logged by this project.
- **Opt-out generation, not scraping.** The data-broker module drafts removal
  letters using brokers' own published opt-out channels — it never scrapes or
  stores a live copy of your listing.
- **Everything is inspectable.** It's a few hundred lines of plain Python.
  Read `osint_audit/` yourself before trusting it with anything sensitive —
  that's the point of it being open source.

## Install

```bash
git clone <this repo>
cd osint-self-audit
pip install --user .
```

This installs a single command, `osint-audit`, with no daemon, no background
service, and no config file created unless you ask it to write a report.

## Commands

### Scan photos for hidden metadata
```bash
osint-audit scan-photos ~/Pictures/vacation --report ~/report.html --open
```
Flags GPS coordinates, camera make/model, and other embedded metadata before
you post a photo somewhere.

### Check where a username is registered
```bash
osint-audit check-username your_handle --report ~/report.html
```
Checks a fixed list of major platforms (see `osint_audit/data/sites.json`,
easy to extend) for that exact handle. Throttled by default to be a polite,
occasional self-check rather than a scraper.

### Score how linkable your separate identities are
```bash
osint-audit linkability real_name_handle throwaway99 my.email.prefix
```
Purely local string comparison — no network call — estimating how easily an
observer could connect accounts you intend to keep separate.

### Generate data-broker opt-out letters
```bash
osint-audit optout-letters --name "Jane Doe" --email jane@example.com --report ~/optout.html
```
Drafts removal-request letters for known people-search sites, linked to each
site's real opt-out form. Nothing is submitted automatically — you review and
send each one yourself.

## What this tool deliberately does NOT do

- It will not look up a person other than you.
- It will not check breach status by email against paid/gated APIs that would
  require an account or API key (you can wire your own key in if you want that,
  see `osint_audit/username_checker.py` and extend from there).
- It will not store a history of past scans anywhere — each report is a
  standalone file you control.

## Extending it

- Add platforms to `osint_audit/data/sites.json`.
- Add brokers to `osint_audit/data/brokers.json` — this list goes stale
  quickly and PRs to keep it current are welcome.
- The whole thing is small enough to read end-to-end in about fifteen minutes.

## License

MIT. Do what you want with it — including forking it to be *more* conservative
about the safeguards above, which the author would consider a strict
improvement.
