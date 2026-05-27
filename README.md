# WooCommerce Email Audit Starter

Dependency-free Python triage for WooCommerce sites where customer/admin emails stop sending, email toggles vanish, or booking/order templates do not populate correctly.

The tool scans a copied `wp-content` folder and optional mail/PHP logs. It looks for common root causes:

- Code that filters or removes WooCommerce email classes.
- Hooks that disable specific WooCommerce emails.
- Theme or plugin template overrides under `woocommerce/emails`.
- `wp_mail`, PHPMailer, SMTP, SendGrid, SES, and Post SMTP customizations.
- Log evidence of SMTP auth failures, blocked mail, fatal PHP errors, missing templates, and DMARC/SPF alignment problems.

It does not need database access or a running WordPress install. Use it as a first-pass audit before logging into production.

## Demo

```bash
PYTHONPATH=src python3 -m woocommerce_email_audit examples/sample-wp-content \
  --logs examples/sample-logs \
  --markdown examples/output/report.md \
  --json examples/output/report.json
```

## Output

The Markdown report gives:

- Severity-ranked findings.
- Files and line numbers.
- Why each finding matters.
- A practical fix path.
- Live-test checklist for confirming booking confirmations, rescheduling notices, invoices/receipts, and booking summaries.

## Scope

This is a starter/audit aid, not a replacement for production testing. Final repair should still be verified with a live test order and real inbox/admin delivery checks.
