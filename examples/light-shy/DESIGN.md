# Light Shy: concept document

Round 2, first version, 2026-12-23. Codename: `LightShy`. The title is a working title; nobody has checked that it is free.

**Your idea**: "You are a lighthouse keeper, and the light is running away. A small 2D game for PC."

**Your pick**: "Let's go with A, Light Shy. Keep B's trick of hiding among ordinary lamps for a later night."
All three directions: [DIRECTIONS.md](DIRECTIONS.md).

**What is decided**: a small 2D PC game about a keeper and a runaway light; direction A; the hiding trick comes on a later
night and is not in v0.1.
**Everything else here is a proposal.** Lines marked *(assumed)* are guesses that need your word; the ones that matter are
in section 12. Every number is a **starting value to tune**. The sums were done by hand and nothing has been played yet.

---

## 1. Pitch

**Your light is scared of you, so the only way to aim it is to frighten it in the right direction.**

You see a small island from above, at night. Ships come in from the dark toward rocks they can't see. The light could
save them, but it runs from you, shining wherever it runs. So you get behind it, and you rush.

**The joke, in two sentences**: The keeper's own light can't stand him, and that fear is his steering wheel. Panic and
charge at it, and it flees across the island and lights up a cow while the ship hits the rocks.

**References** (from the [Steam notes](steam-meta.md), 2026-12-23; saved copies of store pages, not live ones):

| Game | Facts | We take | Our twist |
|---|---|---|---|
| Sheepherds! | $14.99, 98% of 327 (English) | Steering by where you stand | One animal, and it is the only lamp |
| Herdling | $24.99, 93% of 912 | Caring about what you herd | Short nights on one screen |
| Lighthouse's Vigil | Price and reviews unverified; may not be out | Lighting a dark sea from shore | The beam runs from you |

## 2. Pillars

1. **You never hold the light.** Where you stand and how you move are the only controls. No grab button, no aim button.
2. **It is always fair.** The same approach gets the same reaction. No dice in how it reacts.
3. **Every wreck is visibly your fault, and funny.**

Tone: funny and warm, never scary *(assumed)*. Nobody drowns: crews paddle ashore, annoyed.

## 3. Core loop (about 20 seconds)

1. A ship appears at the edge of the screen. A dotted line shows its route and the rock in its way.
2. You get to the far side of the light, so that you, the light and the rock are in a line.
3. You move in. The light bolts away from you, beam first.
4. The beam rests on the rock. The crew sees it, cheers and steers round.
5. The light calms down and its beam goes out. The next ship is already coming.

## 4. How the light behaves

**Measuring**: the screen is 32 units wide and 18 high. The island is an oval, 14 wide and 9 high, centred at (0, 0). The
keeper is about 1 unit tall. Distances are from centre to centre.

### 4.1 The keeper

| Action | Keyboard *(assumed)* | Gamepad *(assumed)* | Speed |
|---|---|---|---|
| Run | WASD or arrows | Left stick, pushed past 60% | 5 units/s |
| Creep | Same, holding Shift | Left stick, 20% to 60% | 1.5 units/s |
| Stand still | Let go | Let go | 0 |

There are exactly two speeds, with instant start and stop, so the same approach really is the same approach.

### 4.2 The four moods

| Mood | What it does | Beam | Leaves when |
|---|---|---|---|
| **Calm** | Looks at you. Comes closer if you stand still (rule 6) | **Off**, only a soft glow | You scare it |
| **Bolting** | Runs in a straight line. Can't be scared again | **On**, pointing the way it runs | It has run its distance or hits something |
| **Wary** | Stands still, trembling, still facing the way it ran | **On**, same direction | 2.5 s pass (then Calm), or you scare it |
| **Hiding** | Night 4 only, see 7.2 | Off | You flush it out |

The key idea: **a calm light is useless; a scared light is a lighthouse.** Fear is what switches the beam on.

### 4.3 The rules

**Rule 1. What scares it.** Moving *toward* it, from close enough:

