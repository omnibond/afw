#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Registry misses no longer scan every manifest (Eureka AFW patch 0007).
"""

from _afwdev.test.c_probe import run_c_probe


def run():
    return run_c_probe(
        "manifest_index_miss_probe.c",
        "manifest index for registry misses",
        [
            (
                "miss_is_cheap",
                "a function registry miss costs about the same as a hit "
                "(no scan of every _AdaptiveManifest_)",
            ),
            (
                "new_manifest_is_seen",
                "a manifest set after the index was built is used on the "
                "next miss (extension load is attempted)",
            ),
            (
                "core_hit_unchanged",
                "core functions still resolve",
            ),
        ],
    )
