# PinkGram (بينك جرام)

نسخة مخصّصة من AyuGram Desktop مع هوية وردية/بنفسجية، مبنية على مشروعه
مفتوح المصدر، مع الحفاظ الكامل على رخصة GPL-3.0 وحقوق النشر الأصلية
وجميع مميزات AyuGram.

> **شكر وتقدير:** هذا المشروع قائم بالكامل على جهود فريق AyuGram
> (Radolyn Labs) وفريق Telegram Desktop الأصلي. شكرًا جزيلًا لهم على
> المصدر البرمجي الممتاز المُتاح برخصة GPL-3.0. صورة الأنمي اللطيفة
> (تميمة التطبيق) أُبقيت كما هي من عملهم.
>
> Upstream: <https://github.com/AyuGram/AyuGramDesktop> — License: GPL-3.0
> (ملف `LICENSE` الأصلي محفوظ في جذر المستودع دون أي تعديل).

---

## المميزات

جميع مميزات AyuGram محفوظة كما هي (وضع التخفي، سجل تعديل الرسائل،
حفظ الرسائل المحذوفة، التخصيصات الإضافية... إلخ)، بالإضافة إلى:

- **هوية وردية:** يبدأ التطبيق عند أول تشغيل بلون **وردي/بنفسجي**.
- **تغيير الألوان حسب رغبتك:** الإعدادات ← المظهر ← الألوان:
  8 ألوان جاهزة (الوردي والبنفسجي في المقدمة) + لون مخصص بالنتقاء الحر
  + خيار متابعة لون النظام + محرر ثيمات كامل + دعم الثيمات السحابية.
- **نظام تحديثات تحت سيطرتك:** يُبنى المحدّث مفعّلًا لكنه لا يفحص أي سيرفر
  حتى تضع سيرفر **أنت** تملكه (دليل كامل: `docs/update_system_ar.md`).

## ما الذي عُدِّل مقارنةً بـ AyuGram؟

| # | التعديل | الملفات المتأثرة |
|---|---------|------------------|
| 1 | إعادة تسمية العلامة: `AyuGram` إلى `PinkGram` (و`ayugram` إلى `pinkgram`) في الواجهة، ملفات البناء، الموارد، مسارات التثبيت وسلاسل اللغة | ~120 ملفًا نصيًا (`Telegram/CMakeLists.txt`، `Telegram/Resources/langs/lang.strings`، `Telegram/Resources/winrc/Telegram.rc`...) |
| 2 | اسم الملف التنفيذي أصبح `PinkGram.exe` | `Telegram/CMakeLists.txt` (`set(output_name ...)`) |
| 3 | لون وردي/بنفسجي افتراضي لأول تشغيل + ترتيب قوائم الألوان | `Telegram/SourceFiles/window/themes/window_themes_embedded.cpp` |
| 4 | سيرفر التحديثات أصبح نطاقًا وهميًا آمنًا `.invalid` مع تعليقات إرشادية | `Telegram/SourceFiles/storage/localstorage.cpp` |
| 5 | فقرة شكر ثنائية اللغة (عربي/إنجليزي) لفريق AyuGram في نافذة "حول التطبيق" | `Telegram/SourceFiles/boxes/about_box.cpp` |
| 6 | حذف زر قناة `@AyuGramReleases` من نافذة "حول التطبيق" | نفس الملف أعلاه |
| 7 | تعليقات إرشادية لملء `API_ID`/`API_HASH` + ملف مساعد | `Telegram/SourceFiles/config.h`، `Telegram/build/pinkgram_api_keys.bat`، `docs/api_credentials.md` |
| 8 | ملفات سطح المكتب لينكس: `com.ayugram.desktop.*` إلى `com.pinkgram.desktop.*` | `lib/xdg/` |
| 9 | توثيق عربي: التحديثات، النشر على GitHub، الحقوق | `docs/`، `README.md`، `CREDITS.md` |

**ما لم يُعدَّل عمدًا (لأسباب قانونية وتقنية):**

- ملف `LICENSE` (GPL-3.0) وملف `LEGAL` — محفوظان كما هما.
- كل ترويسات حقوق النشر مثل `Copyright @Radolyn`.
- روابط GitHub الرسمية لمشروع AyuGram (تظهر في نافذة "حول" كجزء من نسب العمل).
- كل عناوين `*.ayugram.one` (مثل خدمة الترجمة `translate.ayugram.one`)
  بقيت كما هي: خدمات المراجع تظل تشير للسيرفرات الأصلية ولا يُرسل أي طلب
  لنطاق `pinkgram.one` قد يملكه طرف آخر.
