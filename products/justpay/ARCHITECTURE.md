# JustPay.AI — Foundation Architecture

## 1. Product boundary

The JustPay product consists of two clients and one shared backend:

- Consumer mobile application (Flutter).
- Manager console (React/Vite).
- Supabase Auth + PostgreSQL backend, with Row Level Security (RLS).

The existing Nexuscore service is not the JustPay production backend. This foundation lives in an isolated product directory and does not change Nexuscore's existing runtime.

## 2. Manager access model

The Manager is for an authorized team. The owner is the central authority for team access:

- Every team member has an individual Supabase Auth account.
- The owner invites or provisions team members and assigns/revokes roles.
- No shared team password.
- Initial roles: `owner`, `admin`, `finance`, `analyst`, `support`.
- Manager sessions must check an active row in `manager_memberships`.
- The owner role is bootstrapped manually by the platform operator after the owner's Auth account exists. Never expose the Supabase service-role key in either client.
- Administrative actions are recorded in `manager_audit_logs`.

The initial Manager shell supports sign-in and verifies active membership. Role-specific screens and owner invitation workflows are subsequent tasks.

## 3. Data zones

### Consumer-private
Profiles, lists, shopping sessions, raw receipt files, receipt line items, personal discrepancies and contribution history. These are visible to the owning consumer, subject to applicable operational access controls.

### Shared catalog and price intelligence
Normalized products, store records and price observations. Publicly readable catalog entries must not expose contributor identity. Observations are accepted for shared use only when the appropriate optional consent exists and the record passes validation.

### Company operations
Manager memberships, audit events, aggregate reporting and financial ledger. Access is role-restricted. The Manager should use aggregate views rather than query consumer-level histories.

## 4. Consent model

Store each consent event as an append-only record with:
- purpose key;
- exact text/version identifier;
- granted or revoked state;
- timestamp;
- capture channel and evidence metadata.

Required terms acceptance is distinct from optional consent. Optional purposes include collective price analytics and commercial use of properly anonymized aggregates. Users can withdraw optional consent; withdrawal stops future processing for that purpose and triggers the documented retention/deletion workflow where applicable.

## 5. Fiscal-credit funding boundary

The app may explain official tax-credit programs and provide links/instructions. It must not scrape private tax accounts, collect program credentials, claim credits, or transfer credits automatically. The user's selected funding model is credits, but a registration checkbox alone is not sufficient legal or technical authority to redirect credits.

A separate voluntary-contribution flow may be designed only after legal and payment-provider validation. It must be initiated and confirmed by the user, independent of receipt upload, and recorded separately from fiscal documents. The receipt is never donated or transferred to JustPay.

## 6. Receipt audit

Capture expected shelf price with product, package/unit, store, timestamp, image evidence and recognition confidence. Receipt OCR produces normalized lines. A discrepancy is a comparison candidate, not a legal conclusion. Preserve original evidence and show the consumer the matched fields, uncertainty and difference. Never alter the original image.

## 7. Price quality

Each observation needs:
- product identity and package/unit;
- store identity;
- observed price and currency;
- observation timestamp and optional expiry;
- capture source;
- confidence and verification status.

Do not compare unlike package sizes without unit-price normalization. Stale observations must be visibly marked.

## 8. Initial implementation sequence

1. Isolated product directory and architecture.
2. Supabase schema, RLS and owner bootstrap procedure.
3. Manager authentication and membership gate.
4. Consumer identity/profile and consent capture.
5. Consumer shopping-list/budget foundation.
6. Receipt capture and OCR pipeline.
7. Validated price intelligence and aggregate reporting.
8. Funding workflow only after legal review.

## 9. Environment variables

Client apps may use only Supabase project URL and anon/publishable key. The service-role key is backend-only and must never be committed or embedded in an APK/browser bundle.
