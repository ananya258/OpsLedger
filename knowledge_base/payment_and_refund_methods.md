# Payment and Refund Methods Policy

Document ID: PAY-001
Version: 1.0
Effective Date: 1 January 2026

## 1. Original Payment Method

Refunds must be issued through the original
payment method used for the purchase.

## 2. Supported Payment Methods

Supported payment methods include credit cards,
debit cards, UPI, and net banking.

## 3. Refund Processing Time

Approved refunds generally take 5–7 business days
to reflect in the customer's account.

## 4. Failed Refunds

If a refund transaction fails, the system must
verify the transaction status before retrying.

## 5. Duplicate Refund Prevention

Every refund request must have a unique
idempotency key to prevent duplicate transactions.

An order that has already been fully refunded
must not receive another refund.

## 6. Human Approval

All refund transactions require explicit
human approval before execution.

## 7. Payment Exceptions

If the original payment method is unavailable,
the request must be escalated to a human reviewer.

## 8. Source Reference

Document: Payment and Refund Methods Policy
Sections: 1–7