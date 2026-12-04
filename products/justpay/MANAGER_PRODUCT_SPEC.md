# JustPay Manager — Product Specification

## Product direction
JustPay Manager is the private, responsive administrative command center for the JustPay platform. It must work on mobile and desktop browsers. The consumer JustPay application is a separate product phase and is not assumed to have launched or to have users yet.

## Current phase: pre-launch operations
The Manager must distinguish live verified telemetry from empty, unavailable, test, and forecast data. Never fabricate consumers, purchases, revenue, prices, or operational metrics. Pre-launch dashboards focus on service health, deployments, errors, database status, configuration, security, tests, and launch readiness.

## Manager modules
1. Executive overview: verified KPIs, operational status, risks, and priorities.
2. Copilot: answers questions, explains metrics, generates statistical summaries and charts, prepares management briefs, and proposes growth plans. It must cite data sources and time ranges, distinguish facts from estimates, and disclose missing data.
3. Platform operations: service health, latency, error rates, deployments, uptime, and alerts.
4. Configuration: controlled settings, integrations, feature flags, and environment readiness. Secrets remain in provider secret stores and are never displayed to the browser.
5. Data and catalog: products, stores, price observations, quality review, and provenance.
6. Finance: confirmed income/expenses only, with forecast figures visibly separated.
7. Reports and commercial intelligence: configurable tables, summaries, historical trends, charts, report history, and PDF export.
8. Team, permissions, and audit: least-privilege roles and an immutable administrative audit trail.

## Commercial intelligence and supermarket reports
The future platform may offer supermarkets commercial reports about purchase patterns and product/category trends. This feature is not available until the consumer app has generated sufficient lawful data.

Commercial reports must:
- Use aggregate, de-identified statistics only; do not expose names, emails, account IDs, receipt images, exact household histories, or row-level consumer purchases.
- Enforce minimum cohort sizes before displaying/exporting a segment (initial engineering default: at least 20 distinct consenting users; privacy review may require a higher threshold).
- Suppress small cells and combinations that could enable re-identification, including repeated filters and differencing attacks.
- Respect purpose limitation, transparency, consent/opt-out records where required, retention limits, and LGPD obligations. Obtain legal/privacy review before any commercial sale.
- Include methodology, period, geography granularity, sample size band, data freshness, exclusions, and caveats in every PDF.
- Clearly distinguish observed historical data from estimates or projections.
- Record who generated, viewed, and exported each report, when, and for which commercial purpose.
- Never sell or export identifiable individual-level purchase histories.

## PDF and report requirements
- User-configurable date range, region, store, category, brand, and product filters, subject to privacy thresholds.
- Table builder with selected dimensions and metrics.
- Executive summary, methodology, data-quality notes, charts, tables, and report generation timestamp.
- PDF export and a searchable report history with owner, period, filters, status, and download audit.
- Draft preview before export; export only after authorization.

## Copilot behavior
The Copilot is an administrative analyst, not an autonomous operator. It can explain, analyze, chart, summarize, and propose plans. Any write action, deployment, permission change, payment, report sale, or destructive operation requires explicit human approval and must be audited. No claim of "real-time" unless the relevant source is actually queried with a timestamp.

## Release principles
- Owner-only access first; add staff roles only when needed.
- Responsive web experience is the primary administrative surface; Android remains supported.
- Use provider APIs through a protected backend. Model access is subject to provider quotas, rate limits, and pricing; never promise unlimited inference.
- Validate authorization server-side for every Manager endpoint.
- Use least privilege, Supabase RLS, audit logging, and privacy-by-design.
- No consumer launch or commercial reporting until consent, data quality, security, and privacy controls are tested.
