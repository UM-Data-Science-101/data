# NFL

`play_by_play_2025.csv.gz` is the nflverse play-by-play log of the 2025 NFL
season, unchanged: 48,771 rows and 372 columns, gzip-compressed (20 MB; about
390 MB once loaded into pandas). Each row is one play, including kickoffs,
punts, penalties and timeouts, for all 285 games from September 4, 2025 to
the Super Bowl on February 8, 2026 (272 regular-season and 13 playoff games).
Almost all of the 1,445 rows with no `play_type` mark the start of a game,
the end of a quarter or the end of a game.

The file is left in its full width on purpose: the Fall 2026 Module 5 project
starts by reading only the columns it needs.

Column definitions are in the [nflverse data
dictionary](https://nflreadr.nflverse.com/articles/dictionary_pbp.html). Two
that are easy to misread:

- `play_type` is `"run"` for quarterback scrambles and `"pass"` for sacks. The
  `pass` column is 1 for every play the offense called as a pass, counting
  sacks and scrambles.
- `home_score` and `away_score` are the final score of the game, repeated on
  every row; `posteam_score` and `defteam_score` are the score when the play
  starts.

## Source

[nflverse-data](https://github.com/nflverse/nflverse-data), release `pbp`,
file `play_by_play_2025.csv.gz`, built by the
[nflfastR](https://www.nflfastr.com) package from the NFL's game data.
Retrieved 2026-11-30 (release file updated 2026-11-28). SHA-256
`c5d8ea60b5b9163a6db133a0a7a868fb4a325cda03a22e9e1cf620a6868ac280`.

nflverse-data is licensed under [CC BY
4.0](https://creativecommons.org/licenses/by/4.0/). Credit: nflverse
(nflfastR and nflreadr).

## Refreshing

```bash
gh release download pbp --repo nflverse/nflverse-data --pattern 'play_by_play_2025.csv.gz' --clobber
```

nflverse rebuilds every season's file regularly, including past seasons, so
a fresh download can differ slightly from the committed one. The committed
file is the version the Fall 2026 Module 5 project uses.
