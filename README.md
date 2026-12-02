# Festtilstand

**Dansk** · [English below](#english)

Festtilstand er en integration til Home Assistant, der samler alt til en fest på én side: temaknapper der starter
musikken, valg af højttalere, temalys i temaets farver og en jukeboks, hvor gæsterne kan ønske numre. Når festen
er slut, sættes lyset **præcist tilbage**, som det var.

![Festtilstand-siden](docs/festtilstand.png)

> Version 0.2.0. Musikken kræver integrationen [Music Assistant](https://www.home-assistant.io/integrations/music_assistant/).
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
- **Admin-kode**: festtilstand, tema, højttalere og *Tøm køen* kan låses med en kode, mens jukeboksen er åben for
  gæsterne. Se [Admin-kode](#admin-kode).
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

## Admin-kode
Under **Konfigurer → Admin-kode og låste funktioner** vælger man en kode og hvad den låser. Som standard låses
*festtilstand til og fra*, *skift tema og stop musikken*, *vælg højttalere* og *tøm køen*. Temalys, lydstyrke og
pause/næste nummer kan også låses. Jukeboksen (søg og ønsk numre) er altid åben.

- Siden spørger efter koden, første gang man trykker på noget låst – også når man er logget ind som administrator.
  Der er taltastatur på skærmen. Siden låser igen efter 5 minutter (kan ændres), når man trykker på låseknappen,
  og når man forlader siden.
- Brugere i Home Assistant, som **ikke** er administratorer, kan heller ikke bruge de låste funktioner gennem
  integrationens kontakter og tjenester uden koden. Administratorer og automationer kan.
- Koden gemmes som en saltet hash, ikke som tekst. Efter fem forkerte koder afvises alt i et minut.

**Det beskytter den ikke mod:** en person, der kan åbne andre sider i Home Assistant, kan stadig styre højttalere
og lamper direkte. Lad derfor en vægskærm eller en gæste-tablet kun vise Festtilstand-siden, og log den ind med en
bruger, der ikke er administrator.

## Højttalere og synkron lyd
Er der ikke valgt højttalere under *Konfigurer*, viser siden alle afspillere fra Music Assistant som knapper,
og man trykker på dem, der skal spille med. Vælg højttalere under *Konfigurer* for at begrænse listen.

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

## Jukeboks, kø og display
Gæster søger og trykker **Ønsk**: nummeret lægges efter de ønsker, der allerede venter, og før resten af temaets
numre. **Spil som næste** går foran ønskerne og kan låses med admin-koden (sammen med *Tøm køen*). Når køen er
spillet eller tømt, starter temaets playliste forfra (kan slås fra under *Konfigurer*).

Displayet er en stor visning uden knapper med nu spiller, kø og en QR-kode til siden, hvor man ønsker numre:
åbn `/festtilstand/display`, eller brug kortet:
```yaml
type: custom:festtilstand-card
view: display
qr: true         # valgfrit: false skjuler QR-koden
```
QR-koden peger på siden Festtilstand på den adresse, displayet selv bruger; en anden adresse kan skrives under
*Konfigurer*. Gæsterne skal kunne logge ind i Home Assistant, fx med en fælles gæstebruger.

## Entiteter
| Entitet | Hvad |
|---|---|
| `switch.festtilstand` | Festtilstand. Attributter: `theme`, `leader`, `players`, `joined`, `speakers`, `locked` |
| `switch.festtilstand_temalys` | Temalys til/fra |
| `select.festtilstand_tema` | Tema. Det første valg stopper musikken |
| `switch.festtilstand_hojttaler_…` | Én pr. højttaler: er den med til festen |

Navnene følger sproget i Home Assistant, da integrationen blev sat op.

## Tjenester
| Tjeneste | Hvad |
|---|---|
| `festtilstand.start` | Slår festtilstand til. Felter: `theme`, `speakers`, `lights` |
| `festtilstand.stop` | Slår festtilstand fra, stopper musikken og sætter lyset tilbage |
| `festtilstand.stop_music` | Stopper musikken og vælger intet tema |
| `festtilstand.set_speaker` | Slår en højttaler til eller fra: `speaker`, `on` |
| `festtilstand.set_lights` | Temalys til eller fra: `on` |
| `festtilstand.set_volume` | Lydstyrke på en højttaler: `speaker`, `volume` (0–100) |
| `festtilstand.media` | `command`: `previous`, `play_pause` eller `next` |
| `festtilstand.clear_queue` | Tømmer køen |
| `festtilstand.unlock` | Fortæller om en admin-kode er rigtig |
| `festtilstand.request` | Ønsk et nummer: `media_id`, `media_type`, `position` (`next`, `add`, `play`) |
| `festtilstand.search` | Søg i Music Assistant; giver svar tilbage |
| `festtilstand.queue` | Det nummer der spiller, og det næste |
| `festtilstand.set_theme` | Lav eller ret et tema: `name`, `icon`, `playlist`, `colors`, `rotate` (kun administratorer) |
| `festtilstand.delete_theme` | Slet et tema (kun administratorer) |

Tjenesterne fra `start` til `clear_queue` tager også feltet `code` med admin-koden.

## Godt at vide
- Festtilstand slukker ikke sig selv. Brug en automation, hvis den skal slås fra på et bestemt tidspunkt.
- En lysgruppe i temalys deles op i sine lamper, så hver lampe kan sættes tilbage for sig.
- Siden viser kun det næste nummer, ikke hele køen. Hele køen ses i Music Assistant.
- Fjernes integrationen, sættes lys og kontakter tilbage først.

## Udvikling
```bash
uv venv --python 3.14 .venv
uv pip install --python .venv/bin/python pytest-homeassistant-custom-component ruff home-assistant-frontend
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

**Admin code:** under *Configure* you can set a code that locks party mode, themes, speakers and clearing the
queue (and, if you like, the theme lights, volume and pause/next). The page then asks for the code, with a keypad
on the screen, and locks again after a few minutes. The jukebox stays open for guests. Home Assistant users who are
not administrators cannot use the locked functions through the integration's switches and services without the
code. It does not stop someone who can open other pages in Home Assistant from controlling the speakers and lights
directly, so let a wall display show only this page and log it in as a user who is not an administrator.

**Theme lights:** lights without colours are only dimmed and plain on/off lights are left alone. Every light is
put back to its earlier state, colour and brightness, also after a restart.

The page is in the sidebar, and the same content is available as the dashboard card `custom:festtilstand-card`
(option `hide`: any of `head`, `themes`, `speakers`, `now`, `jukebox`). The services are listed in the Danish
section above; their names and fields are English.

Licence: MIT.
