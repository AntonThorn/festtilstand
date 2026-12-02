# Ændringer

Versionerne følger [semantisk versionering](https://semver.org/lang/da/). Hver version har et git-mærke (`v0.1.0`).

## 0.3.0 – 2026-12-02
- Højttalerne vælges på siden: er der ikke valgt højttalere under Konfigurer, vises alle afspillere fra
  Music Assistant som knapper. Jukeboksens søgefelt er altid på siden, når festtilstand er slået til.
- Jukeboks med kø: siden viser de numre der kommer, med mærke på ønskerne. Et ønske (*Ønsk*) lægges efter de
  ønsker der venter og før resten af temaet. *Spil som næste* går foran ønskerne og låses sammen med *Tøm køen*.
- Musikken fortsætter med temaet, når køen er spillet eller tømt (kan slås fra). Ikke efter pause.
- Display: `/festtilstand/display` og kortet med `view: display` viser nu spiller, kø og en QR-kode til ønsker.
- 11 nye temaer: Disco, Rock-klassikere, Dansktop, Fællessang, Børnefest og hyggetemaerne Hyggemusik,
  Familiehygge, Vennespisning, Dinner jazz, Søndagsmorgen og Lounge. De lægges én gang til en ældre installation.
- Temaer har en gruppe (Fest eller Hygge) og kan have deres egen lysstyrke.
- Knappen *Indstillinger* på siden for administratorer. Ny tjeneste `qr`; `request` har placeringen `wish`.
- Kræver Python-pakken `segno` (QR-kode); Home Assistant henter den selv.

## 0.2.0 – 2026-12-02
- Admin-kode: festtilstand, tema, højttalere og *Tøm køen* kan låses, og temalys, lydstyrke og pause/næste kan
  vælges til. Siden har taltastatur og låser selv igen. Jukeboksen er altid åben.
- Ny knap *Tøm køen* og tjenesterne `stop_music`, `set_speaker`, `set_lights`, `set_volume`, `media`,
  `clear_queue` og `unlock`.
- `set_theme` og `delete_theme` er nu kun for administratorer.
- Fejlbeskeder er oversat til dansk.

## 0.1.0 – 2026-12-02
Første version.
- Festtilstand til/fra, med kontakter og hjælpere der følger med.
- Temaer med ikon, playliste og farver; otte temaer på forhånd.
- Højttalere fra Music Assistant med en kontakt pr. højttaler; højttalere samles, når de kan.
- Temalys der sætter lamperne tilbage, som de var.
- Jukeboks: søg og ønsk numre.
- Side i sidemenuen og dashboard-kortet `custom:festtilstand-card`.
