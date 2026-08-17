"""
Username presence checker.

Design note (this is the important part): this module intentionally has NO
free-text "search anyone" mode. It takes exactly one username string --
provided directly by you on the command line -- and checks whether that
exact string is registered on a fixed list of platforms. There is no way to
feed it a target's name and have it go find their handles for you; that's a
different (and much more abusable) tool, and deliberately not this one.

Every request goes straight from your machine to the platform being
checked. Nothing is proxied, logged remotely, or sent to any server
controlled by this project.
"""

from __future__ import annotations
import json
import time
from dataclasses import dataclass
from importlib import resources
from typing import Optional

import requests

USER_AGENT = "osint-self-audit/0.1 (local self-audit tool; +https://github.com/)"
TIMEOUT = 8


@dataclass
class SiteResult:
    site: str
    url: str
    found: Optional[bool]  # None = inconclusive (network error, blocked, etc.)
    note: str = ""


def _load_sites() -> list[dict]:
    with resources.files("osint_audit.data").joinpath("sites.json").open("r") as f:
        data = json.load(f)
    return data["sites"]


def check_username(username: str, delay: float = 0.5) -> list[SiteResult]:
    """
    Check one username against the known site list.
    `delay` throttles requests so this behaves like a polite, occasional
    self-check rather than a scraper -- also reduces your own risk of
    getting IP-blocked by the platforms.
    """
    sites = _load_sites()
    results = []
    headers = {"User-Agent": USER_AGENT}

    for site in sites:
        url = site["url"].format(u=username)
        not_found_codes = set(site.get("not_found_status", [404]))
        try:
            resp = requests.get(url, headers=headers, timeout=TIMEOUT, allow_redirects=True)
            if resp.status_code in not_found_codes:
                found = False
            elif resp.status_code == 200:
                found = True
            else:
                found = None
            note = f"HTTP {resp.status_code}"
        except requests.RequestException as e:
            found = None
            note = f"network error: {e.__class__.__name__}"

        results.append(SiteResult(site=site["name"], url=url, found=found, note=note))
        time.sleep(delay)

    return results


def summarize(results: list[SiteResult]) -> dict:
    found = [r.site for r in results if r.found is True]
    inconclusive = [r.site for r in results if r.found is None]
    return {
        "username_found_on": found,
        "count_found": len(found),
        "inconclusive_checks": inconclusive,
    }
