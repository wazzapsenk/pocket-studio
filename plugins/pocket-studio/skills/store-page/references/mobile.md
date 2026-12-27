# Google Play and App Store

Facts below were checked on 2026-12-26 on the linked official pages. Limits change: open the page again before final text.

## Fields

| | Google Play | App Store |
|:--|:--|:--|
| Name | 30 characters | 30 characters |
| Second line | short description, 80 | subtitle, 30 |
| Long text | full description, 4000 | description |
| Hidden search field | none | keywords, 100 **bytes** (non-Latin letters use more than one) |
| Editable without a new version | listing | promotional text, 170 |
| Wide image | feature graphic, 1024 x 500 | none |
| Screenshots | at least 2 to publish; **games: 3 or more** at 16:9 (1920x1080 or more) or 9:16 (1080x1920 or more) to be eligible for large recommendation formats | up to 10 per language, plus 3 previews |
| A/B test | store listing experiments | product page optimization |
| Pages per audience | custom store listings (country, search keyword, inactive users...) | custom product pages, up to 70, can be given keywords |

Sources: [Play setup](https://support.google.com/googleplay/android-developer/answer/9859152),
[Play assets](https://support.google.com/googleplay/android-developer/answer/9866151),
[Play custom listings](https://support.google.com/googleplay/android-developer/answer/9867158),
[Apple product page](https://developer.apple.com/app-store/product-page/),
[Apple custom pages](https://developer.apple.com/app-store/custom-product-pages/).

## What search uses

- **App Store**: Apple names title, subtitle, keywords and primary category for text match, plus downloads, ratings and
  reviews ([search](https://developer.apple.com/app-store/search/)). Don't put the game or company name in the keyword
  field: those are searchable already. Promotional text does not affect ranking.
- **Google Play**: there is no keyword field, so the name, short and full description carry the words. Google speaks of
  relevance to the query and of app quality, and gives no weights
  ([discovery](https://support.google.com/googleplay/android-developer/answer/9958766)). Treat any "weight" table as a guess.
- So the two stores need **different text**. Don't paste one into the other.

## Play policy traps

([metadata policy](https://support.google.com/googleplay/android-developer/answer/9898842))
No ranking or award claims ("#1", "best", "popular"), no price or deal words ("free", "no ads") in the title, no
repeated or unrelated keywords, no all caps or special characters to stand out. The same applies to text on the icon and images.
A game with ads or purchases must not suggest it has none.

## Text pattern for a small game

- **Name**: `Game Name: what you do` when it fits in 30 ("Name: Tile Match"). The brand first; it has to be findable.
- **Play short description**: action + feeling in one sentence. Don't repeat the name.
- **App Store subtitle**: words that are not already in the name.
- **Play full description**: two sentences on what you do; 4-6 lines of real features; who it suits (short sessions,
  offline: only if true); a closing line. Written for a person, using the search words where they belong.

## Images

1. Core action, mid-play, on a level that looks good. 2. The payoff (cleared, tidied, completed). 3. What makes it
different. 4+. Variety, meta progression, events. For tidy, sort, match and sticker games, before and after is worth testing.
- App Store search results show the first one to three screenshots (by orientation), so those carry the page.
- Capture from the current build at phone resolution; no invented UI. Ad creatives that show other gameplay don't belong here.
- Feature graphic: one focal point, away from the edges; it can appear beside the name, so don't repeat the short description.
- Icon: one object or face, strong silhouette, few or no letters, checked beside the comparable games' icons.

## Experiments

- **Play** ([help](https://support.google.com/googleplay/android-developer/answer/12053285)): one default graphics
  experiment, or up to five localized ones, at the same time; up to 2 variants against the current page; Google advises one asset
  at a time. Text is tested in localized experiments. Users of a language with its own graphics are left out of the default test.
- **App Store** ([help](https://developer.apple.com/app-store/product-page-optimization/)): up to 3 treatments of icon,
  screenshots and previews. Text can't be tested. Languages with little traffic slow the result down.
- Low traffic: test one bold difference with one variant. Order: icon, first screenshot, then short description.

## Ratings and reviews

- **Play** shows a rating weighted towards **recent** ratings
  ([help](https://support.google.com/googleplay/android-developer/answer/138230)), so fixing a problem does recover it.
- **App Store** rating is per territory and carries over between versions **unless the owner resets it** with a release
  ([Apple](https://developer.apple.com/app-store/ratings-and-reviews/)). Resetting also loses the count; rarely worth it.
- Use the system prompt only: Play In-App Review, `SKStoreReviewController`/StoreKit on iOS. Ask after a clear good moment
  (a hard level won, a room finished), never at launch, after a loss, or right after an ad or a purchase screen.
- Play: no button that promises the prompt (a quota may hide it), and **no question first**, such as "Do you like the
  game?" ([rules](https://developer.android.com/guide/playcore/in-app-review)). Never offer a reward for a rating.
- Replies: thank, name the exact problem, say what changed and in which version. No promises without a date from the
  owner. community-manager drafts; the owner posts.

## Events

App Store in-app events have their own card: name 30, short text 50, long text 120 characters
([Apple](https://developer.apple.com/app-store/in-app-events/)). Useful when the game really runs a timed event.
Play has its own promotional content tool; check in Play Console whether the game has access.

## Before handing over

Counts within limits in every language · policy traps checked · every claim true in the current build · data safety, ads and
purchase statements agree with the page · privacy link opens · images are from this version.
