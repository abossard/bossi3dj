// Sends each final frame to the host for Syphon. v0: only the window-capture mode's frame report; no readback yet.
export function createCapture(renderer, post, { invoke, mode }) {
  let lastReport = 0;
  if (mode === "ipc") console.warn("kit v0: no readback yet, Syphon gets no frames in ipc mode");
  return {
    afterRender(now, frames) {
      if (mode !== "sck" || now - lastReport < 200) return;
      lastReport = now;
      invoke("report_raf", { rendered: frames }).catch(() => {});
    },
  };
}
