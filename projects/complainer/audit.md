# Remake A: technical verification (checked in the built scene, not assumed)

Checked by inspecting `remake.blend` with scripts: renderer settings, light list, rig F-curves, constraints and material nodes.

| Item | What is actually used | How it was verified |
|---|---|---|
| Character rig | MPFB 2 (MakeHuman for Blender) default skeleton, 163 pose bones per character. Body, skin, clothes and hair come from the MakeHuman asset packs. Identities and wardrobe are unchanged. | Armature data in the blend |
| Walking animation, Complainer_21.95s (old `scene.py`) | **Procedural.** The object location is keyed between path points, and an acting key-pose walk cycle plays on the bones. This is why the earlier cut looked mechanical. | `scene.py` `key_place` and `acting.perform(body=True)` |
| Walking animation, remake (`remake.py`) | **Motion capture.** 100STYLE takes (Mason, Starke, Komura 2022, CC BY 4.0, SOMA BVH from Hugging Face) are retargeted per bone by `tools/mocap.py`. Root motion comes from the captured hips onto the object, keyed every frame. INF uses `Proud_FW`/`Proud_ID`, F1 `OnPhoneRight_BW`/`_ID`, F2 `OnPhoneRight_FW`/`_ID`. Each character has a different style, take and stopping time. | 66 animated bones per rig, about 211–225 keys per F-curve |
| Motion capture available | Yes. 100 styles × idle, forward, backward and sidestep walks, runs and turns, fetched on demand into `assets/cache/mocap/`. | `mocap.fetch` |
| Inverse kinematics | Yes, **analytic two-bone IK baked into keys**, with no Blender IK constraints. Arms: the phone hold, point and present gestures, with clavicle, upper arm, forearm and hand following each other with their own delays. Legs: `Retarget.leg_ik` inside foot locking. The only constraints on the rigs are the eye damped-tracks to look-at empties. | Constraint dump: 2 per rig, both eye `DAMPED_TRACK` |
| Foot locking | Yes. Contacts are detected from the capture (ankle low and slow), and the planted foot is pinned with leg IK and a three-frame ramp. Planted-foot slide: INF 6.4 → 1.3 cm, F1 12.3 → 0.7 cm, F2 7.9 → 1.3 cm. | Build log |
| Facial animation | MPFB face shape keys: ARKit 52 face units plus visemes (87–91 shape keys per body, animated). Emotion presets cross-fade at react beats. There are scheduled and reactive blinks, eye aim through the eye bones, and head and neck look-at with a head lead. Lip sync (`tools/lipsync.py`) runs only on spoken quotes, so it is **not** used in this narrated segment. | Shape-key F-curves on `*.body` |
| Camera interpolation | Each camera body moves on Bezier location keys (ease in and out) with the lens fixed per shot. The aim is a `TRACK_TO` constraint to a target empty keyed every frame from the subject's eyes, with exponential operator lag and a small lead into the direction of travel. The reveal holds a fixed aim instead. The focus empty is keyed every frame on the eyes. The f-stop comes from `shotcraft.fstop_for` (moderate depth of field). | Camera F-curves and constraints |
| Environment assets | Khronos glTF Sample Assets (CC0 / CC-BY): sofas, chairs, pouf, flowers, potted plants and a bottle. **New, from Poly Haven (CC0):** the modular urban apartment facade across the street (two 51 m modules), street lamps, fire hydrants, trash cans, planters, scanned PBR textures (concrete pavers, asphalt, sandstone blocks for the hotel stone) and the `urban_street_04` HDRI. Everything else (walls, desk, chandelier, elevators, canopy, doors) is still built in code in `tools/hotelkit.py`. | `tools/assets.py`, `assets/CREDITS.md` |

## Lighting: what caused the harsh look

The settings measured in the render of `Complainer_5s_remake.mp4`:

1. **The draft render path (`render_fast.py`) turned ray tracing off.** That removes EEVEE's screen-space GI and reflections, and the scene has no baked light probe. Indirect light came only from the world sky at strength **0.1**, so shadow sides fell close to black while sunlit parts clipped.
2. **`render_fast.py` also removed shadows** from every light except a few named ones. All but one window light lost their shadows and leaked light.
3. **The sun angle was hard-coded at 2.2°,** which gives razor-sharp shadow edges. Its strength of 4.2 was far above the interior practical lights, so the exposure jumped as characters walked between sun and shade.
4. **The tone and grade stacked contrast:** AgX "High Contrast", exposure −0.25, and a compositor grade with warm gain and cool lift.
5. **Skin (the MPFB skin group):** a clearcoat of 0.1 gave a wet sheen, an SSS radius scale of 0.1 m made faces waxy and glowing, and roughness was 0.45. This is what washed the faces out.
6. **Marble, glass and window glass** were at the full specular level of 0.5, which reads as mirror-like.

**The fix** is the new `hotelkit.LOOKS["machinima"]`:
- a 9° sun at 2.4;
- the Poly Haven `urban_street_04` HDRI as the world at 1.0, for real sky and city bounce;
- practical lights raised (chandelier 900, pendants 170, sconces 55);
- AgX "Base Contrast" at exposure +0.45 with a neutral grade;
- skin roughness 0.56, clearcoat 0, SSS strength 0.35 at 12 mm, pore strength 0.12;
- stone and glass specular at 0.3.

The render now keeps ray tracing (fast GI, screen-traced reflections and AO) and every shadow on.

## Fixes found while rendering v2

- **Blotchy light on characters at the door (frames 1–5):** `LGT_window1` was a full-height 150 W area light in the doorway, 0.8 m from INF. It is now a transom strip above head height (`hotelkit.lighting`).
- **Black patches on the hoodie:** the jeans waistband and belt loops poked through it (confirmed by rendering with the jeans hidden). Untucked outer tops get an 8 mm displace after the deform. The bottoms are pulled in 12 mm where the top covers them, and faces more than 6 cm above the top's hem are masked out (`cast.human`).
- **Magenta textures in copied blends:** saved paths are now absolute (`bl.py`).
