# Steam

Facts below were checked on 2026-12-26 on the linked Steamworks pages. Open the page again before relying on a limit.

This file is for auditing and deciding. Drafts go to `Docs/Steam/STORE_PAGE.md`; the user enters them in Steamworks.

## What moves visibility

- **Tags** ([docs](https://partner.steamgames.com/doc/store/tags)): at least 5 are required, up to 20 are used, and their order
  is their weight. Put what the game *is* first (sub-genre, core action, player count, view), mood and theme after. Compare with
  the top tags of games whose players would like this one. Broad tags such as "Indie" or "Action" high in the list waste weight.
- **Languages** ([visibility](https://partner.steamgames.com/doc/marketing/visibility)): Steam shows a game more to players
  whose language it supports. Only tick languages the build really has.
- **Wishlists** are mostly not a ranking factor, according to the same page (Popular Upcoming is an exception). They matter because
  those players may be emailed at release.
- There is no keyword field. Don't write search words into the description; that is mobile thinking.

## Page audit, extra to the score

1. **Short description** ([docs](https://partner.steamgames.com/doc/store/page/description)): plain text, a few hundred
   characters. Genre, what you do, what is special; player count for co-op. No dates, no "available now", no feature list.
2. **Capsules** ([rules](https://partner.steamgames.com/doc/store/assets/rules)): artwork, game name and official subtitle
   only. No reviews, awards, discounts or "Wishlist now". Update text goes in an artwork override, for at most 30 days
   ([overrides](https://partner.steamgames.com/doc/store/assets/overrides)), localized.
3. **First four screenshots**: gameplay with its UI, each a different situation; no concept art. For co-op, more than one
   player visible in at least one.
4. **First trailer**: gameplay within the first seconds, no long logo.
5. **About This Game**: first paragraph works alone; headings and short lists; GIFs show actions, not menus. No other
   products mentioned.
6. **Trust**: developer replies in discussions, recent update post, system requirements filled in honestly.

## Testing

Steam has no A/B test for the store page. Change one thing, note the date, and compare visits, click-through and wishlists in the owner's
traffic report over equal periods. Sales, festivals and press distort it; say so. A before/after comparison is weak evidence.
