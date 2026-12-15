# `tawjih study` · مهارات الدراسة للوجهين البشري والعلمي

This command gives the assistant (and you) skills for a paper: analyze it,
take its laws out, order them by dependency, convert them, and match the
paper's examples against them. It reads a file's **science** face (or its
**human** face with `--side human`), a deposited book (`--book B`) or, for
a person only, a document on disk (`--file paper.pdf`).

## بالعربية: ما يكتبه المستخدم

| يكتب المستخدم | الأمر |
|---|---|
| «حلل هذا البحث» | `tawjih study analyze 1.2` |
| «استخرج منه القوانين» | `tawjih study laws` |
| «رتبها حسب اعتماد كل قانون على الآخر» | `tawjih study order` |
| «حوّلها إلى ملفات» | `tawjih study convert --to files --parent 1` |
| «حوّلها إلى جدول / JSON» | `tawjih study convert --to table` / `--to json` |
| «حوّلها إلى الوجه الآلي» | `tawjih study convert --to machine` (لك وحدك، لا للمساعد) |
| «قابل أمثلة البحث» | `tawjih study examples --verify` |
| «احسب Wk من m=2 و a=3 و d=4» | `tawjih study solve --for Wk --given m=2 a=3 d=4` |
| «استنتج a من القوانين» | `tawjih study solve --for a` (يحتاج SymPy) |

يمكن أيضاً كتابة الجملة كما هي: `tawjih study say "رتبها حسب اعتماد كل قانون على الآخر"`.
إذا لم تذكر ملفاً، يُستخدم آخر بحث دُرس («هذا البحث»، «منه»).

- **حلل**: يعرض اللغة والأقسام والجمل والمصطلحات الأساسية والمفاهيم المركزية والكيانات والعلاقات بين المفاهيم وعدد القوانين والتعريفات والأمثلة.
- **استخرج**: يستخرج كل قانون أو تعريف مع موضعه (الفقرة والجملة) وصيغته الرياضية وشروطه والرموز التي يعرّفها. أضف `--ai` ليشارك النموذج في الاستخراج، وتُفحص كل إجابة منه قبل قبولها.
- **رتب**: القانون (ب) يعتمد على القانون (أ) إذا استخدم رمزاً أو مصطلحاً يعرّفه (أ)، أو ذكر اسمه أو رقمه. الناتج مستويات (كل قانون يعتمد على ما قبله فقط)، مع الاعتماديات المباشرة وسبب كل واحدة، وتنبيه عند وجود دائرة اعتماد.
- **حوّل**:
  - `files`: يُنشئ ملفاً لكل قانون تحت الملف الأب، وكل قانون تحت أحد ما يعتمد عليه، مع رابط `depends-on` لكل اعتمادياته. الوجه البشري (نص القانون وصيغته وشروطه ورموزه واعتمادياته) والوجه العلمي (الاقتباس والمصدر والموضع) يُرحَّلان إلى `stage/`، وتطبّقهما أنت بـ `tawjih stage --apply`.
  - `json` و`table`: ملف `study/….laws.json` وجدول Markdown.
  - `machine`: مسودات للوجه الآلي (تعليمات، وكود يحسب الصيغة فقط إن كانت مقروءة)، مرحّلة أيضاً. هذا الخيار لك وحدك، والمساعد ممنوع منه.
- **احسب / استنتج** (`solve`): ينطلق من القيم المعطاة عبر صيغ القوانين حتى يصل إلى الرمز المطلوب، ويعرض كل خطوة مع القانون الذي استخدمها. بدون SymPy يُستخدم القانون كما كُتب فقط (طرفه الأيسر من الأيمن). ومع SymPy يُحل لأي رمز ناقص، وبلا قيم (`--for a` وحده) يعرض صيغة كل قانون محلولة لذلك الرمز.
- **قابل**: يجد أمثلة البحث ويربط كل مثال بالقانون الذي يطبقه. ومع `--verify` يعوّض أرقام المثال في صيغة القانون ويقول: يوافق ✓، أو يخالف ✗ (مع الحساب)، أو غير محسوم ?. الأمثلة غير المحسومة تُسأل عنها بنموذج NLI محلي إن وُجد، أو بالنموذج مع `--ai`.

