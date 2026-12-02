// The render chain from scene to the final frame on the canvas. v0: AgX tone mapping and sRGB output, no post passes.
// capture.js reads the canvas after render(), so the canvas holds the exact frame Syphon gets.
import * as THREE from "three/webgpu";

export async function createPost(renderer, scene, camera, settings) {
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.AgXToneMapping;
  await renderer.compileAsync(scene, camera);
  return {
    render() {
      renderer.toneMappingExposure = settings.exposure;
      renderer.render(scene, camera);
    },
  };
}
