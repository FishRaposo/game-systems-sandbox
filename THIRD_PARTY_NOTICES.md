# Third-party notices

## Vendored infrastructure runtime

This distribution contains the proven server import closure from the archived
`operator-shared-core` v1.3.0 source commit
`dbf276a7708da65b55e1f10b35af634b300d1f07`.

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

They are shipped under `src.internal.vendor_core`. References within the closure
were retargeted from the former top-level package name to this private namespace.
`redis.py` and `tasks.py` receive small local offline-compatibility patches so a
default installation imports without Redis or Celery; those integrations remain
available through the `workers` extra. No simulator math, bridge payload, or API
response key was changed.

The source is licensed under the MIT License. Its complete license text is included
in this repository's [LICENSE](LICENSE).
