# Liberty Commons

Open building blocks for answers that show where they come from.

**Status: version 0.1, early.** The specification and the evaluation set are a starting point. Please read the [limits](#limits) before relying on them.

*Leé este documento en castellano: [README.es.md](README.es.md).*

## What it is

When a system answers a question about public records, a reader should be able to see, sentence by sentence:

- where the sentence comes from (which official document, which fragment, which date);
- what kind of statement it is: an official text, a human correction, an automatic transcript, or a summary written by the system;
- and, when the records say nothing, that the system **abstained** and where it looked.

Liberty Commons gives you three things to do that: a **specification**, a **validator** and an **evaluation set with a scoring harness**. It works with any system. It does not matter how the answers are produced.

## Why it exists

In Argentina, [Ley 27.275](https://servicios.infoleg.gob.ar/infolegInternet/anexos/265000-269999/265949/texact.htm) sets out the right of access to public information. Having the right is not enough if answers about public records cannot be checked. Shared, open ways to describe a citation and to test whether a system cites correctly and knows when to stay silent help anyone who builds, buys or audits such systems: public bodies, newsrooms, researchers and civic groups.

## What is included

| Folder | What it has |
|---|---|
| [`spec/`](spec/) | The provenance specification: a JSON Schema ([draft 2020-12](https://json-schema.org/draft/2020-12/schema)), a written explanation in English and Spanish, and valid and invalid examples. |
| [`liberty_commons/validate.py`](liberty_commons/validate.py) | A Python validator for answers (`liberty-commons validate`). |
| [`eval/`](eval/) | The evaluation format and a seed set of 40 questions about Argentine national, Río Negro and Bariloche records. 15 of them cannot be answered from the listed documents, to test abstention. |
| [`liberty_commons/eval/`](liberty_commons/eval/) | The scoring harness: citation precision and recall, correct and incorrect abstention, sentences without evidence, sentences with the wrong class. Output in JSON and Markdown. |
| [`liberty_commons/examples/`](liberty_commons/examples/) | Two toy systems, only to show how to use the harness. |
| [`docs/`](docs/) | [Scope](docs/SCOPE.md) and [evaluation guide](docs/eval.md). |

`connectors/` holds polite readers for public official sources (currently the national Boletín Oficial, first section). See `connectors/README.md`.

## What is not included

This repository is separate from the product Liberty Context. It does **not** contain, and will not contain:

- the search and retrieval engine;
- prompts or the logic that builds answers;
- the user interface or the product's modules;
- data about customers or users;
- keys, internal addresses or deployment settings.

**Liberty Context is proprietary and is not open source.** It is not published here or anywhere else, and the open licenses of this repository do not apply to it. The names and logos are trademarks; see [TRADEMARKS.md](TRADEMARKS.md) before using them or naming a fork.

The two example systems are deliberately trivial. They are not Liberty Context and they are not a good way to answer questions. Everything here was written from scratch as a minimal reference. See [docs/SCOPE.md](docs/SCOPE.md).

## The one rule that matters

> **The class of a sentence is declared by the source. It is never deduced.**

A system must not guess whether a sentence is an official record from how it reads, from a missing speaker, or from its own confidence. The only class a system declares is `ai_inference`, and it declares it about itself. Details and examples: [spec/provenance.md](spec/provenance.md).

## Try it

You need Python 3.11 or newer. Work from a clone of this repository.

```bash
git clone https://github.com/g-alfaro/liberty-commons.git
cd liberty-commons
python -m venv .venv
. .venv/bin/activate
pip install -e ".[dev]"
```

Validate the valid and invalid examples. The valid ones should print `OK`, and each invalid one should print `FAIL` with the reason:

```bash
liberty-commons validate spec/examples/valid/*.json
liberty-commons validate spec/examples/invalid/*.json
```

Score a toy system on the seed set:

```bash
liberty-commons example keyword --questions eval/questions.seed.jsonl \
  --corpus eval/corpus/fragments.jsonl --out answers.jsonl
liberty-commons eval --questions eval/questions.seed.jsonl --answers answers.jsonl \
  --name "keyword example" --out-json report.json --out-md report.md
```

To score your own system, write one answer per question in the [provenance format](spec/provenance.md), one per line, each with a `question_id`, and run the second command. The metrics are defined in [docs/eval.md](docs/eval.md).

## Run the checks

```bash
ruff check . && ruff format --check . && mypy && pytest -q
python scripts/check_boundary.py
```

The last command fails if the repository mentions private product internals or looks like it contains a secret. The same checks run in [GitHub Actions](.github/workflows/ci.yml).

To re-check the seed questions against the live official sites, run `python scripts/verify_sources.py` (needs network access and `pdftotext`). It respects each site's `robots.txt`.

## Limits

- **The seed set is small.** It has 40 questions built from 8 official documents. It is meant to start from, not to rank systems.
- **"Not answerable" is relative.** It means the answer is not in the listed documents. The information may exist elsewhere.
- **The documents were opened and read by an AI assistant** on 2026-12-16, and the absence checks are keyword checks. A human review is still pending. See [eval/sources.md](eval/sources.md).
- **One source needs manual checking.** The Boletín Oficial de Río Negro asks automated clients not to fetch its PDF files, so the verification script skips it.
- **The harness checks citations and abstention, not truth.** It does not judge whether the words of a sentence are correct.
- **Legal texts change.** Each question says which version of a text it uses.

## Contributing and governance

Read [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md). Governance is a [draft](GOVERNANCE.md). Report security problems as described in [SECURITY.md](SECURITY.md). A contribution must never include code, prompts or data taken from a proprietary product.

## Licenses

- Code: [Apache-2.0](LICENSE).
- Specification, documentation and evaluation data: [CC BY 4.0](LICENSE-DATA).

The official documents that the evaluation questions point to belong to their publishers. This repository stores only short quotations and links.

## Contact

Gabriela Alfaro, gabriela.alfaro@libertycontext.com
