<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
Build this in the current folder as one file, index.html, then check your work (you may run commands, e.g. to validate the JavaScript) and fix anything broken before you finish.

Scene: a lighthouse on a rocky cliff at night during a violent storm, rendered in real time with three.js.
- The ocean is dark and rough: animated, rolling waves that crash against the rocks below the cliff, with foam where they hit.
- The lighthouse is tall, white with red bands, a glowing lamp room at the top. Its beam rotates continuously and visibly cuts through the rain and mist as a light cone, lighting up whatever it sweeps over.
- Heavy rain falls across the whole scene, slanted by the wind.
- Every few seconds lightning flashes: the storm clouds light up from inside and the whole scene is briefly lit, sometimes with a visible bolt.
- Low, heavy clouds move across the sky.
- The camera drifts slowly around the scene so it feels cinematic, keeping the lighthouse in frame.

Rules:
- One HTML file, index.html. Load three.js only from https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js (an ES module import; addons from the same version's examples/jsm folder are allowed).
- No other external files: no images, textures, models or fonts. Build everything procedurally (geometry, shaders, canvas-generated textures).
- It must fill the window, resize correctly, and run smoothly on a normal laptop GPU.
