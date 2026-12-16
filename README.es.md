# Liberty Commons

Piezas abiertas para que una respuesta muestre de dónde sale.

**Estado: versión 0.1, temprana.** La especificación y el set de evaluación son un punto de partida. Antes de apoyarte en ellos, leé los [límites](#límites).

*Read this in English: [README.md](README.md).*

## Qué es

Cuando un sistema responde una pregunta sobre registros públicos, quien lee debería poder ver, frase por frase:

- de dónde sale la frase (qué documento oficial, qué fragmento, qué fecha);
- qué tipo de afirmación es: un texto oficial, una corrección humana, una transcripción automática o un resumen redactado por el sistema;
- y, si el registro no dice nada, que el sistema **se abstuvo** y dónde buscó.

Liberty Commons ofrece tres cosas para lograrlo: una **especificación**, un **validador** y un **set de evaluación con un arnés de puntaje**. Sirve para cualquier sistema, no importa cómo produzca las respuestas.

## Por qué existe

En Argentina, la [Ley 27.275](https://servicios.infoleg.gob.ar/infolegInternet/anexos/265000-269999/265949/texact.htm) establece el derecho de acceso a la información pública. Tener el derecho no alcanza si las respuestas sobre registros públicos no se pueden comprobar. Contar con formas abiertas y compartidas de describir una cita, y de probar si un sistema cita bien y sabe callarse cuando corresponde, ayuda a quien construye, compra o audita estos sistemas: organismos públicos, redacciones, equipos de investigación y organizaciones cívicas.

## Qué incluye

| Carpeta | Qué tiene |
|---|---|
| [`spec/`](spec/) | La especificación de procedencia: un JSON Schema ([draft 2020-12](https://json-schema.org/draft/2020-12/schema)), una explicación escrita en inglés y castellano, y ejemplos válidos e inválidos. |
| [`liberty_commons/validate.py`](liberty_commons/validate.py) | Un validador en Python para las respuestas (`liberty-commons validate`). |
| [`eval/`](eval/) | El formato de evaluación y una semilla de 40 preguntas sobre registros nacionales, de Río Negro y de Bariloche. 15 no se pueden responder con los documentos listados, para probar la abstención. |
| [`liberty_commons/eval/`](liberty_commons/eval/) | El arnés de puntaje: precisión y cobertura de citas, abstención correcta e incorrecta, frases sin evidencia y frases con la clase equivocada. Salida en JSON y Markdown. |
| [`liberty_commons/examples/`](liberty_commons/examples/) | Dos sistemas de juguete, solo para mostrar cómo se usa el arnés. |
| [`docs/`](docs/) | El [alcance](docs/SCOPE.md) y la [guía de evaluación](docs/eval.md). |

`connectors/` tiene lectores respetuosos de fuentes oficiales públicas (hoy, el Boletín Oficial nacional, primera sección). Ver `connectors/README.md`.

## Qué no incluye

Este repositorio está separado del producto Liberty Context. **No** contiene, y no va a contener:

- el motor de búsqueda y recuperación;
- los prompts ni la lógica que arma las respuestas;
- la interfaz ni los módulos del producto;
- datos de clientes o de usuarios;
- claves, direcciones internas ni configuración de despliegue.

**Liberty Context es un producto propietario y no es de código abierto.** No se publica acá ni en ningún otro lugar, y las licencias abiertas de este repositorio no se le aplican. Los nombres y logos son marcas; leé [TRADEMARKS.md](TRADEMARKS.md) antes de usarlos o de ponerle nombre a un fork.

Los dos sistemas de ejemplo son triviales a propósito. No son Liberty Context ni una buena forma de responder preguntas. Todo se escribió desde cero como referencia mínima. Mirá [docs/SCOPE.md](docs/SCOPE.md).

## La regla que importa

> **La clase de una frase la declara la fuente. Nunca se deduce.**

Un sistema no puede adivinar si una frase es registro oficial por cómo se lee, porque falta un orador o por su propia confianza. La única clase que declara el sistema es `ai_inference`, y la declara sobre sí mismo. Los detalles y ejemplos están en [spec/provenance.md](spec/provenance.md).

## Probalo

Necesitás Python 3.11 o más nuevo. Trabajá desde un clon de este repositorio.

```bash
git clone https://github.com/g-alfaro/liberty-commons.git
cd liberty-commons
python -m venv .venv
. .venv/bin/activate
pip install -e ".[dev]"
```

Validá los ejemplos válidos e inválidos. Los válidos tienen que mostrar `OK`, y cada inválido, `FAIL` con el motivo:

```bash
liberty-commons validate spec/examples/valid/*.json
liberty-commons validate spec/examples/invalid/*.json
```

Puntuá un sistema de juguete sobre la semilla:

```bash
liberty-commons example keyword --questions eval/questions.seed.jsonl \
  --corpus eval/corpus/fragments.jsonl --out answers.jsonl
liberty-commons eval --questions eval/questions.seed.jsonl --answers answers.jsonl \
  --name "keyword example" --out-json report.json --out-md report.md
```

Para puntuar tu propio sistema, escribí una respuesta por pregunta en el [formato de procedencia](spec/provenance.md), una por línea y cada una con su `question_id`, y corré el segundo comando. Las métricas están definidas en [docs/eval.md](docs/eval.md).

## Correr los controles

```bash
ruff check . && ruff format --check . && mypy && pytest -q
python scripts/check_boundary.py
```

El último comando falla si el repositorio menciona detalles internos del producto o parece contener un secreto. Los mismos controles corren en [GitHub Actions](.github/workflows/ci.yml).

Para volver a comprobar las preguntas contra los sitios oficiales en vivo, corré `python scripts/verify_sources.py` (necesita red y `pdftotext`). Respeta el `robots.txt` de cada sitio.

## Límites

- **La semilla es chica.** Tiene 40 preguntas armadas con 8 documentos oficiales. Sirve para empezar, no para rankear sistemas.
- **"No respondible" es relativo.** Significa que la respuesta no está en los documentos listados. La información puede existir en otro lado.
- **Los documentos los abrió y leyó un asistente de IA** el 2026-12-16, y las comprobaciones de ausencia son por palabra clave. Falta una revisión humana. Mirá [eval/sources.md](eval/sources.md).
- **Una fuente requiere control manual.** El Boletín Oficial de Río Negro pide que los clientes automáticos no bajen sus PDF, así que el script de verificación la salta.
- **El arnés controla citas y abstención, no la verdad.** No juzga si las palabras de una frase son correctas.
- **Los textos legales cambian.** Cada pregunta indica qué versión de un texto usa.

## Cómo contribuir y gobernanza

Leé [CONTRIBUTING.md](CONTRIBUTING.md) y el [Código de conducta](CODE_OF_CONDUCT.md). La gobernanza es un [borrador](GOVERNANCE.md). Los problemas de seguridad se reportan como indica [SECURITY.md](SECURITY.md). Ningún aporte puede incluir código, prompts ni datos tomados de un producto propietario.

## Licencias

- Código: [Apache-2.0](LICENSE).
- Especificación, documentación y datos de evaluación: [CC BY 4.0](LICENSE-DATA).

Los documentos oficiales a los que apuntan las preguntas pertenecen a quienes los publican. Este repositorio guarda solo citas breves y enlaces.

## Contacto

Gabriela Alfaro, gabriela.alfaro@libertycontext.com
