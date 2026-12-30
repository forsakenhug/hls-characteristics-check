# HLS Characteristics Check

A tiny, dependency-free Python 3.10+ checker and normalizer for an HLS multivariant playlist. Some clients compare the comma-separated `CHARACTERISTICS` values on `#EXT-X-MEDIA` tags literally. ASCII spaces or tabs around those values can cause a known accessibility role to disappear.

For example, the two values below should both be recognized by tolerant importers:

```m3u8
#EXTM3U
#EXT-X-MEDIA:TYPE=SUBTITLES,GROUP-ID="text",NAME="Synthetic",CHARACTERISTICS="public.accessibility.transcribes-spoken-dialog, public.accessibility.describes-music-and-sound",URI="subtitles.m3u8"
```

The normalizer removes the ASCII space after the comma, without modifying anything else on that line.

## Usage

```sh
python hls_characteristics_check.py --check input.m3u8
python hls_characteristics_check.py input.m3u8 > normalized.m3u8
python -m unittest -v
```

Use a different output path; never redirect to the input file. The check reports the number of `CHARACTERISTICS` attributes that would change and returns 0 when none change, 1 when normalization is needed, or 2 on invalid/unreadable input. Normal output writes the normalized UTF-8 text to stdout, with original line endings and optional BOM retained. The tool never fetches anything, opens playlist URIs, or alters the input file.

## Scope

This is a narrow compatibility preflight, not a complete HLS syntax validator. It processes exact `#EXT-X-MEDIA:` tags and exact `CHARACTERISTICS="..."` keys, trims ASCII space and tab around each comma-delimited value, and preserves value order, duplicates, unknown values and other quoted attributes containing commas. It does not modify any other tag or URI. It refuses duplicate target attributes, invalid quotes or empty items instead of guessing. Unicode whitespace and spacing around the attribute key itself are out of scope.

## Verified reproduction

[AndroidX Media #3686](https://github.com/androidx/media/issues/3686) describes a subtitle rendition losing its second role when a space follows the comma. On Windows, JDK 8u202, the actual inspected `parseRoleFlags` function at [7c5fdf2c](https://github.com/androidx/media/blob/7c5fdf2ca6c1b58d1f08a03dd99448fbf7294dfc/libraries/exoplayer_hls/src/main/java/androidx/media3/exoplayer/hls/playlist/HlsPlaylistParser.java) was compiled in a small local fixture with stubs matching the observed split, contains, flag constants and attribute extraction for these synthetic lines (no variable substitution needed). Eighteen cases (two role pairs × three space/tab patterns × before/after/both comma positions) lost one or both roles. After preprocessing all eighteen returned the same full masks as their two ordinary controls:

- dialog + music-and-sound: 4096, 1024 or 0 before; 5120 after
- describes-video + easy-to-read: 512, 8192 or 0 before; 8704 after

This is a function-level check, not an Android/Media3 integration test or upstream patch. No media stream or recordings were opened. Fourteen independent Python tests passed on CPython 3.14.10.

MIT.