| You are | It reacts within | It runs | At speed |
|---|---|---|---|
| Running at it | 3.5 units | 5 units | 9 units/s |
| Creeping at it | 1.75 units | 1.5 units | 4 units/s |

"Toward" means your movement direction is within 60 degrees of the straight line to the light. Standing still, backing
off or circling around it never scares it, at any distance. That is what lets you get behind it.

**Rule 2. Which way it bolts.** Straight away from you, along the line from you through the light, fixed at the moment of
the scare. It does not swerve afterwards. If the two centres are on the same spot, use the direction you were moving.

**Rule 3. It can be scared again quickly.** After a bolt ends there are 0.4 s when it can't be scared. After that, a new
scare works even while it is Wary. Chasing it gives a chain of bolts, all roughly the same way.

**Rule 4. Shore and obstacles stop it.** It never enters the water. When it hits the shore, the tower or a fence it stops
there: no bouncing, no sliding. **The beam still points directly away from where you scared it**, out over the sea or the
obstacle. The light keeps 0.6 units from the shore; you can go to 0.3. Nothing on the island blocks the beam.

**Rule 5. Cornered.** If a scare moves it less than 1 unit because something is in the way, it is *cornered*.
- **First time**: it stays put, squeaks, and turns its beam directly away from you. This is a fine way to re-aim.
- **Second time in a row**: if it is still blocked, it loses its nerve and bolts 5 units **toward and straight past you**,
  beam first. It passes through the keeper. Rule 4 still applies if it hits something.
- The count goes back to zero when it calms down, moves 1 unit or more, or slips past you.

There is no special case for corners: a corner is just being blocked. This also means the light can never be stuck.

**Rule 6. It comes back.** When it is Calm and you have stood still for 1 s, it creeps toward you at 2 units/s and stops
2.5 units away. It stops the moment you move. If something is in its path, it waits there. This is how you *pull* it off a
shore when you can't get behind it.

**Rule 7. It warns you.** When you are close enough for a run to scare it (3.5 units), it leans away from you and a short
dotted tail shows exactly where it would bolt. Within creeping range it also trembles.

**If two rules clash**: a bolt in progress finishes first; then rule 5, then rule 1, then rule 6.

### 4.4 Why these numbers

- **You must be able to catch it.** After a run-scare the gap is 3.5 + 5 = 8.5 units. While it bolts (5 / 9 = 0.56 s) you
  cover 2.8, leaving 5.7. You are back in range 0.44 s later. So a chain is about one bolt per second.
- **Overshooting should hurt.** 5 units is over a third of the island's width: strong enough to be a mistake.
- **Creeping is the precise tool.** It covers 1.5 units instead of 5, so it costs time but not position.
- **It returns to a safe distance.** It stops at 2.5, outside creeping range (1.75), so you can sneak round it. Running
  at it from there scares it, on purpose.
- **Three ways to turn it round**: circle it, lure it with patience, or corner it twice and let it slip past. The last one
  is fast and rude, and should become the expert trick.

## 5. Beam, ships and rocks

### 5.1 Beam

7.5 units long, 20 degrees to each side of centre. A rock is **lit** when its centre is inside that shape and the beam is
on. Lit rocks glow, so there is no doubt. Unlit rocks are always faintly visible to the player; only the crews can't see them.

**How forgiving is that?** From the island's centre, one run-scare toward the east rock leaves the light 5.5 units from it.
There the beam reaches 2.0 units to each side, so your line may be about 11 degrees off (2.0 across, over 10.5 units). In
your position that is roughly 0.7 units, less than one keeper. **This is the number most likely to be too strict; widen the
beam first.**

### 5.2 Ships

1. A ship follows a straight route: screen edge, rock, jetty. Each route has one rock on it.
2. Its **warning time** is how long it takes from appearing to reaching the last safe point, 1 unit before the rock.
   Standard: 20 s. Speed = that distance / warning time.
3. A ship needs its rock lit for **1.5 s in total** while it is on its way. The time adds up; it need not be in one go. A
   small ring above the ship fills up.
