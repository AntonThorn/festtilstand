# Festtilstand

**Dansk** · [English below](#english)

Festtilstand er en integration til Home Assistant, der samler alt til en fest på én side: temaknapper der starter
musikken, valg af højttalere, temalys i temaets farver og en jukeboks, hvor gæsterne kan ønske numre. Når festen
er slut, sættes lyset **præcist tilbage**, som det var.

![Festtilstand-siden](docs/festtilstand.png)

> Version 0.1.0. Musikken kræver integrationen [Music Assistant](https://www.home-assistant.io/integrations/music_assistant/).
> Uden den virker festtilstand og temalys stadig.

## Det kan den
- **Festtilstand til/fra** (`switch.festtilstand`). Kan også tænde andre kontakter og hjælpere, fx en hjælper der
  sætter spare- eller natautomationer på pause. De slukkes igen, når festen slutter – men kun dem, festtilstand
  selv tændte.
- **Temaer** med ikon, playliste og farver. Otte er lavet på forhånd: 80'er, 90'er, 00'er, Moderne,
  Bodega-klassikere, Julemusik, Sommerparty og Nytår. Nye temaer tilføjes under **Konfigurer** eller med
  tjenesten `festtilstand.set_theme`.
- **Højttalere**: hver valgt afspiller får sin egen kontakt og en lydstyrke på siden. Første gang er kun den
  første højttaler slået til.
- **Temalys**: de valgte lamper får temaets farver, og farverne kan skifte plads mellem lamperne. Lamper uden
  farver dæmpes kun, og almindelige tænd/sluk-lamper røres ikke. Slås temalys fra, sættes hver lampe tilbage til
  den tilstand, farve og lysstyrke, den havde – også efter en genstart af Home Assistant.
- **Jukeboks**: søg efter et nummer og vælg *Spil som næste* eller *Bagerst i køen*.
- **Side og kort**: siden ligger i sidemenuen som *Festtilstand*. Det samme indhold findes som dashboard-kort.

## Installation
1. Åbn HACS, vælg **Tilpassede lagre** (Custom repositories), og tilføj
   `https://github.com/AntonThorn/festtilstand` som **Integration**.
2. Hent *Festtilstand*, og genstart Home Assistant.
3. Gå til **Indstillinger → Enheder og tjenester → Tilføj integration → Festtilstand**.
4. Vælg højttalere (afspillere fra Music Assistant), lamper til temalys og eventuelle kontakter, der skal følge med.

Uden HACS: kopiér mappen `custom_components/festtilstand` til `config/custom_components/`, og genstart.

## Temaer og playlister
Et temas playliste er som standard et **navn**, fx `80s Party`. Music Assistant slår navnet op i biblioteket og hos
de musiktjenester, der er sat op, og spiller det første resultat. Derfor virker de samme temaer, uanset om man
bruger Tidal, Spotify, Qobuz eller noget andet. Vil man have en bestemt playliste, skriver man dens adresse (URI)
fra Music Assistant i stedet, fx `library://playlist/12`.

## Højttalere og synkron lyd
Når flere højttalere er slået til, prøver Festtilstand at samle dem, så de spiller synkront med den første.
Højttalere der ikke kan samles, spiller playlisten hver for sig – og da playlisten blandes, kan de spille
forskellige numre. Skal flere rum spille det samme, er det sikreste at vælge en **gruppe-afspiller** fra Music
Assistant som højttaler. Er en gruppe valgt, får dens medlemmer ikke musikken en ekstra gang.

## Kort til et dashboard
```yaml
type: custom:festtilstand-card
hide:            # valgfrit: head, themes, speakers, now, jukebox
  - jukebox
```
Kortet er tilgængeligt uden at tilføje en ressource.

## Entiteter
| Entitet | Hvad |
|---|---|
| `switch.festtilstand` | Festtilstand. Attributter: `theme`, `leader`, `players`, `joined`, `speakers` |
| `switch.festtilstand_temalys` | Temalys til/fra |
| `select.festtilstand_tema` | Tema. Det første valg stopper musikken |
| `switch.festtilstand_hojttaler_…` | Én pr. højttaler: er den med til festen |

Navnene følger sproget i Home Assistant, da integrationen blev sat op.

## Tjenester
| Tjeneste | Hvad |
|---|---|
| `festtilstand.start` | Slår festtilstand til. Felter: `theme`, `speakers`, `lights` |
| `festtilstand.stop` | Slår festtilstand fra, stopper musikken og sætter lyset tilbage |
| `festtilstand.request` | Ønsk et nummer: `media_id`, `media_type`, `position` (`next`, `add`, `play`) |
| `festtilstand.search` | Søg i Music Assistant; giver svar tilbage |
| `festtilstand.queue` | Det nummer der spiller, og det næste |
| `festtilstand.set_theme` | Lav eller ret et tema: `name`, `icon`, `playlist`, `colors`, `rotate` |
| `festtilstand.delete_theme` | Slet et tema |

## Godt at vide
- Festtilstand slukker ikke sig selv. Brug en automation, hvis den skal slås fra på et bestemt tidspunkt.
- En lysgruppe i temalys deles op i sine lamper, så hver lampe kan sættes tilbage for sig.
- Siden viser kun det næste nummer, ikke hele køen. Hele køen ses i Music Assistant.
- Fjernes integrationen, sættes lys og kontakter tilbage først.

## Udvikling
```bash
uv venv --python 3.14 .venv
uv pip install --python .venv/bin/python pytest-homeassistant-custom-component ruff
.venv/bin/python -m pytest -q
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```
`dev/preview.html` viser siden med opdigtede data uden Home Assistant. Ændringer står i [CHANGELOG.md](CHANGELOG.md).
Versionen står tre steder og skal være ens: `manifest.json`, `const.py` og `frontend/festtilstand-panel.js`
(en test holder øje med det).

---

## English

Festtilstand ("party mode") is a Home Assistant integration that puts everything for a party on one page: theme
buttons that start the music, a choice of speakers, lights in the colours of the theme and a jukebox where guests
can request songs. When the party is over the lights are put back **exactly** as they were.

Music needs the [Music Assistant](https://www.home-assistant.io/integrations/music_assistant/) integration; party
mode and the theme lights work without it.

**Install:** add `https://github.com/AntonThorn/festtilstand` to HACS as a custom repository (Integration),
download it, restart Home Assistant and add the integration *Festtilstand*. Choose speakers (Music Assistant
players), lights for the theme lights and any switches or helpers that should follow party mode.

**Themes:** eight are made for you, and more are added under *Configure* or with `festtilstand.set_theme`. The
playlist of a theme is a name that Music Assistant looks up, so the themes work with any music provider; use a
Music Assistant URI to pin one playlist.

**Speakers:** with several speakers switched on, Festtilstand tries to join them to the first one. Speakers that
cannot be joined play the playlist on their own, and because it is shuffled they may play different songs. To
play the same thing in several rooms, choose a Music Assistant group player as the speaker.

**Theme lights:** lights without colours are only dimmed and plain on/off lights are left alone. Every light is
put back to its earlier state, colour and brightness, also after a restart.

The page is in the sidebar, and the same content is available as the dashboard card `custom:festtilstand-card`
(option `hide`: any of `head`, `themes`, `speakers`, `now`, `jukebox`). The services are listed in the Danish
section above; their names and fields are English.

Licence: MIT.
