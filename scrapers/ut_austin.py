from typing import List, Dict, Set, Tuple
import re
import time
from bs4 import BeautifulSoup
from .base import BaseScraper
from models import DegreePlan, Course


class UTAustinScraper(BaseScraper):
    DEPT_MAPPINGS = {
        'Computer Science': 'CS',
        'C S': 'CS',
        'Mathematics': 'M',
        'Statistics and Data Sciences': 'SDS',
        'Statistics and Data Science': 'SDS',
        'Rhetoric and Writing': 'RHE',
        'English': 'E',
        'Government': 'GOV',
        'Tutorial Course': 'UGS',
        'Signature Course': 'UGS',
        'Physics': 'PHY',
        'Chemistry': 'CH',
        'Biology': 'BIO',
        'Aerospace Engineering': 'ASE',
        'Biomedical Engineering': 'BME',
        'Chemical Engineering': 'CHE',
        'Civil Engineering': 'CE',
        'Electrical and Computer Engineering': 'ECE',
        'Mechanical Engineering': 'ME',
        'Economics': 'ECO',
        'History': 'HIS',
        'Psychology': 'PSY',
        'Sociology': 'SOC',
    }

    def __init__(self):
        super().__init__('https://catalog.utexas.edu')
        self.course_cache = {}

    def get_university_name(self) -> str:
        return "University of Texas at Austin"

    def get_all_degree_plans(self) -> List[Dict[str, str]]:
        soup = self.fetch_page('https://registrar.utexas.edu/catalogs/degree-plans')
        degree_plans = []

        for link in soup.find_all('a', href=True):
            href = link['href']
            if 'catalog.utexas.edu' in href and ('suggested' in href.lower() or 'sugg' in href.lower() or 'arrangement' in href.lower()):
                title = link.get_text(strip=True)
                if title and not title.startswith('Course Descriptions'):
                    degree_plans.append({
                        'title': title,
                        'url': href if href.startswith('http') else self.base_url + href
                    })

        return degree_plans

    def scrape_degree_plan(self, plan_url: str) -> DegreePlan:
        soup = self.fetch_page(plan_url)

        degree_name = soup.find('h1', class_='page-title')
        if degree_name:
            degree_name = degree_name.get_text(strip=True)
        else:
            degree_name = "Unknown Degree"

        degree_type = self._extract_degree_type(degree_name)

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

    def _extract_degree_type(self, degree_name: str) -> str:
        match = re.search(r'\((B[A-Z]+)\)', degree_name)
        if match:
            return match.group(1)

        match = re.search(r'(BA|BS|BBA|BFA|BSN|BSME|BSCE|BSCompSci)', degree_name)
        if match:
            return match.group(1)

        return "Unknown"

    def _extract_courses(self, soup) -> List[Course]:
        courses = []

        course_tables = soup.find_all('table', class_='sc_courselist')

        current_semester = "Unknown"

        for table in course_tables:
            # Try to find semester info from h2/h3/h4 headers before the table
            semester_header = table.find_previous(['h2', 'h3', 'h4'])
            if semester_header:
                header_text = semester_header.get_text(strip=True)
                # Ignore "Edition" headers, only keep semester-related headers
                if not re.search(r'\d{4}-\d{2}\s+Edition', header_text, re.IGNORECASE):
                    if re.search(r'(First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth|Fall|Spring|Summer|Year|Semester)', header_text, re.IGNORECASE):
                        current_semester = header_text

            for row in table.find_all('tr'):
                tds = row.find_all('td')
                if len(tds) < 2:
                    continue

                # Check if this row is a semester indicator (e.g., "1st Semester", "2nd Year")
                row_text = row.get_text(strip=True)
                if re.match(r'^\d+(st|nd|rd|th)\s+(Semester|Year)', row_text, re.IGNORECASE):
                    current_semester = row_text
                    continue

                # Check if first td has class 'codecol' (contains course code)
                codecol = tds[0] if tds[0].get('class') == ['codecol'] else None
                if not codecol:
                    continue

                course_link = codecol.find('a', class_='bubblelink')
                if course_link:
                    course_code_raw = course_link.get('title', '').strip()
                    if not course_code_raw:
                        course_code_raw = course_link.get_text(strip=True)

                    course_code = self._normalize_course_code(course_code_raw)
                    if not course_code:
                        continue

                    # Extract course title from the second td (plain td with no class)
                    course_title = tds[1].get_text(strip=True) if len(tds) > 1 else course_code
                    # Remove category labels like "(Major)", "(Core)", etc. and any trailing numbers
                    course_title = re.sub(r'\s*\((?:Major|General Education|Core)\)\s*\d*\s*$', '', course_title, flags=re.IGNORECASE)
                    course_title = re.sub(r'\d+$', '', course_title).strip()

                    hours_td = tds[2] if len(tds) > 2 and tds[2].get('class') == ['hourscol'] else None
                    if hours_td:
                        credit_hours = self._parse_credit_hours(hours_td.get_text(strip=True))
                    else:
                        hours_match = re.search(r'(\d+)\s*hours?', row.get_text(), re.IGNORECASE)
                        credit_hours = int(hours_match.group(1)) if hours_match else 3

                    course = Course(
                        code=course_code,
                        name=course_title,
                        credit_hours=credit_hours,
                        prerequisites=set(),
                        semester=current_semester
                    )
                    courses.append(course)

        if not courses:
            courses = self._extract_courses_alternative(soup)

        self._fetch_all_prerequisites(courses)

        return courses

    def _extract_courses_alternative(self, soup) -> List[Course]:
        courses = []
        current_semester = "Unknown"

        for td in soup.find_all('td', class_='codecol'):
            course_link = td.find('a')
            if course_link:
                course_code_raw = course_link.get_text(strip=True)
                course_code = self._normalize_course_code(course_code_raw)

                row = td.find_parent('tr')
                title_td = row.find('td', class_='titlecol')
                if not title_td:
                    title_td = row.find('span', class_='courselistcomment')

                if title_td:
                    course_title = title_td.get_text(strip=True)
                    course_title = re.sub(r'^\d+\s*hours?\s*[-–]\s*', '', course_title, flags=re.IGNORECASE)
                    course_title = re.sub(r'\s*\d+\s*hours?\s*$', '', course_title, flags=re.IGNORECASE)
                else:
                    course_title = course_code

                hours_td = row.find('td', class_='hourscol')
                hours_text = hours_td.get_text(strip=True) if hours_td else "3"
                credit_hours = self._parse_credit_hours(hours_text)

                course = Course(
                    code=course_code,
                    name=course_title,
                    credit_hours=credit_hours,
                    prerequisites=set(),
                    semester=current_semester
                )
                courses.append(course)

        return courses

    def _normalize_course_code(self, code: str) -> str:
        code = code.strip()
        code = re.sub(r'\s+', ' ', code)

        match = re.match(r'^([A-Z][A-Za-z\s&]+?)\s+(\d{3,4}[A-Z]?)$', code)
        if match:
            dept_raw = match.group(1).strip()
            num = match.group(2)

            dept = self.DEPT_MAPPINGS.get(dept_raw, dept_raw.replace(' ', ''))

            return f'{dept}{num}'

        return code.replace(' ', '')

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
            formatted_code = self._format_code_for_url(course_code)
            url = f'{self.base_url}/search/?P={formatted_code}'
            soup = self.fetch_page(url)

            courseblock = soup.find('div', class_='courseblock')
            if not courseblock:
                self.course_cache[course_code] = (prerequisites, corequisites)
                return prerequisites, corequisites

            desc = courseblock.find('p', class_='courseblockdesc')
            if desc:
                html_content = desc.decode_contents()

                prereq_start = html_content.find('Prerequisite')
                if prereq_start == -1:
                    prereq_start = html_content.find('prerequisite')

                coreq_start = html_content.find('Corequisite')
                if coreq_start == -1:
                    coreq_start = html_content.find('corequisite')

                if prereq_start != -1:
                    prereq_end = len(html_content)
                    if coreq_start != -1 and coreq_start > prereq_start:
                        prereq_end = coreq_start

                    for term in ['May not be counted', 'Additional requirements', 'Cross Listing', '<br']:
                        pos = html_content.find(term, prereq_start)
                        if pos != -1:
                            prereq_end = min(prereq_end, pos)

                    prereq_section = html_content[prereq_start:prereq_end]
                    prereq_soup = BeautifulSoup(prereq_section, 'lxml')

                    for link in prereq_soup.find_all('a', class_='bubblelink'):
                        link_title = link.get('title', '').strip()
                        if link_title:
                            code = self._normalize_course_code(link_title)
                            if code and code != course_code:
                                if 'concurrent' in str(link.find_parent()).lower():
                                    corequisites.add(code)
                                else:
                                    prerequisites.add(code)

                if coreq_start != -1:
                    coreq_end = len(html_content)
                    for term in ['May not be counted', 'Additional requirements', 'Cross Listing', 'Prerequisite', '<br']:
                        pos = html_content.find(term, coreq_start + 1)
                        if pos != -1 and term != 'Corequisite':
                            coreq_end = min(coreq_end, pos)

                    coreq_section = html_content[coreq_start:coreq_end]
                    coreq_soup = BeautifulSoup(coreq_section, 'lxml')

                    for link in coreq_soup.find_all('a', class_='bubblelink'):
                        link_title = link.get('title', '').strip()
                        if link_title:
                            code = self._normalize_course_code(link_title)
                            if code and code != course_code:
                                corequisites.add(code)

        except Exception as e:
            pass

        self.course_cache[course_code] = (prerequisites, corequisites)
        return prerequisites, corequisites

    def _format_code_for_url(self, code: str) -> str:
        match = re.match(r'^([A-Z&]+)(\d{3,4}[A-Z]?)$', code)
        if match:
            dept = match.group(1)
            num = match.group(2)

            reverse_mapping = {v: k for k, v in self.DEPT_MAPPINGS.items() if ' ' not in k or k == 'C S'}

            if dept in reverse_mapping:
                dept = reverse_mapping[dept]
            elif dept == 'CS':
                dept = 'C S'
            elif len(dept) > 2:
                dept = ' '.join(dept[i:i+1] for i in range(len(dept)))

            return f'{dept}%20{num}'

        return code.replace(' ', '%20')

    def _parse_credit_hours(self, hours_text: str) -> int:
        match = re.search(r'(\d+)', hours_text)
        if match:
            return int(match.group(1))
        return 3
