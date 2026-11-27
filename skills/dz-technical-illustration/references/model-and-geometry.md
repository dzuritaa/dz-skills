# State, meaning and projection
Read when planning or implementing the figure.

Define the question, source facts, inputs, state and outputs. Name units and
limits, and distinguish a true mechanism from a metaphor. A visible number must
come from the state that moves its corresponding part, not a separate animation.
Useful tests exercise conservation, bounds, reset and transitions at thresholds.

Use deterministic state updates for a teaching model. A manual step control can
be clearer and cheaper than a continuous timer. Do not imply realtime measurement
when time is simulated. Keep model tests independent from SVG rendering.

For an isometric-like projection, choose axes and a consistent origin. One common
orthographic mapping is screenX = originX + scale * (x - y) * cos(angle),
screenY = originY + scale * (x + y) * sin(angle) - scale * z.
This is a drawing convention, not a physics engine. Keep angles and depth cues
consistent and draw hidden/back pieces before nearer ones.

Use purposeful geometry: readable silhouettes, structure and active parts.
Check contact, overlap, clipping and important intersections. A dense mechanism
may need explicit depth sorting or a geometry library; select and inspect it
only when justified, rather than importing a large kit automatically.
