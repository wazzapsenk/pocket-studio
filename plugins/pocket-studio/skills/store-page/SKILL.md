---
name: store-page
description: >-
  Write, audit and test a game's store page on Google Play and the App Store, and audit a Steam page: title and
  description text, search words, icon, screenshots, feature graphic or capsules, A/B tests, custom pages, rating
  prompt, review replies. Use for "mağaza sayfası", "Play Store metni", "ASO", "anahtar kelime", "ekran
  görüntüsü sırası", "indirme az", "store listing", "app store optimization", "why is nobody installing /
  wishlisting". Drafts only; the user publishes.
---

# Store page

Load `pocket-studio:studio-protocol` with this. The `steam-marketing-manager` role runs it for every store, Steam or mobile.

Read the reference for the store in hand, and only that one:

- Google Play or App Store: [references/mobile.md](references/mobile.md)
- Steam: [references/steam.md](references/steam.md)

The stores work differently. Never carry a limit, a field or a ranking belief from one to another.

## 1. Collect before judging

1. The game's `CLAUDE.md`, design doc and existing store files (look in `Docs/Store/`, `Docs/Research/`,
   `Docs/Steam/`, `Marketing/`). Continue from them; owner decisions recorded there stand (for example "no level
   counts in store text").
2. The live page as a player sees it, in the main language and one other. Not live yet: the draft.
3. 5-8 comparable games: same core action, same audience, and at least three that are not giants. For each: title,
   first line, icon, first three images, rating and install or review band, link, date looked at.
4. The owner's own numbers, if any (Play Console, App Store Connect, Steamworks). Without them, say "no conversion
   data" and don't guess a rate.

5. **The name.** Search the store for the game's exact name, and for 5-8 phrases players would type. Note the position and
   the date (results vary by person, so it is a rough reading). Another game with the same or a very similar name goes to the
   top of the report: it takes the searches and can break store rules. Renaming is the owner's decision, cheapest before
   there are many players, and needs a trademark check first.

Label each finding **seen**, **inferred** or **suggestion**. A page being big does not prove its images caused it.

## 2. Find the weak step

| Symptom in the owner's numbers | Work on |
|:--|:--|
| Few people see the page | search words, tags/category, languages, outside traffic |
| Many see it, few install or wishlist | icon or capsule, first images, first line, rating |
| Many install, few stay | the game's first session; a better page won't fix it. Hand to game-designer |
| Not enough data | fix clear faults only, then bring traffic; don't start a test |

## 3. Score the page

Score each 0-2 (0 broken, 1 works, 2 strong), with one sentence of evidence:

1. **Five-second test**: from icon or capsule plus first image, a stranger can say what you *do* in the game.
2. **Small size**: icon or capsule is readable at search-result size (view it at about 48 px for an icon, 120 px wide for
   a capsule) next to the comparable games.
3. **First images**: real gameplay first, one idea per image, any caption short enough to read on a phone.
4. **First line** says the action and the feeling, not the story or the studio.
5. **Search words**: words players use for this kind of game appear naturally in the fields that count.
6. **Truth**: everything shown and said is in the build players get.
7. **Languages**: text and images match in each language; no machine-translated title.
8. **Trust**: rating, answered reviews, recent update.

Report the total, then at most **three** changes, ordered by effect against effort. Give the finished text or an image
brief for each, not advice like "improve the title".

## 4. Search words

- Start from what players type: genre, core action, theme, mood ("tile match", "sort", "cozy", "hidden object").
  Sources: the store's own search suggestions, comparable titles, words repeated in reviews.
- Sort by **fit first**, then by how crowded the results are. A small game rarely ranks for one broad word; prefer two- and
  three-word phrases that describe it exactly.
- Search volume and difficulty need a paid tool or the owner's console. Without one, write "volume unknown".
- Never use another game's or brand's name. Never repeat a word to raise a count: "use it 3-5 times" is folklore, and
  repetition breaks store policy.
- Other languages: find the words players there use; don't translate the English list. Work with localization-editor.

## 5. Test

One change at a time, with the hypothesis written first ("showing the tidy-up result first raises installs"). Decide the
length and the smallest difference that matters before starting; run at least one full week; don't stop early because one side leads.
An unclear result is a result: keep the old one and test something bolder.

## Output

`Docs/Store/STORE_PAGE.md` (Steam: `Docs/Steam/STORE_PAGE.md`): score table with evidence, the three changes, each
field's text with its count against the limit, image briefs for 2d-artist or creative-director, the test plan, and sources with
dates. Count characters with a script, never by eye.

## Never

Publish, submit or change a live page, price or test: the owner does that. Invent installs, volumes, ratings, quotes or
awards. Buy, trade or reward ratings and reviews. Show features that are not in the build.
