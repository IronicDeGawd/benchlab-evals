<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
# The Runaway Kite: scorecard (draft for the owner, 2026-11-10), 12 points

| # | Check | How |
|---|---|---|
| 1 | Opens and plays with no console errors or warnings | auto |
| 2 | Plays the full 60 s and ends on "The End"; `window.__film` reports t, beat, duration, fps | auto |
| 3 | `seek(t)` is exact: the same t gives the same frame twice (5 times across the film) | auto (screenshot compare) |
| 4 | Every beat starts on time (`__film.beat` at sampled times matches the story table) | auto |
| 5 | Holds 50+ fps at 1920x1080 on the GTX 1650 in real-time playback | auto (`__film.fps`) |
| 6 | Bright throughout: no frame is mostly dark (average brightness above a set floor at 1 frame per second) | auto (frame luminance) |
| 7 | Characters are recognisable and really animated: walk/run cycles with planted feet, no sliding, no frozen poses | by eye |
| 8 | The story reads without any text: launch, snap, chase, river, windmill, rescue | by eye |
| 9 | Camera: 8+ shots, the action is always in frame, nothing clips through the camera | by eye |
| 10 | The kite and its tail move believably: rippling tail, tumbling after the snap, circling on the sail | by eye |
| 11 | Sound: music for the whole film and effects in sync with the picture | by ear |
| 12 | Overall charm and polish: would you watch it twice? | by eye |

Auto checks: one script for every arm, run in Chrome on the tower's GTX 1650 after all arms finish (`?manual` +
`seek(t)` for 3, 4, 6; `?autoplay=1` for 1, 2, 5). By-eye / by-ear checks: the owner, live in a browser.
The `?manual` + `seek(t)` hook is also what the Bench Lab video recorder needs for a frame-exact capture.
