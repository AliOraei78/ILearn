# جهت طراحی ILearn

## دفتر فنی

کاربر طرح یکپارچهٔ دفتر فنی را تأیید کرد. رنگ زمینه `#151916` است، نعنا `#C4EDC8` اقدام اصلی و وضعیت فعال را مشخص می‌کند و کاغذ `#EAE0C9` به محتوای مرجع اختصاص دارد. قلم فارسی و نشان فعلی حفظ شده‌اند. شناسهٔ فصل و کد با قلم تک‌عرض نمایش داده می‌شوند.

انرژی ۲، ریتم ۲، حرکت ۱. برگهٔ فصل «امروز» از فعالیت واقعیِ برنامه می‌آید. اگر مرحله خواندن درس باشد و متن آن نمونهٔ کد داشته باشد، سه خط از همان نمونه نشان داده می‌شود. در تمرین و ارزیابی، برگه عنوان و هدف فصل را نشان می‌دهد. مقدار بودجه و پیشرفت از دادهٔ بازیکن می‌آید. نقش برگهٔ روشن در درس «اشتباه رایج»، در کُد روم «صورت مسئله»، و در مصاحبه «سؤال» است.

ناوبری اصلی در ستون سمت راست است و در موبایل با دکمه باز می‌شود. متن درس، كد، پاسخ و بازخورد فاصله و سطح جدا دارند. معرفی و حساب از همان زبان بصری استفاده می‌کنند. سرویس‌های داوری، مراحل مطالعه و ذخیرهٔ قبلی از قراردادهای موجود استفاده می‌کنند.

توکن‌های رنگ و تایپوگرافی طرح تأییدشده در `ILearn.Presentation/wwwroot/styles/foundation.css` نگهداری می‌شوند.

## کارگاه شبانهٔ اولیه

چهار گزینه بررسی شدند. کارگاه شبانه با زغالی و نعنا، دفتر مطالعه با کاغذ کرم و زیتونی، اطلس یادگیری با سرمه‌ای و آبی، و میز مصاحبه با خاکستری روشن و بنفش. کاربر کارگاه شبانه را برای وب و نسخهٔ آفلاین انتخاب کرد.

زمینهٔ زغالی `#151A19`، سطح کار `#1D2422`، متن `#F1F5F1`، متن فرعی `#B8C6BF` و سبز نعنایی `#8DE0BC` برای اقدام و انتخاب. کهربایی برای فوکوس و هلویی برای خطا. فارسی با ایران‌سنس محلی، کد با قلم monospace. گوشهٔ ملایم روی کنترل‌ها و سطح‌ها و بدون حرکت تزئینی.

ENERGY 1 / RHYTHM 2 / MOTION 1. متن فارسی و شناسهٔ واقعی فصل‌ها لحن رابط را می‌سازند. فاصلهٔ بیشتر بین ناوبری و محتوا مرز وظیفه را روشن می‌کند. تنها فعالیت بعدی روی «امروز» سطح برجسته می‌گیرد. دو ستون کُد روم برای تطبیق هم‌زمان مسئله و پاسخ‌اند و تک‌ستون مصاحبه ترتیب خواندن و نوشتن را حفظ می‌کند.

### مرجع هر بخش

