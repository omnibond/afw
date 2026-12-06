#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
eval_from_file reuses its compile (Eureka AFW patch 0008).

Times N calls of eval_from_file and N calls of
evaluate(compile_from_file(...)) (which always compiles) on the same
~400-line script in one afw process each. Without the cache both cost
one compile per call (ratio ~1). With it, eval_from_file is a stat()
plus an evaluate. The check is a ratio, so machine speed does not
matter.
"""

import os
import shutil
import subprocess
import tempfile
import time

N = 150
RATIO = 5.0


def _script():
    lines = ["let lib = {};"]
    for i in range(80):
        lines.append(
            "lib.f%d = function (a, b) { let x = a + b; let y = x * %d; "
            "if (y > 10) { return y - a; } return x + b; };" % (i, i + 1))
    lines.append("return lib;")
    return "\n".join(lines) + "\n"


def _case(name, description, passed, error=None):
    return {"test": name, "description": description,
            "passed": bool(passed), "skip": False, "error": error}


def _time(afw, work, source):
    t0 = time.perf_counter()
    out = subprocess.run(
        [afw, "-f", "afw.conf", "-s", "script", "-x", source],
        cwd=work, capture_output=True, text=True, timeout=600)
    elapsed = time.perf_counter() - t0
    text = out.stdout + out.stderr
    if out.returncode != 0 or "--- Error ---" in text:
        raise RuntimeError(text[-800:])
    return elapsed


def run():
    description = "eval_from_file compile cache speed (Eureka patch 0008)"
    afw = os.environ.get("AFW_BIN") or shutil.which("afw")
    if not afw:
        return {"description": description, "tests": [
            _case("afw_found", "afw binary on PATH", False, "afw not found")]}
    with tempfile.TemporaryDirectory(prefix="afw_effc_") as work:
        os.makedirs(os.path.join(work, "inc"))
        path = os.path.join(work, "inc", "lib.as")
        with open(path, "w", encoding="utf-8") as f:
            f.write(_script())
        old = time.time() - 60
        os.utime(path, (old, old))
        with open(os.path.join(work, "afw.conf"), "w", encoding="utf-8") as f:
            f.write('[{type: "application", applicationId: "effc", '
                    'rootFilePaths: {"inc": "inc"}}]')
        loop = ('let s = 0; for (let i = 0; i < %d; i = i + 1) '
                '{ let l = %s; s = s + l.f3(1, 2); } return s;')
        try:
            base = min(_time(afw, work, loop % (0, 'eval_from_file("inc/lib.as")'))
                       for _ in range(2))
            cached = _time(afw, work, loop % (N, 'eval_from_file("inc/lib.as")')) - base
            compiled = _time(afw, work, loop % (N, 'evaluate(compile_from_file("inc/lib.as"))')) - base
        except Exception as e:
            return {"description": description, "tests": [
                _case("run", "afw runs", False, str(e))]}
    ratio = compiled / max(cached, 1e-6)
    detail = ("eval_from_file %.3f ms/call, compile_from_file+evaluate "
              "%.3f ms/call, ratio %.1f (need >= %.1f)"
              % (1000 * cached / N, 1000 * compiled / N, ratio, RATIO))
    return {"description": description, "tests": [
        _case("eval_from_file_reuses_compile",
              "eval_from_file is at least %.0fx cheaper than a compile per call: %s"
              % (RATIO, detail),
              ratio >= RATIO, None if ratio >= RATIO else detail)]}
