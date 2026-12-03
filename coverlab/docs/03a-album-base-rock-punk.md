# 03a — Album Cover Reference Base: Rock & Punk Family

Companion to `references/references-rock-punk.json`. Metadata + links **only** — no images or fonts are stored or downloaded; the cover art stays copyrighted, and every entry links to Wikipedia (primary view) and a MusicBrainz search (fallback) so the user can legally view the original.

## What this base is for

The helper app composites **artist name + release title** onto a user's photo. Each record is a "layout recipe": where the two texts sit, how big they are relative to each other, what kind of lettering is used, and which colors dominate. The user picks a reference cover and the app reproduces that arrangement (position, casing, font class, palette) on their own photo.

- `pattern` — placement archetype (15 values, see below)
- `fontClass` — lettering family (16 values)
- `casing` — `upper` / `lower` / `title` / `mixed` of the main text
- `palette` — **first hex = dominant text color** on the cover; the rest are accents/background hints (2–4 colors)
- `artistPos` / `titlePos` — 9-grid position, or `none` (text absent from front cover) / `integrated` (part of artwork or logo)
- `notes` — concrete imitation instructions (size relations, alignment, effects)

## Scope and coverage

**115 releases** across the rock/punk family, late 1960s → 2021, plus **18 Russian/CIS releases** (USSR + Russia: Кино, Аквариум, Гражданская Оборона ×2, Наутилус Помпилиус, ДДТ, Агата Кристи, Пикник, Король и Шут, Алиса, Мумий Тролль, Земфира, Сплин, Би-2, Ария, Сектор Газа, Телевизор).

### By decade

| Decade | Entries | Notes |
|--------|---------|-------|
| 1960s | 8 | proto-punk, psychedelia, early prog |
| 1970s | 21 | classic/hard rock, prog, first punk/post-punk wave |
| 1980s | 31 | hardcore/Oi!, thrash, goth, NWOBHM, black metal |
| 1990s | 33 | grunge, indie, britpop, death/doom, nu metal |
| 2000s | 15 | post-punk revival, metalcore, garage revival |
| 2010s | 6 | modern metal, indie, blackgaze |
| 2020s | 1 | Turnstile (color-field hardcore) |

### Subgenre families included

classic rock, hard rock, prog, garage/proto-punk, punk, hardcore, Oi!, post-punk, goth, grunge, britpop/indie, emo (midwest + 2000s), thrash, death, doom/stoner, sludge-adjacent (Converge/blackgaze Deafheaven), black, nu metal, and Russian/Soviet rock from both the underground (ГрОб, Кино, Телевизор) and the 90s boom (Мумий Тролль, Сплин, Агата Кристи).

## Recurring layout conventions observed in this genre family