| بخش | اصل الهام و کاربرد در ILearn |
| --- | --- |
| معرفی و ناوبری | تیتر درشت، مسیر واضح به اقدام اصلی و منوی ثابت سمت راست در دسکتاپ. فهرست واقعی مسیرها در معرفی، محتوای در دسترس را نشان می‌دهد. [Recent](https://recent.design/websites) · [Lapa Ninja](https://www.lapa.ninja/category/education/) |
| امروز، مسیرها و پیشرفت | نمایش گام بعد با یک اقدام برجسته، فهرست فصل با شناسهٔ واقعی، نمایش زمان و تسلط با متن قابل خواندن. [Collect UI](https://collectui.com/designs/progress-bar-ui-design-inspiration) · [Refero](https://refero.design/) |
| درس و ارزیابی | عرض خواندن کنترل‌شده، ریتم تایپوگرافی، فهرست بخش‌ها و سطح مستقل برای کد و تمرین. [Siteinspire](https://www.siteinspire.com/) · [Minimal Gallery](https://minimal.gallery/tag/education/) |
| کُد روم و مصاحبه | ابزار انتخاب بالای کاربرگ، دو ستون برای کُد روم در پنجرهٔ عریض، یک ستون برای خواندن سؤال و نوشتن پاسخ مصاحبه. پاسخ مرجع و منابع در بخش‌های بازشونده می‌مانند. [Refero](https://refero.design/) |
| حساب و مربی | فرم با عرض ثابتِ خواندن و اقدام اصلی مشخص. گفت‌وگوی مربی با پیام‌های متمایز، کادر نوشتن و وضعیت واضح، در dialog بومی. [Refero](https://refero.design/) |

Collect UI مستقیماً گالری را در دسترس نگذاشت. از دسته‌بندی پیشرفت و نمونه‌های قابل دسترس در منابع دیگر برای مطالعهٔ الگو استفاده شد. ترکیب‌بندی، نشانه‌ها، رنگ‌ها و متن رابط از نیازهای ILearn می‌آیند.

### نقشهٔ پیاده‌سازی اتمیک

| گام | تغییر | معیار پذیرش |
| --- | --- | --- |
| ۱. پایه | پالت معنایی در Presentation. قلم محلی، واحد نسبی، فاصله، گوشه، فوکوس، کنترل بومی و حالت خطا از همین پایه. | تم تیره روی دو میزبان و در بارگذاری اولیهٔ آفلاین. خوانایی متن اصلی و فرعی حداقل ۴٫۵ به ۱. وضعیت انتخاب با متن یا نشانهٔ جدا از رنگ. |
| ۲. پوسته | نوار کاربر، منوی سه‌بخشی و نشانگر بخش فعلی. انتقال کنترل و رفتار منو به مؤلفهٔ مستقل. | مسیرهای مستقیم و بازگشت مرورگر کار کنند. منوی موبایل با Escape بسته شود و فوکوس برگردد. کنترل‌ها حداقل ۴۴ پیکسل. |
| ۳. آموزشگاه | نشانگر تب، کارت اقدام اول، سه مقدار زمانی بر پایهٔ دادهٔ موجود، فهرست فصل خطی، صفحهٔ درس با عرض خواندن و فهرست بخش‌ها. تقویم، پیشرفت و فرم برنامه از همان پالت. | جریان تنظیم، شروع، ادامه، ذخیره و خواندن آزاد به همان قراردادها وصل باشد. زمان، عنوان و وضعیت واقعی بمانند. |
| ۴. محیط تمرین | ابزارهای فیلتر، متن مسئله، سطح تیرهٔ کد و ویرایشگر. کُد روم با ستون مسئله و پاسخ. مصاحبه با ترتیب سؤال، پاسخ، بازخورد و منابع. | پایداری فیلتر و پیش‌نویس، ورود متن RTL، ورود کد LTR و پیمایش با کیبورد. |
| ۵. صفحه‌های پشتیبان | معرفی، حساب‌های وب، ساخت پروفایل آفلاین، مربی و پیام‌های خطا. | هویت مشترک در مسیرهای عادی و بازیابی. فوکوس و Escape مربی. قلم و فایل‌های UI در بستهٔ آفلاین. |
| ۶. معماری | انتقال فایل‌های مشترک به مالک آن‌ها یعنی Presentation. تفکیک CSS پایه، پوسته و قابلیت‌ها. میزبان‌ها ورودی، ثبت سرویس‌ها و تفاوت‌های میزبان را نگه دارند. | میزبان آفلاین برای فایل‌های رابط به مسیر پروژهٔ وب وصل نباشد. بسته‌های Release منابع مشترک را منتشر کنند. وابستگی Presentation به لایهٔ Application محدود بماند. |
| ۷. پذیرش | ساخت Release، آزمون‌های .NET، جریان‌های مرورگر، تصاویر دسکتاپ و موبایل و بازبینی مقایسه‌ای. رفع هر مشکل پیدا شده و اجرای دوبارهٔ آزمون مربوط. | وب و آفلاین روی عرض‌های کوچک، دسکتاپ و متن ۲۰۰٪ بدون سرریز صفحه. گزارش نتایج و محدودیت‌های واقعی. |

## سابقهٔ طراحی

User direction: minimal Persian UI, one page, fixed dark theme, reusable controls, no decorative animation. The approved plan keeps a mild pixel treatment and uses local IranSans fonts.

ENERGY 1 / RHYTHM 1 / MOTION 1.

- Android reuses the same Razor controls, fonts and palette. First launch asks only for a local name and character. The player band distinguishes local saves from AI requests that need internet. Reference answers and personal completion stay available offline. Keyboard resize, system text scaling, Back navigation and Android's document picker follow platform behavior; no decorative motion is added.

- On phones, interview question position has its own row above equally sized previous/next controls. This keeps the two navigation actions balanced when the count and labels cannot share a row; desktop keeps the existing inline navigation.

- The 2026-11-03 full-app pass keeps the same identity and 44px controls. Code line numbers appear only for code, and their type and gutter scale with text size; prose keeps its full writing width. Technology selectors use LTR text, and the selected exercise names its chapter and describes its selector for assistive technology. Answer-bearing grading criteria appear after submission so opening a criterion cannot solve a fresh attempt. Mobile navigation closes with Escape and restores focus. Native interactive routing makes pending-save guards cover links and browser history, while public/account pages retain static rendering. Recovery reloads the current URL. Group discovery closes its selection undo history; contradiction stage two uses its explicit return action. These changes protect reading, writing and predictable state without changing the palette or dials.

- The requested three-section sidebar and player band share the existing dark surface, teal selection border and square controls. The sidebar stays on the right on desktop and uses a labelled collapse button on phones. The code room separates the problem from the answer so both remain visible during editing; narrow screens stack them in reading order. The native textarea keeps indentation and line numbers without adding an editor dependency. Profile and interview questions reuse the same shell. Interview filters, question navigation and the RTL written-answer editor reuse existing controls; the reference answer and technical sources use disclosures so the current question and response stay the focus. Palette, typography and 1/1/1 dials stay unchanged.

- Lesson introductions use the page heading for the unit name and a separate preparation heading inside the work surface. Programmatic heading focus stays available to assistive technology without drawing an input-style outline or scrolling an introduction on load. Interactive keyboard focus keeps its visible outline. Selected dropdown text is repeated in a wrapping, described paragraph so long answers remain readable on phones and with enlarged text; output choices preserve their line breaks. Recovery links reuse the existing 44px button treatment. The palette, fonts and 1/1/1 dials stay unchanged.

- The full-app audit keeps the existing palette, fonts and pixel treatment. Phones and short landscape viewports use a native challenge selector to keep eight navigation buttons from burying the activity; desktop keeps the existing button navigation. Game choices reuse the existing grid and toolbar spacing. Selected borders retain their dimensions, avatars fit their grid cells, and account verification uses the same reading width as the other account forms. The title progress bar stays full after the only defined promotion, instead of promising an undefined next title.

- Account actions reflect the active session. The introduction offers lobby/profile actions after sign-in; expired editors retain text for copying and show a focused sign-in recovery action. Activity URLs preserve browser history and resume destinations. Reference answers open immediately, with model explanations requested separately. Invalid or incorrect answers use the error surface; incomplete input gives instructions without adding a review mistake.

- Chapter S08 uses the same numbered workspace, native controls and palette. Text labels on feature comparisons and deduction cells convey meaning independently of color. Fixed deduction columns wrap labels so the three-by-three puzzle fits phones without shrinking touch targets. No new identity assets or decorative motion are introduced.

- Account forms use a narrow 520px reading column. Secondary account actions are tactile square pixel controls with a functional portrait, key or back glyph and a short supporting line; raised/pressed edges distinguish actions without decorative animation. The remember option is a native checkbox in a full clickable row. Existing colors and 1/1/1 dials remain unchanged.

- The user requested a pixel brand mark: an open book with code brackets ties the logo to learning programming. It uses the existing teal, ink and light text palette, and links to the public introduction.
- The user explicitly requested RightPixel's exact email template. Its table composition, dark blue/green email palette, monospace wordmark and code box are retained; only the project branding changes to ILearn. This email-specific direction does not change the app's visual system.
- Introduction copy explains the real current game and offers account entry. The lobby is an ordered list of actual subjects; chapter navigation appears only after selecting a subject.
- Profile and lobby navigation remain native links, styled as the same square buttons as actions. A block-pixel portrait glyph identifies the profile control without introducing an icon dependency.

- Dark green surfaces (#141B19 and #1C2723) follow the user's approved palette for extended code practice.
- Light text (#E9EFE9), muted text (#B3C1B7) and teal (#79CDB4) distinguish reading, supporting information and primary actions.
- Bundled IranSans Regular and Bold follow the user's typography request; monospace is reserved for code.
- One column and one work surface keep focus on the current problem and reduce layout variants; dimensions, spacing and breakpoints stay unchanged.
- Numbered challenges form the identity motif and show real progress.
- Comfortable line spacing and 44px controls support reading and touch.
- Square contours and inset strokes repeat a mild pixel motif without custom controls or changes to hit areas.
- The exercise surface has a 4px hard shadow to mark the main work area; the primary action has a 2px hard shadow that presses down on activation.
- The progress bar uses the existing dimensions and square ends to match the pixel motif; radio buttons, checkboxes and dropdowns remain native controls.
- Disabled buttons use readable ink and dashed borders instead of faded text, keeping contrast and dimensions intact.
- The user requested RightPixel's pixel avatars. Reuse its Canvas rectangles at 64px with smoothing disabled; the avatar identifies the active save. No new logo is generated.
- The C# lobby presents R001 through R123 in eleven phases with a native phase selector and search. S01 through S10 remain in a separate archive with their existing progress. Counts derive from the loaded curriculum. All activities retain the numbered workspace, native controls, palette and 1/1/1 dials; no visual assets or motion are added. Multi-file references use named code blocks in the existing answer disclosure; long identifiers wrap on narrow screens.
- The header shows Level and title; its single progress bar measures the 200 XP to the defined promotion and stays full afterward. Total lifetime XP remains visible.
- Player identity and progression live in a separate full-width top band, above page titles and chapter navigation. A slightly darker existing surface and one bottom border separate account state from learning content; the same component is used on the profile page. Responsive rows keep the avatar, name and actions readable without fixing the band over the exercise.
- The introduction occupies the same work surface before challenges, keeping prerequisite reading separate without a new route.
- A 12px label gap protects readability around the input focus ring. Native dark controls keep implementation small.
