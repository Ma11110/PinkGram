# نشر PinkGram على GitHub — دليل خطوة بخطوة

الطريقتان أدناه تعطيان نفس النتيجة: مستودع PinkGram عام على GitHub.
**الطريقة (أ) موصى بها** لأنها تحفظ سجل Git الأصلي والأشجار الفرعية
(submodules) وتسهّل مزامنة تحديثات AyuGram مستقبلًا.

## الطريقة (أ): عبر Fork + سكربت إعادة التسمية (موصى بها)

1. من المتصفح: اعمل **Fork** لمستودع `AyuGram/AyuGramDesktop` إلى حسابك
   (زر Fork أعلى الصفحة) — يصبح عندك `USERNAME/AyuGramDesktop`.
2. استنسخ نسختك مع كل الأشجار الفرعية:

   ```bash
   git clone --recursive https://github.com/USERNAME/AyuGramDesktop.git PinkGram
   cd PinkGram
   ```

3. انسخ ملف `pinkgram_rebrand.py` (المرفق) إلى جذر المستودع ثم شغّله:

   ```bash
   python3 pinkgram_rebrand.py --src .
   ```

   راجع المُلخّص الذي يطبعه (عدد الملفات المعدّلة والأسطر المحمية).
4. اجعل الإعدادات باسمك واحفظ التغييرات:

   ```bash
   git checkout -b pinkgram
   git add -A
   git commit -m "PinkGram: rebrand AyuGram into PinkGram (GPL-3.0 preserved)"
   ```

5. أنشئ مستودعًا **جديدًا وفارغًا** باسم `PinkGram` على GitHub (بدون README)،
   ثم ارفع:

   ```bash
   git remote set-url origin https://github.com/USERNAME/PinkGram.git
   # أو أضف remote جديد إن أردت إبقاء الأصل:
   git remote add pinkgram https://github.com/USERNAME/PinkGram.git
   git push -u origin pinkgram        # أو: git push -u pinkgram pinkgram
   ```

6. من صفحة المستودع: *Settings* → غيّر الوصف إلى وصف PinkGram، وأضف
   Topics مثل `telegram`, `pinkgram`, `gpl-3.0`. لا تنسَ إضافة رابط
   المصدر الأصلي (موجود تلقائيًا في README.md وCREDITS.md).

## الطريقة (ب): نشر شجرة المصدر المرفقة مباشرة

1. فك ضغط `PinkGram_Release/Source_Code` — الشجرة المرفقة **مكتملة**
   وتتضمن كل المكتبات الفرعية الـ 38 جاهزة (vendored) فلا تحتاج أي خطوة
   إضافية. (سكربت `fetch_missing_submodules.py` يبقى للطوارئ فقط: يعيد جلب
   أي مكتبة إن حذفتها بالخطأ، ويتخطى الموجود تلقائيًا.)

2. ثم:

   ```bash
   git init -b main
   git add -A
   git commit -m "PinkGram: initial import (rebranded AyuGram, GPL-3.0)"
   git remote add origin https://github.com/USERNAME/PinkGram.git
   git push -u origin main
   ```

> ملاحظة: في هذه الطريقة تُرفع محتويات الأشجار الفرعية كملفات عادية
> (vendored) بدلًا من gitlinks — البناء يعمل بشكل مطابق، لكن مزامنة
> تحديثات مكتبات Upstream تصبح يدوية.
>
> نصيحة للرفع: استخدم GitHub Desktop (Add existing repository ← Publish)
> — المجلدات لا تُرفع من صفحة الويب إلا مجلدًا واحدًا في كل مرة وحد 100
> ملف للسحب، بينما GitHub Desktop يرفع كل شيء دفعة واحدة.

## إتاحة المصدر (التزام GPL-3.0)

- عند توزيع ملف `PinkGram.exe` مجمّعًا، يجب إتاحة الشيفرة المصدرية
  للمستلمين. أسهل التزام: أبقِ مستودع GitHub عامًا بنفس الإصدار الذي
  توزّعه، وأشِر إليه في صفحة التنزيل.
- أبقِ ملف `LICENSE` و`LEGAL` وكل ترويسات حقوق النشر (السكربت يفعل ذلك
  تلقائيًا) وتأكد أن README يذكر AyuGram وTelegram Desktop كمصدر أصلي.

## إصدارات GitHub Releases + التحديث التلقائي

يمكنك استخدام GitHub Releases لتوزيع الملفات، وسيرفر التحديثات (GitHub
Pages) لدفعها تلقائيًا للعملاء — الخطوات في `docs/update_system_ar.md`.
