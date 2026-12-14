# جهت طراحی ILearn

## دفتر فنی

کاربر طرح یکپارچهٔ دفتر فنی را تأیید کرد. رنگ زمینه `#151916` است، نعنا `#C4EDC8` اقدام اصلی و وضعیت فعال را مشخص می‌کند و کاغذ `#EAE0C9` به محتوای مرجع اختصاص دارد. قلم فارسی و نشان فعلی حفظ شده‌اند. شناسهٔ فصل و کد با قلم تک‌عرض نمایش داده می‌شوند.

انرژی ۲، ریتم ۲، حرکت ۱. برگهٔ فصل «امروز» از فعالیت واقعیِ برنامه می‌آید. اگر مرحله خواندن درس باشد و متن آن نمونهٔ کد داشته باشد، سه خط از همان نمونه نشان داده می‌شود. در معارفهٔ فصل، آزمایشگاه عملی (PRIMM)، مرور و شبیه‌ساز مصاحبه، برگه عنوان و هدف فصل را نشان می‌دهد. نقش برگهٔ روشن در درس «اشتباه رایج» و در شبیه‌ساز مصاحبه «سناریوی مصاحبه و معیارهای پاسخ» است.

ناوبری اصلی در ستون سمت راست است و در موبایل با دکمه باز می‌شود. متن درس، کد، پاسخ، شبیه‌ساز مصاحبه و بازخورد فاصله و سطح جدا دارند. معرفی و حساب از همان زبان بصری استفاده می‌کنند.

توکن‌های رنگ و تایپوگرافی طرح تأییدشده در `ILearn.Presentation/wwwroot/styles/foundation.css`، ناوبری و پوسته در `workspace.css`، سبک آموزشگاه و شبیه‌ساز در `academy.css` و گفت‌وگوی مربی در `tutor-chat.css` نگهداری می‌شوند.

## کارگاه شبانه

زمینهٔ زغالی `#151A19`، سطح کار `#1D2422`، متن `#F1F5F1`، متن فرعی `#B8C6BF` و سبز نعنایی `#8DE0BC` برای اقدام و انتخاب. کهربایی برای فوکوس و هلویی برای خطا. فارسی با ایران‌سنس محلی، کد با قلم monospace. گوشهٔ ملایم روی کنترل‌ها و سطح‌ها و بدون حرکت تزئینی.

ENERGY 1 / RHYTHM 2 / MOTION 1. متن فارسی و شناسهٔ واقعی فصل‌ها (`CSJ00..CSJ26` و `RAJ00..RAJ24`) لحن رابط را می‌سازند. فاصلهٔ بیشتر بین ناوبری و محتوا مرز وظیفه را روشن می‌کند. تنها فعالیت بعدی روی «امروز» سطح برجسته می‌گیرد و شبیه‌ساز مصاحبه با ویرایشگر تک‌ستونه و قفل کتاب‌باز (Closed-Book) ترتیب خواندن و پاسخ‌دهی را حفظ می‌کند.

### مرجع هر بخش

| بخش | اصل الهام و کاربرد در ILearn |
| --- | --- |
| معرفی و ناوبری | تیتر درشت، مسیر واضح به اقدام اصلی (`/study`) و منوی ثابت سمت راست در دسکتاپ. |
| امروز، مسیرها، تقویم و پیشرفت | نمایش گام بعد با یک اقدام برجسته، فهرست فصل با شناسهٔ واقعی، تقویم شمسی، حالت تایم اضطراری و پیشرفت تسلط. |
| معارفه، درس و آزمایشگاه عملی (PRIMM) | عرض خواندن کنترل‌شده، ریتم تایپوگرافی، معارفهٔ فصل (`ChapterBriefing`)، آزمایشگاه عملی روی مخزن `ShopCore` با دروازهٔ قفل‌شدهٔ `PRIMM Predict` و ذخیرهٔ چک‌پوینت. |
| ماتریس مسیر، Test-Out و شبیه‌ساز مصاحبه | ماتریس خوداظهاری آغاز دوره (بدون سؤال چهارگزینه‌ای)، عبور سریع `Test-Out`، شبیه‌ساز مصاحبهٔ بسته‌کتاب به‌همراه Rubric آفلاین/آنلاین، بازتوزیع جبرانی و Blind Mock. |
| حساب، تنظیمات AI و مربی | فرم با عرض ثابتِ خواندن و تنظیمات چندارائه‌دهنده (OpenRouter / Custom API / Ollama). گفت‌وگوی چندرشته‌ای مربی در `<dialog>` بومی (`tutor-chat.css`). |

## سابقهٔ طراحی

User direction: minimal Persian UI, one page, fixed dark theme, reusable controls, no decorative animation. The approved plan keeps a mild pixel treatment and uses local IranSans fonts.

ENERGY 1 / RHYTHM 1 / MOTION 1.

- Android reuses the same Razor controls, fonts and palette. First launch asks only for a local name and character. The player band distinguishes local saves from AI requests that need internet. Reference answers and personal completion stay available offline. Keyboard resize, system text scaling, Back navigation and Android's document picker follow platform behavior; no decorative motion is added.
- Clean Architecture pass removed the deprecated Reference Archive, Code Room, standalone Interview Bank, and legacy redirect routes (`/code-room`, `/interview`, `/lobby`), leaving only the pure reverse-engineered Core interview-driven courses (`csharp-core` and `rest-api-core`: 52 chapters `CSJ00..CSJ26` and `RAJ00..RAJ24`), unified under `/study` and `/profile`.