4. **Ring full**: horn, cheer, it speeds up to 1.5 units/s, curves round the rock and docks. It is safe from then on.
5. **Last safe point reached with the ring not full**: *crunch*. The crew paddles ashore and complains.

A Wary light holds the beam for 2.5 s, so **one good scare is enough**.

**Why 20 s**: the worst normal case is a light pinned at the far shore. By hand: calm down 2.5, wait 1, lure 2.8, circle
round 2.2, two chained scares 2, light the rock 1.5 = **about 12 s**. That leaves a new player about 8 s for mistakes. An
expert who makes it slip past needs roughly 5 to 6 s.

### 5.3 Winning and losing a night

- **Win**: every ship has come and at most 2 were wrecked. The sun rises, the light yawns, and you see "Ships home: 7 of 8".
- **Lose**: the **3rd wreck** ends the night at once: "The harbour has asked you to stop." One button restarts the night.
- A wreck shows one line with its cause:

| At the crunch | Line |
|---|---|
| Beam off | "Your light was calm. Too calm." |
| Beam on, rock out of reach | "Right idea. Too far away." |
| Beam on, anything else | "Lovely beam. Wrong direction." |

No score, money or upgrades. All game text here is a draft.

## 6. Progression

You unlock the next night by winning. You get better because you learn the light, not because numbers go up. Finished
nights can be replayed. Only the highest night reached and the settings are saved.

## 7. Content plan: five nights

Each about 4 minutes, so about 20 minutes to see it all, plus retries *(assumed)*. One new thing per night, same island.

| Night | New thing | Ships | Warning time | What it teaches |
|---|---|---|---|---|
| 1. First Night | The light itself | 8, one at a time | 30 s, then 20 s | Get behind it, then rush |
| 2. Two at Once | A second ship can appear 10 s after the first | 10 | 20 s | Choosing who to save first |
| 3. Wind | Wind moves the light while it is Calm | 10, some overlap | 20 s | Don't leave it alone |
| 4. **Not That Lamp** | **The light hides among the village lamps** | 8, one at a time | 28 s | Find it, then choose your side |
| 5. The Whole Fleet | Nothing new: overlap, wind and hiding together | 12 | 18 s; 28 s if it is hiding | Everything at once |

**Ending**: the final ship arrives, you stand still, and for the first time the light walks right up to you and shines
over your shoulder by itself. It still chooses; you never hold it.

### 7.1 Night 3: wind

A flag shows the direction. Wind pushes the light 0.4 units/s while it is **Calm only**, and it stops at the shore. When
the light is coming to you (rule 6), the two movements add up. Wind never bends a bolt or the beam, so pillar 2 holds.

### 7.2 Night 4: hiding among the lamps (your confirmed trick)

The island now has a small village with **6 lamp posts**, at least 3 units apart.

**When it hides**: the night begins with it already hidden. Later it hides if it is Calm, within 2.5 units of a lamp, and
you have been more than 6 units away for 3 s. Neglect it and it sneaks off.

**How it hides**: all lamps go dark for 1 s. When they come back, the light is posing as one of them: a lamp picked at
random at least 5 units from you (if none is, the farthest). It sits just in front of that post. The random pick is
the **only dice in the game**: it decides *where* it hides, never *how it reacts*.

**How you find it**. It always gives itself away:
1. Within 6 units of you, the false lamp **leans away from you**. Real lamps don't.
2. Shadows near it point away from it, although the lamp there should be out.
3. Each time the ship blows its horn (every 5 s), the false lamp flinches.

**How it works with the scare rule**: nothing new to learn. Rules 1 and 2 still apply. Run at it within 3.5 units, or
creep within 1.75, and it bursts out and bolts straight away from you, beam on. So finding it is only half the job: **you
must also choose which side to pounce from**, because that aims the beam. Pounce from the wrong side and you have found
the light and still lost the ship.

**Wrong guess**: run into a real lamp (within 0.7 units) and it goes out for 10 s while a window opens: "I was READING." It
costs time, nothing else. A lamp that is out can't be a hiding place.

