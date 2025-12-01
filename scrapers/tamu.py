from typing import List, Dict, Set, Tuple
import re
import time
from .base import BaseScraper
from models import DegreePlan, Course


class TAMUScraper(BaseScraper):
    def __init__(self):
        super().__init__('https://catalog.tamu.edu')
        self.course_cache = {}

    def get_university_name(self) -> str:
        return "Texas A&M University"

    def get_all_degree_plans(self) -> List[Dict[str, str]]:
        soup = self.fetch_page(f'{self.base_url}/undergraduate/')
        degree_plans = []

        for link in soup.find_all('a', href=True):
            href = link['href']
            if re.match(r'/undergraduate/[\w-]+/[\w-]+/(ba|bs|bba|bfa|bmus|barch)/', href):
                title = link.get_text(strip=True)
                if title:
                    degree_plans.append({
                        'title': title,
                        'url': self.base_url + href if not href.startswith('http') else href
                    })

        return degree_plans

    def scrape_degree_plan(self, plan_url: str) -> DegreePlan:
        soup = self.fetch_page(plan_url)

        degree_name = soup.find('h1', class_='page-title')
        if degree_name:
            degree_name = degree_name.get_text(strip=True)
        else:
            degree_name = "Unknown Degree"

        degree_type = self._extract_degree_type(plan_url)

        courses = self._extract_courses(soup)

        plan = DegreePlan(
            university=self.get_university_name(),
            degree_name=degree_name,
            degree_type=degree_type,
            url=plan_url,
            courses=courses,
            total_hours=sum(c.credit_hours for c in courses)
        )

        return plan

    def _extract_degree_type(self, url: str) -> str:
        match = re.search(r'/(ba|bs|bba|bfa|bmus|barch)/', url)
        if match:
            return match.group(1).upper()
        return "Unknown"

    def _extract_courses(self, soup) -> List[Course]:
        courses = []

        course_tables = soup.find_all('table', class_='sc_plangrid')

        current_year = "Unknown"
        current_semester = "Unknown"

        for table in course_tables:
            for row in table.find_all('tr'):
                year_header = row.find('th', class_='year')
                if year_header:
                    current_year = year_header.get_text(strip=True)
                    continue

                if row.get('class') and 'plangridterm' in row.get('class'):
                    semester_th = row.find('th', id=lambda x: x and 'plangrid' in x)
                    if semester_th:
                        semester_text = semester_th.get_text(strip=True)
                        if semester_text in ['Fall', 'Spring', 'Summer']:
                            current_semester = f"{semester_text} - {current_year}"
                        continue

                course_code_cell = row.find('td', class_='codecol')
                if course_code_cell:
                    course_code = course_code_cell.get_text(strip=True)

                    course_code = re.sub(r'\s+', ' ', course_code)
                    course_code = re.sub(r'or.*', '', course_code)
                    course_code = course_code.strip()

                    if not re.match(r'^[A-Z]{4}\s*\d{3}', course_code):
                        continue

                    course_code = course_code.replace(' ', '')

                    title_cell = row.find('td', class_='titlecol')
                    course_title = title_cell.get_text(strip=True) if title_cell else "Unknown"
                    course_title = re.sub(r'\d+$', '', course_title).strip()

                    hours_cell = row.find('td', class_='hourscol')
                    credit_hours = self._parse_credit_hours(hours_cell.get_text(strip=True)) if hours_cell else 3

                    course = Course(
                        code=course_code,
                        name=course_title,
                        credit_hours=credit_hours,
                        prerequisites=set(),
                        semester=current_semester
                    )
                    courses.append(course)

        self._fetch_all_prerequisites(courses)

        return courses

    def _fetch_all_prerequisites(self, courses: List[Course]):
        total = len(courses)
        for i, course in enumerate(courses, 1):
            prereqs, coreqs = self._fetch_course_prerequisites(course.code)
            course.prerequisites = prereqs
            course.corequisites = coreqs
            time.sleep(0.1)

    def _fetch_course_prerequisites(self, course_code: str) -> Tuple[Set[str], Set[str]]:
        if course_code in self.course_cache:
            return self.course_cache[course_code]

        prerequisites = set()
        corequisites = set()

        try:
            formatted_code = re.sub(r'([A-Z]+)(\d+)', r'\1 \2', course_code)
            clean_code = formatted_code.replace(' ', '%20')
            url = f'{self.base_url}/search/?P={clean_code}'
            soup = self.fetch_page(url)

            courseblock = soup.find('div', class_='courseblock')
            if not courseblock:
                self.course_cache[course_code] = (prerequisites, corequisites)
                return prerequisites, corequisites

            desc = courseblock.find('p', class_='courseblockdesc')
            if desc:
                text = desc.get_text()
                text = text.replace('\xa0', ' ')

                # Extract prerequisite information from course description
                prereq_match = re.search(r'Prerequisite[s]?:(.*?)(?=Corequisite|Cross Listing|$)', text, re.DOTALL | re.IGNORECASE)
                if prereq_match:
                    prereq_text = prereq_match.group(1)

                    # Split by semicolon to separate different prerequisite requirements
                    segments = prereq_text.split(';')
                    for segment in segments:
                        # Handle "or concurrent enrollment" pattern - this means the course can be taken as a corequisite
                        if 'or concurrent enrollment' in segment.lower():
                            # Look for cross-listings like "CSCE 222/ECEN 222" (same course, different dept codes)
                            cross_listing_pattern = r'([A-Z]{2,4}\s*\d{3,4})\s*/\s*([A-Z]{2,4}\s*\d{3,4})'
                            cross_listings = re.findall(cross_listing_pattern, segment)
                            if cross_listings:
                                # Only use first course code from cross-listing
                                code = cross_listings[0][0].replace(' ', '')
                                if code != course_code:
                                    corequisites.add(code)
                            else:
                                course_codes = re.findall(r'[A-Z]{2,4}\s*\d{3,4}', segment)
                                if course_codes:
                                    code = course_codes[0].replace(' ', '')
                                    if code != course_code:
                                        corequisites.add(code)
                        else:
                            # Handle explicit "concurrent enrollment in/with COURSE" pattern
                            concurrent_match = re.search(r'concurrent enrollment (?:in|with) ([A-Z]{2,4}\s*\d{3,4})', segment, re.IGNORECASE)
                            if concurrent_match:
                                code = concurrent_match.group(1).replace(' ', '')
                                if code != course_code:
                                    corequisites.add(code)
                            else:
                                # Handle regular prerequisites - collapse cross-listings to first code
                                cross_listing_pattern = r'([A-Z]{2,4}\s*\d{3,4})\s*/\s*([A-Z]{2,4}\s*\d{3,4})'
                                segment_clean = segment
                                # Replace "CSCE 222/ECEN 222" with just "CSCE 222"
                                for match in re.finditer(cross_listing_pattern, segment):
                                    full_match = match.group(0)
                                    first_course = match.group(1)
                                    segment_clean = segment_clean.replace(full_match, first_course)

                                # Extract all course codes from cleaned segment
                                course_codes = re.findall(r'[A-Z]{2,4}\s*\d{3,4}', segment_clean)
                                for code_raw in course_codes:
                                    code = code_raw.replace(' ', '')
                                    if code != course_code:
                                        prerequisites.add(code)

                # Extract corequisite information (courses that must be taken at the same time)
                coreq_match = re.search(r'Corequisite[s]?:(.*?)(?=Prerequisite|Cross Listing|$)', text, re.DOTALL | re.IGNORECASE)
                if coreq_match:
                    coreq_text = coreq_match.group(1)
                    # Collapse cross-listings (e.g., "CSCE 222/ECEN 222" -> "CSCE 222")
                    cross_listing_pattern = r'([A-Z]{2,4}\s*\d{3,4})\s*/\s*([A-Z]{2,4}\s*\d{3,4})'
                    coreq_clean = coreq_text
                    for match in re.finditer(cross_listing_pattern, coreq_text):
                        full_match = match.group(0)
                        first_course = match.group(1)
                        coreq_clean = coreq_clean.replace(full_match, first_course)

                    # Extract all course codes from cleaned text
                    course_codes = re.findall(r'[A-Z]{2,4}\s*\d{3,4}', coreq_clean)
                    for code_raw in course_codes:
                        code = code_raw.replace(' ', '')
                        if code != course_code:
                            corequisites.add(code)

        except Exception as e:
            pass

        self.course_cache[course_code] = (prerequisites, corequisites)
        return prerequisites, corequisites

    def _parse_credit_hours(self, hours_text: str) -> int:
        match = re.search(r'(\d+)', hours_text)
        if match:
            return int(match.group(1))
        return 3
