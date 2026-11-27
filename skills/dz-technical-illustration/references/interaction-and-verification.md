# Controls, motion and evidence
Read for interaction and final verification.

Give controls native labels and keyboard operation. State what the action changes
and expose its result as text. If a drawing duplicates readable data, avoid making
every decorative shape a separate focus stop. Use SVG title/description or an
equivalent accessible explanation and preserve the reading order.

Use motion to explain a transition, not to keep the screen busy. Let the reader
pause, restart or step when those actions make sense. Avoid automatic motion
when manual stepping answers the question. Reduced motion must preserve state
and outcome; WebGL or 3D needs a meaningful fallback.

Test the model separately: exhausted capacity, lower/upper bounds, reset and
repeat actions as applicable. Then compare the drawn parts with the readings
after those actions. Inspect narrow and wide layouts, control focus and
overflow. A resized viewport is not a touch-device or screen-reader test.

Use only authorized host tooling. Keep captures local and synthetic. Report
which controls and model transitions were exercised and whether keyboard input,
reduced motion or alternative graphics modes were actually tested. A successful
render demonstrates implementation, not that users understood the lesson.
