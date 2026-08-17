"""
osint-audit -- a local-first, account-free personal footprint auditor.

Run `osint-audit --help` for the full command list. Every subcommand
operates only on identifiers/files you pass in directly and writes its
output only to your local disk.
"""

from __future__ import annotations
import argparse
import sys
import webbrowser

from . import exif_scanner
from . import username_checker
from . import linkability
from . import broker_optout
from . import report


def cmd_scan_photos(args):
    print(f"Scanning {args.path} for embedded metadata (local only, nothing uploaded)...")
    findings = exif_scanner.scan_path(args.path)
    summary = exif_scanner.summarize(findings)
    print(f"\nScanned {summary['total_images']} image(s).")
    print(f"  {summary['images_with_gps']} contain GPS coordinates.")
    print(f"  {summary['images_with_camera_info']} contain camera make/model info.")
    for f in findings:
        if f.has_gps:
            print(f"  [GPS] {f.path} -> {f.latitude:.5f}, {f.longitude:.5f}")

    if args.report:
        out = report.build_report(args.report, exif_findings=findings)
        print(f"\nReport written to {out}")
        if args.open:
            webbrowser.open(f"file://{out}")


def cmd_check_username(args):
    print(f"Checking '{args.username}' against {args.delay}s-throttled requests to each known platform...")
    print("(Each request goes directly from this machine to the platform -- nothing routed through a third party.)\n")
    results = username_checker.check_username(args.username, delay=args.delay)
    for r in results:
        status = "FOUND" if r.found is True else "not found" if r.found is False else f"inconclusive ({r.note})"
        print(f"  {r.site:30s} {status}")

    summary = username_checker.summarize(results)
    print(f"\nPresent on {summary['count_found']} of {len(results)} checked platforms.")

    if args.report:
        out = report.build_report(args.report, username_results=results)
        print(f"Report written to {out}")
        if args.open:
            webbrowser.open(f"file://{out}")


def cmd_linkability(args):
    identities = args.identity
    if len(identities) < 2:
        print("Provide at least two identifiers to compare, e.g.:")
        print("  osint-audit linkability myrealname throwaway_user my.email")
        sys.exit(1)

    findings = linkability.compare_identities(identities)
    if not findings:
        print("No notable similarity detected between the provided identifiers.")
    for f in findings:
        label = linkability.risk_label(f.score)
        print(f"  {f.identity_a!r} <-> {f.identity_b!r}: {f.score:.2f} [{label}]")
        for r in f.reasons:
            print(f"      - {r}")

    if args.report:
        out = report.build_report(args.report, linkability_findings=findings)
        print(f"\nReport written to {out}")
        if args.open:
            webbrowser.open(f"file://{out}")


def cmd_optout_letters(args):
    requests_out, note = broker_optout.generate_requests(
        name=args.name, email=args.email or "", phone=args.phone or "", location=args.location or ""
    )
    print(f"Generated {len(requests_out)} opt-out request letters.")
    print("Nothing has been sent -- these are drafts for you to submit yourself.\n")
    for r in requests_out:
        print(f"  {r.broker:30s} -> {r.optout_url}")
    if note:
        print(f"\nNote: {note}")

    if args.report:
        out = report.build_report(args.report, optout_requests=requests_out)
        print(f"\nFull letters written to {out}")
        if args.open:
            webbrowser.open(f"file://{out}")


def build_parser():
    parser = argparse.ArgumentParser(
        prog="osint-audit",
        description="Local, account-free personal digital-footprint auditor.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("scan-photos", help="Scan photo(s) for embedded GPS/metadata")
    p.add_argument("path", help="File or directory to scan")
    p.add_argument("--report", help="Write an HTML report to this path")
    p.add_argument("--open", action="store_true", help="Open the report in your browser when done")
    p.set_defaults(func=cmd_scan_photos)

    p = sub.add_parser("check-username", help="Check whether a username is registered on known platforms")
    p.add_argument("username")
    p.add_argument("--delay", type=float, default=0.5, help="Seconds between requests (default 0.5)")
    p.add_argument("--report", help="Write an HTML report to this path")
    p.add_argument("--open", action="store_true", help="Open the report in your browser when done")
    p.set_defaults(func=cmd_check_username)

    p = sub.add_parser("linkability", help="Score how easily your own identifiers link to each other")
    p.add_argument("identity", nargs="+", help="Two or more usernames/emails/handles you use")
    p.add_argument("--report", help="Write an HTML report to this path")
    p.add_argument("--open", action="store_true", help="Open the report in your browser when done")
    p.set_defaults(func=cmd_linkability)

    p = sub.add_parser("optout-letters", help="Generate data-broker removal request letters")
    p.add_argument("--name", required=True)
    p.add_argument("--email")
    p.add_argument("--phone")
    p.add_argument("--location")
    p.add_argument("--report", help="Write an HTML report (with full letter text) to this path")
    p.add_argument("--open", action="store_true", help="Open the report in your browser when done")
    p.set_defaults(func=cmd_optout_letters)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
