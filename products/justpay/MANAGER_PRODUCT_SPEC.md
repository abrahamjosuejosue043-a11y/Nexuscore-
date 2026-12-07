# JustPay Manager — Product Specification

## Product direction
JustPay Manager is the private, responsive administrative command center for the JustPay platform. It must work on mobile and desktop browsers. The consumer JustPay application is a separate product phase and is not assumed to have launched or to have users yet.

## Core identity and data flow
JustPay Manager is the operational data and commercial-intelligence center for JustPay AI, the consumer application. JustPay AI captures shopping activity with the consumer's participation: product barcode scans and shelf prices, a running basket total, shopping-list changes, receipt capture and reconciliation, and optional location use while the app is open. Subject to explicit purpose-specific consent, validated events flow to the shared backend and are stored for authorized administration, quality control, aggregate analysis, and reporting.

The Manager's primary responsibility is to receive, organize, validate, retain, analyze, and report this consumer-generated data. Its core operating domains are consumer-account totals and activity, purchase events and items, product catalog, stores and geographic coverage, shelf-price observations, receipt reconciliation and discrepancies, aggregate shopping patterns, and commercial reports for approved partners. The Manager is not primarily a bookkeeping application. Internal company finance is a secondary administrative module and must not displace consumer-data operations or commercial intelligence in navigation, roadmap, or product positioning.

The data flow is: JustPay AI capture -> authenticated backend ingestion -> consent and validation checks -> Supabase persistence -> Manager operational review -> privacy-protected aggregate analytics -> authorized partner reports. The Manager may administer individual records for legitimate operational purposes under strict role controls; commercial reporting and Copilot purchase analysis must remain aggregate and de-identified.

## Current phase: pre-launch operations
The Manager must distinguish live verified telemetry from empty, unavailable, test, and forecast data. Never fabricate consumers, purchases, revenue, prices, or operational metrics. Before the consumer app produces real activity, dashboards must clearly show zero/empty states and launch-readiness gaps rather than simulated commercial results.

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
- Enforce minimum cohort sizes before displaying/exporting a segment (initial engineering default: at least 10 distinct consenting users; privacy review may require a higher threshold).
- Suppress small cells and combinations that could enable re-identification, including repeated filters and differencing attacks.
- Respect purpose limitation, transparency, consent/opt-out records where required, retention limits, and LGPD obligations. Obtain legal/privacy review before any commercial sale.
- Include methodology, period, geography granularity, sample size band, data freshness, exclusions, and caveats in every PDF.
- Clearly distinguish observed historical data from estimates or projections.
- Record who generated, viewed, and exported each report, when, and for which commercial purpose.
- Never sell or export identifiable individual-level purchase histories.


## Copilot privacy boundary for purchase analytics
The Copilot may read and interpret approved summaries, aggregate dashboards, and previously generated commercial reports. For purchase-behavior analysis, its default and permitted analytical scope is population-level/general behavior only, not an individual consumer, household, or identifiable account.

It may describe category and product trends, aggregate purchase frequency, broad basket affinities, seasonality, regional patterns at sufficiently broad geography, and changes over time, only when the underlying dataset passes the report privacy controls. It may compare approved aggregate reports and explain their methodology, sample coverage, limitations, and freshness.

It must not retrieve, infer, summarize, or answer questions about a named or otherwise identifiable consumer's purchases; expose account-level or receipt-level records; reconstruct an individual basket or household routine; or combine filters and time windows to isolate a person or a very small group. If asked for such information, it must explain that the Manager provides only privacy-protected aggregate analysis and offer a general alternative.

The Copilot must use privacy-safe database views or report artifacts, not unrestricted raw purchase tables. Its retrieval layer must enforce the same cohort thresholds, small-cell suppression, purpose restrictions, and access controls as the report exporter. A minimum cohort threshold is a technical safeguard, not proof of LGPD compliance; privacy/legal review must validate thresholds and re-identification risk before commercial use. It must not claim anonymization where data is merely pseudonymized or could reasonably be re-identified.

When reading a report, the Copilot must preserve its scope and caveats: distinguish observed results from projections, show the reporting period and data freshness, identify sample limitations, and never generalize beyond what the aggregate data supports.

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
