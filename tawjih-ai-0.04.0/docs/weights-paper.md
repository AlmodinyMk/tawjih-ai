# A Weighted Input and Output System for Request Envelopes in Tawjih AI: Learned Placement Beside Rules, from Verified Examples Only

**Mohammed Khalid Almodiny**
Independent Researcher
Tawjih AI 0.04.0 · 17 December 2026
License: CC BY-NC-SA 4.0 · Arabic version: [weights-paper_ar.md](weights-paper_ar.md)

---

## Abstract

Tawjih AI places every request in an *envelope* before a language model
sees it. The envelope holds the request's stage (framing, grounding or
doing), its parts in a registry of 9 sections, 40 disciplines and 357
branches, and the elements of its content, each with a kind and a need.
Until now the envelope was filled by hand-written rules. This paper
describes the *weighted input and output system* (نظام الإدخال والإخراج في
التغليف بالأوزان). It is a multinomial Naive Bayes model, written in
Python's standard library, with five input heads (stage, discipline,
branch, element kind, element need) and one output head (the answer's
style). It learns only from the registry and from examples a person gave
or confirmed, never from what a model wrote. It suggests beside the rules
and never replaces them. On 40 requests not used for training or for
tuning the rules, the weights alone place 31 of 40 correctly (77.5%; 95%
Wilson interval 62.5% to 87.7%) when trained on the registry alone, against
30 of 40 for the rules (75.0%; 59.8% to 85.8%). Combining the two gains one
request. That is not a significant difference. In five-fold
cross-validation over all 140 labeled requests the weights reach 82.9%
against the rules' 92.1%, a figure that favors the rules because they were
tuned on 100 of those requests. For element kind the weights reach 62.5%
against a 31.2% majority baseline. For element need they fall below the
baseline (75.0% against 81.2%). We report these results as they are. The
contribution is a working, inspectable and measured mechanism whose
weights grow with the person's corrections. It is not yet a better
classifier than the rules.

## 1. Introduction

A request sent to an assistant carries more than its words. It belongs to
a phase of work: framing a problem, grounding it in knowledge, or doing
the work. It touches fields of knowledge that have their own vocabulary,
prerequisites and methods. And it contains elements that differ in kind,
a requirement being one thing and a law another, and in need: what is
mandatory, what is optional, what is an alternative. Tawjih AI makes
these explicit in an *envelope* (غلاف الطلب) that is built before the model
is called. The envelope then shapes the prompt, the template of the
answer, the check of the answer's elements, and the control layer that
tracks the work.

The first envelope was built from rules: regular expressions for the stage,
and whole-word matching of the registry's names and keywords, with Arabic
normalized, for the parts. Rules are transparent and fast, and they do not
need data. But they are only as good as their keyword lists, and they do
not learn from the corrections a person makes.

This paper adds weights to the envelope under three constraints set by the
project:

1. **Standard library only.** No numerical or machine-learning library is
   required. The weights are a JSON file of counts that anyone can read.
2. **Verified examples only.** What a model wrote is never a training
   example. The model's elements are kept, but marked unverified.
3. **A suggestion, never a replacement.** The place an answer uses stays
   the rules' or the person's. The weights are shown beside it and measured
   against it.

Section 2 describes the envelope. Section 3 describes the model and where
its examples come from. Sections 4 and 5 give the evaluation and its
results, Section 6 discusses them, and Section 7 lists the limits of this
work.

## 2. The envelope

**Stages.** Stage 1 is framing and systems engineering (requirements,
scope, stakeholders). Stage 2 is research and grounding (concepts, laws,
evidence). Stage 3 is managing the work (plans, tasks, tests). A request
may show more than one; the first is its primary stage.

**The registry.** `sci_registry.json` holds 9 sections, 40 disciplines and
357 branches. Each has a fixed number (for example 06.06, *Transformers*
under 06, *Electrical Engineering*), an Arabic and an English name, and
keywords. The registry also holds 40 links of three types (`requires`,
`applied_in`, `shared`). A number is never reused.

**Elements.** The model is asked to list the request's elements. Tawjih
checks each field against fixed sets: kind (concept, fundamental,
requirement, clause, rule), need (mandatory, optional, alternative), stage,
part and links. Each element is marked *unverified*.

