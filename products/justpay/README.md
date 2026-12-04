# JustPay.AI

JustPay is a free consumer shopping assistant supported by a separate, restricted Manager console. This product is intentionally isolated under `products/justpay/` so it can be developed without changing the existing Nexuscore application.

## Applications

- **JustPay consumer app:** shopping lists, budget tracking, product/price capture, receipt review and price intelligence.
- **JustPay Manager:** administrative and commercial console for an authorized team. The owner controls invitations, roles and revocation. Every team member uses an individual account.

## Foundation status

This branch establishes the product boundary, initial database schema and application shells. It does not connect to a live Supabase project, process real receipts, transfer tax credits, or deploy either app.

## Technology direction

- Consumer: Flutter.
- Manager: React + Vite.
- Identity and database: Supabase Auth + PostgreSQL with Row Level Security.
- Geographic data: PostgreSQL initially; PostGIS can be enabled when a live project is provisioned.
- Maps: OpenStreetMap-based rendering, subject to tile/provider terms.
- AI/OCR: provider adapter to be selected after the first capture workflow is tested. Prefer on-device/free options where practical.

## Local development

### Manager
```bash
cd products/justpay/manager
cp .env.example .env.local
npm install
npm run dev
```

### Consumer
Install Flutter, then:
```bash
cd products/justpay/mobile
flutter pub get
flutter run
```

### Database
Review and apply `backend/schema.sql` only to a new, dedicated Supabase development project after creating the project and reviewing the migration. Do not run it against the Nexuscore database.

## Important product and compliance boundaries

1. Tax-program credits remain under the consumer's control. The app must not claim, redirect or automatically transfer Nota Fiscal Paulista credits.
2. Any voluntary contribution is a separate, user-initiated payment after the consumer has independently redeemed eligible credits, and only after legal/payment-provider validation.
3. Terms acceptance, privacy notice and optional data purposes must be recorded separately. Optional analytics/commercial consent must not be a condition for using core shopping features.
4. Raw receipts and identifiable purchase histories are private to the consumer. Manager reporting must use aggregated/anonymized datasets with minimum cohort thresholds.
5. No report may identify a consumer or expose their raw receipt without a separately validated legal basis and explicit, purpose-specific authorization.
6. Prices must carry source, observation time, package/unit details, confidence and verification state. Expired or unverified prices must not be presented as current verified prices.

## Branch

Initial foundation branch: `feature/justpay-foundation`.

## First owner bootstrap

1. Create the owner's individual account in Supabase Auth.
2. Copy that account's Auth user UUID from the Supabase dashboard.
3. After applying `backend/schema.sql` to the dedicated development project, run this once in the Supabase SQL Editor, replacing the placeholder with the owner's UUID:

```sql
insert into public.manager_memberships (auth_user_id, role, active)
values ('<OWNER_AUTH_USER_UUID>'::uuid, 'owner', true);
```

The client cannot create an owner membership. The owner can then manage non-owner team memberships. Ownership transfer requires a separate audited operator procedure.

## AI service

The dedicated FastAPI service in `backend/` authenticates each request against the JustPay Supabase Auth project before using Gemini or Groq. Gemini is the preferred provider; Groq is the fallback. Prompts and receipt images are not persisted or written to logs by this gateway. The endpoint enforces per-user request limits and payload bounds.

The Render Blueprint in `backend/render.yaml` references `GEMINI_API_KEY`, `GROQ_API_KEY`, and model settings from the existing Render web service `Nexuscore--1` using Render service references. Secret values are not copied into Git or printed. The JustPay service still needs its own dedicated `SUPABASE_URL` and `SUPABASE_ANON_KEY`.

Blueprint planning is separate from applying/deploying it. Review the Render sync plan before approving the new free service. The existing Nexuscore services are not modified by the JustPay Blueprint.
