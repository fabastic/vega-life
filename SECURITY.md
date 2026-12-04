# Security

The UI server (`ui/server.py`) is meant to run on your own machine:
- It listens on 127.0.0.1 unless you set `VEGA_HOST`.
- It can start and stop training processes.
- It reads and writes files under `runs/`.

Do not expose it to a network. `tests/test_server_security.py` covers its request checks.

To report a vulnerability, use GitHub's private vulnerability reporting on this repository ("Report a vulnerability"
under the Security tab) rather than a public issue.
