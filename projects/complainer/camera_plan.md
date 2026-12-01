# The Complainer, 0–22 s: camera plan (written before rendering)

The camera is an invisible observer standing in the Grand Aurelia lobby. Medium shots are the default for interactions. Close-ups are used only where a face carries the beat, and extreme close-ups only for the story object (the bug box). There is no push-in on emphasis.

Depth of field is moderate. `shotcraft.fstop_for()` picks the widest f-stop that keeps the background, 3 m behind the subject, under a blur limit for the shot size:
- medium: 0.5% of frame height;
- medium close-up: 0.8%;
- close-up: 1.0%;
- insert: 2.0%.

The subject's face (±0.12 m) always stays sharp. Focus changes only where the story moves the eye.

**Axis of action.** The axis runs between INF at the guest side of the desk and CLK behind it, along x ≈ 0.1. Every desk shot sits on the east side (+x). The cart cutaway (shot 7) shows neither principal.

| # | Time (s) | Dur | Purpose | Subject | Framing | Camera (position → movement) | Focus | Why this choice |
|---|---|---|---|---|---|---|---|---|
| 1 | 00.00–01.95 | 1.95 | Establish: he arrives livestreaming with two filming friends | INF (+F1, F2) | wide (full figure, about 2.9 m frame), three-quarter front, 28 mm | Backward tracking ahead of the walkers, (-2.75,-2.7) → (-2.5,-0.95); aim leads his path | INF eyes, f/5.6 | Physical travel gives parallax against the entrance glass. The camera leads where he is going. |
| 2 | 01.95–04.00 | 2.05 | Who he is: "stays at five-star hotels for free" | INF | medium (waist up), three-quarter from his left-front (west), 35 mm | Slow lateral arc, 0.3 m; aim follows his eyes with operator lag | INF eyes, auto f-stop | Medium, not a face close-up: the narration describes him and doesn't react. A gentle observer drift; F1 soft at the frame edge. |
| 3 | 04.00–05.90 | 1.90 | "His trick?": his eyes go hunting for a problem | INF | medium close-up, three-quarter from the east, 45 mm | Static hold | INF eyes, auto | The eyes carry the information, so this is the one tighter INF shot. His head movement supplies the activity. A 69° change from shot 2, so no jump cut. |
| 4 | 05.90–08.80 | 2.90 | The bug box comes out, the lid flips, a roach peeks out | bug box | extreme close-up insert on the object, 50 mm, about 0.55 m | Static hold | box, auto (about f/10) | A significant object, so this is the extreme close-up. The box and hand stay sharp. The lobby softens but stays readable, not smeared. |
| 5 | 08.80–10.45 | 1.65 | They arrive at reception | INF → desk, CLK waiting | wide three-quarter side from the east, 24 mm | Camera drifts 0.3 m toward the desk; aim anticipates his path to the counter | INF eyes, follow focus, auto | A side angle shows the geography: entrance, walkers, desk, clerk. It replaces the old rack-focus over-the-shoulder. |
| 6 | 10.45–12.00 | 1.55 | The friends work their phones: tap, re-frame, laugh | F1 + F2 | medium two-shot, side angle from the east, 28 mm | Slow truck, 0.25 m | between F2 and F1, auto (both sharp) | A side angle staged in depth. No rack: both friends matter equally. |
| 7 | 12.00–13.80 | 1.80 | Reveal: the wheels roll to a stop, then fourteen suitcases | cart | low insert on the wheels → full tower, 28 mm | Holds on the wheels until they stop (0.55 s), then cranes up and pulls back (motivated reveal), fixed lens | cart, f/5.6 (the tower has depth) | Reveal by physical crane, not a zoom. Lens fixed. Smootherstep eases in and out. |
| 8 | 13.80–14.60 | 0.80 | The clerk's eyes climb the tower: disbelief | CLK | medium close-up, near-frontal from the guest side, east of the axis, 45 mm | Static hold | CLK eyes, auto | A facial reaction, so this is the close shot. The eye line goes left toward the cart (seen in shot 7). |
| 9 | 14.60–16.75 | 2.15 | "Desk boy. Bags. Ninth floor." | INF | medium over CLK's left shoulder (east), 45 mm | Static hold | INF eyes, auto | Dialogue is a medium over-the-shoulder, so his gestures (wave-off, point up) have room. CLK's shoulder is a soft foreground. |
| 10 | 16.75–17.75 | 1.00 | "Elevators for VIPs": his arm swings east; the camera pans with it to the VIP sign | INF → VIP sign | medium over INF's right shoulder, 30 mm | Motivated pan following his arm, with a small physical truck (parallax) | INF → VIP sign (rack, justified: reveal), auto | The pan reveals the object he names. The rack is justified because the eye travels there. |
| 11 | 17.75–19.00 | 1.25 | It lands: the clerk looks to the VIP elevator, then the bags | CLK | medium close-up / medium, three-quarter from the east, 40 mm | Static hold | CLK eyes, auto | A reaction, held still. A wider, 40° angle than shot 8, so the repeat reads as a new view. |
| 12 | 19.00–20.95 | 1.95 | He hauls all fourteen bags up the stairs | CLK | wide low angle from the steps above, 18 mm | Backward tracking up the flight ahead of him (anticipates the climb) | CLK, follow, auto | Movement is spent on action. The camera travels with him. |
| 13 | 20.95–21.95 | 1.00 | His point of view up nine floors of stairwell | stairwell | point-of-view, 14 mm | Static (a slight drift of the look) | deep, f/8 | A closing beat on geography. Everything sharp. |

