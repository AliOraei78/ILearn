# iLearn project instructions

## Platform Scope Flag (WEB-ONLY · ANDROID FROZEN)
- `ACTIVE_PLATFORM=web` | `ANDROID_FROZEN=true` (machine-readable source of truth: `.ilearn-scope.json` and `Directory.Build.props`).
- **CRITICAL SCOPE RULE:** Android is **permanently frozen and out of scope** until the user explicitly requests re-enabling it.
- In every future task and conversation:
  - **DO NOT inspect, read, search, audit, build, test, or modify** `ILearn.Android/**`, `.tools/android/**`, `tests/e2e/android-offline.cjs`, or `tests/e2e/security-android.cjs`.
  - Use `ILearn.Web.slnx` as the default solution for building and testing web changes (`ILearn.Offline` is `frozen-compile-compat-only` — only keep DI signatures compiling if needed; do not add mobile features or run Android/APK checks).
  - Restrict E2E and Docker checks strictly to the **Web + PostgreSQL** host (`ILearn`, `compose.yaml`).

## Multi-step workflow rule
Before executing a multistep iLearn request, read and apply the global `$smartswtch` skill if it is installed.
