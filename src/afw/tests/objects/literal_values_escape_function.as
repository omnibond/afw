#!/usr/bin/env -S afw --syntax test_script
//?
//? testScript: literal_values_escape_function.as
//? customPurpose: Part of core function tests
//? description: Object literals built in a function and kept by the caller keep their compile-literal values after the compiled unit is released.
//? sourceType: script
//?
//? test: literal-values-escape-eval-script
//? description: {kind: "disk"} pushed into a caller list from a function inside eval<script> survives the unit release
//? expect: 0
//? source: ...

let src = 'const m = {}; m.f = function (out) { for (const n of ["a", "b", "c"]) { let users = []; add_entries(out.r, [{kind: "disk", name: n, state: length(users) > 0 ? "attached" : "unattached", attachedTo: users, user: "", project: ""}]); } }; let out = {r: []}; m.f(out); m.f(out); return out.r;';
let all = [];
for (const i of [1, 2, 3, 4, 5, 6, 7, 8]) {
    let r = eval<script>(script(src));
    add_entries(all, r);
}
let junk = [];
for (const i of [1, 2, 3, 4, 5, 6, 7, 8]) {
    add_entries(junk, [eval<script>(script('let x = []; for (const j of [1,2,3,4,5,6,7,8,9,10]) { add_entries(x, [{zzzzzzzz: "yyyyyyyyyyyyyyyyyyyyyyyy"}]); } return x;'))]);
}
assert(length(all) === 48, "count");
for (const o of all) {
    assert(o.kind === "disk", "kind kept");
    assert(o.state === "unattached", "state kept");
}
assert(includes(stringify(all), "\"kind\":\"disk\""), "json");
return 0;
