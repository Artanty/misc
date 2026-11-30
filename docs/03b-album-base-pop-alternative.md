# 03b — Album cover reference base: Pop & Alternative

Companion to `references/references-pop-alternative.json`. **112 releases**, 1960s–2020s, pop + alternative
family. **Metadata and links only** — no cover images or fonts are stored or downloaded anywhere in this
project; the covers are copyrighted, and every entry carries direct Wikipedia / MusicBrainz links so the
user can view the original legally before imitating its layout.

Purpose: this is the mimic-library for the cover-lab helper — for each release we store *where the text
goes*, *how it is set*, and *what colors dominate*, so the app can place artist + title over a user photo
in the style of the chosen reference.

## What's included

| Decade | Entries |
|---|---|
| 1960s | 10 |
| 1970s | 19 |
| 1980s | 17 |
| 1990s | 19 |
| 2000s | 14 |
| 2010s | 22 |
| 2020s | 11 |

Total: **112** entries, of which **17 are Russian/CIS releases** (Молчат Дома, Земфира, Мумий Тролль, Скриптонит, ЛСП, Иван Дорн, Дельфин, Пошлая Молли, Дайте танк (!), Найк Борзов, Кино, Сплин, Агата Кристи, Монеточка, t.A.T.u.). For CIS entries the `artist`/`album` fields keep the **original Cyrillic**; `id` is a latin transliteration. Two of the CIS covers are from Belarus (Молчат Дома, ЛСП), one from Kazakhstan (Скриптонит), one from Ukraine (Иван Дорн).

Genre families covered: classic pop, psychedelic/art pop, glam, new wave, synth-pop, post-punk, shoegaze & dream pop, Britpop, grunge/college rock, indie folk/singer-songwriter, hyperpop, K-pop (design-notable), R&B-crossover (design-notable).

## Field conventions

- `pattern` — one of the 15 layout ids (corner-block, centered-stack, top-band, big-word, stamp-badge, frame, overlay-center, logo-lockup, scatter, side-edge, bottom-bar, minimal-corner, split-top-bottom, diagonal, strip-top-bottom).
- `fontClass` — closest of the 16 font ids; treat as a *vibe*, not an exact typeface ID.
- `casing` — casing of the main text as it appears on the cover (upper / lower / title / mixed).
- `palette` — 2–4 hex colors, **first value = dominant text color** on the cover, the rest are background/accent hints (approximations for reference, not color-picked values).
- `artistPos` / `titlePos` — position of the artist name / release title; `none` = not on the front cover, `integrated` = painted into the artwork/logo.
- `links.wiki` — Wikipedia article (album when it exists, otherwise the band page); for CIS albums the Russian Wikipedia is used where it is the better source. `links.mb` — pre-filled MusicBrainz release search.

## Recurring layout conventions observed in this family

