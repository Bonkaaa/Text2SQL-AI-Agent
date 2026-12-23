# G6-G05 Code Review Rounds

- **Skill**: `.agents/skills/requesting-code-review/SKILL.md` (`code-reviewer.md`)
- **Subagent**: `g05-code-reviewer` (read-only, `EnableWriteTools: false`, `EnableSubagentTools: false`, `EnableMCPTools: false`)
- **Conversation ID**: `ab3d67bb-c6fc-4f94-a1ad-b081d4ea12e7`
- **Model Note**: User requested `carbon med`; `invoke_subagent` tool schema only exposes `inherit | flash_lite | flash | pro` (no dedicated `carbon med` option), so `Model: "pro"` was used and is disclosed here.

---

## Round 1 — 2026-12-17T03:48:27Z (APPROVED)

### Strengths
- **Strict G05 handoff & scope adherence**: Changes are confined to `src/frontend/components/layout/AppSidebar.tsx#L226-L255`, `src/frontend/app/(auth)/login/page.tsx#L141-L176`, `src/frontend/components/layout/__tests__/AppSidebar.test.tsx#L21-L173`, and `src/frontend/app/(auth)/login/__tests__/login.test.tsx#L65-L79`. `SidebarProfile` preserves the disclosure pattern (`aria-label`, `aria-expanded`, `aria-controls="app-sidebar-profile-menu"`, trigger focus retention, natural Tab order to `/settings` and Sign out, and redirect to `/login`) without introducing unrequested Escape handlers, focus traps, or dialog semantics.
- **Valid HTML & single responsive trigger**: Consolidating the split collapsed/desktop markup into one `<button type="button">` with nested `<span>` phrasing elements and `<MoreHorizontal aria-hidden="true" />` eliminates invalid/duplicate triggers while ensuring the `34px x 34px` profile trigger stays visible and accessible at `<768px` (360px mobile) and when collapsed, expanding to `md:h-auto md:w-full` with `min-w-0 flex-1` truncation on desktop.
- **Stacking & clipping safety on 360px**: In `src/frontend/app/(app)/layout.tsx#L18-L24` and `src/frontend/components/layout/AppHeader.tsx#L44-L46`, `<aside>` (`z-20`, no `overflow-hidden`) paints above non-chat `AppHeader` (`z-10`) and `<main>`, allowing `#app-sidebar-profile-menu` (`absolute bottom-12 left-0 z-30 w-48`) to extend from `12px` to `204px` horizontally without clipping inside the `360px` viewport.
- **Verified Tailwind contrast token resolution**: Switching the fixed `bg-slate-950` panel tokens from `bg-emerald`/`text-emerald` and `text-slate-500` to `bg-emerald-400`, `text-emerald-400` (`#34d399`, ~9.8:1 on `#0a1022`), and `text-slate-400` (`#94a3b8`, ~7.55:1 on `#070d1f`) resolves the WCAG 2.1 AA contrast failures while leaving right-panel theme-adaptive tokens (`bg-emerald-soft text-emerald`) intact.
- **Focused unit test coverage**: Covers `/overview`, `/analyses`, `/sql`, collapsed sidebar states, and `/login` token & form-control guards.

### Issues

#### Critical (Must Fix)
- None.

#### Important (Should Fix)
- None.

#### Minor (Nice to Have)
- Desktop WCAG 2.1 SC 2.5.3 (Label in Name) trade-off on the consolidated button (`aria-label={t("nav.accountMenu")}` replaces visible `user.name`; constrained by Handoff G05 keeping `aria-label`).
- Empty/whitespace `user.name` `initials` fallback (`""` on guest fallback).
- jsdom test boundaries (non-evaluation of `md:` media queries and Enter/Space on native button; covered by Chrome CDP run) and decorative pulse dot lacking `aria-hidden="true"`.

### Recommendations (Non-Blocking Follow-ups for Codex Triage)
1. Consider `aria-label` Label-in-Name refinement in a future Gate 6 cleanup if allowed beyond exact string constraint.
2. Harden `initials` in `AppSidebar.tsx` with `.trim().split(/\s+/).filter(Boolean)` + fallback.
3. Consider changing `h-screen` to `h-dvh` on `<aside>` in `AppSidebar.tsx` in a follow-up layout task.

### Declined to judge
- Absence of Escape-key dismissal, outside-click closing, focus return, `role="dialog"`/`role="menu"`, or focus trapping on `#app-sidebar-profile-menu` — Explicitly prohibited by Handoff G05 constraints.
- Pre-existing G0-C06 diff items in `AppSidebar.tsx#L33-L136` and non-G05 sections of `login/page.tsx` — Outside G05 change scope.
- Missing `aria-current="page"` and `aria-hidden` on `dataNavItems` and `HelpCircle` — Pre-existing navigation code outside G05 `SidebarProfile` scope.
- `<aside>` using `h-screen` inside `h-dvh overflow-hidden` shell — Pre-existing container sizing outside G05 scope.
- `animate-in fade-in zoom-in-95` classes on `#app-sidebar-profile-menu` and omission of `user.name` inside dropdown header — Pre-existing menu markup outside G05 scope.
- `bg-primary/20` and `bg-emerald/10` opacity modifiers on decorative blur glows — Pre-existing decorative background styling outside G05 text-contrast scope.

### Assessment
- **Ready to merge?** Yes
- **Reasoning:** Both G05 fixes cleanly resolve F-G04-02 and F-G04-09 within the strict handoff scope, producing valid accessible HTML inside the single responsive `SidebarProfile` disclosure button and verified high-contrast Tailwind v3 tokens on the dark login panel without regressions or layout/theme side effects.
