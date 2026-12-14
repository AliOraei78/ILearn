# Browser verification and anti-slop gate

Active browser and security E2E checks live in `tests/e2e/`:

- `tests/e2e/curriculum-web.cjs`: verifies live PostgreSQL-backed core study sessions (`CSJ00`), removed legacy route `404`/`NotFound` links to `/study`, saved progress, and live cache refresh after DB updates.
- `tests/e2e/curriculum-offline.cjs`: verifies offline WASM/IndexedDB study session persistence, Closed-Book Coding Interview Simulator, PRIMM `PracticalLab` persistence, backup/restore, and removed route `<NotFound>`.
- `tests/e2e/job-ready-core-track.cjs`: verifies zero-MCQ Self-Check Placement Matrix, Modular v4 (`ChapterBriefing`, `PracticalLab` PRIMM gate on `ShopCore`, draft auto-flush on leave, optional lab pause keeping `Review` stage), Closed-Book Coding Interview Simulator, Test-Out pass with/without prerequisite skip, Append-Only attempt history, Blind Mock Interview, and unknown legacy-profile pruning (`csharp-core` / `rest-api-core`).
- `tests/e2e/study-access-and-planning.cjs`, `tests/e2e/emergency-calendar-bonus.cjs`, `tests/e2e/settings-and-chat.cjs`, `tests/e2e/ai-settings.cjs`: verify daily schedule projection, Emergency Mode, Shamsi calendar, bonus XP, OpenRouter/Custom/Ollama settings, and multi-thread AI Tutor dialog.
- `tests/e2e/academy-layout.cjs`, `tests/e2e/night-workshop.cjs`, `tests/e2e/layout-checks.cjs`: verify responsive layout across all 52 chapters and active teaching sessions without horizontal overflow.
- `tests/e2e/security-web.cjs`, `tests/e2e/security-linux.cjs`, `tests/e2e/security-android.cjs`: security checks against isolated test hosts and builds.
- `tests/e2e/offline-server.cjs`, `tests/e2e/test-smtp.cjs`: local static server and SMTP test fixtures.

Automated C# database, persistence, security, and Clean Architecture checks live in `ILearn.Tests` (`dotnet test ILearn.Tests/ILearn.Tests.csproj`).

## Verification commands & UI quality gate

- **C# solution tests (PostgreSQL, Domain/Application, Persistence, Security, Clean Architecture):**

```powershell
dotnet build ILearn.slnx -p:UsingBrowserRuntimeWorkload=false --nologo
dotnet test ILearn.Tests/ILearn.Tests.csproj --no-build --nologo
```

- **Offline, layout, and PostgreSQL web Playwright E2E scripts (after publishing `artifacts/offline/`):**

```powershell
node tests/e2e/curriculum-offline.cjs
node tests/e2e/curriculum-web.cjs
node tests/e2e/job-ready-core-track.cjs
node tests/e2e/study-access-and-planning.cjs
node tests/e2e/emergency-calendar-bonus.cjs
node tests/e2e/settings-and-chat.cjs
node tests/e2e/ai-settings.cjs
node tests/e2e/academy-layout.cjs
node tests/e2e/night-workshop.cjs
```

- **Isolated security scripts (`docs/SECURITY.md`):** `tests/e2e/security-web.cjs`, `tests/e2e/security-linux.cjs`, and `tests/e2e/security-android.cjs` target isolated local HTTPS hosts, hardened Linux containers, and the dedicated QA Android emulator respectively (no production credentials or live provider calls).
- **UI & behavior invariants:**
  - Pure reverse-engineered Core tracks (`csharp-core` `CSJ00..CSJ26`, `rest-api-core` `RAJ00..RAJ24`; `52` chapters, `123` sessions, `134` PRIMM labs, `136` interviews; Modular v4 `ChapterBriefing` + `PracticalLab` PRIMM/`ShopCore` + Closed-Book Interview Rubric).
  - Zero horizontal overflow (`document.scrollWidth <= window.innerWidth`) across `320px` and `1366px` viewports across all active teaching sections.
  - Zero uncaught browser console/page errors and zero raw Markdown leakage in rendered content.
  - Removed routes (`/code-room`, `/interview`, `/lobby`) return HTTP `404` / `<NotFound>` with direct navigation links to `/study`.
  - Native HTML controls, RTL Persian prose layout with LTR monospace code blocks, fixed theme, accessible focus outlines, and gitignored output reports under `artifacts/`.
