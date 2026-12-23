# Phase 8 — Account, schema and admin conveniences

Date: 2026-11-17

## Goal

Add small account and data conveniences while keeping the chat workspace as the
main entry point and preserving the current QueryPilot visual language. The
former HTML is a layout reference only.

## Implementation order

1. **Account settings.** Save a user's display name through the authenticated
   account API. Change passwords only after verifying the current password,
   increment a stored password version to invalidate existing tokens, and send
   the user back to sign-in. Shared demo personas cannot change their name or
   password. Keep the existing language preference control.
2. **DuckDB data dictionary.** Read the live TPC-H columns and types from
   DuckDB's `information_schema`, combine those with the existing business
   descriptions and modeled key relationships, and mark columns restricted
   for the current role. Keep table and column search. Refresh from DuckDB and
   let “Ask about this table” prefill a chat question for the user to review.
3. **In-app notifications.** Persist per-account query-result, clarification,
   approval, error and account-change activity in the application database.
   Create activity in the same database transaction as its source action and
   prevent duplicate events during turn recovery. Display the 20 latest items,
   unread count, mark-through-latest action, and links back to a conversation.
   Poll on open and every 30 seconds while the page is visible. Retain existing
   workspace toasts.
4. **Admin dashboard.** Build a compact operational dashboard from the audit
   JSONL stream and application database counts. Include total audit events,
   success rate, successful-event average execution time, bytes scanned,
   pending approvals, accounts, conversations, a seven-day UTC activity chart,
   and status counts. Label totals as audit events. Require Admin at both the
   dashboard UI and API, including the legacy query-metrics API.

## Interfaces and data

- Add account-profile update and password-change request handling under
  `/api/v1/auth/me` and `/api/v1/auth/me/password`.
- Add `/api/v1/data-dictionary`, `/api/v1/notifications`, and
  `/api/v1/notifications/read`.
- Make `/api/v1/dashboard/stats` and `/api/v1/query/metrics` Admin-only.
- Add one user-owned activity table and a backward-compatible defaulted
  password-version column. Create/upgrade schema during existing DB startup.
- Reuse the current DuckDB connector, TPC-H catalog, auth context, sidebar,
  header, and page styling. Add English and Vietnamese labels.

## Verification

- Test name persistence, wrong-current-password rejection, token invalidation,
  demo-account restrictions, and existing-DB upgrade/idempotent startup.
- Compare dictionary output with all eight live DuckDB tables, including
  DATE/DECIMAL types, nullable fields, analyst restrictions, search and refresh.
- Verify notification ownership, unread behavior, deep-link behavior, and
  duplicate prevention across turn recovery.
- Verify dashboard metrics against seeded audit events and ensure Analyst gets
  403 from both stats APIs.
- Run targeted backend and frontend tests, Ruff, TypeScript, and update graphify.

## Defaults

- Notifications cover chat outcomes and account changes. Routine conversation
  create, rename and delete actions do not create bell items.
- Demo-persona names remain fixed because those accounts are shared.
- Statistics use UTC and describe audit events, since one user question can
  produce more than one pipeline audit event.

## Implementation and verification status

All four work areas are implemented in the existing application UI. Verification
completed on 2026-11-17:

- Backend feature tests: **6 passed**.
- Focused frontend feature tests: **11 passed** across the dashboard, schema,
  settings, inbox bell and workspace notification components.
- TypeScript check and repository Ruff check: **passed**.
- `graphify update .`: **completed**.
- Full frontend suite: **92 passed, 35 failed**. The failing suites include
  legacy assertions that expect English labels while the app defaults to
  Vietnamese, plus dashboard smoke coverage that predates the Admin-only
  requirement. The focused Phase 8 frontend tests pass.
