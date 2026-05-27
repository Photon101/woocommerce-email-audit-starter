from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


EMAIL_TYPES = {
    "new_order": "admin new-order email",
    "customer_processing_order": "customer processing-order email",
    "customer_completed_order": "customer completed-order email",
    "customer_invoice": "customer invoice email",
    "booking": "booking/rescheduling email",
    "appointment": "appointment email",
}

PATTERNS = [
    (
        "email-class-filter",
        "high",
        re.compile(r"(woocommerce_email_classes|WC_Email|emails\s*\[)", re.I),
        "WooCommerce email class registration is being changed.",
        "Check whether the code removes or replaces core/booking email classes. If toggles vanished, this is the first place to inspect.",
    ),
    (
        "email-disable-filter",
        "high",
        re.compile(r"(woocommerce_email_enabled_|return\s+false|__return_false)", re.I),
        "A WooCommerce email enablement filter may be disabling messages.",
        "Remove stale disable filters or scope them only to the intended email type/status.",
    ),
    (
        "mail-transport-customization",
        "medium",
        re.compile(r"(wp_mail|phpmailer_init|WP_Mail|Postman|post_smtp|sendgrid|amazon\s+ses|smtp)", re.I),
        "Mail transport code/plugin customisation is present.",
        "Confirm the SMTP/transactional provider accepts mail from the site and that SPF/DKIM/DMARC alignment is valid.",
    ),
    (
        "template-override",
        "medium",
        re.compile(r"woocommerce[/\\]emails", re.I),
        "Theme or plugin WooCommerce email template override found.",
        "Compare overrides with the installed WooCommerce version and refresh stale templates.",
    ),
    (
        "booking-email-code",
        "medium",
        re.compile(r"(booking|bookings|appointment|reschedul)", re.I),
        "Booking or appointment email code is involved.",
        "Trace booking status transitions and confirm the email trigger hooks still fire.",
    ),
]

LOG_PATTERNS = [
    (
        "smtp-auth-failure",
        "high",
        re.compile(r"(smtp.*(auth|login).*(fail|error)|authentication failed|535|5\.7\.8)", re.I),
        "SMTP authentication failure appears in logs.",
        "Refresh SMTP credentials/API key and re-test provider connection.",
    ),
    (
        "mail-blocked",
        "high",
        re.compile(r"(spf|dmarc|dkim|blocked|rejected|550|554|relay access denied)", re.I),
        "Deliverability or provider rejection appears in logs.",
        "Fix sender domain alignment, provider verification, or blocked recipient/domain rules.",
    ),
    (
        "php-fatal",
        "high",
        re.compile(r"(php fatal|fatal error|uncaught error|call to undefined|class .* not found)", re.I),
        "PHP fatal error may stop email generation.",
        "Fix the fatal error before changing mail transport settings.",
    ),
    (
        "missing-template",
        "medium",
        re.compile(r"(template.*missing|failed to open stream|no such file|woocommerce.*emails)", re.I),
        "Template/file path problem appears in logs.",
        "Restore missing template files or remove stale overrides.",
    ),
]


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str
    path: str
    line: int
    excerpt: str
    impact: str
    fix: str


def iter_files(root: Path, suffixes: tuple[str, ...]) -> Iterable[Path]:
    for path in root.rglob("*"):
        if path.is_file() and path.suffix.lower() in suffixes:
            yield path


