# Provenance specification, v0.1

Machine-readable schema: [`provenance.schema.json`](provenance.schema.json) (JSON Schema draft 2020-12).
License: CC BY 4.0. Examples use a fictional body (`Example Municipal Council`) and `example.org`; they are not real records.

## Goal

An answer about public records should show, **sentence by sentence**, where it comes from and what kind of statement it is. If the records say nothing, the system should say so and show where it looked.

## The core rule

> **The class is declared by the source. It is never deduced.**

A system must not guess a class from the wording, the absence of a speaker or a session, or its own confidence. The class comes from what the source says about itself. The only class the system declares is `ai_inference`, and it declares it about itself (`class_declared_by: "system"`).

## Provenance classes

| Class | Meaning | `class_declared_by` |
|---|---|---|
| `official_record` | Text published by the issuing body. | `source` |
| `human_correction` | Text reviewed or corrected by a person. | `source` |
| `machine_transcript` | Automatic transcription, not reviewed. | `source` |
| `ai_inference` | Summary or wording written by the system. | `system` |

## Structure

An answer is an object with `spec_version` (`"0.1"`) and `abstained`.

**Answer** (`abstained: false`): `sentences` (at least one). Each sentence has `text`, `provenance_class`, `class_declared_by` and `evidence` (at least one). Each evidence has:

- `source`: `body` (issuing body), `document_type`, `official_id`;
- `url`;
- `published_date` (`YYYY-MM-DD`);
- `quoted_fragment` (the text cited);
- `data_cutoff_date` (`YYYY-MM-DD`): the date up to which the data was collected.

**Abstention** (`abstained: true`): `abstention` with `reason` and `sources_consulted` (at least one: `body`, `url`). An abstention has no `sentences`.

Beyond the schema, the validator checks that dates exist on the calendar, that `data_cutoff_date` is not earlier than `published_date`, and that no fragment is blank.

## Valid examples

See [`examples/valid/`](examples/valid/): an official-record answer, an AI-inference sentence backed by evidence, an answer mixing classes, and an abstention.

## Invalid examples

See [`examples/invalid/`](examples/invalid/). Each fails for one reason:

| File | Why it fails |
|---|---|
| `missing_class.json` | A sentence has no `provenance_class`. |
| `unknown_class.json` | The class is not one of the four. |
| `sentence_without_evidence.json` | `evidence` is empty. |
| `ai_inference_declared_by_source.json` | An inference cannot claim the source declared it. |
| `abstention_without_sources.json` | An abstention must list where the system looked. |
| `abstained_with_sentences.json` | An answer cannot both abstain and answer. |
| `cutoff_before_publication.json` | The data cutoff precedes the publication date. |
| `impossible_date.json` | `2025-02-31` is not a real date. |

## Validate

```bash
liberty-commons validate answer.json
```

or in Python: `from liberty_commons.validate import validate_answer`.

---

# Especificación de procedencia, v0.1 (resumen en castellano)

**Objetivo.** Una respuesta sobre registros públicos tiene que mostrar, frase por frase, de dónde sale y qué tipo de afirmación es. Si los registros no dicen nada, el sistema lo dice y muestra dónde buscó.

**Regla central.** La clase la declara la fuente; nunca se deduce. Un sistema no puede adivinarla por el estilo del texto ni por su propia confianza. La única clase que declara el sistema es `ai_inference`, y la declara sobre sí mismo.

**Clases.**
- `official_record`: texto publicado por el organismo.
- `human_correction`: revisado o corregido por una persona.
- `machine_transcript`: transcripción automática sin revisar.
- `ai_inference`: resumen o redacción del sistema.

**Cada frase** lleva su texto, su clase y al menos una evidencia. **Cada evidencia** indica la fuente (organismo, tipo de documento, identificador oficial), la URL, la fecha de publicación, el fragmento citado y la fecha de corte de los datos.

**Abstención.** Se marca `abstained: true`, con el motivo y la lista de fuentes consultadas (al menos una). No lleva frases.

**Validación.** Además del schema, el validador comprueba que las fechas existan, que el corte no sea anterior a la publicación y que ningún fragmento esté vacío. Se usa con `liberty-commons validate respuesta.json`.
