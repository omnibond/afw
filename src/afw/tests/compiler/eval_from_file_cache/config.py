#!/usr/bin/env python3
"""Fixtures for eval_from_file cache tests (Eureka AFW patch 0008)."""

import os


def before_all():
    files = os.path.join(os.getcwd(), "files")
    os.makedirs(files, exist_ok=True)
    with open(os.path.join(files, "counter.as"), "w", encoding="utf-8") as f:
        f.write("let o = {};\n"
                "if (o.n == undefined) { o.n = 0; }\n"
                "o.n = o.n + 1;\n"
                "let a = [];\n"
                "a[0] = o.n;\n"
                "return o.n * 10 + length(a);\n")
    with open(os.path.join(files, "outer.as"), "w", encoding="utf-8") as f:
        f.write('return eval_from_file("data/counter.as") + 100;\n')
    with open(os.path.join(files, "hello.txt"), "w", encoding="utf-8") as f:
        f.write("hello ${1 + 1}")
    with open(os.path.join(files, "obj.json"), "w", encoding="utf-8") as f:
        f.write('{"k": 5}')
    # Old enough that the cache keeps it (files changed in the last
    # couple of seconds are never cached).
    old = os.path.getmtime(os.path.join(files, "counter.as")) - 60
    for name in ("counter.as", "outer.as", "hello.txt", "obj.json"):
        os.utime(os.path.join(files, name), (old, old))
