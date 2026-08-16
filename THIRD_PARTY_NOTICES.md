# Third-party notices

## Vendored infrastructure runtime

This distribution contains the package-private server runtime modules selected
from archived `operator-shared-core` v1.3.0 source commit
`dbf276a7708da65b55e1f10b35af634b300d1f07`. The isolated wheel checks prove the
runtime import set. `docparse.py` is intentionally vendored beyond the proven
runtime import set as an optional transitive document-parsing capability exposed
by the `document-parsers` extra; it is not needed by the simulator or default API.

The copied modules are:

- `__init__.py`
- `config.py`
- `database.py`
- `errors.py`
- `health.py`
- `logging.py`
- `redis.py`
- `tasks.py`
- `clients.py`
- `docparse.py`

They are shipped under `src.internal.vendor_core`. Each copied file was compared
with the named source commit; references within the selected module set were
retargeted from the former top-level package name to this private namespace.
`redis.py` and `tasks.py` receive small local offline-compatibility patches so a
default installation imports without Redis or Celery; those integrations remain
available through the `workers` extra. No simulator math, bridge payload, or API
response key was changed.

The source is licensed under the MIT License. Its complete license text is included
in this repository's [LICENSE](LICENSE).
