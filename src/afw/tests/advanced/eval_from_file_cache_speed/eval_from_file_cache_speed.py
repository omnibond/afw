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


UNCACHED_MAX = 2.0


def _ms(afw, work, base, expr):
    loop = ('let s = 0; for (let i = 0; i < %d; i = i + 1) '
            '{ let l = %s; s = s + l.f3(1, 2); } return s;')
    return _time(afw, work, loop % (N, expr)) - base


def run():
    description = "eval_from_file compile cache speed and secret opt-outs (Eureka patch 0008)"
    afw = os.environ.get("AFW_BIN") or shutil.which("afw")
    if not afw:
        return {"description": description, "tests": [
            _case("afw_found", "afw binary on PATH", False, "afw not found")]}
    with tempfile.TemporaryDirectory(prefix="afw_effc_") as work:
        os.makedirs(os.path.join(work, "inc"))
        body = _script()
        files = {
            # Cached.
            "lib.as": body,
            # Never cached: the name contains "secret" (Eureka's eureka_secret.as).
            "eureka_secret.as": body,
            # Never cached: the name contains "key" (Eureka's keys.as).
            "keys.as": body,
            # Never cached: not readable by others (mode 0600).
            "private.as": body,
            # Never cached: opt-out marker in a leading comment.
            "marked.as": "// afw:no-compile-cache\n" + body,
        }
        old = time.time() - 60
        for name, text in files.items():
            path = os.path.join(work, "inc", name)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            os.chmod(path, 0o600 if name == "private.as" else 0o644)
            os.utime(path, (old, old))
        with open(os.path.join(work, "afw.conf"), "w", encoding="utf-8") as f:
            f.write('[{type: "application", applicationId: "effc", '
                    'rootFilePaths: {"inc": "inc"}}]')
        loop0 = ('let s = 0; for (let i = 0; i < 0; i = i + 1) '
                 '{ let l = eval_from_file("inc/lib.as"); s = s + l.f3(1, 2); } return s;')
        try:
            base = min(_time(afw, work, loop0) for _ in range(2))
            compiled = _ms(afw, work, base, 'evaluate(compile_from_file("inc/lib.as"))')
            cached = _ms(afw, work, base, 'eval_from_file("inc/lib.as")')
            secret = _ms(afw, work, base, 'eval_from_file("inc/eureka_secret.as")')
            marked = _ms(afw, work, base, 'eval_from_file("inc/marked.as")')
            keyname = _ms(afw, work, base, 'eval_from_file("inc/keys.as")')
            private = _ms(afw, work, base, 'eval_from_file("inc/private.as")')
        except Exception as e:
            return {"description": description, "tests": [
                _case("run", "afw runs", False, str(e))]}
    def ratio(t):
        return compiled / max(t, 1e-6)
    def detail(name, t):
        return ("%s %.3f ms/call, compile_from_file+evaluate %.3f ms/call, ratio %.1f"
                % (name, 1000 * t / N, 1000 * compiled / N, ratio(t)))
    r_c, r_s, r_m = ratio(cached), ratio(secret), ratio(marked)
    r_k, r_p = ratio(keyname), ratio(private)
    d_c, d_s, d_m = detail("lib.as", cached), detail("eureka_secret.as", secret), detail("marked.as", marked)
    d_k, d_p = detail("keys.as", keyname), detail("private.as (0600)", private)
    return {"description": description, "tests": [
        _case("eval_from_file_reuses_compile",
              "eval_from_file of an ordinary file is at least %.0fx cheaper than a compile per call: %s"
              % (RATIO, d_c), r_c >= RATIO, None if r_c >= RATIO else d_c),
        _case("secret_named_file_is_not_cached",
              "a file named *secret* (eureka_secret.as) compiles every call (ratio <= %.1f): %s"
              % (UNCACHED_MAX, d_s), r_s <= UNCACHED_MAX, None if r_s <= UNCACHED_MAX else d_s),
        _case("marked_file_is_not_cached",
              "a file with afw:no-compile-cache compiles every call (ratio <= %.1f): %s"
              % (UNCACHED_MAX, d_m), r_m <= UNCACHED_MAX, None if r_m <= UNCACHED_MAX else d_m),
        _case("key_named_file_is_not_cached",
              "a file named *key* (keys.as) compiles every call (ratio <= %.1f): %s"
              % (UNCACHED_MAX, d_k), r_k <= UNCACHED_MAX, None if r_k <= UNCACHED_MAX else d_k),
        _case("owner_only_file_is_not_cached",
              "a file not readable by others (0600) compiles every call (ratio <= %.1f): %s"
              % (UNCACHED_MAX, d_p), r_p <= UNCACHED_MAX, None if r_p <= UNCACHED_MAX else d_p),
    ]}
