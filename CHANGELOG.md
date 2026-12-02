# Ændringer

Versionerne følger [semantisk versionering](https://semver.org/lang/da/). Hver version har et git-mærke (`v0.1.0`).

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