1. **Metal loves the logo-lockup split.** The single most common arrangement (see Slayer, Metallica, Pantera, Sepultura, Dio, Ария): stylized band logo top-center/top-left, title in caps bottom-center/bottom-left. 33 of 115 entries use `split-top-bottom`. The logo is usually the largest element; the title is small caps at the opposite edge.
2. **Punk is small text in corners.** Ramones-descendants and DIY hardcore (Black Flag, Minor Threat, Wire, Dead Kennedys variants) push tiny text into corners with huge empty space — `minimal-corner`/`corner-block` (30 entries combined). The Sex Pistols exception is the flat-color bars.
3. **Post-punk/indie loves the quiet white caption.** Joy Division (both albums), The Cure, Sonic Youth, Pavement, Radiohead, Interpol: small white lowercase/uppercase sans in a corner of a dark or washed-out image. White-on-black is the genre's signature (`Unknown Pleasures` is the template).
4. **Britpop = red headers in top corners.** Definitely Maybe, Parklife, Different Class, Elephant: matched corner wordmarks at the top, red or white, plain sans (Pulp swaps in stencil).
5. **Blackletter belongs to dark genres.** Ghost, Mayhem, Burzum, Emperor, AC/DC (×2), КиШ: gothic lettering signals occult/doom/black/horror-punk identity.
6. **Script = melancholy pop with a film still.** The Smiths' bottom-edge script over a movie-still photo is its own convention (2 entries: Queen Is Dead; cf. Closer's serif frame).
7. **Stamp/sticker/badge device.** Dead Kennedys (price sticker), New Order (colour-code table), Аквариум (hieroglyph-seal): text placed inside a plate-like object instead of directly on the art.
8. **Textless/near-textless covers exist** and are worth mimicking: White Album (embossed grey wordmark only), Led Zeppelin IV (name on a poster prop), Yes/Genesis (tiny logo), Strokes (no artist name), Is This It / AM / Meliora-era Ghost push toward one dominant glyph (`big-word`).
9. **Ransom-note aesthetics** (Jamie Reid, ГрОб samizdat, Zappa collage) appear as `scatter` — words placed as art objects rather than captions.
10. **Cyrillic typography notes (Russian section).** Suprematist geometry (Кино — Группа крови), hand-painted collage lettering (Кино — Начальник Камчатки, Прыг-скок), samizdat typewriter caps (ГрОб), luxury-ad serif (Агата Кристи), gothic logo for horror-punk (Король и Шут), heavy slab/stencil headers for ДДТ/Алиса, and quiet white sans captions for the 90s pop-rock wave (Мумий Тролль, Би-2). Keep Latin-transliterated *and* Cyrillic spellings available — the JSON stores Cyrillic artist/album strings; ids and MusicBrainz queries use transliteration.

## Pattern usage (counts)

`split-top-bottom` 33 · `minimal-corner` 18 · `top-band` 16 · `corner-block` 12 · `logo-lockup` 8 · `centered-stack` 8 · `scatter` 4 · `strip-top-bottom` 4 · `bottom-bar` 4 · `stamp-badge` 2 · `overlay-center` 2 · `big-word` 2 · `frame` 1 · `side-edge` 1

Font classes lean on `grotesque-sans` (35), `techno` (13), `serif-display` (10), `serif-text` (9), with `blackletter`/`graffiti`/`wide-display` (7 each) carrying the metal and punk signatures.

## Full entry list

115 entries. Wiki links point to the album article (ru.wikipedia for Russian releases); MusicBrainz search links are transliterated (Russian: `Кино` → `Kino`, etc.).


## Sources and verification

Cover-layout facts were verified against Wikipedia (EN/RU), Discogs release galleries, Fonts In Use, Behind The Covers, Creative Review and band retrospectives where uncertain (e.g. Trout Mask Replica text block on Fonts In Use, Toxicity sign letters on Behind the Covers, Back in Black embossed lettering, Nevermind/Closer text placement, Russian releases against ru.wikipedia). Layout details that vary by pressing/edition are flagged in the `notes` field — the app should treat notes as the authoritative recipe.

## Sources and verification

