// See the 'COPYING' file in the project root for licensing information.
/*
 * Adaptive Framework manifest index probe (Eureka AFW patch 0007)
 *
 * Copyright (c) 2010-2024 Clemson University
 *
 */

#include "afw.h"

#include <stdio.h>
#include <string.h>
#include <time.h>

/**
 * @file manifest_index_miss_probe.c
 * @brief C probe: registry misses use the manifest index.
 */

#define IMPL_LOOPS 20000
#define IMPL_MAX_RATIO 10.0
#define IMPL_EXTRA_MANIFESTS 40

static const afw_utf8_t impl_hit = AFW_UTF8_LITERAL("add<integer>");
static const afw_utf8_t impl_miss =
    AFW_UTF8_LITERAL("zz_no_such_function_probe");
static const afw_utf8_t impl_new_fn = AFW_UTF8_LITERAL("zz_probe_fn");
static const afw_utf8_t impl_manifest_json = AFW_UTF8_LITERAL(
    "{\"extensionId\": \"zz_probe\","
    " \"modulePath\": \"/nonexistent/libzz_probe.so\","
    " \"registers\": [\"function/zz_probe_fn\"]}");
static const afw_utf8_t impl_afw = AFW_UTF8_LITERAL("afw");
static const afw_utf8_t impl_manifest_id = AFW_UTF8_LITERAL("zz_probe");


static double
impl_now(void)
{
    struct timespec ts;

    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + (double)ts.tv_nsec / 1e9;
}


static double
impl_time_lookups(const afw_utf8_t *id, afw_xctx_t *xctx)
{
    double t0;
    int i;

    t0 = impl_now();
    for (i = 0; i < IMPL_LOOPS; i++) {
        (void)afw_environment_get_function(id, xctx);
    }
    return impl_now() - t0;
}


/* Manifests like an installed set of extensions (none match the miss). */
static void
impl_add_extra_manifests(afw_xctx_t *xctx)
{
    const afw_object_t *manifest;
    const afw_utf8_t *json;
    const afw_utf8_t *id;
    int i;

    for (i = 0; i < IMPL_EXTRA_MANIFESTS; i++) {
        id = afw_utf8_printf(xctx->env->p, xctx, "zz_extra_%d", i);
        json = afw_utf8_printf(xctx->env->p, xctx,
            "{\"extensionId\": \"zz_extra_%d\","
            " \"modulePath\": \"/nonexistent/libzz_extra_%d.so\","
            " \"registers\": [\"function/zz_extra_%d_a\","
            " \"function/zz_extra_%d_b\", \"function/zz_extra_%d_c\","
            " \"adapter_type/zz_extra_%d\"]}",
            i, i, i, i, i, i);
        manifest = afw_compile_json_to_object(json, NULL,
            &impl_afw, afw_s__AdaptiveManifest_, id,
            false, xctx->env->p, xctx);
        afw_runtime_env_set_object(manifest, false, xctx);
    }
}


static int
impl_miss_is_cheap(afw_xctx_t *xctx)
{
    double hit;
    double miss;

    impl_add_extra_manifests(xctx);

    /* Warm up (first miss builds the index). */
    (void)afw_environment_get_function(&impl_miss, xctx);
    hit = impl_time_lookups(&impl_hit, xctx);
    miss = impl_time_lookups(&impl_miss, xctx);
    fprintf(stderr, "miss_is_cheap: %d hits %.4f s, %d misses %.4f s, "
        "ratio %.1f (max %.1f)\n",
        IMPL_LOOPS, hit, IMPL_LOOPS, miss,
        miss / (hit > 1e-9 ? hit : 1e-9), IMPL_MAX_RATIO);
    if (miss > hit * IMPL_MAX_RATIO && miss > 0.005) {
        return 1;
    }
    return 0;
}


static int
impl_new_manifest_is_seen(afw_xctx_t *xctx)
{
    const afw_object_t *manifest;
    afw_boolean_t threw;

    /* Build the index and see the miss. */
    if (afw_environment_get_function(&impl_new_fn, xctx) != NULL) {
        fprintf(stderr, "new_manifest_is_seen: unexpected function\n");
        return 1;
    }

    manifest = afw_compile_json_to_object(&impl_manifest_json, NULL,
        &impl_afw, afw_s__AdaptiveManifest_, &impl_manifest_id,
        false, xctx->env->p, xctx);
    afw_runtime_env_set_object(manifest, false, xctx);

    /* The new manifest names the function: the extension load is tried. */
    threw = false;
    AFW_TRY {
        (void)afw_environment_get_function(&impl_new_fn, xctx);
    }
    AFW_CATCH_UNHANDLED {
        threw = true;
    }
    AFW_ENDTRY;
    if (!threw) {
        fprintf(stderr, "new_manifest_is_seen: the new manifest was not "
            "consulted (no extension load attempted)\n");
        return 1;
    }
    return 0;
}


static int
impl_core_hit_unchanged(afw_xctx_t *xctx)
{
    if (!afw_environment_get_function(&impl_hit, xctx)) {
        fprintf(stderr, "core_hit_unchanged: add<integer> not found\n");
        return 1;
    }
    return 0;
}


int
main(int argc, char **argv)
{
    const afw_error_t *create_error;
    afw_xctx_t *xctx;
    const char *case_name;
    int rc;

    xctx = afw_environment_create(afw_version(), argc,
        (const char * const *)argv, &create_error);
    if (!xctx) {
        fprintf(stderr, "environment create failed\n");
        return 2;
    }

    case_name = (argc > 1) ? argv[1] : "";
    rc = 0;
    AFW_TRY {
        if (strcmp(case_name, "miss_is_cheap") == 0) {
            rc = impl_miss_is_cheap(xctx);
        }
        else if (strcmp(case_name, "new_manifest_is_seen") == 0) {
            rc = impl_new_manifest_is_seen(xctx);
        }
        else if (strcmp(case_name, "core_hit_unchanged") == 0) {
            rc = impl_core_hit_unchanged(xctx);
        }
        else {
            fprintf(stderr, "usage: manifest_index_miss_probe "
                "miss_is_cheap|new_manifest_is_seen|core_hit_unchanged\n");
            rc = 2;
        }
    }
    AFW_CATCH_UNHANDLED {
        fprintf(stderr, "%s: unexpected error\n", case_name);
        rc = 1;
    }
    AFW_ENDTRY;

    afw_environment_release(xctx);
    return rc;
}
