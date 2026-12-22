# Wall of Makerspaces

[![Wall of Makerspaces: a world map of the makerspaces in the guide](assets/og.png)](https://servantsofknowledge.github.io/wall-of-makerspaces/)

**The world’s makerspaces on one wall and one map: hackerspaces, fab labs, community biology labs and school and library makerspaces, with their open nights and the fairs where makers meet. Free, works offline.**

A sister of [Wall of Libraries](https://servantsofknowledge.github.io/wall-of-libraries/), [Wall of Archives](https://servantsofknowledge.github.io/wall-of-archives/), [Wall of Museums](https://servantsofknowledge.github.io/wall-of-museums/) and [Wall of Galleries](https://servantsofknowledge.github.io/wall-of-galleries/), all gathered on the [Grand Wall of GLAM](https://servantsofknowledge.github.io/grand-wall-of-glam/). A project of [Servants of Knowledge](https://servantsofknowledge.in/). One static site, no account, no ads, works offline after the first visit.

## Three layers

- **The wall** (`data/makerspaces.json`, built by `tools/makerspaces.py`): a hand-picked list, each with what makes it special and how to visit or take part.
- **Wikidata** (`data/world-makerspaces.json`, built by `tools/world.py makerspaces`): every item on Wikidata of this kind with a location, refreshed weekly.
- **OpenStreetMap** (`data/osm-makerspaces.json`, built by `tools/osm.py makerspaces`): places mapped on OpenStreetMap that Wikidata lacks, scouted weekly.
- **Directories** (`data/directories-makerspaces.json`, built by `tools/directories.py makerspaces`): active spaces listed on hackerspaces.org and fablabs.io that Wikidata lacks, and India’s Atal Tinkering Labs (at district level), weekly.

All data work runs in GitHub Actions (`.github/workflows/`): the weekly world refresh (Wikidata, OpenStreetMap, cities and states, photos, logos), a daily news feed and a weekly photo copy. Nothing needs to be run by hand.

## Add one

Add a row to `A` (or an event to `DAYS`) in `tools/makerspaces.py`, run `python3 tools/makerspaces.py`, and open a pull request. Places added on Wikidata or OpenStreetMap reach the map at the next weekly refresh.

## Licence

Code: MIT. Data: see [LICENSE-DATA.md](LICENSE-DATA.md).