Cover-layout facts were verified against Wikipedia (EN/RU), Discogs release galleries, Fonts In Use, Behind The Covers, Creative Review and band retrospectives where uncertain (e.g. Trout Mask Replica text block on Fonts In Use, Toxicity sign letters on Behind the Covers, Back in Black embossed lettering, Nevermind/Closer text placement, Russian releases against ru.wikipedia). Layout details that vary by pressing/edition are flagged in the `notes` field — the app should treat notes as the authoritative recipe.
| # | Artist | Album | Year | Pattern | fontClass | Wiki link |
|---|--------|-------|------|---------|-----------|-----------|
| 1 | The Velvet Underground | The Velvet Underground & Nico | 1967 | `corner-block` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/The_Velvet_Underground_%26_Nico) |
| 2 | The Beatles | The White Album | 1968 | `minimal-corner` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/The_Beatles_(album)) |
| 3 | The Rolling Stones | Let It Bleed | 1969 | `scatter` | `serif-text` | [wiki](https://en.wikipedia.org/wiki/Let_It_Bleed) |
| 4 | Led Zeppelin | Led Zeppelin | 1969 | `minimal-corner` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Led_Zeppelin_(album)) |
| 5 | Led Zeppelin | Led Zeppelin IV | 1971 | `corner-block` | `serif-text` | [wiki](https://en.wikipedia.org/wiki/Led_Zeppelin_IV) |
| 6 | The Stooges | Fun House | 1970 | `top-band` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Fun_House_(album)) |
| 7 | MC5 | Kick Out the Jams | 1969 | `split-top-bottom` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Kick_Out_the_Jams) |
| 8 | Captain Beefheart | Trout Mask Replica | 1969 | `corner-block` | `serif-text` | [wiki](https://en.wikipedia.org/wiki/Trout_Mask_Replica) |
| 9 | Frank Zappa | We're Only in It for the Money | 1968 | `scatter` | `psychedelic` | [wiki](https://en.wikipedia.org/wiki/We%27re_Only_in_It_for_the_Money) |
| 10 | Black Sabbath | Paranoid | 1970 | `top-band` | `serif-display` | [wiki](https://en.wikipedia.org/wiki/Paranoid_(album)) |
| 11 | Deep Purple | Machine Head | 1972 | `top-band` | `serif-display` | [wiki](https://en.wikipedia.org/wiki/Machine_Head_(album)) |
| 12 | King Crimson | In the Court of the Crimson King | 1969 | `corner-block` | `serif-display` | [wiki](https://en.wikipedia.org/wiki/In_the_Court_of_the_Crimson_King) |
| 13 | Yes | Close to the Edge | 1972 | `minimal-corner` | `script` | [wiki](https://en.wikipedia.org/wiki/Close_to_the_Edge) |
| 14 | Genesis | Selling England by the Pound | 1973 | `minimal-corner` | `serif-text` | [wiki](https://en.wikipedia.org/wiki/Selling_England_by_the_Pound) |
| 15 | Emerson, Lake & Palmer | Brain Salad Surgery | 1973 | `logo-lockup` | `serif-display` | [wiki](https://en.wikipedia.org/wiki/Brain_Salad_Surgery) |
| 16 | Jethro Tull | Thick as a Brick | 1972 | `frame` | `typewriter` | [wiki](https://en.wikipedia.org/wiki/Thick_as_a_Brick) |
| 17 | Rush | 2112 | 1976 | `split-top-bottom` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/2112_(album)) |
| 18 | Queen | A Night at the Opera | 1975 | `logo-lockup` | `serif-display` | [wiki](https://en.wikipedia.org/wiki/A_Night_at_the_Opera_(Queen_album)) |
| 19 | Aerosmith | Toys in the Attic | 1975 | `corner-block` | `serif-text` | [wiki](https://en.wikipedia.org/wiki/Toys_in_the_Attic_(album)) |
| 20 | Van Halen | 1984 | 1984 | `strip-top-bottom` | `wide-display` | [wiki](https://en.wikipedia.org/wiki/1984_(Van_Halen_album)) |
| 21 | AC/DC | Highway to Hell | 1979 | `centered-stack` | `blackletter` | [wiki](https://en.wikipedia.org/wiki/Highway_to_Hell) |
| 22 | AC/DC | Back in Black | 1980 | `centered-stack` | `blackletter` | [wiki](https://en.wikipedia.org/wiki/Back_in_Black) |
| 23 | Dio | Holy Diver | 1983 | `logo-lockup` | `wide-display` | [wiki](https://en.wikipedia.org/wiki/Holy_Diver) |
| 24 | Motörhead | Ace of Spades | 1980 | `split-top-bottom` | `wide-display` | [wiki](https://en.wikipedia.org/wiki/Ace_of_Spades_(album)) |
| 25 | Iron Maiden | The Number of the Beast | 1982 | `split-top-bottom` | `techno` | [wiki](https://en.wikipedia.org/wiki/The_Number_of_the_Beast_(album)) |
| 26 | Sex Pistols | Never Mind the Bollocks, Here's the Sex Pistols | 1977 | `strip-top-bottom` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Never_Mind_the_Bollocks) |
| 27 | The Clash | London Calling | 1979 | `split-top-bottom` | `condensed-sans` | [wiki](https://en.wikipedia.org/wiki/London_Calling) |
| 28 | Television | Marquee Moon | 1977 | `minimal-corner` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Marquee_Moon) |
| 29 | Blondie | Parallel Lines | 1978 | `top-band` | `geometric-sans` | [wiki](https://en.wikipedia.org/wiki/Parallel_Lines) |
| 30 | Talking Heads | More Songs About Buildings and Food | 1978 | `bottom-bar` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/More_Songs_About_Buildings_and_Food) |
| 31 | Devo | Q: Are We Not Men? A: We Are Devo! | 1978 | `minimal-corner` | `geometric-sans` | [wiki](https://en.wikipedia.org/wiki/Q:_Are_We_Not_Men%3F_A:_We_Are_Devo!) |
| 32 | Wire | Pink Flag | 1977 | `minimal-corner` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Pink_Flag) |
| 33 | Gang of Four | Entertainment! | 1979 | `corner-block` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Entertainment!_(album)) |
| 34 | Joy Division | Unknown Pleasures | 1979 | `split-top-bottom` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Unknown_Pleasures) |
| 35 | Joy Division | Closer | 1980 | `strip-top-bottom` | `serif-display` | [wiki](https://en.wikipedia.org/wiki/Closer_(Joy_Division_album)) |
| 36 | New Order | Power, Corruption & Lies | 1983 | `minimal-corner` | `geometric-sans` | [wiki](https://en.wikipedia.org/wiki/Power,_Corruption_%26_Lies) |
| 37 | The Cure | Disintegration | 1989 | `corner-block` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Disintegration_(album)) |
| 38 | Killing Joke | Killing Joke | 1980 | `minimal-corner` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Killing_Joke_(album)) |
| 39 | The Smiths | The Queen Is Dead | 1986 | `bottom-bar` | `script` | [wiki](https://en.wikipedia.org/wiki/The_Queen_Is_Dead) |
| 40 | Sonic Youth | Daydream Nation | 1988 | `bottom-bar` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Daydream_Nation) |
| 41 | Pixies | Doolittle | 1989 | `minimal-corner` | `serif-text` | [wiki](https://en.wikipedia.org/wiki/Doolittle_(album)) |
| 42 | Black Flag | Damaged | 1981 | `logo-lockup` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Damaged_(Black_Flag_album)) |
| 43 | Minor Threat | Minor Threat | 1981 | `minimal-corner` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Minor_Threat_(EP)) |
| 44 | Dead Kennedys | Fresh Fruit for Rotting Vegetables | 1980 | `stamp-badge` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Fresh_Fruit_for_Rotting_Vegetables) |
| 45 | Misfits | Walk Among Us | 1982 | `logo-lockup` | `graffiti` | [wiki](https://en.wikipedia.org/wiki/Walk_Among_Us) |
| 46 | Fugazi | Repeater | 1990 | `split-top-bottom` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Repeater_(album)) |
| 47 | Cock Sparrer | Shock Troops | 1983 | `split-top-bottom` | `stencil` | [wiki](https://en.wikipedia.org/wiki/Shock_Troops) |
| 48 | Rancid | ...And Out Come the Wolves | 1995 | `split-top-bottom` | `graffiti` | [wiki](https://en.wikipedia.org/wiki/...And_Out_Come_the_Wolves) |
| 49 | Refused | The Shape of Punk to Come | 1998 | `split-top-bottom` | `stencil` | [wiki](https://en.wikipedia.org/wiki/The_Shape_of_Punk_to_Come) |
| 50 | Nirvana | Nevermind | 1991 | `split-top-bottom` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Nevermind) |
| 51 | Pearl Jam | Ten | 1991 | `top-band` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Ten_(Pearl_Jam_album)) |
| 52 | Alice in Chains | Dirt | 1992 | `split-top-bottom` | `condensed-sans` | [wiki](https://en.wikipedia.org/wiki/Dirt_(Alice_in_Chains_album)) |
| 53 | Soundgarden | Superunknown | 1994 | `strip-top-bottom` | `stencil` | [wiki](https://en.wikipedia.org/wiki/Superunknown) |
| 54 | Tool | Ænima | 1996 | `minimal-corner` | `techno` | [wiki](https://en.wikipedia.org/wiki/%C3%86nima) |
| 55 | System of a Down | Toxicity | 2001 | `overlay-center` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Toxicity_(album)) |
| 56 | Deftones | White Pony | 2000 | `top-band` | `techno` | [wiki](https://en.wikipedia.org/wiki/White_Pony) |
| 57 | Slipknot | Iowa | 2001 | `top-band` | `techno` | [wiki](https://en.wikipedia.org/wiki/Iowa_(album)) |
| 58 | Pavement | Slanted and Enchanted | 1992 | `corner-block` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Slanted_and_Enchanted) |
| 59 | Metallica | Master of Puppets | 1986 | `logo-lockup` | `techno` | [wiki](https://en.wikipedia.org/wiki/Master_of_Puppets) |
| 60 | Slayer | Reign in Blood | 1986 | `split-top-bottom` | `techno` | [wiki](https://en.wikipedia.org/wiki/Reign_in_Blood) |
| 61 | Megadeth | Peace Sells... but Who's Buying? | 1986 | `split-top-bottom` | `techno` | [wiki](https://en.wikipedia.org/wiki/Peace_Sells..._but_Who%27s_Buying%3F) |
| 62 | Anthrax | Among the Living | 1987 | `split-top-bottom` | `graffiti` | [wiki](https://en.wikipedia.org/wiki/Among_the_Living) |
| 63 | Pantera | Vulgar Display of Power | 1992 | `split-top-bottom` | `wide-display` | [wiki](https://en.wikipedia.org/wiki/Vulgar_Display_of_Power) |
| 64 | Sepultura | Roots | 1996 | `split-top-bottom` | `techno` | [wiki](https://en.wikipedia.org/wiki/Roots_(Sepultura_album)) |
| 65 | Cannibal Corpse | Butchered at Birth | 1991 | `logo-lockup` | `graffiti` | [wiki](https://en.wikipedia.org/wiki/Butchered_at_Birth) |
| 66 | Carcass | Heartwork | 1993 | `logo-lockup` | `techno` | [wiki](https://en.wikipedia.org/wiki/Heartwork) |
| 67 | Opeth | Blackwater Park | 2001 | `split-top-bottom` | `serif-display` | [wiki](https://en.wikipedia.org/wiki/Blackwater_Park) |
| 68 | Electric Wizard | Dopethrone | 2000 | `split-top-bottom` | `psychedelic` | [wiki](https://en.wikipedia.org/wiki/Dopethrone) |
| 69 | Darkthrone | A Blaze in the Northern Sky | 1992 | `split-top-bottom` | `graffiti` | [wiki](https://en.wikipedia.org/wiki/A_Blaze_in_the_Northern_Sky) |
| 70 | Mayhem | De Mysteriis Dom Sathanas | 1994 | `split-top-bottom` | `blackletter` | [wiki](https://en.wikipedia.org/wiki/De_Mysteriis_Dom_Sathanas) |
| 71 | Burzum | Filosofem | 1996 | `centered-stack` | `blackletter` | [wiki](https://en.wikipedia.org/wiki/Filosofem) |
| 72 | Emperor | In the Nightside Eclipse | 1994 | `split-top-bottom` | `blackletter` | [wiki](https://en.wikipedia.org/wiki/In_the_Nightside_Eclipse) |
| 73 | Deafheaven | Sunbather | 2013 | `split-top-bottom` | `serif-display` | [wiki](https://en.wikipedia.org/wiki/Sunbather) |
| 74 | Converge | Jane Doe | 2001 | `split-top-bottom` | `graffiti` | [wiki](https://en.wikipedia.org/wiki/Jane_Doe_(album)) |
| 75 | Ghost | Meliora | 2015 | `centered-stack` | `blackletter` | [wiki](https://en.wikipedia.org/wiki/Meliora) |
| 76 | Bring Me the Horizon | Sempiternal | 2013 | `split-top-bottom` | `techno` | [wiki](https://en.wikipedia.org/wiki/Sempiternal) |
| 77 | The Stone Roses | The Stone Roses | 1989 | `overlay-center` | `handwritten` | [wiki](https://en.wikipedia.org/wiki/The_Stone_Roses_(album)) |
| 78 | Radiohead | OK Computer | 1997 | `minimal-corner` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/OK_Computer) |
| 79 | Oasis | Definitely Maybe | 1994 | `top-band` | `condensed-sans` | [wiki](https://en.wikipedia.org/wiki/Definitely_Maybe) |
| 80 | Blur | Parklife | 1994 | `top-band` | `geometric-sans` | [wiki](https://en.wikipedia.org/wiki/Parklife) |
| 81 | Pulp | Different Class | 1995 | `top-band` | `stencil` | [wiki](https://en.wikipedia.org/wiki/Different_Class) |
| 82 | R.E.M. | Automatic for the People | 1992 | `bottom-bar` | `serif-text` | [wiki](https://en.wikipedia.org/wiki/Automatic_for_the_People) |
| 83 | U2 | The Joshua Tree | 1987 | `top-band` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/The_Joshua_Tree) |
| 84 | Arctic Monkeys | Whatever People Say I Am, That's What I'm Not | 2006 | `split-top-bottom` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Whatever_People_Say_I_Am,_That%27s_What_I%27m_Not) |
| 85 | Arctic Monkeys | AM | 2013 | `big-word` | `wide-display` | [wiki](https://en.wikipedia.org/wiki/AM_(Arctic_Monkeys_album)) |
| 86 | The Strokes | Is This It | 2001 | `minimal-corner` | `handwritten` | [wiki](https://en.wikipedia.org/wiki/Is_This_It) |
| 87 | Interpol | Turn On the Bright Lights | 2002 | `minimal-corner` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Turn_On_the_Bright_Lights) |
| 88 | Franz Ferdinand | Franz Ferdinand | 2004 | `side-edge` | `geometric-sans` | [wiki](https://en.wikipedia.org/wiki/Franz_Ferdinand_(album)) |
| 89 | The White Stripes | Elephant | 2003 | `top-band` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Elephant_(album)) |
| 90 | Queens of the Stone Age | Songs for the Deaf | 2002 | `split-top-bottom` | `wide-display` | [wiki](https://en.wikipedia.org/wiki/Songs_for_the_Deaf) |
| 91 | IDLES | Joy as an Act of Resistance | 2018 | `split-top-bottom` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Joy_as_an_Act_of_Resistance) |
| 92 | Fontaines D.C. | Dogrel | 2019 | `top-band` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Dogrel) |
| 93 | Turnstile | Glow On | 2021 | `centered-stack` | `techno` | [wiki](https://en.wikipedia.org/wiki/Glow_On) |
| 94 | My Chemical Romance | The Black Parade | 2006 | `split-top-bottom` | `serif-display` | [wiki](https://en.wikipedia.org/wiki/The_Black_Parade) |
| 95 | Sunny Day Real Estate | Diary | 1994 | `minimal-corner` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/Diary_(Sunny_Day_Real_Estate_album)) |
| 96 | American Football | American Football | 1999 | `minimal-corner` | `grotesque-sans` | [wiki](https://en.wikipedia.org/wiki/American_Football_(album)) |
| 97 | Brand New | The Devil and God Are Raging Inside Me | 2006 | `split-top-bottom` | `serif-text` | [wiki](https://en.wikipedia.org/wiki/The_Devil_and_God_Are_Raging_Inside_Me) |
| 98 | Кино | Группа крови | 1988 | `corner-block` | `geometric-sans` | [wiki](https://ru.wikipedia.org/wiki/Группа_крови_(альбом)) |
| 99 | Кино | Начальник Камчатки | 1984 | `scatter` | `handwritten` | [wiki](https://ru.wikipedia.org/wiki/Начальник_Камчатки) |
| 100 | Аквариум | Радио Африка | 1983 | `stamp-badge` | `handwritten` | [wiki](https://ru.wikipedia.org/wiki/Радио_Африка) |
| 101 | Гражданская Оборона | Всё идёт по плану | 1988 | `corner-block` | `typewriter` | [wiki](https://ru.wikipedia.org/wiki/Всё_идёт_по_плану_(альбом)) |
| 102 | Гражданская Оборона | Прыг-скок (под именем «Егор и Опизденевшие») | 1990 | `scatter` | `handwritten` | [wiki](https://ru.wikipedia.org/wiki/Прыг-скок_(альбом)) |
| 103 | Наутилус Помпилиус | Разлука | 1986 | `corner-block` | `grotesque-sans` | [wiki](https://ru.wikipedia.org/wiki/Разлука_(альбом)) |
| 104 | ДДТ | Пластун | 1991 | `top-band` | `slab` | [wiki](https://ru.wikipedia.org/wiki/Пластун_(альбом)) |
| 105 | Агата Кристи | Опиум | 1995 | `centered-stack` | `serif-display` | [wiki](https://ru.wikipedia.org/wiki/Опиум_(альбом)) |
| 106 | Пикник | Иероглиф | 1986 | `big-word` | `psychedelic` | [wiki](https://ru.wikipedia.org/wiki/Иероглиф_(альбом)) |
| 107 | Король и Шут | Камнем по голове | 1996 | `split-top-bottom` | `blackletter` | [wiki](https://ru.wikipedia.org/wiki/Камнем_по_голове_(альбом)) |
| 108 | Алиса | Шабаш | 1991 | `centered-stack` | `wide-display` | [wiki](https://ru.wikipedia.org/wiki/Шабаш_(альбом)) |
| 109 | Мумий Тролль | Морская | 1997 | `top-band` | `grotesque-sans` | [wiki](https://ru.wikipedia.org/wiki/Морская_(альбом)) |
| 110 | Земфира | Земфира | 1999 | `minimal-corner` | `techno` | [wiki](https://ru.wikipedia.org/wiki/Земфира_(альбом)) |
| 111 | Сплин | Гранатовый альбом | 1998 | `corner-block` | `serif-text` | [wiki](https://ru.wikipedia.org/wiki/Гранатовый_альбом) |
| 112 | Би-2 | Мяу кисс ми | 2001 | `top-band` | `grotesque-sans` | [wiki](https://ru.wikipedia.org/wiki/Мяу_кисс_ми) |
| 113 | Ария | Герой асфальта | 1987 | `split-top-bottom` | `techno` | [wiki](https://ru.wikipedia.org/wiki/Герой_асфальта) |
| 114 | Сектор Газа | Колхозный панк | 1991 | `split-top-bottom` | `graffiti` | [wiki](https://ru.wikipedia.org/wiki/Колхозный_панк) |
| 115 | Телевизор | Отечество иллюзий | 1987 | `centered-stack` | `condensed-sans` | [wiki](https://ru.wikipedia.org/wiki/Отечество_иллюзий) |
