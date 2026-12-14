# Browser verification and anti-slop gate

Active **Web** browser and security E2E checks live in `tests/e2e/` (`ACTIVE_PLATFORM=web` / `ANDROID_FROZEN=true`):

- `tests/e2e/curriculum-web.cjs`: verifies live PostgreSQL-backed core study sessions (`CSJ00`), removed legacy route `404`/`NotFound` links to `/study`, saved progress (`DailyMinutes = 30`), PRIMM lab drafts, and live cache refresh after DB updates.
- `tests/e2e/curriculum-offline.cjs`: verifies IndexedDB persistence, backup/restore over corrupted state, Closed-Book Coding Interview Simulator, PRIMM `PracticalLab` persistence, and removed route `<NotFound>`.
- `tests/e2e/job-ready-core-track.cjs`: verifies zero-MCQ Self-Check Placement Matrix, Modular v4 (`ChapterBriefing`, `PracticalLab` PRIMM gate on `ShopCore`, draft auto-flush, optional lab pause), Closed-Book Coding Interview Simulator, Test-Out pass with/without prerequisite skip, append-only attempt history, Blind Mock Interview, legacy profile migration, and live Docker `/login` + `404` checks.
- `tests/e2e/study-access-and-planning.cjs`, `tests/e2e/emergency-calendar-bonus.cjs`, `tests/e2e/settings-and-chat.cjs`, `tests/e2e/ai-settings.cjs`: verify daily schedule projection, Emergency Mode, Shamsi calendar, bonus XP, OpenRouter/Custom/Ollama settings, and multi-thread AI Tutor dialog.
- `tests/e2e/academy-layout.cjs`, `tests/e2e/night-workshop.cjs`, `tests/e2e/layout-checks.cjs`: verify responsive layout across all 53 chapters / 127 teaching sections at `320px` and `1366px` without horizontal overflow, plus contrast pairs and font loading.
- `tests/e2e/security-web.cjs`, `tests/e2e/security-linux.cjs`: isolated HTTPS QA host and hardened Linux container security scripts (require dedicated pre-seeded QA stacks).
- `tests/e2e/offline-server.cjs`, `tests/e2e/test-smtp.cjs`: local static server and SMTP test fixtures.

Automated C# database, persistence, security, and Clean Architecture checks live in `ILearn.Tests` (`Architecture/`, `Identity/`, `Curriculum/`, `Learning/`, `Assessment/`, `AiTutor/`, `Presentation/`, `Infrastructure/`).

## Verification commands & UI quality gate

- **Web solution build & tests (PostgreSQL, Domain/Application, Persistence, Security, Architecture):**

```powershell
dotnet build ILearn.Web.slnx --no-restore -warnaserror -m:1
dotnet test ILearn.Web.slnx --no-build -m:1
```

- **Web & shared-Presentation Playwright E2E scripts (after publishing `artifacts/curriculum-web-app/` and `artifacts/offline/`):**

```powershell
node tests/e2e/curriculum-web.cjs
node tests/e2e/curriculum-offline.cjs
node tests/e2e/job-ready-core-track.cjs
node tests/e2e/study-access-and-planning.cjs
node tests/e2e/emergency-calendar-bonus.cjs
node tests/e2e/settings-and-chat.cjs
node tests/e2e/ai-settings.cjs
node tests/e2e/academy-layout.cjs
node tests/e2e/night-workshop.cjs
```

- **UI & behavior invariants:**
  - Active Core tracks: `dev-foundations` (`1ch / 4s / 2l / 1iv`), `csharp-core` (`CSJ00..CSJ26`, `27ch / 65s / 79l / 71iv`), `rest-api-core` (`RAJ00..RAJ24`, `25ch / 58s / 55l / 65iv`); total `53` chapters, `127` sessions, `136` PRIMM labs, `137` interview scenarios, `0` MCQs.
  - Zero horizontal overflow (`document.scrollWidth <= window.innerWidth`) across `320px` and `1366px` viewports across all 127 active teaching sections.
  - Zero uncaught browser console/page errors and zero raw Markdown leakage in rendered content.
  - Removed routes (`/code-room`, `/interview`, `/lobby`) return HTTP `404` / `<NotFound>` with direct links to `/study`.
  - Android scripts and builds remain frozen and out of scope until explicitly re-enabled.
