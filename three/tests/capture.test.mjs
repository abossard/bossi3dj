import { test } from "node:test";
import assert from "node:assert/strict";
import {
  SLOT_FREE,
  SLOT_ENCODING,
  SLOT_MAPPING,
  SLOT_SENDING,
  alignBytesPerRow,
  normalizePixelFormat,
  parseSlotGeneration,
  parseCaptureOptions,
  createRingStateMachine,
} from "../kit/runtime/capture.js";

const strideCases = [
  [1920, 7680],
  [1280, 5120],
  [960, 3840],
  [1000, 4096],
  [64, 256],
  [65, 512],
];
for (const [width, want] of strideCases) {
  test(`alignBytesPerRow(${width}) === ${want}`, () => {
    assert.equal(alignBytesPerRow(width), want);
    assert.equal(want % 256, 0);
  });
}

const formatCases = [
  ["bgra8unorm", "bgra8"],
  ["bgra8unorm-srgb", "bgra8"],
  ["rgba8unorm", "rgba8"],
  ["rgba8unorm-srgb", "rgba8"],
  ["rgba8", "rgba8"],
  ["bgra8", "bgra8"],
];
for (const [raw, want] of formatCases) {
  test(`normalizePixelFormat(${raw}) === ${want}`, () => {
    assert.equal(normalizePixelFormat(raw), want);
  });
}

const genCases = [
  ["/__slot/a/1/index.html", 1],
  ["/__slot/planet/42/index.html", 42],
  ["__slot/b/7", 7],
  ["/__slot/a/0/index.html", null],
  ["/index.html", null],
  ["", null],
];
for (const [pathname, want] of genCases) {
  test(`parseSlotGeneration(${JSON.stringify(pathname)}) === ${want}`, () => {
    assert.equal(parseSlotGeneration(pathname), want);
  });
}

const optionCases = [
  ["defaults", { width: 1920, height: 1080 }, "", { ringDepth: 3, maxInFlight: 1, stagingMode: "direct", transferWidth: 1920, transferHeight: 1080 }],
  ["query ring 2 inflight 2 copy 720p", { width: 1920, height: 1080 }, "?capture_ring=2&capture_inflight=2&capture_staging=copy&capture_transfer=1280x720", { ringDepth: 2, maxInFlight: 2, stagingMode: "copy", transferWidth: 1280, transferHeight: 720 }],
  ["clamps out-of-range query values", { width: 1920, height: 1080 }, "?capture_ring=99&capture_inflight=99&capture_transfer=9999x9999", { ringDepth: 4, maxInFlight: 4, stagingMode: "direct", transferWidth: 1920, transferHeight: 1080 }],
];
for (const [label, opts, query, want] of optionCases) {
  test(`parseCaptureOptions: ${label}`, () => {
    assert.deepEqual(parseCaptureOptions(opts, query), want);
  });
}

test("ring state machine: full lifecycle FREE -> ENCODING -> MAPPING -> SENDING -> FREE", () => {
  const sm = createRingStateMachine(2, 1);
  const s0 = sm.acquireForEncode();
  assert.equal(s0, 0);
  assert.equal(sm.slots[0].state, SLOT_ENCODING);

  sm.finishEncode(s0);
  assert.equal(sm.slots[0].state, SLOT_MAPPING);

  const mapRes = sm.finishMap(s0);
  assert.equal(mapRes.action, "send");
  assert.equal(sm.slots[0].state, SLOT_SENDING);
  assert.equal(sm.activeSends, 1);

  const promoted = sm.finishSend(s0);
  assert.equal(promoted, -1);
  assert.equal(sm.slots[0].state, SLOT_FREE);
  assert.equal(sm.activeSends, 0);
});

test("ring state machine: drops readback when all slots busy and replaces stale queued frame LIFO", () => {
  const sm = createRingStateMachine(3, 1);
  const s0 = sm.acquireForEncode();
  sm.finishEncode(s0);
  assert.equal(sm.finishMap(s0).action, "send");

  const s1 = sm.acquireForEncode();
  sm.finishEncode(s1);
  assert.equal(sm.finishMap(s1).action, "queue");

  const s2 = sm.acquireForEncode();
  sm.finishEncode(s2);
  // All 3 slots busy -> next acquire drops readback cleanly without blocking.
  assert.equal(sm.acquireForEncode(), -1);
  assert.equal(sm.droppedReadback, 1);

  // s2 finishes mapping while s1 is still queued -> s1 is dropped/unmapped in favor of fresher s2.
  const res2 = sm.finishMap(s2);
  assert.equal(res2.action, "drop_previous_and_queue");
  assert.equal(res2.unmapId, s1);
  assert.equal(sm.slots[s1].state, SLOT_FREE);
  assert.equal(sm.droppedIpc, 1);

  // When s0 completes IPC, s2 is promoted directly to SENDING.
  const next = sm.finishSend(s0);
  assert.equal(next, s2);
  assert.equal(sm.slots[s2].state, SLOT_SENDING);
  assert.equal(sm.slots[s0].state, SLOT_FREE);
});

test("ring state machine: staged copy frees GPUBuffer before IPC settles while respecting maxInFlight", () => {
  const sm = createRingStateMachine(2, 1);
  const s0 = sm.acquireForEncode();
  sm.finishEncode(s0);
  assert.equal(sm.finishMap(s0).action, "send");

  sm.releaseBufferForStagedSend(s0);
  assert.equal(sm.slots[s0].state, SLOT_FREE);
  assert.equal(sm.activeSends, 1);

  // Freed slot 0 can immediately be reused for encoding while IPC is still in flight.
  const s1 = sm.acquireForEncode();
  assert.equal(s1, 1);
  const s0Again = sm.acquireForEncode();
  assert.equal(s0Again, 0);

  sm.finishEncode(s1);
  assert.equal(sm.finishMap(s1).action, "queue");
  const next = sm.finishSend(s0, true);
  assert.equal(next, s1);
  assert.equal(sm.activeSends, 1);
});