**Movement variety, in order:** track back, arc, hold, hold (insert), drift with anticipating aim, truck, crane-reveal, hold, hold, pan with arm, hold, track back, hold. There is no zoom, and no push-in on a face. Every lens is fixed inside its shot.

**Accepted lint note.** In shot 7 the camera is west of the INF–CLK line. This is a cutaway of the cart with neither principal in frame. The cart stands west of the desk, so this is the side it is seen from, and the geography stays consistent.

## Remake A, 0.00–5.90 s (`remake.py`): motion-captured performance, relit hotel

The action runs as one continuous performance. INF walks in off the street (100STYLE walks spliced on footfalls), F1 backs in ahead of him filming, and F2 films from his left. The three cameras cover that one performance. The axis runs between INF and F1 (north–south, x ≈ 0.2), and every camera stays east of it. The reveal (A2) is a cut to the hotel itself, so it does not cross the line.

| # | Time (s) | Purpose | Subject | Framing | Camera | Focus | Why |
|---|---|---|---|---|---|---|---|
| A1 | 0.00–1.36 | "This influencer stays at": he is recognizable at once, livestreaming his entrance | INF (+F1, F2) | medium-wide three-quarter from his right, 28 mm | Tracks back 1.3 m ahead of him; the aim leads his walk slightly | INF eyes, auto f-stop | No empty foreground: he fills the frame from the first frame. At 1.05 s he points at F1's phone ("you getting this?") and F1 laughs. |
| A2 | 1.36–2.56 | "five-star hotels": the hotel itself | facade, entrance, chandelier | wide low angle from the street edge, out past the canopy, 24 mm | Cut on "five". Cranes up 0.9 m and pushes 1.2 m toward the entrance; fixed aim | deep | A motivated reveal: the brass stars, the glass doors and the plaque read as five-star before he is back on screen. |
| A3 | 2.56–3.90 | "for free": he walks the lobby and presents it to his phone | INF (F2 behind) | medium side-tracking from his right and slightly ahead, 35 mm | Trucks 0.95 m alongside him | INF eyes, auto | His face stays toward the camera. The left-arm "present" sweep lands on "free". |
| A4 | 3.90–5.90 | "His trick? He finds a problem": the knowing look | INF | close-up, near-frontal, 45 mm | Subtle push-in, 1.5 m to 1.3 m | INF eyes, auto (moderate) | The phone drops on "His", and the mischief expression lands on "trick?": an asymmetric smirk and a raised brow. Then his eyes hunt the room: the chandelier, then west. |
