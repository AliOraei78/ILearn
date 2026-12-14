# ShopCore — مخزن آمادهٔ اجرای آزمایش‌های PRIMM

این مخزن به‌صورت **بدون اصطکاک (Zero-Friction)** آماده شده است تا هر آزمایشگاه را مستقیم روی `.NET 10` اجرا کنی:

- **آزمایشگاه‌های سینتکسی، دامنه، حافظه، هم‌زمانی و WebAPI (`TestServer` / `.ToQueryString()`):** بدون نیاز به Docker، PostgreSQL یا Redis با یک دستور اجرا می‌شوند:
  ```bash
  dotnet test tests/ShopCore.Tests --filter <InitialTestsName>
  ```
- **تست‌های اختیاری پایگاه‌دادهٔ زنده (`PostgresLive`):** فقط در صورت نیاز به تست یکپارچگی زنده با PostgreSQL 18، دستور `docker compose up -d` را اجرا کن.
