// Unit tests of the poses of the item planet-scale (tools/planet_scale_shots.mjs), no GPU.
//
//   node --test three/scenes/synth_borg/tests/planet_scale.test.mjs
//   CITY_PACKAGE=<folder> node --test ...      (default: project/city-package/artifacts/package)
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { POSES, heightOf, newFrame, poseFrame } from "../frame.js";
import { WALL_DISTANCE, descent, farWall, poseToward } from "../tools/planet_scale_shots.mjs";

const SCENE = join(dirname(fileURLToPath(import.meta.url)), "..");
const DIR = process.env.CITY_PACKAGE ?? join(SCENE, "project/city-package/artifacts/package");
const manifest = JSON.parse(readFileSync(join(DIR, "manifest.json")));
const readBin = (file) => { const b = readFileSync(join(DIR, file)); return b.buffer.slice(b.byteOffset, b.byteOffset + b.length); };
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

test("poseToward is the inverse of poseFrame for the position, the heading and the tilt", async (t) => {
  for (const pose of POSES) {
    await t.test(pose.name, () => {
      const f = poseFrame(pose, newFrame());
      const back = poseToward(f.eye, [-f.back[0], -f.back[1], -f.back[2]], pose.lens);
      for (const k of ["lon", "lat", "height", "pitch"]) assert.ok(Math.abs(back[k] - pose[k]) < 1e-6, `${k}: ${back[k]} against ${pose[k]}`);
      assert.ok(Math.abs(((back.yaw - pose.yaw + 540) % 360) - 180) < 1e-6, `yaw: ${back.yaw} against ${pose.yaw}`);
    });
  }
});

test("the wall: the camera is 1 m in front of a tower wall on the far side and looks at its centre", () => {
  const wall = farWall(manifest, readBin);
  const f = poseFrame(poseToward(wall.eye, wall.look, 24), newFrame());
  assert.ok(wall.angleFromExchange > 170, `the batch is ${wall.angleFromExchange} degrees from the Exchange`);
  assert.ok(Math.abs(dot(wall.eye.map((c, k) => c - wall.centre[k]), wall.normal) - WALL_DISTANCE) < 1e-9, "1 m from the wall plane");
  assert.ok(Math.abs(dot(f.back, wall.normal) - 1) < 1e-9 && f.eye.every((c, k) => Math.abs(c - wall.eye[k]) < 1e-6), "the pose gives the eye and the view");
  assert.ok(Math.abs(heightOf(wall.eye) - wall.height) < 2, "the eye is at the height of the wall centre");
});

test("the descent: 20 stops, from the height of the orbit pose to that of the street pose, each lower than the one before", () => {
  const stops = descent(20);
  assert.equal(stops.length, 20);
  assert.equal(stops[0].height, POSES.find((p) => p.name === "orbit").height);
  assert.ok(Math.abs(stops[19].height - POSES.find((p) => p.name === "street").height) < 1e-9);
  stops.slice(1).forEach((s, i) => assert.ok(s.height < stops[i].height));
});
