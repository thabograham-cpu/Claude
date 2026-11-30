# DoF Guide

Code:
- `camera.dof(rig, fstop, focus=obj, bone="head")`. The default is f/4.
- `shotcraft.fstop_for(lens, focus_dist, size)` picks the f-stop.
- `shotcraft.blur(lens, fstop, focus_d, d)` gives the blur as a fraction of frame height.
- `camera.rack_focus(rig, f0, f1, a, b)` moves a focus empty between subjects, so the pull is smooth.

- **Moderate, like the reference.** The background 3 m behind the subject may blur by at most:
  - wide/medium: 0.5% of frame height;
  - medium close-up: 0.8%;
  - close-up: 1.0%;
  - insert/extreme close-up: 2.0%.
  `fstop_for` returns the widest standard stop that stays under the limit and keeps a face (±0.12 m) or an insert object (±0.05 m) sharp.
- **Typical results:**
  - a 35 mm medium at 2 m: f/4;
  - a 45 mm medium close-up at 1.6 m: f/5.6;
  - a 50 mm object insert at 0.55 m: f/11–16.
- **Never use f/2–2.8 near a face.** At 1–1.5 m the nose and the ears fall out of focus and the room smears.
- **Keep the focus object on the subject's eyes.** It follows them as they move.
- **Rack only when the story moves the eye:** a reveal, the person who answers. Never hunt for focus mid-shot.
- Preview in EEVEE; confirm in Cycles if Cycles is the final renderer.
