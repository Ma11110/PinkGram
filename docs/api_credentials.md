# PinkGram - Telegram API Credentials / مفاتيح API الخاصة بـ Telegram

> **Heads up / تنبيه:** AyuGram ships with the *official Telegram Desktop* keys.
> For your own branded build (`PinkGram`) you **must** register your own
> application and use your own keys.

## How to get your keys (English)

1. Open **https://my.telegram.org** and log in with your Telegram account.
2. Choose **API development tools**.
3. Fill in the form: *App title* = `PinkGram`, *Short name* = `PinkGram`,
   *Platform* = Other, *URL* can be empty.
4. You will see **App api_id** (a number) and **App api_hash** (a hex string).
5. Either edit `Telegram/build/pinkgram_api_keys.bat` and run it, or pass
   them straight to CMake:
   `configure.bat x64 -D TDESKTOP_API_ID=<id> -D TDESKTOP_API_HASH=<hash>`

## كيفية الحصول على المفاتيح (العربية)

1. افتح **https://my.telegram.org** وسجّل الدخول بحسابك في تيليجرام.
2. اختر **API development tools**.
3. املأ النموذج: *App title* = `PinkGram` و *Short name* = `PinkGram`،
   واختر *Platform* = Other، وحقل *URL* يمكن تركه فارغًا.
4. ستظهر لك قيمتان: **App api_id** (رقم) و **App api_hash** (نص رقمي سداسي عشري).
5. ضعهما في ملف `Telegram\build\pinkgram_api_keys.bat` ثم شغّله، أو مرّرهما
   مباشرة عند تهيئة البناء:
   `configure.bat x64 -D TDESKTOP_API_ID=<id> -D TDESKTOP_API_HASH=<hash>`

> لا يمكن بناء التطبيق بدون مفاتيح صحيحة (يوجد `#error` في config.h يوقف البناء).
