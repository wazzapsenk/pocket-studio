# Lantern Post

**Pitch**: a short 2D game about a lighthouse keeper who chases the lighthouse's own light across the island and coaxes it home before the last ship arrives.

## Pillars
1. The light is a character. It is scared, not evil.
2. The dark is the obstacle. You see only what is lit.
3. One night, one sitting: 20 minutes.

## Core loop
Spot the light -> relight lamp posts to build a path it trusts -> it moves one screen closer to home -> the next screen has fewer posts.

## Main systems
| System | Data | First version |
|:--|:--|:--|
| Lamp posts | `LampConfig`: radius, burn time | hold a key for 1 s to relight |
| The light | `LightMoodConfig`: trust, fear range | walks to the nearest lit post, flees if you run |
| Ship timer | `NightConfig`: minutes | a ship silhouette crosses the horizon |

## First playable
One screen, five posts, the light, no menu. Done when a new player leads the light to the exit without being told how.

## Open decisions
- Can the player lose, or does the ship only wait? Recommended: it waits, the ending changes.
