# DexNav

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows-blue)
![License](https://img.shields.io/badge/License-MIT-green)

DexNav is a modern desktop companion for Pokémon players built with **Python** and **Tkinter**. It combines a Pokédex, regional GameDex tracker, type matchup analyzer, and interactive type chart into one clean offline-first application.

Designed for casual players, completionists, Nuzlocke runs, and shiny hunters, DexNav helps you keep track of your progress across multiple Pokémon games.

---

## Features

### 🎮 GameDex

Track your progress through regional Pokédexes across multiple Pokémon games.

- Automatic save/load
- Progress tracking
- Search Pokémon by name or number
- Filter by:
  - All
  - Caught
  - Missing
- Mark All / Clear All
- Offline database (no internet required)

Supported games include:

- FireRed / LeafGreen
- Ruby / Sapphire / Emerald
- Diamond / Pearl / Platinum
- Black / White
- Black 2 / White 2
- X / Y
- Sun / Moon
- Ultra Sun / Ultra Moon
- Pokémon Legends: Arceus
- Scarlet / Violet
- Scarlet & Violet DLC Dexes
- Pokémon Unbound (Borrius Dex + National Dex)

---

### 📖 Pokédex

Search any Pokémon using PokéAPI.

Displays:

- Artwork
- Types
- Stats
- Basic Pokémon information

Results are cached locally for faster future lookups.

---

### ⚔️ Matchups

Analyze defensive weaknesses by selecting:

- One type
- Dual types
- Any Pokémon

Instantly view:

- 4× damage
- 2× damage
- Neutral
- Resistances
- Immunities

---

### 🧩 Interactive Type Chart

Complete 18×18 Pokémon type effectiveness chart.

- Click any matchup
- Instantly open the Matchups page
- Great for learning type interactions

---

### 📊 Dashboard

Quick overview of:

- GameDex completion
- Recent progress
- Matchup shortcuts
- Pokédex search

---

### 👥 Team Builder _(Coming Soon)_

Planned features include:

- Team management
- Coverage analysis
- Weakness balancing
- Team recommendations

---

## Screens

- Dashboard
- Matchups
- Type Chart
- Pokédex
- GameDex
- Team Builder (Upcoming)
- Settings

---

## Built With

- Python 3.10+
- Tkinter
- PokéAPI
- Pillow
- Requests

---

## Installation

Clone the repository

```bash
git clone https://github.com/Pushkar-33/DexNav.git
cd DexNav
```

Install dependencies

```bash
pip install -r requirements.txt
```

Run

```bash
python main.py
```

---

## Build Executable

Use the included build script.

```bash
build.bat
```

The executable will be generated inside:

```
dist/
```

---

## Project Structure

```
DexNav/
│
├── assets/
├── dexnav/
│   ├── pages/
│   ├── api.py
│   ├── games.py
│   ├── dexdata.py
│   ├── widgets.py
│   ├── type_data.py
│   └── app.py
│
├── tests/
├── tools/
├── main.py
├── requirements.txt
└── build.bat
```

---

## Offline Support

GameDex works completely offline.

Internet access is only required for:

- Pokédex data
- Pokémon artwork

Fetched Pokémon information is cached locally for future use.

---

## Testing

Run the tests:

```bash
python tests/test_type_data.py
python tests/test_games.py
```

---

## Future Improvements

- Team Builder
- Advanced filtering
- Import / Export progress
- Theme customization
- Additional game support

---

## Contributing

Contributions, suggestions, and bug reports are always welcome.

Feel free to fork the repository and submit a Pull Request.

---

## License

This project is licensed under the MIT License.

See the LICENSE file for details.
