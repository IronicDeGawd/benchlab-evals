<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
Make "The Runaway Kite", a 60-second animated short film that plays in the browser, as ONE self-contained HTML file.
Use three.js r160 from https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js (and its addons from the same
version on jsdelivr if you need them). No other files, images, fonts, video or audio files: every model, texture and
sound is made in code.

== LOOK ==
- Bright, sunny, colourful daytime, like a cheerful animated film: clear blue sky with soft clouds, warm sunlight,
  saturated colours, soft shadows. Never dark: no night, no storm, no scene where most of the frame is shadow.
- Stylised low-poly / toy-like world with smooth shading where it helps (rounded characters, soft ground).
- Renderer: ACES filmic tone mapping, sRGB output, shadow map from the sun, gentle fog for depth. 1920x1080 frame.

== WORLD ==
A small hillside village by a river, built from code:
- A grassy hill with a lone tree on top, where the story starts.
- Below it a village street of 6-10 small colourful houses with roofs, doors and windows, a market square with 3-4
  stalls (striped awnings, crates of fruit), bunting strung across the street.
- A river crossed by an arched stone bridge, a small wooden ferry boat on the water, reeds on the bank.
- A tall windmill on the far bank with 4 turning sails.
- Background: rolling hills, a few trees with leaves that sway, birds in the sky.

== CHARACTERS (all built from primitives, each clearly recognisable) ==
- MILA: a child in a yellow raincoat and red boots, about 1.1 m tall. Must walk, run, jump, point, reach up and cheer
  with real limb motion (no sliding feet: feet stay planted while walking).
- PIP: Mila's small brown dog with floppy ears and a wagging tail; trots, runs, jumps, barks (head bob).
- The KITE: a red and white diamond kite with a long tail of bows that ripples; its string is a visible curve.
- A grey GOOSE on the river and a MILLER (adult in a blue apron) at the windmill.

== STORY (timings are fixed; each beat starts at its time) ==
| Time | Beat |
|---|---|
| 0-6 s | Title card "The Runaway Kite" over a slow aerial push-in on the sunny village; it fades as the camera reaches the hill. |
| 6-14 s | On the hilltop, Mila runs into the wind and launches the kite; it climbs, Pip bounces around her. |
| 14-18 s | A gust: the string snaps (a visible snap and a little recoil), the kite tumbles away over the village. Mila's surprised reaction. |
| 18-30 s | Chase: Mila and Pip run down the hill path and through the market; the kite skims the bunting, an awning flaps, a few apples roll from a crate. |
| 30-38 s | The kite drops toward the river; Pip leaps onto the ferry; the goose honks and flaps; the kite skips off the water and lifts again. |
| 38-48 s | The kite snags on a windmill sail and is carried round in a slow circle, high up. Mila points up from the bridge. |
| 48-55 s | The miller stops the mill (sails slow to a stop with the kite at the bottom), unhooks the kite and hands it down to Mila. |
| 55-60 s | Mila hugs the kite, Pip jumps, everyone waves; the camera pulls back over the golden late-afternoon village (still bright, warm light) and an end card "The End" fades in. |

== CAMERA ==
- At least 8 shots with clear cuts or smooth moves: wide establishing shots, a close-up of Mila's face at the snap, a
  low tracking shot following Pip through the market, an over-the-shoulder shot looking up at the windmill.
- The camera never passes through objects; the action of each beat is always in frame and readable.

== SOUND (Web Audio, synthesised, no files) ==
- A light, happy music track (melody + bass + simple percussion) that runs the full 60 s and ends with the film.
- Sound effects in sync with the picture: wind gust, the string snap, footsteps, barks, the goose honk, a splash,
  the windmill creak, a final chime on the end card.
- Audio starts only after the viewer clicks "Play" (browsers block autoplay); the picture never waits for audio.

== CONTROLS ==
- Start screen: the title and a Play button. Space pauses and resumes; R restarts; the film loops back to the start
  screen when it ends.

== TESTING HOOKS ==
- ?autoplay=1 starts the film immediately with sound off (for automated tests).
- ?manual: the clock does not run by itself; window.seek(t) renders the exact frame for time t (seconds, 0-60) and
  returns after that frame is drawn. The same t must always give the same frame (all motion is a function of time:
  no Math.random without a fixed seed, no accumulated per-frame state that depends on the frame rate).
- Always expose window.__film = { t, playing, beat, duration, fps }, where beat is the index (0-7) of the current beat
  in the story table, duration is 60, and fps is the average of the last 60 frames.
- Log no errors or warnings to the console.

== PERFORMANCE ==
- At least 50 fps in Chrome on a GTX 1650 at 1920x1080 in real-time playback.
- Build geometry and materials once; no per-frame allocation in the render loop.
