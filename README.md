# prereqtui

Scrape university degree plans and visualize them.

![ncurses TUI](https://img.shields.io/badge/Interface-ncurses-green)
![Python](https://img.shields.io/badge/Python-3.8+-blue)

## Features

- Multi-university support
- Search functionality
- Multiple visualization modes
  - Tree View - courses organized by prerequisite levels
  - Semester View - courses grouped by suggested semester
  - Topological Order - optimal course sequence based on prerequisites
  - Statistics - graph Metrics and degree plan analytics
- Graph algorithms
  - Topological sorting for course ordering
  - Cycle detection for invalid prerequisites
  - DAG analysis for prerequisite relationships
  - Critical path analysis

## Supported Universities

| University | Code | Status |
|------------|------|--------|
| Texas A&M University | `tamu` | Active |
| University of Texas at Austin | `ut` | Active |

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Run the Interactive TUI

```bash
./tui.py
```

### Adding New Universities

Create a new scraper implementing the `BaseScraper` interface:

```python
from .base import BaseScraper
from models import DegreePlan, Course

class NewUniversityScraper(BaseScraper):
    def __init__(self):
        super().__init__('https://catalog.newuni.edu')

    def get_university_name(self) -> str:
        return "New University"

    def get_all_degree_plans(self) -> List[Dict[str, str]]:
        # Scrape and return list of degree plan URLs
        pass

    def scrape_degree_plan(self, plan_url: str) -> DegreePlan:
        # Scrape individual degree plan and extract courses
        pass
```

Register in `scrapers/__init__.py`:
```python
SCRAPERS = {
    'tamu': TAMUScraper,
    'ut': UTAustinScraper,
    'newuni': NewUniversityScraper,  # Add here
}
```

## Example Output

### Tree View
```
Level 0:
  CHEM1411     | 4hrs | General Chemistry I               | Prereqs: None
  MATH1411     | 4hrs | Calculus I                        | Prereqs: None

Level 1:
  CHEM1412     | 4hrs | General Chemistry II              | Prereqs: CHEM1411
  MATH1412     | 4hrs | Calculus II                       | Prereqs: MATH1411
  PHYS2425     | 4hrs | University Physics I              | Prereqs: MATH1411

Level 2:
  MATH2413     | 4hrs | Calculus III                      | Prereqs: MATH1412
  PHYS2426     | 4hrs | University Physics II             | Prereqs: MATH1412, PHYS2425
```

### Statistics View
```
Degree Plan Statistics
Total Courses: 42
Total Credit Hours: 128
Average Hours per Course: 3.0
Graph Nodes: 42
Graph Edges (Prerequisites): 67
Is DAG (No Cycles): True
Number of Cycles: 0
Maximum Prerequisite Depth: 8
```

## Command-Line Alternative

For non-interactive use, you can use the CLI version:

```bash
# List universities
./degree_plan_scraper.py --list-universities

# List degree plans
./degree_plan_scraper.py --university tamu --list-plans

# Scrape and visualize
./degree_plan_scraper.py --university tamu \
  --url "https://catalog.tamu.edu/undergraduate/engineering/computer-science/bs/" \
  --view tree

# Export graph image
./degree_plan_scraper.py --university ut \
  --url "https://catalog.utexas.edu/.../bs-computer-science/..." \
  --view all \
  --export graph.png
```

## Dependencies

- `requests` - HTTP requests for web scraping
- `beautifulsoup4` - HTML parsing
- `lxml` - Fast XML/HTML parser
- `networkx` - Graph data structures and algorithms
- `matplotlib` - Graph visualization (for export feature)
- `curses` - TUI library (built-in on Unix, windows-curses on Windows)

## Troubleshooting

**TUI doesn't display properly**
- Ensure terminal supports colors and has sufficient size (min 80x24)
- Try resizing terminal window

**Scraping fails**
- Check internet connection
- University catalog websites may change structure

**Search not working**
- Ensure you're on a screen that supports search (shows "/ to search")
- Press ESC to cancel search input
