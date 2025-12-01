from .base import BaseScraper
from .tamu import TAMUScraper
from .ut_austin import UTAustinScraper

SCRAPERS = {
    'tamu': TAMUScraper,
    'ut': UTAustinScraper,
}

__all__ = ['BaseScraper', 'TAMUScraper', 'UTAustinScraper', 'SCRAPERS']
