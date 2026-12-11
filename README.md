# رفيق الطاعة: المحتوى

محتوى يقرأه التطبيق، ولوحة إدارته. الكود في مستودع خاص.

## الملفات

| الملف | ما هو |
|---|---|
| `content.json` | ما يقرؤه كل المستخدمين. تكتبه اللوحة عند «انشر للمستخدمين» فقط. |
| `preview.json` | ما تقرؤه هواتف وضع المعاينة (من 1.1.0). |
| `draft.json` | المسودة. تكتبها اللوحة عند «احفظ»، ولا يقرؤها التطبيق. |
| `hadith-checks.json` | نتيجة التحقق من الدرر السنية، يكتبها `tools/verify_hadith.py` على GitHub بعد كل حفظ. |
| `catalog.json` و`catalog-sections.json` | قوائم المحتوى المدمج و«خريطة التطبيق». |
| `catalog-items.json` | عناصر كل مجموعة مدمجة بمعرّفاتها، لمحررات «قادم في 1.2». |

الثلاثة الأخيرة يكتبها `tools/export_catalog.py` في مستودع التشغيل الخاص.

## حقول «قادم في 1.2» (مسودة الإصدار 3 من الصيغة)

حقلان جديدان. يحفظهما محرر اللوحة في `draft.json`، و«انشر للمعاينة» يحملهما إلى `preview.json`.
لا يكتبهما «انشر للمستخدمين» في `content.json` حتى يُضبط `V12_RELEASED = true` في `index.html` بعد صدور التطبيق 1.2.
الإصدارات 1.0.x و1.1.x تتجاهلهما لو وصلا.

### `overrides`: تعديل المحتوى المدمج (المرحلة ب)

```json
"overrides": {
  "hisn":  { "hide": ["2", "5.3"], "edit": { "2.3": { "count": 3, "was": "باسمك ربي وضعت جنبي" } }, "add": [{ "group": "5", "text": "…", "count": 1, "source": "رواه مسلم" }] },
  "radio": { "hide": ["cairo"], "edit": { "saudi": { "url": "https://…" } }, "add": [{ "id": "xabc", "name": "…", "url": "https://…" }] }
}
```

- `hide`: معرّفات تُخفى. إخفاء باب (مثل `"2"`) يخفي الباب كله.
- `edit`: لكل معرّف الحقول المعدّلة فقط. `was` بداية النص الأصلي وقت التعديل: لو غيّر إصدار لاحق العنصر أو نقله، لا يُطبَّق التعديل.
- `add`: عناصر جديدة. `group` مكانها (رقم باب الحصن، أو `m`/`e` للصباح والمساء، أو معرّف باب الأدعية والرقية).

| المجموعة | المعرّف | حقول التعديل | الإضافة (المطلوب بنجمة) |
|---|---|---|---|
| `hisn` حصن المسلم (من الباب 2؛ الباب 1 هو أذكار الصباح والمساء) | `5` باب، `5.3` ذكر | title, text, count | group*, text*, count, source |
| `adhkar` الصباح والمساء | `m.3`، `e.3` | text, target, source, note | group*, text*, source*, target, note |
| `duas` الأدعية، `ruqyah` الرقية | `rizq` باب، `rizq.2` عنصر | title, about, text, source, note | group*, text*, source*, note |
| `nawawi`، `qudsi` | رقم الحديث | title, source, text | لا |
| `stories`، `kids`، `debates` | معرّف القصة | name, title, source, youtube | لا (القصص القصيرة تُضاف من تبويب «القصص») |
| `fiqh` | `b-water` كتاب، `b-water/water` باب | title, about | لا |
| `scholars` | معرّف العالم | name, title, url, region | id*, name*, url*, title, region, category |
| `radio` | معرّف المحطة | name, about, url | id*, name*, url*, about |

قواعد ثابتة (في اللوحة وفي `sanitizeOverrides` داخل التطبيق):

- **القرآن والمصحف والتفاسير لا مجموعة لها**، ولا تُعدَّل أبدًا. أي نص فيه `﴿` أو `﴾` يُرفض. الآية داخل دعاء أو رقية تُعرض من المصحف المدمج بمرجعها، ويُعدَّل منها حقل الملاحظة فقط.
- **كل نص حديث أو ذكر** يُعدَّل أو يُضاف في `hisn` و`adhkar` و`duas` و`ruqyah` و`nawawi` و`qudsi` يتحقق منه `tools/verify_hadith.py` في الدرر بعد الحفظ، ولا يُنشر حتى للمعاينة إلا بحالة «صحيح» أو «تحققت بنفسي».
- الروابط `https://` فقط. المعرّفات الجديدة حروف إنجليزية صغيرة وأرقام و`-`، ويضيف التطبيق قبلها `remote-`.
- الحدود: 500 إخفاء و500 تعديل و200 إضافة لكل مجموعة. أي حقل غير مذكور في الجدول يُحذف.

### `home`: تصميم الرئيسية (المرحلة ج)

```json
"home": { "order": ["radio", "quran"], "tiles": { "radio": { "size": "l", "icon": "radio", "color": "gold" } } }
```

- `order`: معرّفات الأقسام بالترتيب. ما لم يُذكر يأتي بعدها بترتيبه المعتاد. في 1.2 يُقدَّم على `sections.*.order`. الاسم والإخفاء يبقيان في `sections`.
- `size`: `s` البلاطة الصغيرة الحالية، `l` بلاطة بعرض اثنتين والأيقونة بجانب الاسم.
- `icon` من: quran, checklist, radio, mosque, kaaba, hands, book, scroll, scale, coins, calendar, debate, lectern, tv, trophy, heartHome, home, clock (الأيقونات المملوءة في `src/iconsSolid.tsx`).
- `color` من: green, red, rose, blue, teal, orange, violet, brown, slate, amber, cyan, stone, umber, indigo, bronze, berry (ألوان الأقسام الحالية) وbrand, gold (أخضر الهوية وذهبها).

القوائم نفسها في `src/remote.ts` (`OVERRIDE_SPEC` و`TILE_ICONS` و`TILE_COLORS`) وفي `index.html`. يتحقق `tools/test_remote_v3.cjs` في مستودع التشغيل من تطابقها.