- صورة الأنمي (التميمة) وكل أيقونات التطبيق — كما هي من عمل AyuGram.
- مجلد الشيفرة الداخلي `Telegram/SourceFiles/ayu/` — اسم داخلي غير مرئي
  للمستخدم، وتغييره يقتضي تعديل مسارات `#include` في عشرات الملفات دون فائدة.

## مفاتيح API (إلزامية)

انظر `docs/api_credentials.md` ثم ضع مفاتيحك في
`Telegram/build/pinkgram_api_keys.bat` وشغّله. لا يمكن البناء بدونهما.

## بناء نسخة Windows (Release)

> **هذه الشجرة (Source_Code) جاهزة أصلًا**: كل المكتبات الفرعية الـ 38
> مضمّنة داخلها — لا تحتاج `git submodule` ولا `fetch_missing_submodules.py`
> إطلاقًا. الخطوات التالية مخصصة لمن يريد البدء من استنساخ AyuGram خام.

**المتطلبات:** ويندوز + Visual Studio 2026 (أحمال عمل C++ مع
MSVC v143 v14.44-17.14 + C++ MFC v14.44 + C++ ATL v14.44 +
Windows 11 SDK 10.0.26100.0) + Python 3.10+ + Git. المساحة المطلوبة
للتهيئة الأولى ~60GB والوقت 2-5 ساعات (مرة واحدة).

```bat
git clone --recursive https://github.com/AyuGram/AyuGramDesktop.git PinkGram
cd PinkGram
python pinkgram_rebrand.py --src .          :: أو استخدم هذه الشجرة الجاهزة
python fetch_missing_submodules.py           :: إن كانت الشجرة ناقصة
:: افتح "x64 Native Tools Command Prompt" ثم:
vcvars64.bat -vcvars_ver=14.44
cd Telegram\build\prepare
win.bat                                      :: تهيئة المكتبات (مرة واحدة)
cd ..\..
Telegram\build\pinkgram_api_keys.bat         :: بعد وضع مفاتيح API الخاصة بك
cd out
cmake --build . --config Release --target Telegram
:: الناتج: out\Release\PinkGram.exe
```

> ملاحظة: لا تمرّر خيار `DESKTOP_APP_DISABLE_AUTOUPDATE` — التحديث التلقائي
> **مفعّل** في PinkGram بنيةً حتى تستطيع دفع تحديثات لمستخدميك لاحقًا عبر
> سيرفرك (انظر `docs/update_system_ar.md`). وقبل إعداد سيرفرك، لا يفحص
> التطبيق شيئًا (النطاق الافتراضي `.invalid` آمن تمامًا).

## إرسال تحديثات للمستخدمين مستقبلًا

ملخص التشغيل (الشرح الكامل خطوة بخطوة في `docs/update_system_ar.md`):

1. ولّد مفاتيح Ed25519 الخاصة بك واستبدل ملفات `Telegram/Resources/update/`.
2. ضع عنوان سيرفرك مكان `https://update.pinkgram.invalid/`
   (موضعان في `localstorage.cpp`) وأعد البناء.
3. استضف ملف الاستجابة `/v2/current` وحزم `.tdup` الموقّعة على GitHub Pages.
4. عند كل إصدار: احزم، وقّع بمفاتيحك، وحدّث `current` — سيصل التحديث
   تلقائيًا لجميع المستخدمين بعد التحقق من التوقيع.

## النشر على GitHub

دليل كامل بالعربية: `docs/github_publish_ar.md`
(طريقة Fork + السكربت، أو نشر هذه الشجرة مباشرة).

## استكشاف الأخطاء

- **فشل prepare/win.bat:** تأكد من إصدار MSVC بالضبط (v14.44) وأن
  `vcvars64.bat -vcvars_ver=14.44` نجح قبل التشغيل.
- **المضاد للفيروسات يحذف الملف:** أضف مجلد `out` للاستثناءات.
- **مساحة/زمن:** التهيئة الأولى تنزّل Qt وتبنيه — مرة واحدة فقط.


## English summary

PinkGram is a GPL-3.0 fork of AyuGram Desktop (itself a Telegram Desktop
fork) with: full rebranding, the original cute anime mascot kept unchanged,
a default pink/violet accent on first launch (fully user-changeable in
Settings -> Appearance -> Colors), an enabled but safely-neutralized updater
(point it at your own server, see `docs/update_system_ar.md`), Arabic docs
for GitHub publishing, and all AyuGram features preserved.
