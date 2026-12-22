# نظام التحديثات في PinkGram — دليل النشر لصاحب التطبيق

هذا الدليل يشرح كيف تمنح نسختك قدرة **إرسال التحديثات للمستخدمين مستقبلًا**
عبر سيرفر تحديثات تملكه أنت (مثل GitHub Pages)، مع الحفاظ على التوقيع
الرقمي الذي يمنع أي طرف آخر من دفع تحديثات مزيفة.

## 1. كيف يعمل النظام (مختصر)

- التطبيق (إن لم يُبنَ بخيار تعطيل التحديث) يفحص دوريًا العنوان:
  `https://<سيرفرك>/v2/current`
- يستجيب الخادم بـ JSON مثل:

```json
{
  "win64": {
    "stable": {
      "released": 12000100,
      "link": "pinkgram-12000100-win64.tdup"
    }
  }
}
```

  المفتاح `win64` هو معرّف منصة ويندوز 64-بت (لمعرفة كل المعرّفات انظر
  `Core::Updates::TargetFromPlatformKey` في `Telegram/SourceFiles/core/update_verify.h`).
  `released` = رقم الإصدار الجديد، و`link` = مسار حزمة التحديث **نسبي إلى
  بادئة السيرفر**. إذا كان رقم الإصدار أكبر من إصدار المستخدم، يُنزّل الملف
  ويُتحقق منه ثم يُثبَّت عند إعادة التشغيل.

- حزمة التحديث (امتداد `.tdup`، الترويسة `TDUP`) **موقّعة رقميًا** بمفاتيح
  **Ed25519** مضمّنة في البناء من الملفات الثلاثة في `Telegram/Resources/update/`:
  - `root-public.pem` — المفتاح العام الجذري المثبّت داخل التطبيق
  - `manifest.min.json` — قائمة مفاتيح التوقيع والقنوات
  - `manifest.sig` — توقيع الجذر على القائمة

## 2. توليد مفاتيحك الخاصة (مرة واحدة)

**تحذير:** مفاتيح AyuGram لا تملكها، لذا لن تستطيع توقيع تحديثات تمر عبر
نسختهم — يجب توليد مفاتيحك أنت قبل توزيع أي بناء:

```bash
# 1) المفتاح الجذري (احتفظ به سرًا ولوّعه نسخة احتياطية)
openssl genpkey -algorithm Ed25519 -out pinkgram-root-private.pem
openssl pkey -in pinkgram-root-private.pem -pubout -out root-public.pem

# 2) مفتاح توقيع حزم القناة المستقرة (stable)
openssl genpkey -algorithm Ed25519 -out pinkgram-rl-private.pem
openssl pkey -in pinkgram-rl-private.pem -pubout -out pinkgram-rl-public.pem

# 3) استخرج الإحداثي الخام x (base64 بدون padding) للمفتاح العام
#    (Ed25519: المفتاح العام = 32 بايت)
openssl pkey -in pinkgram-rl-public.pem -text -noout | head -2
```

أنشئ ملف `manifest.min.json` (بصيغة مثل الملف الموجود حاليًا، مع تغيير
المعرّفات والمفاتيح إلى مفاتيحك):

```json
{"format":1,"manifest_version":2,"issued":1796658730,"expires":2112016092,
 "keys":[{"id":"pink-rl-2026a","alg":"Ed25519","x":"<base64url(x لمفتاحك)>"}],
 "channels":{"stable":[["pink-rl-2026a"]],"beta":[["pink-rl-2026a"]]},
 "revoked":[]}
```

وقّع القائمة بمفتاحك الجذري (توقيع Ed25519 منفصل detached على بايتات
الملف كما هي تمامًا):

```bash
openssl pkeyutl -sign -rawin -inkey pinkgram-root-private.pem     -in manifest.min.json -out manifest.sig
```

ضع الملفات الثلاثة مكان القديمة في `Telegram/Resources/update/` ثم أعد
البناء. من هذه اللحظة لا يقبل تطبيقك سوى التحديثات الموقّعة بمفاتيحك.

## 3. توجيه التطبيق إلى سيرفرك

في `Telegram/SourceFiles/storage/localstorage.cpp` يوجد الموضعان
(ابحث عن `update.pinkgram.invalid`):

1. داخل `readAutoupdatePrefixRaw()` — البادئة الافتراضية.
2. داخل `writeAutoupdatePrefix()` — البادئة المثبّتة.

استبدل القيمة في الموضعين بسيرفرك، مثال مع GitHub Pages:

```
https://USERNAME.github.io/PinkGram-Updates/
```

ثم أعد البناء. (القيمة الافتراضية حاليًا نطاق `.invalid` غير قابل للتوجيه
عن قصد: لا يفحص التطبيق شيئًا حتى تضع سيرفرك — وهذا الأسلم أثناء التطوير).

## 4. تجهيز حزمة تحديث موقّعة

أدوات البناء في المستودع تحزم وتوقّع تلقائيًا. بعد بناء Release
(انظر README.md):

```bat
cd Telegram
call build\build.bat ... -disable-autoupdating NO
```

الأمر المستخدم داخل `build.bat` لإنشاء الحزمة (عدّل الأسماء لنسختك):

```bat
Packer.exe -version <الإصدار> ^
  -path out\Release\PinkGram.exe -path out\Release\Updater.exe ^
  -path out\Release\modules\x64\TelegramWidgetHelper.exe ^
  -path out\Release\modules\x64\d3d\d3dcompiler_47.dll ^
  -target win64 -channel stable ^
  -keys-loc "Resources\update" ^
  -emit-signing-input signing-input.bin

python build\sign_update.py --local-key pinkgram-rl-private.pem ^
  --key-id pink-rl-2026a ^
  signing-input.bin

Packer.exe -channel stable -keys-loc "Resources\update" ^
  -unsigned update.tdup.unsigned ^
  -embed-signatures pink-rl-2026a:signature.bin ^
  -local-key pinkgram-rl-private.pem -local-key-id pink-rl-2026a
```

(مفاتيح Ed25519 تُوقّع داخل Packer عبر `-local-key` مباشرة؛ راجع التعليقات
في `Telegram/build/sign_update.py` و`Telegram/build/build.bat` للاستخدام الدقيق.)

## 5. الاستضافة على GitHub Pages (مجانًا)

1. أنشئ مستودعًا عامًا `PinkGram-Updates` وفعّل **GitHub Pages** على فرعه.
2. ارفع ملف الاستجابة على المسار `/v2/current` (ملف JSON كما في القسم 1 —
   يجب أن يكون الاسم `current` بلا امتداد، داخل مجلد `v2`).
3. ارفع ملفات الحزم (`.tdup`) بجانبه بأسماء مطابقة لما في `link`.
4. عند إصدار نسخة جديدة: كرّر الحزم والتوقيع وحدّث `current`.

## 6. ملخص الأمان

| العنصر | من يملكه | أثره |
|---|---|---|
| `root-public.pem` | أنت (عام، مضمّن في التطبيق) | يمنع قبول تحديثات موقّعة من غيرك |
| المفتاح الخاص الجذري | أنت (سرّي) | يوقّع قائمة المفاتيح |
| مفاتيح الحزم | أنت (سرّية) | توقيع كل حزمة `.tdup` |
| `tdata/prefix` | نادر الاستخدام | يمكن للمستخدم المتقدم توجيه عميله لسيرفر آخر |

> خسرت المفتاح الخاص؟ ولّد مفاتيح جديدة، حدّث الملفات الثلاثة، أعد البناء،
> وارفع الإصدار الجديد يدويًا مرة واحدة (العملاء سيتبعونك بعدها).
