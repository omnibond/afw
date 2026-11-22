#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
afw exit code (#530): a compile error, an uncaught throw or a failing
test_script exits non-zero; a good expression, script or test_script exits 0.
"""

from __future__ import print_function

import os
import subprocess
import tempfile


GOOD_TEST = """#!/usr/bin/env -S afw --syntax test_script
//?
//? testScript: exit_code_good.as
//? description: passes
//? sourceType: script
//?
//? test: adds
//? description: 1 + 1 is 2
//? expect: 2
//? source: return 1 + 1;
"""

BAD_TEST = GOOD_TEST.replace("//? expect: 2", "//? expect: 3")
ERROR_TEST = GOOD_TEST.replace("return 1 + 1;", 'throw "boom";')


def _case(name, description, passed, error=None):
    return {
        "test": name,
        "description": description,
        "passed": bool(passed),
        "skip": False,
        "error": error,
    }


def _run(args):
    return subprocess.run(
        ["afw"] + args,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=20,
    )


def _check(tests, name, description, args, want_zero):
    run_ = _run(args)
    ok = (run_.returncode == 0) == want_zero
    tests.append(_case(
        name, description, passed=ok,
        error=None if ok else "returncode={} stdout={!r} stderr={!r}".format(
            run_.returncode,
            (run_.stdout or b"")[:300].decode("utf-8", "replace"),
            (run_.stderr or b"")[:300].decode("utf-8", "replace")),
    ))


def run():
    description = "afw exits non-zero after a compile error, a throw or a failed test (#530)"
    tests = []
    try:
        with tempfile.TemporaryDirectory(prefix="afw-exit-") as tmp:
            def write(name, text):
                path = os.path.join(tmp, name)
                with open(path, "w") as f:
                    f.write(text)
                return path

            _check(tests, "x-compile-error", "-x with a compile error is non-zero",
                   ["-s", "script", "-x", "let x = ;"], False)
            _check(tests, "x-throw", "-x with an uncaught throw is non-zero",
                   ["-s", "script", "-x", 'throw "boom";'], False)
            _check(tests, "x-good", "-x with a good expression is 0",
                   ["-x", "1 + 1"], True)
            _check(tests, "x-good-script", "-x with a good script is 0",
                   ["-s", "script", "-x", "let x = 1; return x;"], True)
            _check(tests, "file-compile-error", "script file with a compile error is non-zero",
                   ["-s", "script", write("bad.as", "let x = ;\n")], False)
            _check(tests, "file-throw", "script file with an uncaught throw is non-zero",
                   ["-s", "script", write("throw.as", 'throw "boom";\n')], False)
            _check(tests, "file-good", "script file returning 0 is 0",
                   ["-s", "script", write("good.as", "let x = 1;\nreturn 0;\n")], True)
            _check(tests, "file-return-3", "script file returning 3 still exits 3 (not 0)",
                   ["-s", "script", write("three.as", "return 3;\n")], False)
            _check(tests, "test-script-pass", "passing test_script is 0",
                   ["-s", "test_script", write("good_test.as", GOOD_TEST)], True)
            _check(tests, "test-script-fail", "failing test_script is non-zero",
                   ["-s", "test_script", write("bad_test.as", BAD_TEST)], False)
            _check(tests, "test-script-error", "test_script whose source throws is non-zero",
                   ["-s", "test_script", write("err_test.as", ERROR_TEST)], False)
    except FileNotFoundError as e:
        tests.append(_case(
            "setup", "afw on PATH", passed=False,
            error="afw not on PATH (./afwdev build --cdev --install): " + str(e),
        ))
    except Exception as e:
        tests.append(_case("setup", "Run afw exit code cases", passed=False, error=str(e)))

    return {
        "description": description,
        "tests": tests,
    }
