# AuroraCommerce Refund & Return Policy

**Effective Date:** 2026-01-01  
**Reference Date for Assessments:** 2026-12-28

## 1. Eligibility Windows by Account Tier

Refund eligibility is measured in calendar days from the order's `delivered_dt` to the refund request date (`req_dt`):

- **Standard tier (`standard`):** 30 calendar days from delivery.
- **Plus tier (`plus`):** 45 calendar days from delivery.
- **Enterprise tier (`enterprise`):** 60 calendar days from delivery.

Requests submitted after the tier's eligibility window expires are automatically marked ineligible and rejected unless a VP of Support approves a written exception.

## 2. Product Category Exceptions

- **Software licenses (`software_license`):** Non-refundable once delivered/activated (regardless of account tier).
- **Perishable items (`is_perishable = 1`):** Eligible for refund only within **7 calendar days** of delivery, and only for `damaged` or `defective` reason codes. `changed_mind` returns are not accepted on perishables.
- **Electronics (`electronics`):** Eligible under standard tier windows, subject to the restocking fee policy below.
- **Home & Accessories (`home`, `accessories`):** No restocking fee if returned unused in original packaging.

## 3. Restocking Fees

A **15% restocking fee** (calculated on the order's `net_paid_cents`) applies to all `electronics` returns where the reason code is `changed_mind`.

**Exemptions (fee waived to $0.00):**
- Orders placed by **`enterprise` tier** customers are **exempt** from restocking fees.
- Returns with reason codes `defective`, `damaged`, `late_delivery`, or `billing_error` are **never** charged a restocking fee.
- **Note:** `plus` tier customers are **not** exempt from the 15% restocking fee on `changed_mind` electronics returns.

## 4. Processing Timelines & Escalations

- Approved refunds are issued back to the original payment method within **5 business days**.
- Any refund remaining in `pending` status for more than **5 business days** (7 calendar days) must be escalated to Finance Ops.
- Partial refunds are permitted when only a subset of items in a multi-unit order is affected.
- Comped or 100%-promo orders (`net_paid_cents = 0`) have zero cash refund value.
