#!/usr/bin/env -S afw --syntax test_script --conf ./afw.conf
//?
//? testScript: eval_from_file_cache.as
//? customPurpose: Part of compiler category tests
//? description: eval_from_file keeps the same results with the compile cache (Eureka AFW patch 0008)
//? sourceType: script
//?
//? test: eval_from_file-fresh-instance-each-call
//? description: Each call evaluates again; objects and arrays from the file are new each time
//? expect: 0
//? source: ...

const a = eval_from_file("data/counter.as");
const b = eval_from_file("data/counter.as");
const c = eval_from_file("data/counter.as");
assert(a === 11, "first call " + string(a));
assert(b === 11, "second call " + string(b));
assert(c === 11, "third call " + string(c));
return 0;


//? test: eval_from_file-nested
//? description: A cached file can eval_from_file another cached file
//? expect: 0
//? source: ...

assert(eval_from_file("data/outer.as") === 111);
assert(eval_from_file("data/outer.as") === 111);
return 0;


//? test: eval_from_file-template-and-json
//? description: template is cached per compile type; json is not cached and still works
//? expect: 0
//? source: ...

assert(eval_from_file("data/hello.txt", "template") === "hello 2");
assert(eval_from_file("data/hello.txt", "template") === "hello 2");
assert(eval_from_file("data/obj.json", "json").k === 5);
assert(eval_from_file("data/obj.json", "json").k === 5);
return 0;


//? test: eval_from_file-rewrite-same-size-is-seen
//? description: A file rewritten right away with the same size is read again
//? expect: 0
//? source: ...

let sn = open_file("w1", "data/v.as", "w");
write(sn, "return 1;");
close(sn);
assert(eval_from_file("data/v.as") === 1);
sn = open_file("w1", "data/v.as", "w");
write(sn, "return 2;");
close(sn);
assert(eval_from_file("data/v.as") === 2);
sn = open_file("w1", "data/v.as", "w");
write(sn, "return 3;");
close(sn);
assert(eval_from_file("data/v.as") === 3);
assert(eval_from_file("data/v.as") === 3);
return 0;


//? test: eval_from_file-compile-error-not-cached
//? description: A compile error is reported each time and a fixed file then works
//? expect: 0
//? source: ...

let sn = open_file("w2", "data/bad.as", "w");
write(sn, "return (");
close(sn);
let errors = 0;
try { eval_from_file("data/bad.as"); } catch (e) { errors = errors + 1; }
try { eval_from_file("data/bad.as"); } catch (e) { errors = errors + 1; }
assert(errors === 2, "errors " + string(errors));
sn = open_file("w2", "data/bad.as", "w");
write(sn, "return 42;");
close(sn);
assert(eval_from_file("data/bad.as") === 42);
return 0;


//? test: eval_from_file-missing-file
//? description: A missing file still throws
//? expect: 0
//? source: ...

let threw = false;
try { eval_from_file("data/no-such-file.as"); } catch (e) { threw = true; }
assert(threw);
return 0;


//? test: eval_from_file-secret-and-marked-files-work
//? description: Files kept out of the cache (name contains secret, or the afw:no-compile-cache marker) evaluate fresh each call and see edits
//? expect: 0
//? source: ...

assert(eval_from_file("data/eureka_secret.as") === 11);
assert(eval_from_file("data/eureka_secret.as") === 11);
assert(eval_from_file("data/marked.as") === 7);
assert(eval_from_file("data/marked.as") === 7);
let sn = open_file("w3", "data/marked.as", "w");
write(sn, "// afw:no-compile-cache\nreturn 8;");
close(sn);
assert(eval_from_file("data/marked.as") === 8);
return 0;