**Output.** The answer takes one of ten styles (templates). The person's
choice comes first; otherwise the style that fits the stage.

**The rules.** `sci.stages_of` uses strong and weak regular expressions in
Arabic and English. `sci.parts_of` matches phrases of the registry,
longest first, with weights of 1 for a whole name and 0.5 for one word of
a longer name. A discipline needs a score of at least 1.0 and 30% of the
best score, and at most three are kept.

## 3. Method

### 3.1 Model

Each head is a multinomial Naive Bayes classifier (McCallum and Nigam,
1998; Manning et al., 2008, ch. 13). For a class *c* and the features
*f₁ … fₙ* of a text that are known to the head:

  score(c) = log P(c) + Σᵢ log P(fᵢ | c)

  P(f | c) = (n(f, c) + α) / (n(c) + α·|V|)

where *n(f, c)* is the weighted count of feature *f* in the examples of
class *c*, *n(c)* is their total, *|V|* is the head's vocabulary, and the
smoothing is α = 0.5. The scores are normalized with a softmax to give
probabilities. Features the head has never seen are ignored, so a text
with no known feature gets no guess at all rather than the prior's guess.

Naive Bayes was chosen for four reasons. First, it trains in one pass of
counting, about 50 ms here, with no numerical library. Second, its weights
are counts a person can read and check. Third, it is competitive on short
texts, where it can beat discriminative models (Wang and Manning, 2012).
Fourth, its decisions can be right even when its independence assumption
is wrong (Domingos and Pazzani, 1997). Its known weaknesses are poorly
calibrated probabilities and a bias toward classes with more examples
(Rennie et al., 2003; Niculescu-Mizil and Caruana, 2005). Section 3.4 uses
probabilities only as relative evidence because of the first, and Section
6 returns to the second.

### 3.2 Features

Text is normalized as in the rules: Unicode NFKC, Arabic digits, letter
forms and diacritics evened (with CAMeL Tools when it is installed;
Obeid et al., 2020), stop words removed, and light stemming of common
Arabic endings. The features are:

- **words:** the matching keys of the content words, without the generic
  words that say nothing about a part (such as *engineering*, *system*,
  *explain*);
- **pairs:** adjacent pairs of those keys (word bigrams help short texts;
  Wang and Manning, 2012);
- **form** (stage and style heads only): the first two words of the
  request, a final question mark, and which of the rules' stage patterns
  fire.

The discipline, branch, kind and need heads use words and pairs only. The
stage head also uses the form features. Its stage features therefore
*include the rules' own signals*, so the stage head is not independent of
the rules (Section 6).

### 3.3 Examples and their provenance

