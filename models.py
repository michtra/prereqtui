from dataclasses import dataclass, field
from typing import List, Set, Optional


@dataclass
class Course:
    code: str
    name: str
    credit_hours: int = 3
    prerequisites: Set[str] = field(default_factory=set)
    corequisites: Set[str] = field(default_factory=set)
    semester: Optional[str] = None

    def __hash__(self):
        return hash(self.code)

    def __eq__(self, other):
        if isinstance(other, Course):
            return self.code == other.code
        return False

    def __repr__(self):
        return f"Course({self.code}, {self.credit_hours}hrs)"


@dataclass
class DegreePlan:
    university: str
    degree_name: str
    degree_type: str
    url: str
    courses: List[Course] = field(default_factory=list)
    total_hours: int = 0

    def __repr__(self):
        return f"DegreePlan({self.university} - {self.degree_name} {self.degree_type})"

    def get_course_by_code(self, code: str) -> Optional[Course]:
        for course in self.courses:
            if course.code == code:
                return course
        return None