**While it hides**, rules 5 and 6 are off, and the dotted tail is hidden because it would give the answer away.

## 8. Data shape (for the developer)

All values live in editable data files, not in code.

| Data | Fields |
|---|---|
| `LightTuning` | `runScareRadius` 3.5, `runBoltDistance` 5, `runBoltSpeed` 9, `creepScareRadius` 1.75, `creepBoltDistance` 1.5, `creepBoltSpeed` 4, `approachAngle` 60, `rescareDelay` 0.4, `waryTime` 2.5, `corneredMoveLimit` 1, `stillTime` 1, `returnSpeed` 2, `returnStopDistance` 2.5, `shoreMargin` 0.6 |
| `BeamTuning` | `length` 7.5, `halfAngle` 20, `litSecondsNeeded` 1.5 |
| `KeeperTuning` | `runSpeed` 5, `creepSpeed` 1.5, `shoreMargin` 0.3 |
| `Route` | `start`, `rock`, `jetty` (positions) |
| `Night` | `ships` (list: route, appear rule, warning time), `wrecksToLose` 3, `gapSeconds` 3, `wind`, `hidingOn` |

Units are world units, seconds and degrees. Run the light and keeper on a fixed time step so behaviour doesn't depend on
the computer's speed.

## 9. Screens and presentation

**Screens**: title (Play, Nights, Settings, Quit), the night, pause, night result. During play: ships still to come, three
small wreck marks, and the ring above each ship. Nothing else.

**Camera**: from above, slightly tilted drawing style, fixed; the whole island always fits.
**Look** (for creative-director): deep blue night, one warm light. The light should be the brightest and most expressive
thing on screen: a small flame-like creature with legs. Silhouettes first, detail second.
**Sound**: the light needs a voice (squeak, tremble, curious hum), which carries half the comedy. Ships have a horn.
**Accessibility**: the beam, ring and lean must read without colour; offer screen shake off and remappable keys.

## 10. First playable: v0.1

**The question it answers: does steering by scaring feel funny, or like bad controls?**

### 10.1 What is in it

One island, one night, plain shapes:

| Thing | Shape |
|---|---|
| Island, sea | Oval 14 x 9, dark rectangle |
| Tower | Grey circle, radius 0.8, at (0, 3.2). Blocks keeper and light |
| Keeper | Blue circle, radius 0.3, with a nose showing direction |
| Light | Yellow circle, radius 0.4, two dot eyes, a dotted tail for rule 7. Squashes when it bolts, trembles when Wary |
| Beam | See-through yellow wedge |
| Ship, rock | White triangle with ring; grey polygon that turns yellow when lit |
| Cow | Brown rectangle at (-3, -2). No collision. Says "Moo." when lit, at most every 5 s |

The keeper starts at (-3, 0) and the light at (0, 0), Calm. The light keeps its place and mood between ships.

**Routes**

| Route | Start | Rock | Jetty | Distance to last safe point | Speed at 20 s |
|---|---|---|---|---|---|
| East | (16, 0) | (10.5, 0) | (7, 0) | 4.5 | 0.23 |
| West | (-16, 0) | (-10.5, 0) | (-7, 0) | 4.5 | 0.23 |
| North-east | (9, 9) | (5.15, 6.4) | (2, 4.3) | 3.6 | 0.18 |
| South-west | (-9, -9) | (-5.15, -6.4) | (-2, -4.3) | 3.6 | 0.18 |

**Ship order**: East (30 s), East, West, North-east, West, South-west, East, West (20 s each). Each appears 3 s after the
previous one docks or wrecks. The whole night takes at most about 4 minutes. Win and lose as in 5.3.

**Also**: keyboard and gamepad; restart key; placeholder squeak, horn and crunch; all numbers changeable without code; a
practice mode with no ships and all four rocks; a simple log of scares, ships saved and wreck causes.

**Not in it**: hiding, village, wind, overlapping ships, art, music, menus, saving.

**Who builds it**: unity-developer (all of it); qa-tester (checks below). No artist needed.

### 10.2 Ready to test when

