# Sources of the seed evaluation set

Every question in `questions.seed.jsonl` rests on one or more official documents that the maintainer's AI assistant opened and read on **2026-12-16**. A human maintainer still has to review the set before it is relied on.
The check that backs each question is in [`verification.json`](verification.json):

- answerable question: a passage from the document that answers it (`must_contain`);
- not answerable: a term that the document does **not** contain (`must_not_contain`).

Run `python scripts/verify_sources.py` to repeat the automatic checks against the live sites.
Sources whose `robots.txt` asks automated clients to stay away are marked **manual**: the script does not fetch them.

## Important limits

- "Not answerable" means *not answerable from the documents listed in `expected_sources`*. The information may exist elsewhere. The absence check is a keyword check, backed by the assistant's reading of the document; it is not proof that no official source has the data.
- Legal texts change. InfoLEG's `norma.htm` is the text as first sanctioned; `texact.htm` is the updated text. For example, Ley 24.240 art. 34 says 5 days in the original and 10 days in the updated text. Each question names the version it uses.
- Questions about the Boletín Oficial de Río Negro Nº 6550 describe acts published on 2026-12-14. Later events (such as the result of a session) are not in it.
- Publication dates are only given where the document states them. The example corpus uses only Boletín Oficial Nº 6550 for that reason.

## Documents

| Document | Publisher | Opened on | robots.txt | Questions |
|---|---|---|---|---|
| [Constitución de la Nación Argentina (texto ordenado, Ley 24.430)](https://servicios.infoleg.gob.ar/infolegInternet/anexos/0-4999/804/norma.htm) | Infoleg / Ministerio de Justicia | 2026-12-16 | no robots.txt (404) | q001, q002, q003, q026, q030 |
| [Ley 27.275 - Derecho de acceso a la información pública (texto actualizado)](https://servicios.infoleg.gob.ar/infolegInternet/anexos/265000-269999/265949/texact.htm) | Infoleg / Ministerio de Justicia | 2026-12-16 | no robots.txt (404) | q004, q005, q006, q007, q008, q027, q028, q040 |
| [Ley 25.326 - Protección de los datos personales (texto actualizado)](https://servicios.infoleg.gob.ar/infolegInternet/anexos/60000-64999/64790/texact.htm) | Infoleg / Ministerio de Justicia | 2026-12-16 | no robots.txt (404) | q009, q028 |
| [Ley 24.240 - Defensa del Consumidor (texto actualizado)](https://servicios.infoleg.gob.ar/infolegInternet/anexos/0-4999/638/texact.htm) | Infoleg / Ministerio de Justicia | 2026-12-16 | no robots.txt (404) | q010, q029 |
| [Ley 26.657 - Derecho a la Protección de la Salud Mental (texto original sancionado)](https://servicios.infoleg.gob.ar/infolegInternet/anexos/175000-179999/175977/norma.htm) | Infoleg / Ministerio de Justicia | 2026-12-16 | no robots.txt (404) | q011 |
| [Constitución de la Provincia de Río Negro (texto definitivo, 1988)](https://web.legisrn.gov.ar/digesto/normas/documento?id=1988060019&e=DEFINITIVO) | Legislatura de Río Negro - Digesto Jurídico | 2026-12-16 | allows all | q012, q013, q014, q015, q016, q017, q031, q032 |
| [Boletín Oficial de Río Negro Nº 6550 (14-12-2026)](https://boletinoficial.rionegro.gov.ar/download/boletin/6550.pdf) | Secretaría Legal y Técnica de Río Negro | 2026-12-16 | `Disallow: /download/` (automated access not allowed) | q018, q019, q020, q033, q034, q035 |
| [Carta Orgánica Municipal de San Carlos de Bariloche (2007)](https://concejobariloche.gov.ar/index.php/legislacienuprincipal-382/carta-orgca-2007-menuprincipal-447) | Concejo Municipal de San Carlos de Bariloche | 2026-12-16 | allows all | q021, q022, q023, q024, q025, q036, q037, q038, q039 |

## Verification status

- Automatic (script): all documents except the Boletín Oficial de Río Negro.
- Manual: Boletín Oficial de Río Negro Nº 6550. It was downloaded once, by hand, and `robots.txt` disallows `/download/` for bots, so the script does not fetch it. A human maintainer should re-check those passages by hand, and decide whether to keep the questions that depend on this source.
