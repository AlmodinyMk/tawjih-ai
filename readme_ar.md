<div dir="rtl">

# توجيه الذكي · Tawjih AI

**توجيه الذكي 0.04.0 وAgent Zero Lite في مجلد واحد، ومعهما توجيه 0.20.0 محفوظ كما نُشر:** توجيه كاملاً، ومعه مساعد ذكاء
اصطناعي لـ**إدارة ملفات المشروع**، و**تحرير الكتب**، و**الكتابة باللغة البشرية**، وإدارة
المهام والتقارير والبحث والمراجعات والمراجع والتهيئة والمشورة البحثية داخل الجهاز، وفي
الشبكة العالمية وعبر خوادم MCP إذا سمحت سياسة المشروع.

[English](README.md) · [من صنع ماذا](NOTICE.md) · [توجيه](https://github.com/AlmodinyMk/LLM-tawjih-Model-building) · [Agent Zero Lite](https://github.com/agent0ai/a0lite)

## من صنعه

- **توجيه**، الإصدار 0.04.0 في `tawjih-ai-0.04.0/` (مع المساعد) والإصدار 0.20.0 في `tawjih-0.20.0/` (كما نُشر بلا تغيير): من صنع **محمد خالد المديني** (Star Sky Readers
  Corporation). أشجار ملفات معرفة ثلاثية الأوجه، ومسارات عبر الأشجار، وتقييم، ومزوّدون،
  وخوادم نماذج، وغيرها.
- **Agent Zero Lite**، في `a0lite/`: من صنع شركة **Agent Zero, s.r.o.**، صانعة إطار
  Agent Zero ([agent-zero.ai](https://agent-zero.ai)). وكيل طرفية صغير يعمل بمكتبة
  بايثون القياسية وحدها، برخصة MIT. منسوخ كما هو بلا تعديل، ويُرقّى من إصدارات مؤسسيه.

## البداية

بلا تثبيت: بايثون 3.12 فأحدث (3.11 لتوجيه وحده)، ولا شيء غيره.

```
git clone https://github.com/AlmodinyMk/tawjih-ai
cd my-books
python /path/to/tawjih-ai/tawjih-ai.py init           # مشروع توجيه، مرة واحدة
python /path/to/tawjih-ai/tawjih-ai.py                # حادث المساعد
python /path/to/tawjih-ai/tawjih-ai.py "أعد كتابة مقدمة 1.2 بأسلوب أبسط"
python /path/to/tawjih-ai/tawjih-ai.py tree           # أي أمر من أوامر توجيه
python /path/to/tawjih-ai/tawjih-ai.py stage --apply 1.2   # أنت تطبّق ما جهّزه
```

`tawjih-ai` (لينكس وماك) و`tawjih-ai.cmd` (ويندوز) يفعلان الشيء نفسه.

**النموذج.** يحتاج المساعد نموذجاً لغوياً. مع Agent Zero Lite يسأل في أول تشغيل عن
المزوّد (Ollama أو LM Studio أو llama.cpp على حاسوبك، أو OpenAI وOpenRouter وغيرها
بمفتاح). والمساعد المدمج يستعمل مزوّد توجيه في المشروع: `tawjih-ai.py provider add`.
لا يوجد نموذج داخل هذا المجلد.

## إصداران من توجيه، كل منهما في مجلده

رقم توجيه الذكي 0.04.0 للمستودع فقط: لا يُنشر على PyPI (هناك يُقرأ 0.4.0، أي أقدم من
0.20.0، و`pip install -U` يعيدك إلى 0.20.0). استعمله من هذا المجلد.

| المجلد | الإصدار | ما هو |
|---|---|---|
| `tawjih-ai-0.04.0/` | 0.04.0، الحالي | توجيه مع المساعد والمهام والبحث وخوادم MCP؛ وهو ما يشغّله `tawjih-ai.py` |
| `tawjih-0.20.0/` | 0.20.0، محفوظ | إصدار 14 ديسمبر 2026 كما هو بلا تغيير؛ بلا مساعد |

```
python tawjih-ai.py tree                    # 0.04.0
python tawjih-ai.py --tawjih 0.20.0 tree    # 0.20.0 كما نُشر
python tawjih-0.20.0/tawjih.py tree         # الشيء نفسه مباشرة
```

يتشارك الإصداران ملفات المشروع: المشروع الذي يُنشأ بأحدهما يُفتح بالآخر. وما يضيفه 0.04.0
(tasks.json وtawjih.mcp.json وhistory/research/ وhistory/assistant/ ومفتاحا السياسة
allow_web وallow_mcp) ملفات ومفاتيح جديدة لا يقرؤها 0.20.0، وهو يرفض ملف سياسة فيه
المفتاحان الجديدان، فلا تضعهما في مشروع ما زلت تفتحه بـ0.20.0. و`update.py tawjih TAG`
يضيف إصداراً أحدث في مجلد خاص به ولا يحذف أي إصدار.

## أي مساعد، وأين

| | لينكس وماك (بايثون 3.12+) | ويندوز |
|---|---|---|
| المساعد | Agent Zero Lite مع إضافة توجيه | مساعد توجيه المدمج في هيكله |
| أداته | واحدة: `tawjih`، أمر يفحصه توجيه | نفسها |
| نموذجه | مزوّدو A0 Lite | مزوّد توجيه في المشروع |
| الترقية | `python update.py a0lite` (من إصدارات مؤسسيه) | مع توجيه |

`--builtin` يستعمل مساعد توجيه المدمج على أي نظام. Agent Zero Lite لا يعمل على
ويندوز نفسه (يعتمد على طرفيات ومقابس يونكس)، ويعمل تحت WSL كما على لينكس.

## ما يُسمح للمساعد به

أداته الوحيدة تشغّل أمراً من أوامر توجيه بعد أن يفحصه توجيه: القراءة (`tree`، و`show`
للوجهين البشري والعلمي، و`read`، و`search`، و`log`، و`library`، والتقارير)، وإدارة
الملفات (`new` و`rename` و`move` و`copy` و`import`)، والكتب (`deposit` و`ingest`
و`filter`)، وكتابة الوجه البشري أو وجه القراءة، وهذه **تُجهَّز لمراجعتك** (`stage --show`
و`stage --apply`). لا يرى الوجه الآلي ولا الكود، ولا يشغّل مساراً، ولا يعطي `--yes` أو
`--apply`، ولا يغيّر السياسة أو المزوّدين أو العتاد. ومع Agent Zero Lite تُنزع طرفيته
وأدواته الأخرى ما دام توجيه الذكي يشغّله؛ وإذا شُغّل وحده فلا يتغيّر فيه شيء.
التفاصيل: [tawjih-ai-0.04.0/readme_ar.md](tawjih-ai-0.04.0/readme_ar.md#المساعد-المرفق-مع-توجيه-assist).

## خارج الجهاز، والأوامر جنباً إلى جنب

- **البحث** (`tawjih-ai.py research web|papers|fetch|cite`) و**خوادم MCP**
  (`tawjih-ai.py mcpc list|tools|call`) لا تعمل إلا بعد أن يسمح بها إنسان في سياسة
  المشروع: `tawjih-ai.py policy set --allow-web true --yes` و`tawjih-ai.py policy
  set --allow-mcp true --yes`. كل بحث يُسجَّل بمصادره في `history/research/`، والاستعلام
  الذي يحمل نصاً من ملف موسوم `private` يُرفض قبل إرساله. والمساعد يستعملها عبر أداته
  الوحيدة، فيصل A0 Lite إلى MCP باسم توجيه.
- **المهام:** `tawjih-ai.py task add|list|done ...`.
- **الأوامر:** داخل A0 Lite تكون أوامر توجيه `/tree` و`/task` و`/research`...
  و`/tawjih أي أمر` (`/t`)؛ وأوامر A0 Lite نفسها `tawjih-ai.py a0 goal ...` و`a0 model`
  و`a0 transcript`. والأسماء المشتركة (`init` و`provider` و`pause` و`resume` و`compact`
  و`new`) تبقى منفصلة ولا تُدمج: `/t-init` لتوجيه داخل A0 Lite، و`a0 init` لـA0 Lite في
  توجيه.

## التحديث

```
python update.py check            # الجزآن، وهل يتوافقان
python update.py a0lite           # أحدث Agent Zero Lite من PyPI
python update.py a0lite 0.13.0    # ... أو إصدار بعينه
python update.py tawjih v0.22.0   # إصدار أحدث من توجيه، في مجلد خاص به
```

كل واحد يستبدل مجلده فقط، ويُبقي القديم إذا لم يتوافق الجديد (مثلاً إذا غيّر A0 Lite
واجهة الإضافات التي يستعملها توجيه). و`VERSIONS.json` يقول ما الموجود.

## ما تم اختباره

اختبارات توجيه نفسها؛ و`update.py check`؛ وAgent Zero Lite 0.12.0 من هذا المجلد أمام
خادم نموذج بديل (`tests/smoke_a0lite.py`): أداته الوحيدة كانت `tawjih`، و`tree` نُفّذ،
و`run` رُفض. لم يُختبر بنموذج حقيقي.

## الترخيص

توجيه وملفات الربط: CC BY-NC-SA 4.0 ([LICENSE](LICENSE)). Agent Zero Lite: MIT
([a0lite/LICENSE](a0lite/LICENSE)). انظر [NOTICE.md](NOTICE.md).

</div>
