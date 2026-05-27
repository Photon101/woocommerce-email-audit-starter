<?php
/**
 * Example problematic overrides for scanner demos only.
 */

add_filter('woocommerce_email_classes', function ($emails) {
    unset($emails['WC_Email_Customer_Invoice']);
    return $emails;
});

add_filter('woocommerce_email_enabled_customer_processing_order', '__return_false');

add_action('phpmailer_init', function ($phpmailer) {
    $phpmailer->Host = 'smtp.example.com';
});

add_action('woocommerce_booking_confirmed', function ($booking_id) {
    wp_mail('admin@example.com', 'Booking confirmed', 'Booking ' . $booking_id);
});
