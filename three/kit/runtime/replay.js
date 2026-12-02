// Plays a recorded OSC stream (docs/port/osc/*.jsonl or .jsonl.gz: a header line, then one {"t", "a", "v"} per message,
// t in song seconds) into the page as if the host had delivered it, in order and at its times.

export function parseRecording(text) {
  const times = [];
  const msgs = [];
  for (const line of text.split("\n")) {
    if (!line) continue;
    const m = JSON.parse(line);
    if (typeof m.t !== "number" || typeof m.a !== "string" || !Array.isArray(m.v)) continue;
    times.push(m.t);
    msgs.push({ addr: m.a, args: m.v, rx_ms: null });
  }
  return { times, msgs };
}

export async function loadRecording(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`replay: ${url} answered ${res.status}`);
  const body = url.endsWith(".gz") ? res.body.pipeThrough(new DecompressionStream("gzip")) : res.body;
  return parseRecording(await new Response(body).text());
}

// upTo(songT) returns the messages recorded after the previous call up to songT, in order (the same array, refilled).
export function createReplay({ times, msgs }) {
  const out = [];
  let i = 0;
  return {
    upTo(songT) {
      out.length = 0;
      while (i < times.length && times[i] <= songT) out.push(msgs[i++]);
      return out;
    },
  };
}
