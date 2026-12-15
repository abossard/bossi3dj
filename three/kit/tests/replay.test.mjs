import { test } from "node:test";
import assert from "node:assert/strict";
import { createReplay, parseRecording } from "../runtime/replay.js";

const TEXT = [
  '{"song": "x.mp3", "pre_roll_s": 3.0}',
  '{"t":-1.0,"a":"/vj/level","v":[0.2]}',
  '{"t":0.5,"a":"/vj/shock","v":[1.0]}',
  '{"t":0.51,"a":"/vj/shock","v":[0.0]}',
  '{"t":2.0,"a":"/vj/level","v":[0.9]}',
  "",
].join("\n");

test("parse skips the header and keeps order", () => {
  const rec = parseRecording(TEXT);
  assert.deepEqual(rec.times, [-1.0, 0.5, 0.51, 2.0]);
  assert.deepEqual(rec.msgs[1], { addr: "/vj/shock", args: [1.0], rx_ms: null });
});

const windows = [
  ["catch-up before from", [0], [["/vj/level", 0.2]]],
  ["a pulse inside one frame", [0, 0.6], [["/vj/shock", 1.0], ["/vj/shock", 0.0]]],
  ["nothing new", [0, 0.6, 1.0], []],
  ["end of song", [0, 0.6, 1.0, 9], [["/vj/level", 0.9]]],
];
for (const [label, calls, want] of windows) {
  test(`upTo: ${label}`, () => {
    const replay = createReplay(parseRecording(TEXT));
    let got;
    for (const t of calls) got = replay.upTo(t);
    assert.deepEqual(got.map((m) => [m.addr, m.args[0]]), want);
  });
}
