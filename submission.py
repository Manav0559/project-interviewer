"""Entry point. Class mode: submission.py:MyCopilot. Standard input/output mode: python3 submission.py"""

import json
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from interviewer.copilot import Copilot  # noqa: E402


class MyCopilot(Copilot):
    """The class the harness loads."""


def serve():
    """Answer one JSON request per input line with one JSON reply per output line."""
    system = MyCopilot()
    out = sys.stdout
    sys.stdout = sys.stderr  # nothing but replies may reach standard output
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            req = json.loads(line)
            method = getattr(system, req["method"])
            result = method(**(req.get("params") or {}))
            reply = {"result": {} if result is None else result}
        except Exception as exc:  # report and keep the protocol clean
            traceback.print_exc(file=sys.stderr)
            reply = {"error": {"message": "%s: %s" % (type(exc).__name__, exc)}}
        out.write(json.dumps(reply, ensure_ascii=False, separators=(",", ":")) + "\n")
        out.flush()


if __name__ == "__main__":
    serve()
