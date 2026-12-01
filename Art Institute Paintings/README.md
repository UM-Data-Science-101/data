# Art Institute Paintings

`paintings.csv` holds 966 European paintings in the collection of the Art
Institute of Chicago, from 1235 to 1917. These are the paintings in the
museum's Painting and Sculpture of Europe department that are in the public
domain and have an image (972 in the API; the image server refused 6). Each
row has the museum's catalog information, counts of the painting's exhibitions
and publications, and six numbers computed from the painting's image.

| Column | Meaning |
|---|---|
| `id` | Art Institute artwork id; the page is `https://www.artic.edu/artworks/{id}` |
| `title`, `artist` | Title and artist as the museum lists them (e.g. `Follower of Rembrandt van Rijn`) |
| `year` | Earliest year of the museum's date for the work; a work dated "c. 1630" may have `year` 1628 |
| `place` | Place of origin (e.g. `France`, `Holland`, `Flanders`) |
| `art_style` | Museum's style label; mixes movements (`Impressionism`) and centuries (`17th Century`, `nineteenth century`) |
| `medium` | Medium as the museum describes it (e.g. `Oil on canvas`) |
| `dimensions` | Museum's size text, in cm and inches |
| `width_cm`, `height_cm` | Width and height of the unframed work in cm, from `dimensions`; missing for 13 round or frame-only entries. Multi-panel works use the first size listed (often the overall size) |
| `exhibitions` | Number of entries in the museum's exhibition history for the work; 0 when there is none |
| `publications` | Number of entries in the museum's publication history (books, catalogs and articles that discuss the work); 0 when there is none |
| `image_url` | Image of the work, 843 pixels wide |
| `brightness` | Average gray level of the image: 0 is all black, 100 all white |
| `contrast` | Standard deviation of the gray level, same scale |
| `saturation` | Average color saturation, 0 (gray) to 100 (pure color) |
| `colorfulness` | Hasler and Süsstrunk (2003) colorfulness, times 100 |
| `warmth` | Average of red minus blue, times 100; negative for blue-leaning images |
| `edges` | Average absolute change in gray level between neighboring pixels, times 100; higher for detailed or textured images |

The six image columns are computed from each image resized to 200 pixels
wide. They describe the museum's photograph, so lighting, varnish and the
condition of the painting affect them along with the artist's choices.

The two counts come from the API's `exhibition_history` and
`publication_history` text, one entry per line. The script joins lines that
end mid-entry, so a few entries are split or merged by mistake; the counts are
close but not exact. A traveling exhibition listed as one entry counts once.
How thoroughly the museum has written up a work's history also affects them.

## Source

Art Institute of Chicago, [public API](https://api.artic.edu/docs/)
(artworks search endpoint) and [IIIF image
server](https://www.artic.edu/iiif/2). Retrieved 2026-11-30.

The API's license notice says its data, apart from the `description` field
(not used here), "is licensed under a Creative Commons Zero (CC0) 1.0
designation". The museum's [open access
page](https://www.artic.edu/open-access/open-access-images) says images of
public-domain works are "made available under Creative Commons Zero (CC0)
designation", and asks that reproductions carry the caption "Artist. Title,
Date. The Art Institute of Chicago."

## Refreshing

```bash
python paintings_cleaning.py --cache images/ --out paintings.csv
```

The script needs `pandas`, `numpy` and `Pillow`. It downloads about 970
images, one per second as the API documentation asks, so a first run takes
about 20 minutes; later runs reuse the images in `--cache`. The museum
updates its catalog, so a refresh can change rows. The committed CSV is the
version the Fall 2026 Module 5 plenary 5.1 uses.
