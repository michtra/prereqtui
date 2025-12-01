from abc import ABC, abstractmethod
from typing import List, Dict
import requests
from bs4 import BeautifulSoup
from models import DegreePlan


class BaseScraper(ABC):
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })

    def fetch_page(self, url: str) -> BeautifulSoup:
        response = self.session.get(url)
        response.raise_for_status()
        return BeautifulSoup(response.content, 'lxml')

    @abstractmethod
    def get_all_degree_plans(self) -> List[Dict[str, str]]:
        pass

    @abstractmethod
    def scrape_degree_plan(self, plan_url: str) -> DegreePlan:
        pass

    @abstractmethod
    def get_university_name(self) -> str:
        pass