def read_lines(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def scan_patterns(root: Path, patterns: list[tuple[str, str, re.Pattern[str], str, str]], suffixes: tuple[str, ...]) -> list[Finding]:
    findings: list[Finding] = []
    for path in iter_files(root, suffixes):
        rel = path.relative_to(root).as_posix()
        emitted_path_rules: set[str] = set()
        for number, line in enumerate(read_lines(path), 1):
            compact = line.strip()
            for rule, severity, pattern, impact, fix in patterns:
                path_match = pattern.search(rel)
                line_match = bool(compact and pattern.search(compact))
                if path_match and rule not in emitted_path_rules:
                    emitted_path_rules.add(rule)
                    findings.append(
                        Finding(
                            rule=rule,
                            severity=severity,
                            path=rel,
                            line=number,
                            excerpt=f"path matches {rule}: {rel}",
                            impact=impact,
                            fix=fix,
                        )
                    )
                if line_match:
                    findings.append(
                        Finding(
                            rule=rule,
                            severity=severity,
                            path=rel,
                            line=number,
                            excerpt=compact[:220],
                            impact=impact,
                            fix=fix,
                        )
                    )
    return findings


def summarize_email_types(findings: list[Finding]) -> dict[str, bool]:
    text = "\n".join(f"{f.path}\n{f.excerpt}" for f in findings).lower()
    return {label: token in text for token, label in EMAIL_TYPES.items()}


def markdown_report(target: Path, log_root: Path | None, findings: list[Finding]) -> str:
    high = sum(1 for f in findings if f.severity == "high")
    medium = sum(1 for f in findings if f.severity == "medium")
    email_types = summarize_email_types(findings)
    lines = [
        "# WooCommerce Email Audit Report",
        "",
        f"- Target: `{target}`",
        f"- Logs: `{log_root}`" if log_root else "- Logs: not supplied",
        f"- Findings: {len(findings)} total, {high} high, {medium} medium",
        "",
        "## Likely Email Surface",
        "",
    ]
    for label, present in email_types.items():
        lines.append(f"- {'Seen' if present else 'Not seen'}: {label}")
    lines.extend(["", "## Findings", ""])
    if not findings:
        lines.append("No obvious code/log causes found. Next step is a live test order with mail logging enabled.")
    else:
        for f in findings:
            lines.extend(
                [
                    f"### {f.severity.upper()} - {f.rule}",
                    "",
                    f"- File: `{f.path}:{f.line}`",
                    f"- Evidence: `{f.excerpt}`",
                    f"- Impact: {f.impact}",
                    f"- Fix path: {f.fix}",
                    "",
                ]
            )
    lines.extend(
        [
            "## Live Test Checklist",
            "",
            "- Place a test booking/order with a real customer email and admin recipient.",
            "- Confirm booking confirmation arrives with booking date/time and customer details.",
            "- Trigger a reschedule/cancellation path if relevant and confirm the matching notice arrives.",
            "- Confirm invoice/receipt email arrives and includes totals plus payment/order status.",
            "- Confirm admin summary email arrives.",
            "- Check WooCommerce > Settings > Emails shows the expected toggles again.",
            "- Re-check SPF, DKIM, and DMARC alignment for the From domain after transport changes.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit WooCommerce email configuration/code/log evidence.")
    parser.add_argument("wp_content", type=Path, help="Path to copied wp-content or plugin/theme folder")
    parser.add_argument("--logs", type=Path, help="Optional directory of PHP/mail/provider logs")
    parser.add_argument("--markdown", type=Path, help="Write Markdown report")
    parser.add_argument("--json", type=Path, help="Write JSON report")
    args = parser.parse_args()

    target = args.wp_content.resolve()
    if not target.exists():
        parser.error(f"target does not exist: {target}")

    findings = scan_patterns(target, PATTERNS, (".php", ".txt", ".log", ".html", ".css", ".js"))
    if args.logs and args.logs.exists():
        log_findings = scan_patterns(args.logs.resolve(), LOG_PATTERNS, (".log", ".txt", ".out", ".err"))
        findings.extend(log_findings)

    order = {"high": 0, "medium": 1, "low": 2}
    findings.sort(key=lambda f: (order.get(f.severity, 9), f.path, f.line, f.rule))

    payload = {
        "target": str(target),
        "logs": str(args.logs.resolve()) if args.logs and args.logs.exists() else None,
        "finding_count": len(findings),
        "email_surface": summarize_email_types(findings),
        "findings": [asdict(f) for f in findings],
    }

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    if args.markdown:
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        args.markdown.write_text(markdown_report(target, args.logs, findings), encoding="utf-8")
    if not args.json and not args.markdown:
        print(markdown_report(target, args.logs, findings))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