1. Standing still, or circling at 3 units without closing in, never scares the light.
2. The same scripted approach, 10 times, ends in the same place and direction every time (within 0.05 units, 1 degree).
3. The light never enters the sea or the tower. The second cornered scare in a row always makes it slip past.
4. A ship whose rock is lit for 1.5 s in total always docks; one with less always wrecks.
5. Doing nothing loses the night at the third ship.
6. Every wreck shows a cause line that matches what happened.

### 10.3 The playtest

**Who**: 5 people who have never seen it, one at a time. Tell them only the controls and "keep the ships off the rocks".
Don't explain the light. Watch and stay quiet.

**Steps**: play the night twice. Then, in practice mode, you name a rock and they try to light it within 15 s, four times
(once per rock). Finally ask: "What happened with the last ship you lost?" and "Would you like another go?"

| Check | What you watch for | Pass |
|---|---|---|
| **Control** | They light the named rock within 15 s | At least 3 of 4 rocks, by 4 of 5 people |
| **Blame** | They explain a wreck by what *they* did ("I came from the wrong side"), not "it's random" or "the controls are bad" | 4 of 5 people |
| **Funny** | They laugh, or talk to the light, when a plan goes wrong | 3 of 5 people |
| **Again** | They want another go | 3 of 5 people |

**Pass = all four.** If someone never loses a ship, ask about a scare that went wrong instead. Five people can show a big
problem, not prove success, so treat a near miss as a reason to look closer.

### 10.4 If it fails

Change one group at a time, then test with new people.

| What fails | Likely cause | Change, in this order |
|---|---|---|
| Control: right idea, beam misses | Aim too strict | Beam 20 to 28 degrees each side; then the beam leans up to 10 degrees toward the nearest rock |
| Control: light goes too far | Bolt too strong | Run bolt 5 to 3.5; then keeper speed 5 to 4 |
| Control: they scare it while going round it | "Toward" too wide | 60 to 40 degrees; then run-scare radius 3.5 to 2.8 |
| Control: no time to think | Ships too fast | Warning time 20 to 28 s |
| Blame | They can't see the reason | Longer dotted tail; short pause at each scare; show the last scare after a wreck |
| Funny only | Works but is dry | Bigger reactions and sounds, more things to light up by mistake. Leave the rules alone |
| Again only | Too long or flat | 5 ships instead of 8; quicker restart |

**When to stop**: if Control or Blame still fails after two rounds of changes, the core idea is not working. Go back to the
three directions before paying for any art.

## 11. Edge cases and out of scope

**Edge cases**
- Paused: everything stops, all timers included. Window loses focus: pause.
- Ring fills at the exact moment of the last safe point: the ship is saved.
- Two ships with one rock: the beam counts for both.
- Third wreck while another ship is docking: the night is still lost.
- The light bolts through the keeper only when it slips past; otherwise it always runs away from him.
- Both run and creep would apply (you run within 1.75 units): run wins.

**Out of scope**: playing together, online, level editor, random islands, upgrades, money, story scenes, phone version,
endless mode. An endless mode is the obvious extra if people ask for more.

**Market**: tags Action, Arcade, Funny, 2D, Cute. The notes cover only this idea, and our own earlier games were not
checked for overlap. The lighthouse games we found are mostly dark, so a funny one should stand out, but that is our
reading, not a measurement. Refresh the notes before deciding a price or a store page.

## 12. Open questions for you

| # | Question | Recommended |
|---|---|---|
| 1 | Is it a game for one player? | Yes. It keeps the game small |
| 2 | Is the tone funny and warm, with nobody ever hurt? | Yes |
| 3 | Is five short nights, about 20 minutes plus retries, the right size? | Yes. Decide on more only after the playtest |
| 4 | Do three wrecks end a night? | Yes, with an instant retry |
| 5 | Is it for sale on Steam, at $5 to $10? | Plan for Steam, but set the price after v0.1 |

Only 1 and 2 matter before v0.1 is built. Controls (keyboard and gamepad, no mouse) follow the recommendation unless you object.