| Source | Gives | Weight |
|---|---|---|
| The registry: every part's Arabic and English names and keywords | discipline, branch | 1 |
| Labeled files (`--data`): requests `{text, stage, parts}` and elements `{text, kind, need}` | all input heads | 1 (shared among a request's parts) |
| Requests the person corrected with `sci fix` | stage and/or parts, as corrected | 2 |
| The person's concept cards: a definition is a concept, a law a rule, an assumption a fundamental, a limitation a clause | kind | 1 |
| Answers whose style the person chose | style | 1 |

Three kinds of data are excluded on purpose. Elements the model wrote,
which are stored with each request, are excluded because they are
unverified. Requests whose place is the rules' guess are excluded because
they would only teach the rules back to the weights. And a person's
correction that Tawjih carries over to a *similar* request (more than 60%
of keys shared) is excluded, because only the request the person corrected
carries their label. This last exclusion was found and fixed during review.

This follows the idea behind weak supervision: the sources of labels
differ in accuracy, and that difference must be kept (Ratner et al.,
2017). Here we keep it by admitting only the sources whose accuracy we can
vouch for.

### 3.4 Decisions

- **Discipline:** the first class is accepted when its probability is at
  least 0.08 *and* at least 1.5 times the second. Up to three disciplines
  are kept, each at least a third of the first. The lead over the runner-up
  is used because probabilities spread over 41 classes, and their absolute
  values are poorly calibrated.
- **Branch:** within the chosen discipline, the best branch, if its
  probability is at least 0.2; otherwise the discipline itself.
- **Stage, kind, need, style:** the first class, if its probability is at
  least 0.35; otherwise no guess.

### 3.5 Beside the rules

`sci.locate` builds the envelope by the rules and the person's
corrections. Later modules add a second opinion through a hook,
`sci.SUGGEST`. When the project has weights, their guess is stored in the
envelope as `model` and shown by `tawjih sci locate`. The parts and stage
used for the answer do not change. A broken or foreign weights file gives
no guess, and it never stops a request.

In evaluation, *both* means the rules' parts, or the weights' parts when
the rules find none, together with the rules' stage. The stage stays the
rules' because their "no stage" is an answer, not a gap: when the weights
were allowed to fill it, cross-validated stage accuracy fell from 140 to
138 of 140.

### 3.6 Privacy and publication

The weights' features are words. Weights trained on a person's requests
and cards therefore carry fragments of them. `tawjih weights export`
refuses such weights unless the person passes `--with-mine`. `tawjih
weights train --public` trains from the registry and labeled files only,
for a copy that can be published. Training and exporting are refused to
the assistant (`TAWJIH_ASSISTANT`), and the command is not in its
allowlist. The export writes a model card (Mitchell et al., 2019) with the
training sources and the measured numbers.

## 4. Evaluation

**Data.** There are two hand-labeled sets of requests in Arabic and
English. Each request has its acceptable stages and its acceptable
disciplines; an empty list means outside the registry.

- *Tuned* (100 requests): written first and used to tune the rules'
  keywords.
- *Unseen* (40 requests): written after the tuning and never used to
  tune the rules or to train the weights.

There are also two seed sets of elements: 32 for training and 16 unseen,
with kind and need.

**Metrics.** *top1*: the first discipline is acceptable (or, for a request
outside the registry, none is given). *top3*: any of the disciplines given
is acceptable. *stage*: the primary stage is acceptable (or none, when
none is expected). For elements: accuracy, beside the share of the most
common label (the majority baseline).

**Intervals.** 95% Wilson score intervals (Wilson, 1927), which behave
better than the normal approximation for small *n*.

**Protocols.**
(a) Unseen set, weights trained on the registry alone.
(b) Unseen set, weights trained on the registry and the tuned set.
(c) Five-fold cross-validation over all 140 requests (Kohavi, 1995), with
a fixed shuffle and the weights retrained on four folds each time. The
rules are fixed, and they were tuned on 100 of these requests, so (c)
favors them.
(d) For *both* against the rules on the unseen set, the discordant pairs
for McNemar's test (McNemar, 1947; Dietterich, 1998).

Everything is reproduced by `python bench/weights_cv.py`.

## 5. Results

**Table 1. Unseen requests (n = 40). Correct counts, with the top1 interval.**

| Protocol | | top1 | 95% CI | top3 | stage |
|---|---|---|---|---|---|
| (a) registry only | rules | 30 (75.0%) | 59.8–85.8 | 31 | 40 |
| | weights | 31 (77.5%) | 62.5–87.7 | 33 | 0 |
| | both | 31 (77.5%) | 62.5–87.7 | 32 | 40 |
| (b) registry + tuned | rules | 30 (75.0%) | 59.8–85.8 | 31 | 40 |
| | weights | 30 (75.0%) | 59.8–85.8 | 31 | 39 |
| | both | 31 (77.5%) | 62.5–87.7 | 32 | 40 |

Under (a) the stage head has no examples (the registry has no stages), so
it gives no stage.

**Table 2. Five-fold cross-validation, all requests (n = 140).**

| | top1 | 95% CI | top3 | stage |
|---|---|---|---|---|
| rules (tuned on 100 of these) | 129 (92.1%) | 86.5–95.6 | 131 | 140 |
| weights | 116 (82.9%) | 75.8–88.2 | 117 | 132 |
| both | 129 (92.1%) | 86.5–95.6 | 131 | 140 |

**Discordant pairs (unseen, b).** *Both* was right where the rules were
wrong once, and the reverse never happened (1 against 0). McNemar's exact
test cannot find a difference with one discordant pair (*p* = 1.0).

**Table 3. Unseen elements (n = 16).**

| Head | Weights | Majority baseline |
|---|---|---|
| kind | 62.5% | 31.2% |
| need | 75.0% | 81.2% |

**Cost.** The weights file is 157 KB. Training takes about 0.05 s and a
guess about 0.5 ms on the development machine, in pure Python. The heads
have 4 stage classes, 41 discipline classes (40 and *none*), 350 branch
classes with examples (of 357), 5 kinds and 3 needs, with vocabularies of
586, 2,256, 1,961 and 176 features.

## 6. Discussion

**What holds.** Weights learned from the registry's own words place unseen
requests as well as hand-tuned rules do, and their mistakes are not the
same as the rules'. For element kind they double the majority baseline.
The mechanism is complete: training, measuring, suggesting, exporting
with a card, and the guarantees on provenance and privacy. All of it is
tested, 18 tests for this module.

**What does not hold yet.** No measured gain is significant. On 40
requests one request is 2.5 points, and the intervals overlap almost
entirely. In cross-validation the weights alone are clearly below the
rules (82.9% against 92.1%), even allowing for the rules' advantage. The
need head is worse than always answering *mandatory*. Its training set is
mostly *mandatory*, and Naive Bayes is known to favor the larger class in
such a case (Rennie et al., 2003). The stage head gets most of its
accuracy from the rules' own patterns, which are among its features, so
its 98% is not independent evidence.

**Why it is still worth having.** The rules improve only when someone
edits keywords. The weights improve with every correction the person
makes with `sci fix`, every concept card they write, and every style they
choose. Their file is a record of that knowledge, which a person can
inspect, measure and publish. The project's rule that a model's output is
never evidence carries over to training: nothing a model wrote can drift
into the weights.

## 7. Limitations and threats to validity

- **Small samples.** 40 unseen requests and 16 unseen elements are too few
  for firm conclusions. The intervals in Section 5 should be read before
  the point estimates.
- **One author of labels.** The request sets were labeled by the project's
  author, and the element seed was written with an AI assistant for review.
  No agreement between annotators was measured. The labels need review
  (goal 18 in `docs/knowledge-engine.md`).
- **Thresholds seen on the test data.** The decision thresholds (0.08,
  1.5) were chosen after looking at the weights' guesses on the unseen set,
  which biases the unseen figures in the weights' favor. Cross-validation
  over all 140 requests, which used the same fixed thresholds, is the more
  conservative figure.
- **The rules' advantage in cross-validation.** The rules were tuned on 100
  of the 140 requests, so Table 2 overstates them.
- **Stage features include rule signals.** See Section 6.
- **No calibration.** Naive Bayes probabilities are not calibrated
  (Niculescu-Mizil and Caruana, 2005). They are used only as relative
  evidence.
- **The style head is untested.** It has no examples until the person
  chooses styles.

## 8. Further work

1. Grow the labeled sets from real use. Every `sci fix` is a label, and the
   first goal is several hundred corrected requests.
2. Complement Naive Bayes for the skewed heads (Rennie et al., 2003), and
   class weighting for need.
3. Repeat the measurement with thresholds chosen by cross-validation only.
4. A second annotator for the labeled sets, with an agreement measure.
5. Publish public weights (registry and reviewed labeled files only) on
   Hugging Face with their card, and the registry as a dataset.
6. Let the weights decide, not only suggest, but only where measured
   significantly better on unseen data, and only with the person's
   approval.

## 9. Reproducibility

```
cd tawjih-ai-0.04.0
python tawjih.py weights train --data tests/data/sci_requests.json tests/data/sci_elements.json \
    --eval tests/data/sci_requests_unseen.json tests/data/sci_elements_unseen.json --out w.json
python tawjih.py weights locate "كيف يعمل المحول الكهربائي؟" --weights w.json
cd .. && python bench/weights_cv.py          # all tables of Section 5
```

Code: `tawjih-ai-0.04.0/tawjihlib/weights.py`; tests:
`tests/test_weights.py`; data: `tests/data/`. Repository:
https://github.com/AlmodinyMk/tawjih-ai

## References

Dietterich, T. G. (1998). Approximate statistical tests for comparing
supervised classification learning algorithms. *Neural Computation*,
10(7), 1895–1923.

Domingos, P., and Pazzani, M. (1997). On the optimality of the simple
Bayesian classifier under zero-one loss. *Machine Learning*, 29(2–3),
103–130. https://doi.org/10.1023/A:1007413511361

Habash, N. Y. (2010). *Introduction to Arabic Natural Language
Processing*. Synthesis Lectures on Human Language Technologies. Morgan &
Claypool.

Kohavi, R. (1995). A study of cross-validation and bootstrap for accuracy
estimation and model selection. In *Proceedings of the 14th International
Joint Conference on Artificial Intelligence (IJCAI)*, 1137–1143.

Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to
Information Retrieval*. Cambridge University Press. (Chapter 13: Text
classification and Naive Bayes.)

McCallum, A., and Nigam, K. (1998). A comparison of event models for
Naive Bayes text classification. In *Learning for Text Categorization:
Papers from the 1998 AAAI Workshop*, 41–48. AAAI Press.

McNemar, Q. (1947). Note on the sampling error of the difference between
correlated proportions or percentages. *Psychometrika*, 12(2), 153–157.

Mitchell, M., Wu, S., Zaldivar, A., Barnes, P., Vasserman, L.,
Hutchinson, B., Spitzer, E., Raji, I. D., and Gebru, T. (2019). Model
cards for model reporting. In *Proceedings of the Conference on Fairness,
Accountability, and Transparency (FAT\* '19)*, 220–229. ACM.
https://doi.org/10.1145/3287560.3287596

Niculescu-Mizil, A., and Caruana, R. (2005). Predicting good
probabilities with supervised learning. In *Proceedings of the 22nd
International Conference on Machine Learning (ICML)*, 625–632.

Obeid, O., Zalmout, N., Khalifa, S., Taji, D., Oudah, M., Alhafni, B.,
Inoue, G., Eryani, F., Erdmann, A., and Habash, N. (2020). CAMeL Tools: An
open source Python toolkit for Arabic natural language processing. In
*Proceedings of the 12th Language Resources and Evaluation Conference
(LREC)*, 7022–7032. https://aclanthology.org/2020.lrec-1.868/

Ratner, A., Bach, S. H., Ehrenberg, H., Fries, J., Wu, S., and Ré, C.
(2017). Snorkel: Rapid training data creation with weak supervision.
*Proceedings of the VLDB Endowment*, 11(3), 269–282.
https://doi.org/10.14778/3157794.3157797

Rennie, J. D. M., Shih, L., Teevan, J., and Karger, D. R. (2003).
Tackling the poor assumptions of Naive Bayes text classifiers. In
*Proceedings of the 20th International Conference on Machine Learning
(ICML)*, 616–623. AAAI Press.

Wang, S., and Manning, C. D. (2012). Baselines and bigrams: Simple, good
sentiment and topic classification. In *Proceedings of the 50th Annual
Meeting of the Association for Computational Linguistics (Volume 2: Short
Papers)*, 90–94. https://aclanthology.org/P12-2018/

Wilson, E. B. (1927). Probable inference, the law of succession, and
statistical inference. *Journal of the American Statistical
Association*, 22(158), 209–212.
https://doi.org/10.1080/01621459.1927.10502953

## Addendum (2026-12-18): registry 1.1

The numbers above are for registry 1.0. Registry 1.1 splits the 11
branches of mathematics into 35 sub-branches (`01.01.02` and so on) with
174 rules from the author's domain specs (and 251 rules on the branches of physics, chemistry, earth sciences,
computer science, data science, AI, networks and nine engineering disciplines, that name the rules of other disciplines they use), which adds many mathematics
words. To keep mathematics from pulling other requests, the discipline
and branch heads now use a uniform prior, and the floor was chosen again
on the 100 tuned requests (0.06). On the 40 unseen requests the rules
reach 34/40, the weights 30/40 and "both" 35/40: the gain of "both" is
again one request, as in Section 6, and as small. While the words came in
it was sometimes none (31/40 for both and rules at one step), so it is not
a stable result. In five-fold
cross-validation: weights 119/140, rules 133/140, both 134/140.

---

Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny ·
SPDX-License-Identifier: CC-BY-NC-SA-4.0
