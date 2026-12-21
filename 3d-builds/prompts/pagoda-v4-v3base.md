<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
# Build a Japanese Pagoda — A Floating Voxel Sanctuary

Create a breathtaking, highly detailed voxel-art diorama of a traditional Japanese Buddhist temple complex, centered around an architecturally accurate five-story wooden pagoda (Goju-no-To), standing on a floating island above the clouds.

The result should feel like a meticulously handcrafted miniature world, not a generic Minecraft build. Every architectural element should be recognizable, deliberate, and thoughtfully constructed.

## 1. The Pagoda — Main Centrepiece

Build a traditional Japanese five-story wooden pagoda, with five clearly distinguishable floors, each progressively smaller towards the top.

**Architecture and proportions:**
- A square, symmetrical wooden structure with five distinct stories.
- Each successive floor approximately 10–12% narrower than the one below.
- Five broad, dramatically projecting roofs with elegant, gently curved rooflines.
- Distinctively upturned roof corners, particularly at the four corners of each level.
- Elaborate multi-layered wooden bracket systems (kumimono) supporting the projecting eaves.
- Visible wooden rafters beneath every roof, with repeating structural details.
- Vermilion-red wooden pillars contrasting against warm ivory wall panels.
- Dark timber framing, decorative lattice windows and traditional sliding doors.
- Small balconies and railings surrounding the upper floors.
- A prominent golden sorin finial rising above the fifth roof, featuring a lotus base, multiple ornamental rings, and a jewel-shaped terminal.

**Roof detailing:**
- Individually distinguishable rows of dark jade-green ceramic tiles.
- Raised roof ridges with ornamental ridge-end decorations.
- Gold accents at roof corners and ridge intersections.
- Visible layered construction rather than simple flat roof slabs.
- Small hanging wind bells beneath selected eaves.

The pagoda must have convincing architectural proportions. Avoid flat, repetitive roofs, cylindrical towers, generic Chinese-style architecture, or oversized decorative elements.

## 2. The Floating Island

Build an organic, floating island with a roughly circular or gently irregular silhouette.

The pagoda should dominate the composition, but the surrounding landscape should feel like a complete miniature world.

**Terrain:**
- Multiple layers of rich green grass and moss.
- Exposed dark soil and rocky stone formations beneath the island.
- A tapered, irregular rocky underside with individual protruding voxel formations.
- Small floating rock fragments surrounding the island.
- Natural variations in terrain height.

**Garden:**
- A carefully arranged Japanese garden surrounding the pagoda.
- A winding stone pathway leading from a traditional entrance gate to the pagoda.
- A small koi pond with clear turquoise water.
- An elegant arched wooden bridge crossing the pond.
- Japanese stone lanterns (tōrō) placed along the pathway.
- Small clusters of moss, flowers, ornamental grasses and bamboo.
- A traditional vermilion torii gate marking the entrance.

## Voxel Resolution and Geometry Constraints

The entire floating island should occupy approximately 160 voxels across its widest horizontal dimension.

Use a consistent, discrete voxel grid throughout the environment.

**Resolution requirements:**
- Target island diameter: 160 voxels.
- Maximum horizontal extent: 168 voxels.
- Target total island height: 100–115 voxels, including the floating underside.
- Use consistent voxel dimensions and avoid arbitrary sub-voxel geometry.
- Architectural details must be represented through actual voxel geometry rather than flat textures.

**Detail allocation:**
- Pagoda: approximately 30–36 voxels wide and 55–65 voxels tall.
- Each of the five floors must have sufficient vertical separation to remain visually distinguishable.
- Roofs should have at least 4 voxels of visible projection on each side.
- Bracket systems should have multiple discernible voxel layers.
- The finial should have enough resolution to distinguish its ornamental rings.
- Smaller garden objects should remain recognizable rather than becoming indistinct clusters.

Prioritize architectural readability over filling every available voxel with decoration.

Do not artificially increase the island dimensions by adding disconnected floating objects.

## 3. Vegetation and Environmental Details

Include a diverse collection of carefully constructed voxel vegetation:

- Japanese cherry blossom trees with distinctive pink canopies in multiple shades.
- Dark green Japanese pine trees with layered, irregular branches.
- A few Japanese maple trees with red and orange foliage.
- Bamboo clusters and smaller ornamental shrubs.
- Scattered flower patches and individual plants.
- Small fallen cherry blossom petals around the pathways and pond.

Trees must have recognizable silhouettes and visible trunks. Avoid repetitive, identical tree shapes.

## 4. Colour and Materials

Use a rich but harmonious Japanese-inspired palette:

