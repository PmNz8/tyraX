# Lark sound sources

[The compiled bank](bank/AIR.BIN) and the [flight preview](results/lark-flight.mp3) combine original synthesis with excerpts from the recordings below. Each linked Freesound page identified its recording as [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) when selected. The links preserve the creators' credits and identify the exact takes.

| Recording | Creator | Use |
| --- | --- | --- |
| [Large Wings Flapping](https://freesound.org/people/tothrec2/sounds/596541/) | tothrec2 | Downstroke |
| [Huge wing flaps](https://freesound.org/people/2create/sounds/670509/) | 2create | Push, membrane, fold, braking and breath |
| [Fabric Flapping](https://freesound.org/people/IENBA/sounds/701647/) | IENBA | Membrane and slipstream |
| [Trees rustling in the wind](https://freesound.org/people/Anya_Media/sounds/523389/) | Anya_Media | Valley and canopy |
| [Forest ambience with singing birds](https://freesound.org/people/priesjensen/sounds/488328/) | priesjensen | Canopy and four bird phrases |
| [Boots on heavy gravel](https://freesound.org/people/kyles/sounds/452629/) | kyles | Ground contacts and jaw snap |
| [Grass footsteps](https://freesound.org/people/conleec/sounds/149233/) | conleec | Ground contacts, launch and hare movement |
| [Beast Breath](https://freesound.org/people/NearTheAtmoshphere/sounds/676477/) | NearTheAtmoshphere | Exhalation and jaw snap |
| [Dragon roars, growls and snarls](https://freesound.org/people/Breviceps/sounds/479380/) | Breviceps | Launch, rest and exhaustion |
| [Seagull](https://freesound.org/people/AlienXXX/sounds/798340/) | AlienXXX | Gull calls |
| [Raven x3](https://freesound.org/people/nielstii/sounds/346318/) | nielstii | Raven calls |
| [Pig snort 8](https://freesound.org/people/JarredGibb/sounds/233159/) | JarredGibb | Boar |

## Optional sound design

The game build only needs the finished pair in `bank/`. To redesign a sound, place the official high-quality MP3 previews from the linked pages in `takes/` as `596541.mp3`, etc. The edits use offsets in those previews and read at most the first minute. The original implementation used Python 3.14, NumPy 2.5.5, SciPy 1.18.1 and FFmpeg on PATH.

```powershell
py -3.14 -B author23.py takes new-bank --review audition
```

[author23.py](author23.py) fixes the random seed at 23. It layers the cuts with filtered noise, tuned resonances, impact decays and early reflections. The settlement bell, hammer, high air tones and hunt chimes use synthesis. Continuous sounds crossfade at 28-sample block boundaries. [adpcm23.py](adpcm23.py) packs the clips as mono SPU ADPCM at 12–24 kHz. Keep `AIR.BIN` and `bank23.hpp` together and pass `--bank new-bank` to the builder. The order of cues is part of the mixer's interface. No model or remote service is involved.
