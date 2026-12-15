// The kit's smoke scene: the smallest scene on the API, used by the kit's own checks.
// Centre luma follows /vj/level; the ring pulses on /vj/beat; each /vj/shock edge flips the ring's colour.
import * as THREE from "three/webgpu";
import { color, mix, uniform } from "three/tsl";

const level = uniform(0);
const beat = uniform(0);
const flip = uniform(0);

export default {
  name: "smoke",

  async init(ctx) {
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(40, ctx.width / ctx.height, 0.1, 100);
    camera.position.set(0, 0, 8);

    const backdrop = new THREE.MeshBasicNodeMaterial();
    backdrop.colorNode = mix(color(0x000000), color(0xffffff), level);
    const plane = new THREE.Mesh(new THREE.PlaneGeometry(40, 24), backdrop);
    plane.position.z = -2;
    scene.add(plane);

    const ringMat = new THREE.MeshBasicNodeMaterial();
    ringMat.colorNode = mix(color(0xe63946), color(0x2a9d8f), flip).mul(beat.mul(3).add(1));
    const ring = new THREE.Mesh(new THREE.TorusGeometry(1, 0.18, 24, 96), ringMat);
    ring.position.set(3.2, 1.2, 0);
    scene.add(ring);
    this.ring = ring;
    return { scene, camera };
  },

  update(f) {
    level.value = f.c.level;
    beat.value = f.c.beat;
    if (f.hits.shock % 2 === 1) flip.value = 1 - flip.value;
    this.ring.rotation.y = f.t * 0.8;
  },
};
