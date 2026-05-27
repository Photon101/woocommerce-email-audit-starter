# WooCommerce Email Audit Report

- Target: `/home/semy/github/woocommerce-email-audit-starter/examples/sample-wp-content`
- Logs: `examples/sample-logs`
- Findings: 12 total, 6 high, 6 medium

## Likely Email Surface

- Not seen: admin new-order email
- Seen: customer processing-order email
- Not seen: customer completed-order email
- Seen: customer invoice email
- Seen: booking/rescheduling email
- Not seen: appointment email

## Findings

### HIGH - smtp-auth-failure

- File: `mail.log:1`
- Evidence: `[2026-05-27 10:14:02] SMTP ERROR: Password command failed: 535 5.7.8 Authentication failed`
- Impact: SMTP authentication failure appears in logs.
- Fix path: Refresh SMTP credentials/API key and re-test provider connection.

### HIGH - mail-blocked

- File: `mail.log:2`
- Evidence: `[2026-05-27 10:14:05] DMARC reject for customer-confirmation@example.com`
- Impact: Deliverability or provider rejection appears in logs.
- Fix path: Fix sender domain alignment, provider verification, or blocked recipient/domain rules.

### HIGH - email-class-filter

- File: `mu-plugins/email-overrides.php:6`
- Evidence: `add_filter('woocommerce_email_classes', function ($emails) {`
- Impact: WooCommerce email class registration is being changed.
- Fix path: Check whether the code removes or replaces core/booking email classes. If toggles vanished, this is the first place to inspect.

### HIGH - email-class-filter

- File: `mu-plugins/email-overrides.php:7`
- Evidence: `unset($emails['WC_Email_Customer_Invoice']);`
- Impact: WooCommerce email class registration is being changed.
- Fix path: Check whether the code removes or replaces core/booking email classes. If toggles vanished, this is the first place to inspect.

### HIGH - email-disable-filter

- File: `mu-plugins/email-overrides.php:11`
- Evidence: `add_filter('woocommerce_email_enabled_customer_processing_order', '__return_false');`
- Impact: A WooCommerce email enablement filter may be disabling messages.
- Fix path: Remove stale disable filters or scope them only to the intended email type/status.

### HIGH - php-fatal

- File: `php.log:1`
- Evidence: `[27-May-2026 10:15:04 UTC] PHP Fatal error: Uncaught Error: Class "WC_Email_Booking_Confirmed" not found`
- Impact: PHP fatal error may stop email generation.
- Fix path: Fix the fatal error before changing mail transport settings.

### MEDIUM - mail-transport-customization

- File: `mu-plugins/email-overrides.php:13`
- Evidence: `add_action('phpmailer_init', function ($phpmailer) {`
- Impact: Mail transport code/plugin customisation is present.
- Fix path: Confirm the SMTP/transactional provider accepts mail from the site and that SPF/DKIM/DMARC alignment is valid.

### MEDIUM - mail-transport-customization

- File: `mu-plugins/email-overrides.php:14`
- Evidence: `$phpmailer->Host = 'smtp.example.com';`
- Impact: Mail transport code/plugin customisation is present.
- Fix path: Confirm the SMTP/transactional provider accepts mail from the site and that SPF/DKIM/DMARC alignment is valid.

### MEDIUM - booking-email-code

- File: `mu-plugins/email-overrides.php:17`
- Evidence: `add_action('woocommerce_booking_confirmed', function ($booking_id) {`
- Impact: Booking or appointment email code is involved.
- Fix path: Trace booking status transitions and confirm the email trigger hooks still fire.

### MEDIUM - booking-email-code

- File: `mu-plugins/email-overrides.php:18`
- Evidence: `wp_mail('admin@example.com', 'Booking confirmed', 'Booking ' . $booking_id);`
- Impact: Booking or appointment email code is involved.
- Fix path: Trace booking status transitions and confirm the email trigger hooks still fire.

### MEDIUM - mail-transport-customization

- File: `mu-plugins/email-overrides.php:18`
- Evidence: `wp_mail('admin@example.com', 'Booking confirmed', 'Booking ' . $booking_id);`
- Impact: Mail transport code/plugin customisation is present.
- Fix path: Confirm the SMTP/transactional provider accepts mail from the site and that SPF/DKIM/DMARC alignment is valid.

### MEDIUM - template-override

- File: `themes/storefront-child/woocommerce/emails/customer-processing-order.php:1`
- Evidence: `path matches template-override: themes/storefront-child/woocommerce/emails/customer-processing-order.php`
- Impact: Theme or plugin WooCommerce email template override found.
- Fix path: Compare overrides with the installed WooCommerce version and refresh stale templates.

## Live Test Checklist

- Place a test booking/order with a real customer email and admin recipient.
- Confirm booking confirmation arrives with booking date/time and customer details.
- Trigger a reschedule/cancellation path if relevant and confirm the matching notice arrives.
- Confirm invoice/receipt email arrives and includes totals plus payment/order status.
- Confirm admin summary email arrives.
- Check WooCommerce > Settings > Emails shows the expected toggles again.
- Re-check SPF, DKIM, and DMARC alignment for the From domain after transport changes.
