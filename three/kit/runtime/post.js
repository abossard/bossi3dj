// The render chain from scene to the final frame. v0: AgX tone mapping and sRGB output straight to the canvas.
// `output` is the RenderTarget holding the final sRGB frame for capture.js, or null while the frame goes only to the canvas.
import * as THREE from "three/webgpu";

export async function createPost(renderer, scene, camera, settings, { width, height }) {
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.AgXToneMapping;
  await renderer.compileAsync(scene, camera);
  return {
    output: null,
    width,
    height,
    render() {
      renderer.toneMappingExposure = settings.exposure;
      renderer.render(scene, camera);
    },
  };
}