- Vermilion red for pillars and torii gates.
- Deep jade and forest green for roof tiles and vegetation.
- Warm ivory for wall panels.
- Dark teak brown for wooden structures.
- Muted gold for ornamental details and the finial.
- Sakura pink for cherry blossoms.
- Slate grey for stone foundations and exposed rock.
- Turquoise and pale blue for water and atmospheric elements.

Use subtle colour variation within materials. Avoid large monochromatic surfaces.

## 5. Lighting and Atmosphere

Create a cinematic late-afternoon atmosphere.

- Warm sunlight illuminating the pagoda from one side.
- Soft ambient illumination from the sky.
- Clearly visible shadows beneath roofs, trees and architectural overhangs.
- Gentle atmospheric haze surrounding the floating island.
- Soft clouds below and behind the island.
- Subtle highlights on the golden finial and pond.
- Warm interior illumination visible through selected windows.

The final scene should feel peaceful, magical and visually rich without relying on excessive bloom or artificial glow.

## 6. Composition and Camera

Present the island as a floating architectural diorama.

- Open on a three-quarter perspective view, slightly above the island (the starting point of the slow orbit in section 8).
- Keep the entire island visible, including its rocky underside.
- Make the pagoda the unmistakable focal point.
- Ensure the roof tiers, finial and architectural details remain clearly visible.
- Use a visually balanced composition with trees and garden elements framing the pagoda.
- Avoid obstructing the pagoda with vegetation.
- Maintain enough negative space around the island to distinguish its silhouette.

## 7. Quality Requirements

This should look like a premium handcrafted voxel-art environment.

Every object should be constructed from deliberate voxel geometry. Use consistent voxel dimensions, clean edges, thoughtful detailing and believable proportions.

Prioritize:
1. Architectural accuracy of the five-story pagoda.
2. Distinctive, beautifully constructed roof geometry.
3. Rich environmental composition.
4. Fine details that reward closer inspection.
5. A cohesive, polished overall appearance.

Do not simplify the pagoda into a generic tower. Do not substitute architectural details with flat textures. Do not leave large empty areas or scatter arbitrary decorative objects merely to increase complexity.

**The final result should resemble a beautifully crafted Japanese temple miniature suspended in the sky — something that could be displayed as a premium voxel-art collectible.**

## 8. Motion and Interaction

The diorama is alive, not a still image:

- The camera slowly orbits the island (about one full turn every 90 seconds), keeping the whole island and the pagoda in frame. The orbit stops as soon as the user drags; use OrbitControls so the user can rotate and zoom freely.
- Gentle life: cherry petals drift down, bamboo and canopies sway slightly, the pond water ripples, koi swim, the wind bells swing, small floating rocks bob slowly.
- Keep motion subtle and calm; the pagoda must stay readable at every angle of the orbit.
- A small top-left HUD shows the frames per second.

## 9. Technical

- One file, `index.html`, in the current directory. three.js 0.170 from jsDelivr through an importmap (`three` and `three/addons/`); do not mix the UMD build with module imports.
- No images, textures, models or fonts: everything procedural, made of voxels (cubes).
- Rendering: ACES filmic tone mapping and sRGB output, soft shadows from the sun (shadow map on the main directional light), gentle atmospheric fog. A subtle bloom (EffectComposer + UnrealBloomPass from `three/addons`) only if it lifts the lanterns, windows and finial without washing out the scene.
- Performance: build only surface voxels (skip fully enclosed ones) and draw them with chunked InstancedMesh or merged BufferGeometry, never one Mesh per voxel. The page must load in under 10 s and run smoothly on a laptop GPU.
- Fill the window and resize correctly. No console errors.

## How to work (agent rules)

1. Write `index.html`, then check it in a real GPU browser: write a small headless test with Playwright (`python`, `from playwright.sync_api import sync_playwright`) launching `/usr/bin/google-chrome` with args `["--use-gl=angle", "--use-angle=vulkan", "--enable-gpu", "--ignore-gpu-blocklist"]`. It loads in seconds, reports the real FPS, prints console and shader errors (`THREE.WebGLProgram: Shader Error ...`), and can save a screenshot for you to look at. Do not render on the CPU (SwiftShader): it is very slow and tells you nothing about real speed.
2. Fix every error it reports and check again, at most 6 rounds. A scene with a shader error renders blank.
3. When you are unsure of a three.js API (importmap paths, OrbitControls, InstancedMesh, EffectComposer), look it up (threejs.org docs, the jsDelivr file listing for 0.170) before guessing. One wrong import breaks the page.
4. Once the page loads with 0 errors and the scene is visible, look at your screenshot and do at most 3 visual polish rounds (edit, check, look), measured against sections 1-8 and the resolution constraints.
5. Do not ask questions. When you are satisfied, or after the polish rounds, stop and reply exactly: DONE.
