import networkx as nx
from typing import List, Dict, Set
from models import DegreePlan, Course


class Colors:
    RESET = '\033[0m'
    BOLD = '\033[1m'
    DIM = '\033[2m'

    BLUE = '\033[38;5;75m'
    CYAN = '\033[38;5;87m'
    GREEN = '\033[38;5;120m'
    YELLOW = '\033[38;5;228m'
    ORANGE = '\033[38;5;215m'
    RED = '\033[38;5;210m'
    PURPLE = '\033[38;5;183m'
    PINK = '\033[38;5;218m'

    BG_BLUE = '\033[48;5;24m'
    BG_GREEN = '\033[48;5;22m'
    BG_YELLOW = '\033[48;5;58m'

    LEVEL_COLORS = [BLUE, CYAN, GREEN, YELLOW, ORANGE, RED, PURPLE, PINK]


class DegreePlanVisualizer:
    def __init__(self, degree_plan: DegreePlan):
        self.degree_plan = degree_plan
        self.graph = nx.DiGraph()
        self._build_graph()

    def _build_graph(self):
        for course in self.degree_plan.courses:
            self.graph.add_node(course.code, **{
                'name': course.name,
                'hours': course.credit_hours,
                'semester': course.semester
            })

        for course in self.degree_plan.courses:
            for prereq in course.prerequisites:
                if self.graph.has_node(prereq):
                    self.graph.add_edge(prereq, course.code)

    def get_topological_order(self) -> List[str]:
        try:
            return list(nx.topological_sort(self.graph))
        except nx.NetworkXError:
            return []

    def find_cycles(self) -> List[List[str]]:
        try:
            cycles = list(nx.simple_cycles(self.graph))
            return cycles
        except:
            return []

    def get_critical_path(self) -> List[str]:
        try:
            return list(nx.dag_longest_path(self.graph))
        except:
            return []

    def get_courses_by_level(self) -> Dict[int, List[str]]:
        levels = {}
        try:
            for node in nx.topological_generations(self.graph):
                level = len(levels)
                levels[level] = list(node)
        except:
            pass
        return levels

    def print_tree_structure(self, max_depth: int = None):
        c = Colors
        print(f"\n{c.CYAN}{'═'*80}{c.RESET}")
        print(f"{c.BOLD}{c.BLUE}{self.degree_plan.degree_name} ({self.degree_plan.degree_type}){c.RESET}")
        print(f"{c.DIM}{self.degree_plan.university}{c.RESET}")
        print(f"{c.GREEN}Total Credit Hours: {self.degree_plan.total_hours}{c.RESET}")
        print(f"{c.CYAN}{'═'*80}{c.RESET}\n")

        cycles = self.find_cycles()
        if cycles:
            print(f"{c.RED}⚠ Found {len(cycles)} prerequisite cycle(s):{c.RESET}")
            for i, cycle in enumerate(cycles, 1):
                print(f"  {c.YELLOW}{i}.{c.RESET} {' → '.join(cycle)} → {cycle[0]}")
            print()

        levels = self.get_courses_by_level()

        print(f"{c.BOLD}Courses by Prerequisite Level:{c.RESET}\n")
        for level, courses in sorted(levels.items()):
            if max_depth and level >= max_depth:
                break

            level_color = c.LEVEL_COLORS[level % len(c.LEVEL_COLORS)]
            print(f"{level_color}┌─ Level {level} {c.DIM}({len(courses)} courses){c.RESET}")

            for i, course_code in enumerate(sorted(courses)):
                course = self.degree_plan.get_course_by_code(course_code)
                if course:
                    is_last = i == len(courses) - 1
                    branch = "└─" if is_last else "├─"

                    prereqs = f"{c.PURPLE}→ {', '.join(sorted(course.prerequisites))}{c.RESET}" if course.prerequisites else f"{c.DIM}(no prereqs){c.RESET}"

                    print(f"{level_color}{branch} {c.BOLD}{course.code:12}{c.RESET} {c.DIM}({course.credit_hours}hr){c.RESET} {course.name[:35]:35} {prereqs}")
            print()

    def print_semester_view(self):
        print(f"\n{'='*80}")
        print(f"{self.degree_plan.degree_name} ({self.degree_plan.degree_type})")
        print(f"Semester-by-Semester View")
        print(f"{'='*80}\n")

        by_semester = {}
        for course in self.degree_plan.courses:
            semester = course.semester if course.semester else "Unknown"
            if semester not in by_semester:
                by_semester[semester] = []
            by_semester[semester].append(course)

        for semester, courses in sorted(by_semester.items()):
            total_hours = sum(c.credit_hours for c in courses)
            print(f"\n{semester} ({total_hours} hours):")
            print("-" * 80)
            for course in sorted(courses, key=lambda c: c.code):
                prereqs = ", ".join(sorted(course.prerequisites)) if course.prerequisites else "None"
                print(f"  {course.code:12} | {course.credit_hours}hrs | {course.name[:40]:40} | Prereqs: {prereqs}")

    def print_topological_order(self):
        c = Colors
        print(f"\n{c.CYAN}{'═'*80}{c.RESET}")
        print(f"{c.BOLD}{c.GREEN}Topological Order{c.RESET} {c.DIM}(suggested course sequence){c.RESET}")
        print(f"{c.CYAN}{'═'*80}{c.RESET}\n")

        order = self.get_topological_order()
        if not order:
            print(f"{c.RED}Cannot determine topological order (graph contains cycles){c.RESET}")
            return

        levels = self.get_courses_by_level()
        course_to_level = {}
        for level, courses in levels.items():
            for course_code in courses:
                course_to_level[course_code] = level

        for i, course_code in enumerate(order, 1):
            course = self.degree_plan.get_course_by_code(course_code)
            if course:
                level = course_to_level.get(course_code, 0)
                level_color = c.LEVEL_COLORS[level % len(c.LEVEL_COLORS)]

                prereqs_str = f"{c.PURPLE}→ {', '.join(sorted(course.prerequisites))}{c.RESET}" if course.prerequisites else ""

                print(f"{c.DIM}{i:3}.{c.RESET} {level_color}{course.code:12}{c.RESET} {c.DIM}({course.credit_hours}hr){c.RESET} {course.name[:40]:40} {prereqs_str}")

    def get_statistics(self) -> Dict:
        return {
            'total_courses': len(self.degree_plan.courses),
            'total_hours': self.degree_plan.total_hours,
            'avg_hours_per_course': self.degree_plan.total_hours / len(self.degree_plan.courses) if self.degree_plan.courses else 0,
            'num_nodes': self.graph.number_of_nodes(),
            'num_edges': self.graph.number_of_edges(),
            'is_dag': nx.is_directed_acyclic_graph(self.graph),
            'num_cycles': len(self.find_cycles()),
            'max_depth': len(self.get_courses_by_level()),
        }

    def print_statistics(self):
        stats = self.get_statistics()
        print(f"\n{'='*80}")
        print(f"Degree Plan Statistics")
        print(f"{'='*80}")
        print(f"Total Courses: {stats['total_courses']}")
        print(f"Total Credit Hours: {stats['total_hours']}")
        print(f"Average Hours per Course: {stats['avg_hours_per_course']:.1f}")
        print(f"Graph Nodes: {stats['num_nodes']}")
        print(f"Graph Edges (Prerequisites): {stats['num_edges']}")
        print(f"Is DAG (No Cycles): {stats['is_dag']}")
        print(f"Number of Cycles: {stats['num_cycles']}")
        print(f"Maximum Prerequisite Depth: {stats['max_depth']}")
        print(f"{'='*80}\n")

    def export_graph_image(self, filename: str):
        try:
            import matplotlib.pyplot as plt

            pos = nx.spring_layout(self.graph, k=2, iterations=50)

            plt.figure(figsize=(20, 16))
            nx.draw(self.graph, pos, with_labels=True, node_color='lightblue',
                   node_size=3000, font_size=8, font_weight='bold',
                   arrows=True, arrowsize=20, edge_color='gray')

            plt.title(f"{self.degree_plan.degree_name} - Prerequisite Graph", fontsize=16)
            plt.savefig(filename, dpi=300, bbox_inches='tight')
            plt.close()
            print(f"Graph saved to {filename}")
        except Exception as e:
            print(f"Error exporting graph: {e}")
