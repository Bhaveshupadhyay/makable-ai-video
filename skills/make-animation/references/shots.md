# Writing the style, the stills and the motion

Image and video models do what's described, and invent everything that isn't. Describe pictures, exactly.

## The style

One sentence, written once, that every image prompt starts with. Name the render, the light and the background:

> Stylized 3D medical-explainer CGI, glossy Pixar-like render, soft studio light, clean cyan-to-white radial
> gradient background

If some shots happen outdoors, say so in the style ("…, outdoor shots in warm afternoon sun"). Otherwise the model
picks its own background for each still, and the shots stop looking like one video.

### Ready-made styles

Use one when the user names it, or asks for that look in other words.

- **Glossy explainer** (the default): the sentence above.
- **Cutaway** (also "Blender", "Blender cross-section", "like those 3D Blender Shorts"): a plain Blender render with
  the scene cut open, so the viewer sees what happens underground, underwater or inside a wall.

  > Simple 3D Blender Eevee render: plain matte materials with no textures, simple props, simple stylized
  > characters, flat soft daylight, not glossy, not cinematic, no depth of field

  The style is the look alone, because it starts the character sheets' prompts too, and a sheet needs its plain
  background and its three clean views. The cut goes in each still instead. Start every still with the same
  framing, written once for the Short and fitted to what's cut open:

  - underground: "Straight-on side view, the ground cut away as a cross-section filling the lower half of the
    frame, soil in sandy-brown layers with faint strata lines, a blue sky with soft realistic clouds above";
  - underwater: "Straight-on side view, the sea cut away as a cross-section, clear blue water in the upper half,
    the seabed in layers of sand and rock below";
  - inside a wall or a body: "Straight-on side view, the wall cut open as a cross-section, its layers of plaster,
    brick and insulation showing", with the room or the place around it.

  Keep the camera the same in every motion: it holds still or pans sideways along the cut ("the camera pans right
  along the cut"). Say what moves in plain physical terms ("sand falls into the hole in chunky clumps", "water
  rises in the hole and fills it to the brim"). Water, splashes and flying sand are where a video model goes wrong
  most (stray rocks in the sky, a blob of a splash). With H3, give those shots an `end_still` that shows where the
  water or the sand ends up. Omni takes no last frame, so with Omni say that end state in the motion instead ("…
  and settles, the water still and level with the brim").
- **Storybook** (also "2D", "2D cartoon", "flat cartoon", "like those moral-story / bhakti story Reels"): a flat,
  hand-drawn 2D cartoon in warm sepia, for a simple story with a lesson (a man, an animal, a danger he can't see).
  The user's choice for these Reels (2026-12-07): it took a devotional story to 3,000 views and 300 likes in two hours.

  > Flat 2D hand-drawn cartoon storybook illustration, simple clean ink outlines, flat warm sepia and muted earthy
  > colours, soft paper texture, simple rounded characters with small dot eyes, minimal flat backgrounds, gentle
  > storybook lighting, not 3D, not photorealistic, no text

  Make it with the highlight captions and no music: `new --captions --caption-style highlight --captions-at bottom
  --music "" --subscribe ""`, each scene's `caption` in Hinglish (the fonts have Latin letters only), and cut at the
  narration's natural pauses, 3 to 5 s a shot, with one gentle camera move or one simple action in each clip. A
  danger in the story looks dangerous: a tiger "crouching, ears flat, teeth bared, glowing eyes", never a cute one
  (a calm, smiling tiger came out in the first one). A still that looks 3D, shaded or photographic fails: draw it
  again.
- **Devotional** (also "mythology", "bhakti", "like those AI Bhagwan / Mahadev / Krishna Shorts"): a live-action
  epic film's look, with real-looking people, places, cloth and light. Never a cartoon or a 3D animated film (the
  user's choice, 2026-11-30, in place of the big-eyed animated-feature look): never write "animated", "3D",
  "stylised", "big eyes", "soft", "glossy" or "chubby" in a style, a look, a still or a motion.

  > Photorealistic frame from a big-budget live-action Indian mythological epic film, shot on 35mm anamorphic: real
  > human faces and natural adult or child proportions, real skin texture, real silk, fur and hammered gold, towering scale,
  > a dynamic diagonal composition caught in the middle of the action, wind in hair and cloth, dramatic backlight,
  > rich high-contrast colour grade, atmospheric haze, crisp detail, not a cartoon, not animated, not a 3D render

  **The sun** is the real sun: say "one single, blinding golden-white disc with a soft orange halo, no craters and no
  markings". "A huge deep-red sun" came out as a cratered red moon, with a second sun beside it (2026-11-30).

  A still or a sheet that looks like a 3D render or a family cartoon (big eyes, smooth plastic skin) fails: draw it
  again. Nobody has a real actor's face.

  Add the setting to the style when the whole Short happens in one place ("…, a rocky seashore under a stormy
  sky"), so the backgrounds match. What H3 did below was tested on the earlier animated look (2026-11-28): faces,
  beads and tilak held through 4.5 s clips at 720p. 720p was sharper than 480p for this look, but these are made at 480p, H3's default, by the user's
  choice (2026-11-28); `new --animator-model 720` when a Short needs the detail.

  - **The shots: no close-ups** (the user's choice, 2026-12-01). Every character is seen from the waist up at the
    closest, and doing something: never a face filling the frame, or only the head and shoulders. A tear, a glance or
    a smile is shown with the whole body: he drops to his knees, she runs to the child. Mix medium shots with wide
    ones of the place (the sea, the forest, Kailash, the cosmos) for scale. A hand, a foot or an object may fill the
    frame when it's the action (the toe pressing the mountain, the mace on the pillar).
  - **The first 10 seconds** are what viewers judge it by (a 60 s Reel was watched about 10 s on average, 2026-12-01;
    its hook ran 12 s over three pictures, and the third was a face that only blinked):
    - **frame 1 is mid-action:** the mace hitting, the vajra flying, the mountain lifting. Nobody stands still;
    - **6 or 7 shots, 2 s at most each**, about 3 to 5 words a shot, each with a visible event and a clear change of
      scale or place from the one before. Cut the lines at commas and phrase ends, and set `pause` to 0.1 on every
      scene but the hook's last, so the sentence runs on over the cuts;
    - **the action happens at once:** the clip is made 3 s long and cut or sped up to the line, so the still shows it already
      under way and the biggest moment comes in the first 2 seconds. No `end_still`, which
      would come after the cut. Set the script's `format` to `devotional`, so `check-script` expects these shots;
    - nothing covers the main character's face: say where a swung weapon goes ("follows through down to his side, away
      from his face"). A mace rebounded over the king's face in 2 s (2026-12-01);
    - a strong picture changes all the time it's on screen: a crack that only glows for 2.5 s is a still;
    - a sound hit on frame 1, and on the cuts that matter.
  - **From 10 to 25 s: no shot over 3 s** (about 7 words), and something happens in each. A boon listed over a god
    standing in a cave, a king sitting and a boy praying, 13 s in all, is where a fast opening is thrown away
    (2026-12-01). Cut a list at its commas and show each item.
  - **At least three clearly different places or colours of light in the first 15 s.** Seven shots of one brown torch-lit
    hall look like one shot. Places H3 keeps clean: a cold blue cave, a green forest under its canopy, a white marble
    courtyard by day, a moonlit corridor, a lamp-lit temple. Or open sky with Omni.
  - **It's a film, not animated pictures** (the user's choice, 2026-12-02: the Neelkanth Short, made with Omni 1.2). The
    H3 Shorts before it were nearly still 48 to 71% of the time, because their prompts said so. With `format:
    devotional`, every clip is told to be one live-action take with a moving camera, so a shot's `still` and `motion` are
    written like a director's:
    - **the still is caught mid-action:** the biggest moment already happening, a diagonal composition, huge scale (a wave
      as tall as a mountain over a tiny figure), wind in hair and cloth, a strong light behind. Never a person standing
      and looking;
    - **the motion has three parts, in this order.** *Camera:* the lens, the height, one move and its speed ("24mm at
      knee height, rushing backward in front of him, handheld"). *Action:* what the body does from start to end, in
      strong verbs ("strides forward with heavy unstoppable steps"). *What reacts:* ("the rock cracks and glows under each
      footfall, a wave bursts over the causeway, embers streak past the lens");
    - **a different camera move each shot:** rushing backward ahead of runners, a dive, an FPV bank, a crane up from a
      crowd, an orbit against a spin, being thrown back by a blast, surfing a wave. Two shots in a row never share one;
    - **something hits or passes the lens** in many shots: spray, sand, a boulder, birds. A shot can end on it;
    - **use the whole world:** sea, sky, underwater, snow, space, fire, from very wide to waist-up. Alternate dark storm with
      gold or daylight so it isn't all one colour;
    - **never** "holds still", "only … moves", "stays exactly as drawn", "slow" or "gentle" in a motion, and no `end_still`.
  - **An example** (a god walking through a storm). Still: "Low-angle tracking shot on a cracked black rock causeway running out
    into a burning sea: Lord Shiva, seen from the knees up, strides straight toward us against a hurricane, his
    dreadlocks and tiger skin whipping sideways, blue-violet firelight raging behind him". Motion: "Camera: 24mm, knee
    height, rushing backward in front of him, handheld. Shiva strides forward fast with heavy unstoppable steps, the rock
    cracking and glowing under each footfall, his dreadlocks and tiger skin cracking like flags in the wind. A wave bursts
    over the causeway behind him and he does not flinch. Embers streak past the lens. Never closer than the waist."
  - **Omni animates it** (`animator: omni`, version 1.2), about 80 s of clips, $5.70. It beat Veo 3.1 Fast on the same two
    shots (2026-12-01). Ask for 3 s clips (its shortest): `assemble` plays them up to 1.4 times faster, so a 2 s shot has
    3 s of action in it. H3 is for other styles.
  - **What Omni got wrong, and the words that fixed it** (3 of 25 clips): a second serpent rose from the bottom of the frame
    ("only the serpent already in the picture, no new coils, clean lens"); an orbit behind him came back with a fur on
    his shoulder ("a fast quarter arc in front of him, always seeing his face and chest"); snow turned into cartoon
    flakes ("fine powder snow, real and out of focus"). A circle all the way round, a crown flying off and a globe that
    turns to another continent went wrong too.
  - **A god in power is calm:** the world shakes, cracks and burns around them and they don't stagger or suffer.
  - **Respect:** a god is never comic, harmed, or shown in a way their devotees would find mocking. Keep each
    god's traditional marks: Vishnu's and Krishna's blue skin, Shiva's third eye, crescent moon and snake, a
    Vaishnava U-shaped tilak or Shaiva ash lines as the story's tradition has them.
  - **A violent moment is never shown.** Show the cause and the reaction instead: the glance, a blinding flash that
    hides the throne, the mother's horror, the gods recoiling.
  - **Say a god's skin colour in every still they're in** when the Short has two dark or blue gods: with Shani in
    the Short, Vishnu came out with Shani's blue-black skin until his still said "his bright light sky-blue skin
    exactly as on his character sheet".
  - **If a shot is ever made with H3 instead, what it got wrong, and the words that fixed it** (the Ganesha and Shani Short, 2026-11-28, 4 of 15 clips):
    - an expression drifts: a mother's horror turned into a smile mid-line. Say it holds: "Parvati stays frozen in
      horror the whole time: her eyes stay wide and full of tears and her mouth stays open in a cry";
    - a push in pulls a character toward the camera: Shani's wife walked in front of him. Say "stays standing
      exactly where she is", and let the camera hold still;
    - "bows his head" became crouching: say "his body and feet perfectly still. Only his head moves";
    - "lifts the baby higher, nodding" brought in a giant ghost of her face: a gentle push in and one nod came out
      clean.
  - **With narration from elsewhere** (ElevenLabs' website, say), cut it at the speaker's own pauses, one piece per
    shot, and bring the pieces in with `import RUN narration`: every cut lands between phrases. assemble adds a
    short pause after each scene, so 15 shots of a 65 s take made a 71 s video.

## A still

What the first frame shows: who, where, doing what, and from where the camera sees it.

- **Who:** by the names in `characters`, and list them in the shot's `characters`, so their sheets go in as
  references. Don't describe their looks again: the sheet does that.
- **Where:** the place, and anything in it that matters. Say "the same place as shot 1" and set `follows` when it
  continues the shot before.
- **The camera:** "low angle looking up the trunk", "close-up of his face", "side view".
- **One moment.** A still is a frame: "the coconut a metre above his head", not "the coconut falls and hits him".

## The motion

What the video model does with the still, in one action, and the camera's move:

- one thing happens: "a coconut snaps loose and falls; it freezes just above his head";
- the camera's move named: "tilts up", "tracks down with it", "slow push in", "holds still";
- the end state said: where it stops is where the next shot picks up.

The clip is 3 to 8 seconds with Omni, 3 to 6.5 with H3: one action, two at most. H3 is at its best at 5 seconds
or less: a short clip is made far quicker than a long one (about a minute for 4.5 s at 480p, several times that for
15 s) and drifts less. So with H3, about 5 seconds a shot, 6 to 8 shots for a 30-second Short, joined one after
another. Split anything longer into two shots, each with a still of its own.

## A shot with no one in it

A video model fills what a shot leaves open, and the style can steer it: with "medical-explainer" in the style, H3
turned a still of a balance scale into an anatomy figure. For a shot of things (a scale, an x-ray, a chart), say in
the motion that what's drawn stays exactly as drawn ("the scale, the coconut and the bottle stay exactly as
drawn"), say the one thing that moves, and give it an end still. Don't list what mustn't appear ("no confetti, no
people"): the words bring some of it in.

## Never in a prompt

- **Text, captions, logos, brands, watermarks:** the models are told to show none, and the check refuses a prompt
  that asks for them. They spell words wrong, and brands are someone else's.
- **Real people,** by name or by likeness.
- **Gore.** "Clinical and non-graphic, no blood" for anything medical: an x-ray cutaway shows impact without it.

## The end still

`end_still` describes a shot's last frame, for a video model that takes one, to end a shot exactly ("the crack lines
glowing across the top of the skull"). `stills` draws it from the shot's still, as `stills/<shot>-end.png`, for one
more image.

- **H3 takes one: give it one** (but not in a devotional Short's shots under 3 s, which are cut before their end) on every shot where something moves toward a moment the next shot picks up, and on
  every shot with no one in it. Without it, H3 hurries the action to its end: the coconut that was to stop in
  mid-air above his head fell all the way and landed beside him, giving the answer away before the question. Make
  it the next shot's opening ("the coconut a couple of metres above his head, he hasn't noticed").
- **Omni takes only a first frame,** so with Omni leave it out: say the end state in the motion instead.
