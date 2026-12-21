<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
Build this in the current folder as one file, index.html, then check your work (you may run commands, e.g. to validate the JavaScript) and fix anything broken before you finish.

Scene: a small island in a still mountain lake at dusk, with a red Japanese torii gate standing in the shallow water, rendered in real time with three.js.
- The sky fades from deep orange at the horizon to violet and dark blue overhead; a few stars come out as it darkens.
- A full moon rises slowly behind dark, layered mountain silhouettes.
- The lake mirrors the sky, the moon and the torii; gentle ripples spread across the water and distort the reflection.
- A cherry blossom tree on the island sheds pink petals that drift down on a light breeze and settle on the water.
- Dozens of fireflies glow and wander near the shore, each blinking on its own rhythm.
- Thin mist hangs low over the water and slowly drifts.
- The camera glides slowly along the shore, keeping the torii in frame.

Rules:
- One HTML file, index.html. Load three.js only from https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js (an ES module import; addons from the same version's examples/jsm folder are allowed).
- No other external files: no images, textures, models or fonts. Build everything procedurally (geometry, shaders, canvas-generated textures).
- It must fill the window, resize correctly, and run smoothly on a normal laptop GPU.