## The libraries (all optional; Tawjih installs none)

Every step works with the standard library alone. A library is used only
when you have installed it and have not turned it off. `tawjih study libs`
shows which ones are here.

| Library | Install (yourself) | Used for |
|---|---|---|
| Docling | `pip install docling` | `--file` PDF/DOCX/HTML to text, with formulas as LaTeX (`do_formula_enrichment`) |
| spaCy | `pip install spacy` + a model, e.g. `python -m spacy download en_core_web_sm` | sentences, entities, subject-verb-object relations |
| Stanza | `pip install stanza` + `stanza.download("ar")` | sentences, lemmas and syntax (Arabic too) |
| CAMeL Tools | `pip install camel-tools` (+ its data) | Arabic diacritics, letter forms, morphology |
| NLTK | `pip install nltk` (+ `punkt`, `stopwords` data) | sentences, stop words |
| Sentence Transformers, or Ollama | `pip install sentence-transformers` + `embed_model`, or `embed_model: "ollama:bge-m3"` | meaning similarity between examples and laws |
| SymPy | `pip install sympy` (LaTeX: + `antlr4-python3-runtime` or `lark`) | `solve` for any symbol, laws that say the same, an example's missing value, simplified formulas in `expr` |
| NetworkX | `pip install networkx` | concept network (PageRank), dependency graph, cycles, transitive reduction |
| Pydantic | `pip install pydantic` | every law, example and model answer checked against its schema |
| Transformers | `pip install transformers torch` + `local_model` / `nli_model` | a local model for `--ai`, an NLI check of examples |
| XGrammar | `pip install xgrammar` | with `local_model`: the output is held to the JSON schema while it is generated |
| TranX | its own conda environment and server (see its README) + `tranx_url` | an English sentence turned into an expression (`study expr`) |

Settings go in `tawjih.assist.json`:

```json
{
  "study": {
    "off": ["stanza"],
    "spacy_model": "en_core_web_sm",
    "stanza": "ar",
    "embed_model": "ollama:bge-m3",
    "nli_model": "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7",
    "local_model": "Qwen/Qwen2.5-1.5B-Instruct",
    "tranx_url": "http://127.0.0.1:8081/parse/conala/",
    "symbols": {"force": "F", "القوة": "F", "mass": "m", "الكتلة": "m"},
    "docling_formulas": true
  }
}
```

`TAWJIH_STUDY_OFF=all` (or a list such as `spacy,nltk`) turns libraries off
for one run.

## Rules it keeps

- Models are loaded from this computer only (`HF_HUB_OFFLINE`), unless the
  policy's `allow_web` is on.
- A file tagged private is never sent to a model off this computer, and it
  is kept from the assistant as the policy says.
- Nothing is written to a face directly: everything is staged.
- The assistant may not use `--file` (outside the project) or
  `--to machine`. Its output from `study` is framed as external data.
- `convert` makes files, so the assistant's call takes a snapshot first.

## Limits, honestly

- Without a model, laws, definitions and examples are found by cue words
  (Arabic and English) and formulas. A law stated in prose with no cue
  word and no formula can be missed; `--ai` helps there.
- Dependency is found from symbols, defined terms and names. Two laws that
  depend on each other only in meaning are not linked.
- A formula is read when it is plain, Unicode or common LaTeX
  (`\frac`, `\sqrt`, `\cdot`, Greek letters). Integrals, sums and vectors
  are left as text, with no code draft.
- Number checks compare within 2%. Units are not converted.
- TranX is 2018 research code for English (CoNaLa, ATIS, GEO); it needs its
  own environment and trained models. Tawjih only calls a TranX server on
  this computer.
- XGrammar holds output to the schema only for a local Transformers model.
  For providers over the network, the answer is repaired and checked
  afterwards (Pydantic or Tawjih's own checks).