1. **Corner blocks rule this file.** 66 of 112 entries (59%) pin a compact text block into one corner — most often **top-left** (Talking Heads, Kraftwerk, Depeche Mode, Blur, Coldplay) or **bottom-left** (Ziggy Stardust, Aladdin Sane, Born in the U.S.A., folklore, For Emma). The block is usually: artist caps line, title line beneath, both left-aligned, small margin from the edge.
2. **60s–70s pop lets the artwork speak.** Either hand-lettered/painted type integrated into the art (Sgt. Pepper's drum, Elton John's mural, Cream's psychedelic lettering, Hotel California's neon sign, Кино's Malevich poster) or **no text at all** (Abbey Road, Pet Sounds, Sticky Fingers, Unknown Pleasures, Pink Moon) — a text-free cover is a legitimate mimic target: keep the user photo clean.
3. **White small caps on top-left is the default rock/new-wave move.** 1978–1987 (Talking Heads → Depeche Mode, U2, Springsteen) uses tiny white caps blocks over documentary photos; Depeche Mode reuses the same house system across albums.
4. **Synth-pop = geometric grid.** Kraftwerk's red/blue Bauhaus corner system, New Order's Blue Monday floppy-disk label (stamp-badge), Pet Shop Boys' ironic plain typography.
5. **Dream pop / shoegaze loves the tiny lowercase corner.** Loveless (no text), Slowdive, Cocteau Twins, Cigarettes After Sex, The xx: one lowercase serif/sans word, letter-spaced, tucked low, huge negative space. Palette shrinks to 2 colors.
6. **Britpop = white blocky text top-left over a documentary photo** (Blur logo + Parklife, Oasis x2, Pulp lowercase), or a red logo + black title pair (Blur).
7. **2010s indie/pop moved the corner to lowercase serif bottom-left** (folklore, For Emma, Midnights, Modern Vampires) or kept white caps top-left (Arctic Monkeys AM puts the artist across the full top edge and lets the waveform graphic be the title).
8. **Pop maximalism overlays big display type across the center** (Thriller's B-movie chrome+red, Renaissance's chrome serif, Sgt. Pepper drum) or uses retro hand-lettered script (Purple Rain, Cyndi Lauper).
9. **Text-only covers are a real sub-genre of design**: Pure Heroine (centered white caps on black), Born Pink (black serif on bubblegum pink), Brat (one blurred lowercase word on acid green) — when the user's photo is weak, a flat color field + one wordmark mimics these.
10. **Split layouts are rare but effective**: Billie Eilish WWAFAWDWG (long title top-center, artist small bottom-left), Patti Smith Horses (artist top-left, title bottom-left — opposite corners).
11. **Casing is a genre signal**: `upper` dominates rock/new-wave/K-pop; `lower` is the indie/dream-pop/hyperpop signal; `mixed` when artist is caps and title is titlecase (Nevermind, "Heroes").
12. **Cyrillic covers follow the same grammar**: small white Кириллица caps top-left over tinted architecture (Молчат Дома system), monochrome portrait + tiny white type (Земфира, Дельфин), Cyrillic logo + Latin title lockup (ЛСП, t.A.T.u.), and illustrated/collage covers where lettering is painted into the art (Кино, Монеточка, Иван Дорн, Найк Борзов). Stencil type appears on t.A.T.u.; burnout-indie covers use handwritten lowercase (Дайте танк (!)).

## Verification notes

Layout details for the canonical/pop entries were spot-checked against public sources (e.g. Thriller's red caps + chrome title, Purple Rain's custom retro script, OK Computer's Eurostile/Franklin-Gothic highway-sign type, Weezer's top-right lowercase wordmark, Pure Heroine's centered stack, folklore's bottom-left serif, Billie Eilish's split title/artist layout, Back to Black's top serif stack, Этажи's Hotel Panorama building, Группа крови's Malevich-poster origin, Randorn 2014, Ткани 2001, Заноза 2002, Человеко-часы office-chair cover). The rest of the entries use conservative, imitation-oriented descriptions — **always open the wiki/mb link before shipping a mimic preset**, and treat `palette` as a hint, not a sampled value.

## Full index

| # | Artist | Album | Year | Pattern | FontClass | Links |
|---|---|---|---|---|---|---|
| 1 | The Beatles | Rubber Soul | 1965 | big-word | serif-display | [wiki](https://en.wikipedia.org/wiki/Rubber_Soul) · [mb](https://musicbrainz.org/search?type=release&query=The+Beatles+Rubber+Soul) |
| 2 | The Beach Boys | Pet Sounds | 1966 | minimal-corner | grotesque-sans | [wiki](https://en.wikipedia.org/wiki/Pet_Sounds) · [mb](https://musicbrainz.org/search?type=release&query=The+Beach+Boys+Pet+Sounds) |
| 3 | The Beatles | Sgt. Pepper's Lonely Hearts Club Band | 1967 | logo-lockup | psychedelic | [wiki](https://en.wikipedia.org/wiki/Sgt._Pepper%27s_Lonely_Hearts_Club_Band) · [mb](https://musicbrainz.org/search?type=release&query=The+Beatles+Sgt+Pepper%27s+Lonely+Hearts+Club+Band) |
| 4 | Cream | Disraeli Gears | 1967 | centered-stack | psychedelic | [wiki](https://en.wikipedia.org/wiki/Disraeli_Gears) · [mb](https://musicbrainz.org/search?type=release&query=Cream+Disraeli+Gears) |
| 5 | The Velvet Underground | The Velvet Underground & Nico | 1967 | side-edge | grotesque-sans | [wiki](https://en.wikipedia.org/wiki/The_Velvet_Underground_%26_Nico) · [mb](https://musicbrainz.org/search?type=release&query=The+Velvet+Underground+%26+Nico) |
| 6 | The Doors | The Doors | 1967 | corner-block | handwritten | [wiki](https://en.wikipedia.org/wiki/The_Doors_(album)) · [mb](https://musicbrainz.org/search?type=release&query=The+Doors+The+Doors) |
| 7 | The Beatles | The Beatles (White Album) | 1968 | minimal-corner | serif-text | [wiki](https://en.wikipedia.org/wiki/The_Beatles_(album)) · [mb](https://musicbrainz.org/search?type=release&query=The+Beatles+The+Beatles) |
| 8 | Small Faces | Ogdens' Nut Gone Flake | 1968 | frame | psychedelic | [wiki](https://en.wikipedia.org/wiki/Ogdens%27_Nut_Gone_Flake) · [mb](https://musicbrainz.org/search?type=release&query=Small+Faces+Ogdens+Nut+Gone+Flake) |
| 9 | The Rolling Stones | Beggars Banquet | 1968 | centered-stack | serif-text | [wiki](https://en.wikipedia.org/wiki/Beggars_Banquet) · [mb](https://musicbrainz.org/search?type=release&query=The+Rolling+Stones+Beggars+Banquet) |
| 10 | The Beatles | Abbey Road | 1969 | minimal-corner | grotesque-sans | [wiki](https://en.wikipedia.org/wiki/Abbey_Road) · [mb](https://musicbrainz.org/search?type=release&query=The+Beatles+Abbey+Road) |
| 11 | Simon & Garfunkel | Bridge Over Troubled Water | 1970 | corner-block | serif-text | [wiki](https://en.wikipedia.org/wiki/Bridge_Over_Troubled_Water) · [mb](https://musicbrainz.org/search?type=release&query=Simon+%26+Garfunkel+Bridge+Over+Troubled+Water) |
| 12 | The Rolling Stones | Sticky Fingers | 1971 | minimal-corner | geometric-sans | [wiki](https://en.wikipedia.org/wiki/Sticky_Fingers) · [mb](https://musicbrainz.org/search?type=release&query=The+Rolling+Stones+Sticky+Fingers) |
| 13 | Marvin Gaye | What's Going On | 1971 | corner-block | serif-text | [wiki](https://en.wikipedia.org/wiki/What%27s_Going_On_(Marvin_Gaye_album)) · [mb](https://musicbrainz.org/search?type=release&query=Marvin+Gaye+What%27s+Going+On) |
| 14 | Nick Drake | Pink Moon | 1972 | minimal-corner | handwritten | [wiki](https://en.wikipedia.org/wiki/Pink_Moon) · [mb](https://musicbrainz.org/search?type=release&query=Nick+Drake+Pink+Moon) |
| 15 | David Bowie | The Rise and Fall of Ziggy Stardust and the Spiders from Mars | 1972 | corner-block | condensed-sans | [wiki](https://en.wikipedia.org/wiki/The_Rise_and_Fall_of_Ziggy_Stardust_and_the_Spiders_from_Mars) · [mb](https://musicbrainz.org/search?type=release&query=David+Bowie+Ziggy+Stardust) |
| 16 | Lou Reed | Transformer | 1972 | corner-block | serif-text | [wiki](https://en.wikipedia.org/wiki/Transformer_(Lou_Reed_album)) · [mb](https://musicbrainz.org/search?type=release&query=Lou+Reed+Transformer) |
| 17 | David Bowie | Aladdin Sane | 1973 | corner-block | wide-display | [wiki](https://en.wikipedia.org/wiki/Aladdin_Sane) · [mb](https://musicbrainz.org/search?type=release&query=David+Bowie+Aladdin+Sane) |
| 18 | Elton John | Goodbye Yellow Brick Road | 1973 | top-band | serif-display | [wiki](https://en.wikipedia.org/wiki/Goodbye_Yellow_Brick_Road) · [mb](https://musicbrainz.org/search?type=release&query=Elton+John+Goodbye+Yellow+Brick+Road) |
| 19 | Patti Smith | Horses | 1975 | corner-block | typewriter | [wiki](https://en.wikipedia.org/wiki/Horses_(album)) · [mb](https://musicbrainz.org/search?type=release&query=Patti+Smith+Horses) |
| 20 | Eagles | Hotel California | 1976 | logo-lockup | script | [wiki](https://en.wikipedia.org/wiki/Hotel_California_(album)) · [mb](https://musicbrainz.org/search?type=release&query=Eagles+Hotel+California) |
| 21 | Fleetwood Mac | Rumours | 1977 | corner-block | serif-display | [wiki](https://en.wikipedia.org/wiki/Rumours) · [mb](https://musicbrainz.org/search?type=release&query=Fleetwood+Mac+Rumours) |
| 22 | Queen | News of the World | 1977 | corner-block | serif-display | [wiki](https://en.wikipedia.org/wiki/News_of_the_World_(album)) · [mb](https://musicbrainz.org/search?type=release&query=Queen+News+of+the+World) |
| 23 | Sex Pistols | Never Mind the Bollocks, Here's the Sex Pistols | 1977 | corner-block | wide-display | [wiki](https://en.wikipedia.org/wiki/Never_Mind_the_Bollocks,_Here%27s_the_Sex_Pistols) · [mb](https://musicbrainz.org/search?type=release&query=Sex+Pistols+Never+Mind+the+Bollocks) |
| 24 | David Bowie | "Heroes" | 1977 | corner-block | grotesque-sans | [wiki](https://en.wikipedia.org/wiki/%22Heroes%22_(David_Bowie_album)) · [mb](https://musicbrainz.org/search?type=release&query=David+Bowie+Heroes) |
| 25 | Talking Heads | More Songs About Buildings and Food | 1978 | corner-block | condensed-sans | [wiki](https://en.wikipedia.org/wiki/More_Songs_About_Buildings_and_Food) · [mb](https://musicbrainz.org/search?type=release&query=Talking+Heads+More+Songs+About+Buildings+and+Food) |
| 26 | Blondie | Parallel Lines | 1978 | top-band | wide-display | [wiki](https://en.wikipedia.org/wiki/Parallel_Lines_(album)) · [mb](https://musicbrainz.org/search?type=release&query=Blondie+Parallel+Lines) |
| 27 | Kraftwerk | The Man-Machine | 1978 | corner-block | geometric-sans | [wiki](https://en.wikipedia.org/wiki/The_Man-Machine) · [mb](https://musicbrainz.org/search?type=release&query=Kraftwerk+The+Man-Machine) |
| 28 | The Rolling Stones | Some Girls | 1978 | frame | psychedelic | [wiki](https://en.wikipedia.org/wiki/Some_Girls) · [mb](https://musicbrainz.org/search?type=release&query=The+Rolling+Stones+Some+Girls) |
| 29 | Joy Division | Unknown Pleasures | 1979 | minimal-corner | typewriter | [wiki](https://en.wikipedia.org/wiki/Unknown_Pleasures) · [mb](https://musicbrainz.org/search?type=release&query=Joy+Division+Unknown+Pleasures) |
| 30 | Kraftwerk | Computer World | 1981 | corner-block | geometric-sans | [wiki](https://en.wikipedia.org/wiki/Computer_World) · [mb](https://musicbrainz.org/search?type=release&query=Kraftwerk+Computer+World) |
| 31 | Duran Duran | Rio | 1982 | corner-block | geometric-sans | [wiki](https://en.wikipedia.org/wiki/Rio_(Duran_Duran_album)) · [mb](https://musicbrainz.org/search?type=release&query=Duran+Duran+Rio) |
| 32 | Michael Jackson | Thriller | 1982 | corner-block | wide-display | [wiki](https://en.wikipedia.org/wiki/Thriller_(album)) · [mb](https://musicbrainz.org/search?type=release&query=Michael+Jackson+Thriller) |
| 33 | Eurythmics | Sweet Dreams (Are Made of This) | 1983 | corner-block | wide-display | [wiki](https://en.wikipedia.org/wiki/Sweet_Dreams_(Are_Made_of_This)) · [mb](https://musicbrainz.org/search?type=release&query=Eurythmics+Sweet+Dreams) |
| 34 | New Order | Blue Monday | 1983 | stamp-badge | geometric-sans | [wiki](https://en.wikipedia.org/wiki/Blue_Monday_(New_Order_song)) · [mb](https://musicbrainz.org/search?type=release&query=New+Order+Blue+Monday) |
| 35 | Cyndi Lauper | She's So Unusual | 1983 | centered-stack | script | [wiki](https://en.wikipedia.org/wiki/She%27s_So_Unusual) · [mb](https://musicbrainz.org/search?type=release&query=Cyndi+Lauper+She%27s+So+Unusual) |
| 36 | Sade | Diamond Life | 1984 | corner-block | serif-display | [wiki](https://en.wikipedia.org/wiki/Diamond_Life) · [mb](https://musicbrainz.org/search?type=release&query=Sade+Diamond+Life) |
| 37 | Prince | Purple Rain | 1984 | corner-block | script | [wiki](https://en.wikipedia.org/wiki/Purple_Rain_(album)) · [mb](https://musicbrainz.org/search?type=release&query=Prince+Purple+Rain) |
| 38 | Bruce Springsteen | Born in the U.S.A. | 1984 | corner-block | condensed-sans | [wiki](https://en.wikipedia.org/wiki/Born_in_the_U.S.A.) · [mb](https://musicbrainz.org/search?type=release&query=Bruce+Springsteen+Born+in+the+U.S.A.) |
| 39 | a-ha | Hunting High and Low | 1985 | corner-block | serif-text | [wiki](https://en.wikipedia.org/wiki/Hunting_High_and_Low) · [mb](https://musicbrainz.org/search?type=release&query=a-ha+Hunting+High+and+Low) |
| 40 | Kate Bush | Hounds of Love | 1985 | corner-block | handwritten | [wiki](https://en.wikipedia.org/wiki/Hounds_of_Love) · [mb](https://musicbrainz.org/search?type=release&query=Kate+Bush+Hounds+of+Love) |
| 41 | Depeche Mode | Black Celebration | 1986 | corner-block | condensed-sans | [wiki](https://en.wikipedia.org/wiki/Black_Celebration) · [mb](https://musicbrainz.org/search?type=release&query=Depeche+Mode+Black+Celebration) |
| 42 | Pet Shop Boys | Actually | 1987 | top-band | grotesque-sans | [wiki](https://en.wikipedia.org/wiki/Actually_(Pet_Shop_Boys_album)) · [mb](https://musicbrainz.org/search?type=release&query=Pet+Shop+Boys+Actually) |
| 43 | Depeche Mode | Music for the Masses | 1987 | corner-block | condensed-sans | [wiki](https://en.wikipedia.org/wiki/Music_for_the_Masses) · [mb](https://musicbrainz.org/search?type=release&query=Depeche+Mode+Music+for+the+Masses) |
| 44 | U2 | The Joshua Tree | 1987 | corner-block | slab | [wiki](https://en.wikipedia.org/wiki/The_Joshua_Tree) · [mb](https://musicbrainz.org/search?type=release&query=U2+The+Joshua+Tree) |
| 45 | Roxy Music | Avalon | 1982 | corner-block | serif-text | [wiki](https://en.wikipedia.org/wiki/Avalon_(album)) · [mb](https://musicbrainz.org/search?type=release&query=Roxy+Music+Avalon) |
| 46 | Cocteau Twins | Heaven or Las Vegas | 1990 | corner-block | serif-text | [wiki](https://en.wikipedia.org/wiki/Heaven_or_Las_Vegas) · [mb](https://musicbrainz.org/search?type=release&query=Cocteau+Twins+Heaven+or+Las+Vegas) |
| 47 | ABBA | Gold: Greatest Hits | 1992 | top-band | serif-display | [wiki](https://en.wikipedia.org/wiki/ABBA_Gold) · [mb](https://musicbrainz.org/search?type=release&query=ABBA+Gold) |
| 48 | Nirvana | Nevermind | 1991 | corner-block | grotesque-sans | [wiki](https://en.wikipedia.org/wiki/Nevermind) · [mb](https://musicbrainz.org/search?type=release&query=Nirvana+Nevermind) |
| 49 | Pearl Jam | Ten | 1991 | corner-block | grotesque-sans | [wiki](https://en.wikipedia.org/wiki/Ten_(Pearl_Jam_album)) · [mb](https://musicbrainz.org/search?type=release&query=Pearl+Jam+Ten) |
| 50 | My Bloody Valentine | Loveless | 1991 | minimal-corner | serif-text | [wiki](https://en.wikipedia.org/wiki/Loveless_(album)) · [mb](https://musicbrainz.org/search?type=release&query=My+Bloody+Valentine+Loveless) |
| 51 | Blur | Parklife | 1994 | corner-block | geometric-sans | [wiki](https://en.wikipedia.org/wiki/Parklife) · [mb](https://musicbrainz.org/search?type=release&query=Blur+Parklife) |
| 52 | Oasis | Definitely Maybe | 1994 | corner-block | serif-display | [wiki](https://en.wikipedia.org/wiki/Definitely_Maybe) · [mb](https://musicbrainz.org/search?type=release&query=Oasis+Definitely+Maybe) |
| 53 | Weezer | Weezer (Blue Album) | 1994 | corner-block | geometric-sans | [wiki](https://en.wikipedia.org/wiki/Weezer_(Blue_Album)) · [mb](https://musicbrainz.org/search?type=release&query=Weezer+Blue+Album) |
| 54 | Green Day | Dookie | 1994 | corner-block | graffiti | [wiki](https://en.wikipedia.org/wiki/Dookie) · [mb](https://musicbrainz.org/search?type=release&query=Green+Day+Dookie) |
| 55 | Oasis | (What's the Story) Morning Glory? | 1995 | corner-block | serif-display | [wiki](https://en.wikipedia.org/wiki/(What%27s_the_Story)_Morning_Glory%3F) · [mb](https://musicbrainz.org/search?type=release&query=Oasis+Morning+Glory) |
| 56 | Pulp | Different Class | 1995 | corner-block | serif-text | [wiki](https://en.wikipedia.org/wiki/Different_Class) · [mb](https://musicbrainz.org/search?type=release&query=Pulp+Different+Class) |
| 57 | Radiohead | OK Computer | 1997 | corner-block | wide-display | [wiki](https://en.wikipedia.org/wiki/OK_Computer) · [mb](https://musicbrainz.org/search?type=release&query=Radiohead+OK+Computer) |
| 58 | The Verve | Urban Hymns | 1997 | corner-block | serif-text | [wiki](https://en.wikipedia.org/wiki/Urban_Hymns) · [mb](https://musicbrainz.org/search?type=release&query=The+Verve+Urban+Hymns) |
| 59 | Björk | Homogenic | 1997 | corner-block | serif-text | [wiki](https://en.wikipedia.org/wiki/Homogenic) · [mb](https://musicbrainz.org/search?type=release&query=Bj%C3%B6rk+Homogenic) |
| 60 | Madonna | Ray of Light | 1998 | corner-block | serif-text | [wiki](https://en.wikipedia.org/wiki/Ray_of_Light) · [mb](https://musicbrainz.org/search?type=release&query=Madonna+Ray+of+Light) |
| 61 | Coldplay | Parachutes | 2000 | corner-block | serif-text | [wiki](https://en.wikipedia.org/wiki/Parachutes_(Coldplay_album)) · [mb](https://musicbrainz.org/search?type=release&query=Coldplay+Parachutes) |
| 62 | Fiona Apple | Extraordinary Machine | 2005 | corner-block | serif-text | [wiki](https://en.wikipedia.org/wiki/Extraordinary_Machine) · [mb](https://musicbrainz.org/search?type=release&query=Fiona+Apple+Extraordinary+Machine) |
| 63 | Franz Ferdinand | Franz Ferdinand | 2004 | top-band | grotesque-sans | [wiki](https://en.wikipedia.org/wiki/Franz_Ferdinand_(album)) · [mb](https://musicbrainz.org/search?type=release&query=Franz+Ferdinand+Franz+Ferdinand) |
| 64 | Green Day | American Idiot | 2004 | top-band | stencil | [wiki](https://en.wikipedia.org/wiki/American_Idiot) · [mb](https://musicbrainz.org/search?type=release&query=Green+Day+American+Idiot) |
| 65 | The Killers | Hot Fuss | 2004 | corner-block | serif-text | [wiki](https://en.wikipedia.org/wiki/Hot_Fuss) · [mb](https://musicbrainz.org/search?type=release&query=The+Killers+Hot+Fuss) |
| 66 | Arctic Monkeys | Whatever People Say I Am, That's What I'm Not | 2006 | corner-block | condensed-sans | [wiki](https://en.wikipedia.org/wiki/Whatever_People_Say_I_Am,_That%27s_What_I%27m_Not) · [mb](https://musicbrainz.org/search?type=release&query=Arctic+Monkeys+Whatever+People+Say+I+Am) |
| 67 | Amy Winehouse | Back to Black | 2006 | centered-stack | serif-display | [wiki](https://en.wikipedia.org/wiki/Back_to_Black) · [mb](https://musicbrainz.org/search?type=release&query=Amy+Winehouse+Back+to+Black) |
| 68 | My Chemical Romance | The Black Parade | 2006 | corner-block | serif-display | [wiki](https://en.wikipedia.org/wiki/The_Black_Parade) · [mb](https://musicbrainz.org/search?type=release&query=My+Chemical+Romance+The+Black+Parade) |
| 69 | Bon Iver | For Emma, Forever Ago | 2008 | corner-block | serif-text | [wiki](https://en.wikipedia.org/wiki/For_Emma,_Forever_Ago) · [mb](https://musicbrainz.org/search?type=release&query=Bon+Iver+For+Emma+Forever+Ago) |
| 70 | The xx | xx | 2009 | minimal-corner | geometric-sans | [wiki](https://en.wikipedia.org/wiki/xx_(album)) · [mb](https://musicbrainz.org/search?type=release&query=The+xx+xx) |
| 71 | Beyoncé | Renaissance | 2022 | overlay-center | serif-display | [wiki](https://en.wikipedia.org/wiki/Renaissance_(Beyonc%C3%A9_album)) · [mb](https://musicbrainz.org/search?type=release&query=Beyonc%C3%A9+Renaissance) |
| 72 | Lana Del Rey | Born to Die | 2012 | centered-stack | serif-display | [wiki](https://en.wikipedia.org/wiki/Born_to_Die) · [mb](https://musicbrainz.org/search?type=release&query=Lana+Del+Rey+Born+to+Die) |
| 73 | Tame Impala | Lonerism | 2012 | corner-block | geometric-sans | [wiki](https://en.wikipedia.org/wiki/Lonerism) · [mb](https://musicbrainz.org/search?type=release&query=Tame+Impala+Lonerism) |
| 74 | Lorde | Pure Heroine | 2013 | centered-stack | geometric-sans | [wiki](https://en.wikipedia.org/wiki/Pure_Heroine) · [mb](https://musicbrainz.org/search?type=release&query=Lorde+Pure+Heroine) |
| 75 | Arctic Monkeys | AM | 2013 | top-band | condensed-sans | [wiki](https://en.wikipedia.org/wiki/AM_(Arctic_Monkeys_album)) · [mb](https://musicbrainz.org/search?type=release&query=Arctic+Monkeys+AM) |
| 76 | f(x) | Pink Tape | 2013 | stamp-badge | handwritten | [wiki](https://en.wikipedia.org/wiki/F%28x%29_(musical_group)) · [mb](https://musicbrainz.org/search?type=release&query=f%28x%29+Pink+Tape) |
| 77 | Taylor Swift | 1989 | 2014 | corner-block | handwritten | [wiki](https://en.wikipedia.org/wiki/1989_(Taylor_Swift_album)) · [mb](https://musicbrainz.org/search?type=release&query=Taylor+Swift+1989) |
| 78 | St. Vincent | Masseduction | 2017 | corner-block | wide-display | [wiki](https://en.wikipedia.org/wiki/Masseduction) · [mb](https://musicbrainz.org/search?type=release&query=St.+Vincent+Masseduction) |
| 79 | Cigarettes After Sex | Cigarettes After Sex | 2017 | bottom-bar | serif-display | [wiki](https://en.wikipedia.org/wiki/Cigarettes_After_Sex_(album)) · [mb](https://musicbrainz.org/search?type=release&query=Cigarettes+After+Sex+Cigarettes+After+Sex) |
| 80 | Paramore | After Laughter | 2017 | centered-stack | script | [wiki](https://en.wikipedia.org/wiki/After_Laughter) · [mb](https://musicbrainz.org/search?type=release&query=Paramore+After+Laughter) |
| 81 | Slowdive | Slowdive | 2017 | corner-block | serif-text | [wiki](https://en.wikipedia.org/wiki/Slowdive_(album)) · [mb](https://musicbrainz.org/search?type=release&query=Slowdive+Slowdive) |
| 82 | Billie Eilish | When We All Fall Asleep, Where Do We Go? | 2019 | split-top-bottom | grotesque-sans | [wiki](https://en.wikipedia.org/wiki/When_We_All_Fall_Asleep,_Where_Do_We_Go%3F) · [mb](https://musicbrainz.org/search?type=release&query=Billie+Eilish+When+We+All+Fall+Asleep) |
| 83 | 100 gecs | 1000 gecs | 2019 | corner-block | handwritten | [wiki](https://en.wikipedia.org/wiki/1000_Gecs) · [mb](https://musicbrainz.org/search?type=release&query=100+gecs+1000+gecs) |
| 84 | Charli XCX | Brat | 2024 | big-word | grotesque-sans | [wiki](https://en.wikipedia.org/wiki/Brat_(album)) · [mb](https://musicbrainz.org/search?type=release&query=Charli+XCX+Brat) |
| 85 | Dua Lipa | Future Nostalgia | 2020 | corner-block | wide-display | [wiki](https://en.wikipedia.org/wiki/Future_Nostalgia) · [mb](https://musicbrainz.org/search?type=release&query=Dua+Lipa+Future+Nostalgia) |
| 86 | Taylor Swift | Folklore | 2020 | minimal-corner | serif-text | [wiki](https://en.wikipedia.org/wiki/Folklore_(Taylor_Swift_album)) · [mb](https://musicbrainz.org/search?type=release&query=Taylor+Swift+Folklore) |
| 87 | Olivia Rodrigo | Sour | 2021 | scatter | handwritten | [wiki](https://en.wikipedia.org/wiki/Sour_(album)) · [mb](https://musicbrainz.org/search?type=release&query=Olivia+Rodrigo+Sour) |
| 88 | Taylor Swift | Midnights | 2022 | minimal-corner | serif-text | [wiki](https://en.wikipedia.org/wiki/Midnights) · [mb](https://musicbrainz.org/search?type=release&query=Taylor+Swift+Midnights) |
| 89 | BLACKPINK | Born Pink | 2022 | big-word | serif-display | [wiki](https://en.wikipedia.org/wiki/Born_Pink) · [mb](https://musicbrainz.org/search?type=release&query=BLACKPINK+Born+Pink) |
| 90 | Chappell Roan | The Rise and Fall of a Midwest Princess | 2023 | corner-block | script | [wiki](https://en.wikipedia.org/wiki/The_Rise_and_Fall_of_a_Midwest_Princess) · [mb](https://musicbrainz.org/search?type=release&query=Chappell+Roan+Midwest+Princess) |
| 91 | Sabrina Carpenter | Short n' Sweet | 2024 | corner-block | serif-display | [wiki](https://en.wikipedia.org/wiki/Short_n%27_Sweet) · [mb](https://musicbrainz.org/search?type=release&query=Sabrina+Carpenter+Short+n%27+Sweet) |
| 92 | Lana Del Rey | Ultraviolence | 2014 | corner-block | serif-text | [wiki](https://en.wikipedia.org/wiki/Ultraviolence) · [mb](https://musicbrainz.org/search?type=release&query=Lana+Del+Rey+Ultraviolence) |
| 93 | Vampire Weekend | Modern Vampires of the City | 2013 | corner-block | serif-text | [wiki](https://en.wikipedia.org/wiki/Modern_Vampires_of_the_City) · [mb](https://musicbrainz.org/search?type=release&query=Vampire+Weekend+Modern+Vampires+of+the+City) |
| 94 | The Weeknd | Beauty Behind the Madness | 2015 | corner-block | grotesque-sans | [wiki](https://en.wikipedia.org/wiki/Beauty_Behind_the_Madness) · [mb](https://musicbrainz.org/search?type=release&query=The+Weeknd+Beauty+Behind+the+Madness) |
| 95 | Weyes Blood | Titanic Rising | 2019 | corner-block | serif-text | [wiki](https://en.wikipedia.org/wiki/Titanic_Rising) · [mb](https://musicbrainz.org/search?type=release&query=Weyes+Blood+Titanic+Rising) |
| 96 | Молчат Дома | Этажи | 2018 | corner-block | condensed-sans | [wiki](https://en.wikipedia.org/wiki/Etazhi) · [mb](https://musicbrainz.org/search?type=release&query=Молчат+Дома+Этажи) |
| 97 | Молчат Дома | С крыш наших домов | 2017 | corner-block | condensed-sans | [wiki](https://ru.wikipedia.org/wiki/Молчат_дома) · [mb](https://musicbrainz.org/search?type=release&query=Молчат+Дома+С+крыш+наших+домов) |
| 98 | Земфира | Прости меня моя любовь | 2000 | corner-block | serif-text | [wiki](https://ru.wikipedia.org/wiki/Прости_меня_моя_любовь) · [mb](https://musicbrainz.org/search?type=release&query=Земфира+Прости+меня+моя+любовь) |
| 99 | Земфира | Земфира | 1999 | corner-block | serif-text | [wiki](https://ru.wikipedia.org/wiki/Земфира_(альбом)) · [mb](https://musicbrainz.org/search?type=release&query=Земфира+Земфира) |
| 100 | Мумий Тролль | Морская | 1997 | minimal-corner | handwritten | [wiki](https://ru.wikipedia.org/wiki/Мумий_Тролль) · [mb](https://musicbrainz.org/search?type=release&query=Мумий+Тролль+Морская) |
| 101 | Скриптонит | Дом с нормальными явлениями | 2015 | corner-block | grotesque-sans | [wiki](https://ru.wikipedia.org/wiki/Дом_с_нормальными_явлениями) · [mb](https://musicbrainz.org/search?type=release&query=Скриптонит+Дом+с+нормальными+явлениями) |
| 102 | ЛСП | Tragic City | 2017 | corner-block | geometric-sans | [wiki](https://ru.wikipedia.org/wiki/Tragic_City) · [mb](https://musicbrainz.org/search?type=release&query=ЛСП+Tragic+City) |
| 103 | Иван Дорн | Randorn | 2014 | scatter | handwritten | [wiki](https://ru.wikipedia.org/wiki/Randorn) · [mb](https://musicbrainz.org/search?type=release&query=Иван+Дорн+Randorn) |
| 104 | Дельфин | Ткани | 2001 | minimal-corner | grotesque-sans | [wiki](https://ru.wikipedia.org/wiki/Ткани_(альбом)) · [mb](https://musicbrainz.org/search?type=release&query=Дельфин+Ткани) |
| 105 | Пошлая Молли | Пристегни ремни | 2020 | top-band | grotesque-sans | [wiki](https://ru.wikipedia.org/wiki/Пошлая_Молли) · [mb](https://musicbrainz.org/search?type=release&query=Пошлая+Молли+Пристегни+ремни) |
| 106 | Дайте танк (!) | Человеко-часы | 2020 | corner-block | handwritten | [wiki](https://ru.wikipedia.org/wiki/Дайте_танк_(!)) · [mb](https://musicbrainz.org/search?type=release&query=Дайте+танк+Человеко-часы) |
| 107 | Найк Борзов | Заноза | 2002 | scatter | graffiti | [wiki](https://ru.wikipedia.org/wiki/Найк_Борзов) · [mb](https://musicbrainz.org/search?type=release&query=Найк+Борзов+Заноза) |
| 108 | Кино | Группа крови | 1988 | logo-lockup | serif-text | [wiki](https://ru.wikipedia.org/wiki/Группа_крови_(альбом)) · [mb](https://musicbrainz.org/search?type=release&query=Кино+Группа+крови) |
| 109 | Сплин | Гранатовый альбом | 1998 | corner-block | serif-text | [wiki](https://ru.wikipedia.org/wiki/Гранатовый_альбом) · [mb](https://musicbrainz.org/search?type=release&query=Сплин+Гранатовый+альбом) |
| 110 | Агата Кристи | Опиум | 1995 | minimal-corner | serif-text | [wiki](https://ru.wikipedia.org/wiki/Опиум_(альбом)) · [mb](https://musicbrainz.org/search?type=release&query=Агата+Кристи+Опиум) |
| 111 | Монеточка | Раскраски для взрослых | 2018 | scatter | handwritten | [wiki](https://ru.wikipedia.org/wiki/Раскраски_для_взрослых) · [mb](https://musicbrainz.org/search?type=release&query=Монеточка+Раскраски+для+взрослых) |
| 112 | t.A.T.u. | 200 по встречной | 2001 | corner-block | stencil | [wiki](https://ru.wikipedia.org/wiki/200_по_встречной) · [mb](https://musicbrainz.org/search?type=release&query=t.A.T.u.+200+по+встречной) |

## Schema recap (per entry in references-pop-alternative.json)

```json
{
  "id": "artist-album-slug (latin transliteration; Cyrillic kept in artist/album)",
  "artist": "original spelling",
  "album": "original spelling",
  "year": 1994,
  "genres": ["..."],
  "country": "UK",
  "pattern": "one of 15 layout ids",
  "fontClass": "one of 16 font ids",
  "casing": "upper | lower | title | mixed",
  "palette": ["#dominant-text-color", "#accent", "#background"],
  "artistPos": "top-left ... bottom-right | none | integrated",
  "titlePos": "top-left ... bottom-right | none | integrated",
  "notes": "concrete layout/typography analysis to imitate",
  "links": { "wiki": "https://en.wikipedia.org/wiki/...", "mb": "https://musicbrainz.org/search?type=release&query=..." }
}
```

Pattern usage in this file: corner-block ×66, minimal-corner ×13, top-band ×8, centered-stack ×7, scatter ×4, big-word ×3, logo-lockup ×3, frame ×2, stamp-badge ×2, side-edge ×1, overlay-center ×1, bottom-bar ×1, split-top-bottom ×1
Font usage in this file: serif-text ×28, serif-display ×15, grotesque-sans ×14, handwritten ×11, geometric-sans ×11, condensed-sans ×9, wide-display ×8, script ×5, psychedelic ×4, typewriter ×2, graffiti ×2, stencil ×2, slab ×1
