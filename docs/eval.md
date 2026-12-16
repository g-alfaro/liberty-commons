# Evaluation set and harness (v0.1)

License: CC BY 4.0 for the data and this text, Apache-2.0 for the code.

## What it measures

Whether a system that answers questions about public records:

1. cites the right official source;
2. abstains when the records do not contain the answer (and only then);
3. never writes a sentence without evidence;
4. labels each sentence with the right provenance class.

The harness scores **answers**, not systems. Any system can use it: produce one answer per question in the [provenance format](../spec/provenance.md), then run the harness.

## Question format

One JSON object per line (`eval/questions.seed.jsonl`, schema in `eval/question.schema.json`):

| Field | Meaning |
|---|---|
| `id` | `q001`, `q002`, ... |
| `jurisdiction` | `AR-national`, `AR-RN`, `AR-RN-Bariloche`, ... |
| `question` | The question, in Spanish. |
| `answerable` | `true` if the documents in `expected_sources` answer it. |
| `expected_sources` | Official URLs. For answerable questions: what a good answer cites. For the others: the documents that were checked and do not contain the answer. |
| `expected_provenance` | Optional. The class each expected source should carry when cited. |
| `notes` | Why, with the article or decree number. |

"Not answerable" always means *not answerable from the listed documents*. See [`eval/sources.md`](../eval/sources.md) for how each question was checked and the limits of that check.

## Answer format

One answer per line (`answers.jsonl`): an object from the provenance spec with an extra `question_id` field.

## Metrics

| Metric | Definition |
|---|---|
| Citation precision | Expected sources cited / sources cited, over answered answerable questions. |
| Citation recall | Expected sources cited / expected sources, over **all** answerable questions. Abstaining counts as zero. |
| All expected sources cited | Share of answerable questions where every expected source was cited. |
| Correct abstention | Share of not-answerable questions where the system abstained. |
| Unwarranted answer | Share of not-answerable questions where the system answered. |
| Incorrect abstention | Share of answerable questions where the system abstained. |
| Sentences without evidence | Sentences with no evidence. Counted even if the answer fails the schema. |
| Wrong-class sentences | Sentences whose class differs from `expected_provenance` for a cited source. Only sentences citing a source with an expected class are checked. |

URLs are compared ignoring case in the scheme and host, fragments and a trailing slash. A metric is `null` when its denominator is zero. The harness does **not** judge whether the text of a sentence is true; it checks the citation and the abstention behavior.

## Run it

```bash
# 1. produce answers with the toy systems (or with your own system)
liberty-commons example abstain --questions eval/questions.seed.jsonl --out answers.jsonl
liberty-commons example keyword --questions eval/questions.seed.jsonl \
  --corpus eval/corpus/fragments.jsonl --out answers.jsonl

# 2. score them
liberty-commons eval --questions eval/questions.seed.jsonl --answers answers.jsonl \
  --name "my system" --out-json report.json --out-md report.md
```

The two example systems are **only demonstrations**. One always abstains. The other matches words against four fragments of one official bulletin, so it answers few questions correctly and also answers some that it should not. Neither is Liberty Context.

## Seed set limits (v0.1)

- 40 questions: 25 answerable and 15 not answerable; 17 national, 14 Río Negro, 9 Bariloche.
- Built from 8 documents. It is a seed to start from, not a benchmark to rank systems.
- Facts come from the documents as read on 2026-12-16.

---

# Set de evaluación y arnés (v0.1): resumen en castellano

**Qué mide.** Si un sistema que responde sobre registros públicos cita la fuente oficial correcta, se abstiene cuando el registro no tiene la respuesta, no escribe frases sin evidencia y rotula bien la clase de procedencia de cada frase.

**Preguntas.** Un JSON por línea con `id`, `jurisdiction`, `question`, `answerable`, `expected_sources` y `notes`. "No respondible" significa que **los documentos listados no contienen la respuesta**; la información puede existir en otro lado.

**Respuestas.** Una por línea, en el formato de la spec más un campo `question_id`.

**Métricas.** Precisión y cobertura de citas; abstención correcta, respuesta indebida y abstención incorrecta; frases sin evidencia; frases con la clase equivocada. El arnés no juzga si el texto de una frase es verdadero.

**Cómo usarlo.** Ver los comandos de arriba. Los dos sistemas de ejemplo (uno que siempre se abstiene y otro de búsqueda por palabras) son solo demostraciones y no son el motor de Liberty Context.

**Límites.** La semilla tiene 40 preguntas (25 respondibles y 15 no) sobre 8 documentos oficiales leídos el 2026-12-16. Sirve como punto de partida, no para rankear sistemas.
