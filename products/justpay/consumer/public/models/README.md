# JustChat 3D avatar models

Place the official GLB models in this directory using these exact filenames:

- `raposa_cibernetica.glb`
- `coruja_holografica.glb`
- `nucleo_energia_ai.glb`
- `robo_assistente.glb`

The app checks whether each model is available. If a model is absent or cannot be loaded, the Three.js viewer automatically renders its procedural 3D fallback. The Android/Web build therefore does not depend on these binary assets being present.

Recommended GLB export: glTF 2.0, meters as units, origin centered at the character's feet/center, forward facing +Z, embedded textures, and animation clips named with recognizable terms such as Idle, Greeting/Wave, Talking/Gesture.
