# State trace of the SYNTH-BORG simulation

This file defines the trace that item `simulation-core` compares. Two writers make it: the reference writer runs the Python `Fabric` (`blender/scenes/synth_borg/fabric.py`), and the port writer runs the JavaScript port (`three/scenes/synth_borg/sim/`). Both use this format.

## Run

- Seed: the diagnostic seed, 1 unless the command says other. `Fabric(seed)` with 144 vehicles, the default count (`fabric.py:45`).
- Controls: the defaults of the `borg` rows of `osc/contract.json`, read the same way as `runtime.controls` (`runtime.py:30-32`). No cue, no pulse.
- Step: one call of `advance(1/30, controls)` for each step. `1/30` is `fabric.STEP` (`fabric.py:20`), so each call makes one step of `Fabric` (`fabric.py:235`). 180 s are 5,400 steps.
- Inside one step, the traffic makes 2 or 3 ticks of 1/60 s, because `Fabric` scales its time by the traffic control (`fabric.py:239`, `fabric.py:244`, `traffic.py:509-511`). The trace records the state after each step, not after each traffic tick.
- The show calls `advance` with the real frame time, limited to 0.12 s (`runtime.py:298`). `Fabric` collects that time and makes the same steps (`fabric.py:232-235`). The trace is a diagnostic at a fixed call size.

## Files

A trace is one folder. All numbers are in metres, seconds and radians. Positions are in the street frame of the traffic: metres east, north and above the street (`traffic.py:1`), not on the Planet.

| File | Content | Shape and type |
|---|---|---|
| `header.json` | format version 1, seed, step, steps, vehicle count, flock count, the controls, and the shape of each binary file | JSON |
| `events.jsonl` | one line for each event, in emit order | JSON lines |
| `vehicles.f64` | the position `x, y, h` of each vehicle, row 0 before the first step, row k after step k | (steps + 1) x 144 x 3, float64 |
| `flocks.f64` | the newest wake point of each flock, `wake[i, head]` (`fabric.py:207-216`), rows as above | (steps + 1) x 12 x 3, float64 |
| `swarm.f32` | all swarm points (`fabric.py:218-229`), row 0 before the first step, row s after step 30 s (each second) | (seconds + 1) x 12 x 128 x 3, float32 |

Binary files are little-endian, row-major, with no header and no padding. `flocks.f64` holds float32 values, written as float64.

### One event line

```
{"kind":"arrival","location":[x,y,h],"payload":{...},"source":"vehicle:0007","tick":412,"time":13.733333333333333}
```

- `kind`, `source`, `location` and `payload` are the fields of `Fabric.emit` (`fabric.py:101`). `version` is always 1 and is not written.
- `time` is `Fabric.time` at the emit, in seconds. `tick` is `Fabric.ticks`, the step count (`fabric.py:237-238`).
- `location` is in metres. For a signal on a vehicle it is the vehicle position, for a transfer it is the passenger position in survey metres (`transfer.py:1`).
- Payload tuples are written as lists: a route is a list of edges, an edge is `[[i, j], [i, j]]` of junction numbers.

## Same bytes for two runs

- A writer writes no time of day, no host name, no path and no run number into the trace. Those go into the report of the command, next to the trace.
- JSON: keys sorted, separators `,` and `:` with no spaces, one event for each line, `\n` at the end of each line. Each writer prints a number with the shortest text that reads back as the same float64 (Python `repr`, JavaScript `Number.prototype.toString`). The two writers can print the same number in two ways (`1e-07` and `1e-7`, `100.0` and `100`), so the comparison reads numbers, not bytes.
- The simulation reads no clock and no random source other than its seed. The same writer with the same seed gives the same bytes. The command checks this with the SHA-256 of each file from two runs.

## Random numbers

The port makes the same random numbers as Python from the seed alone. No Python process and no number table is in the show path, and each start with a new seed gives a new city state.

| Generator in Python | Where | Port |
|---|---|---|
| `random.Random(seed)` | `Fabric.rng` (`fabric.py:47`), `Traffic.rng` (`traffic.py:274`) | Mersenne Twister MT19937 with the CPython seeding: `init_by_array` on the 32-bit words of the seed. `random()`, `getrandbits(k)`, `_randbelow(n)` by rejection with `bit_length(n)` bits, `randint`, `choice`, `choices` (cumulative weights, `bisect_right`), `uniform`, `shuffle`, as in CPython 3.13 `Lib/random.py`. |
| `random.Random(seed ^ 74359)` | `Fabric.power_rng` (`fabric.py:55`) | same |
| `random.Random(1980)` | the street plan (`traffic.py:118`) | same |
| `np.random.default_rng(seed).uniform(0, 1, (12, 128, 4))` cast to float32 | `Fabric.noise` (`fabric.py:88`) | `SeedSequence(seed)` gives 4 words of 64 bits, they seed PCG64 (XSL-RR 128/64), each value is `(next64 >> 11) * 2^-53`, cast to float32. |

A choice with one option still draws numbers (`choice` of a list of 1 calls `getrandbits(1)` until it gets 0). The port keeps each draw, in the order of the Python lines.

## Orders and number rules that the port keeps

- Dict and list orders: the junctions in order `i` then `j`, the exits in order east, north, west, south (`traffic.py:110-111`); the candidate list before the shuffle (`traffic.py:116-118`); the stops in the order of `STATIONS` (`traffic.py:97-106`), which sets the order of the draws at `traffic.py:289-290` and `traffic.py:522-525`; the impedance draws in junction and exit order (`fabric.py:75`); the floor draws row by row (`fabric.py:78`); the vehicles in fleet order (`traffic.py:375`, `traffic.py:526`); the disturbed links in insertion order (`traffic.py:517`).
- Queues: `heapq` pops the smallest tuple. The tuples of `_path` (`traffic.py:137-160`) and of the wave queue (`fabric.py:135`, `fabric.py:183`) have a total order, so any heap with the same tuple order pops the same sequence.
- Ties: `min` keeps the first smallest vehicle (`fabric.py:119`). `bisect_right` in `choices`.
- Sums: cumulative weights add from left to right (`traffic.py:306-310`, `fabric.py:113`, `fabric.py:202`).
- Rounding: `round` rounds half to even (`fabric.py:37`). `int` cuts toward zero (`traffic.py:525`). `math.remainder` is the IEEE remainder (`traffic.py:267`). A negative index wraps (`fabric.py:209`, `fabric.py:221`).
- float32: `field`, `floor`, `current`, `feed`, `traction`, `drive`, `heat`, `wake`, `noise` and `swarm` are float32 arrays. NumPy 2 casts a Python float to float32 before it meets a float32 value (NEP 50), and it calculates in float32. The port rounds each such result to float32. The flock choice adds its weights in float32 and multiplies `random()` by a float32 total (`fabric.py:199-202`); the port does the same. A Python tuple minus a float32 row is float64 (`fabric.py:215`).

## The comparison

- Events: the same count, and for each line the same `kind`, `source` and `tick`, `time` within 1e-9 s, `location` within 0.01 m, the same payload keys, the same strings, booleans and lists, and payload numbers within 1e-6.
- Positions: vehicles, flocks and swarm within 0.01 m at each row. The command reports the largest difference and the first row above the limit.
- Picture times: the port runs at 30, 60 and 120 calls of `advance` each second (1/30, 1/60 and 1/120 s). At each picture time it gives the vehicle positions interpolated between the two last steps. The command compares them with the reference rows interpolated at the same time, and the three rates with each other at the times that they share, within 0.01 m.
