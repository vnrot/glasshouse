"""
Data broker opt-out request generator.

This does NOT scrape or query broker sites on your behalf -- that would
mean this tool is the one holding a live copy of your listing, which is
exactly the kind of centralized exposure this project tries to avoid.

Instead it generates the text of a removal request for each known broker,
using each broker's own published opt-out channel, for you to submit
yourself (by visiting the link, or by copy-pasting the letter into their
form/email). You stay in control of when and to whom your information is
sent.
"""

from __future__ import annotations
import json
from dataclasses import dataclass
from datetime import date
from importlib import resources


@dataclass
class OptOutRequest:
    broker: str
    optout_url: str
    letter: str


LETTER_TEMPLATE = """To Whom It May Concern at {broker}:

I am writing to request the removal of my personal information from your
service, pursuant to applicable consumer privacy law (including, where
applicable, the California Consumer Privacy Act / CPRA, or equivalent
opt-out rights in my jurisdiction).

Please remove any listing, profile, or record containing the following
identifying information:

  Full name:     {name}
  Email:         {email}
  Phone:         {phone}
  City/State:    {location}

Please confirm in writing once this information has been removed, and
retain a suppression record to prevent it from being re-added in future
data refreshes.

Thank you,
{name}

(Generated {today} by osint-self-audit -- a local, open-source tool.
 This letter was produced entirely on the requester's own device.)
"""


def _load_brokers() -> list[dict]:
    with resources.files("osint_audit.data").joinpath("brokers.json").open("r") as f:
        data = json.load(f)
    return data["brokers"], data.get("note", "")


def generate_requests(name: str, email: str = "", phone: str = "", location: str = "") -> tuple[list[OptOutRequest], str]:
    brokers, note = _load_brokers()
    today = date.today().isoformat()
    requests_out = []
    for b in brokers:
        letter = LETTER_TEMPLATE.format(
            broker=b["name"],
            name=name,
            email=email or "(not provided)",
            phone=phone or "(not provided)",
            location=location or "(not provided)",
            today=today,
        )
        requests_out.append(OptOutRequest(broker=b["name"], optout_url=b["optout_url"], letter=letter))
    return requests_out, note
