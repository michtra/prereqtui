#!/usr/bin/env python3

import curses
import textwrap
from typing import List, Tuple, Optional
from scrapers import SCRAPERS
from visualizer import DegreePlanVisualizer
from models import DegreePlan


class DegreePlanTUI:
    def __init__(self, stdscr):
        self.stdscr = stdscr
        self.current_row = 0
        self.scrapers = SCRAPERS
        curses.curs_set(0)
        curses.start_color()
        curses.use_default_colors()
        curses.init_pair(1, curses.COLOR_BLACK, curses.COLOR_WHITE)
        curses.init_pair(2, curses.COLOR_CYAN, curses.COLOR_BLACK)
        curses.init_pair(3, curses.COLOR_GREEN, curses.COLOR_BLACK)
        curses.init_pair(4, curses.COLOR_YELLOW, curses.COLOR_BLACK)
        curses.init_pair(5, curses.COLOR_RED, curses.COLOR_BLACK)
        curses.init_pair(6, curses.COLOR_WHITE, curses.COLOR_BLUE)
        curses.init_pair(7, curses.COLOR_MAGENTA, curses.COLOR_BLACK)

    def show_message(self, message: str, color_pair: int = 0):
        height, width = self.stdscr.getmaxyx()
        self.stdscr.clear()
        lines = textwrap.wrap(message, width - 4)
        y = (height - len(lines)) // 2
        for i, line in enumerate(lines):
            x = (width - len(line)) // 2
            self.stdscr.addstr(y + i, x, line, curses.color_pair(color_pair))
        self.stdscr.refresh()

    def show_loading(self, message: str = "Loading..."):
        height, width = self.stdscr.getmaxyx()
        self.stdscr.clear()

        y = height // 2 - 2

        lines = textwrap.wrap(message, width - 10)

        for i, line in enumerate(lines):
            x = (width - len(line)) // 2
            self.stdscr.addstr(y + i, x, line, curses.color_pair(2) | curses.A_BOLD)

        spinner = "[ ●○○ Loading... ]"
        spinner_x = (width - len(spinner)) // 2
        self.stdscr.addstr(y + len(lines) + 2, spinner_x, spinner, curses.color_pair(3) | curses.A_BOLD)

        self.stdscr.refresh()

    def get_search_input(self, prompt: str = "Search: ") -> Optional[str]:
        height, width = self.stdscr.getmaxyx()
        self.stdscr.clear()

        y = height // 2
        x = (width - len(prompt) - 40) // 2

        self.stdscr.addstr(y, x, prompt, curses.color_pair(2) | curses.A_BOLD)
        self.stdscr.addstr(y + 2, x, "Press ESC to cancel", curses.color_pair(4))

        curses.echo()
        curses.curs_set(1)

        search_win = curses.newwin(1, 40, y, x + len(prompt))
        search_win.keypad(1)

        try:
            search_text = search_win.getstr(0, 0, 40).decode('utf-8')
            curses.noecho()
            curses.curs_set(0)
            return search_text.strip()
        except:
            curses.noecho()
            curses.curs_set(0)
            return None

    def draw_menu(self, title: str, options: List[str], selected_idx: int, scroll_offset: int, footer: str = ""):
        self.stdscr.clear()
        height, width = self.stdscr.getmaxyx()

        title_x = max(0, (width - len(title)) // 2)
        self.stdscr.addstr(1, title_x, title[:width-1], curses.color_pair(2) | curses.A_BOLD | curses.A_REVERSE)
        self.stdscr.addstr(2, 0, "=" * width, curses.color_pair(3))

        visible_height = height - 6

        for i in range(visible_height):
            idx = scroll_offset + i
            if idx >= len(options):
                break

            y = 4 + i
            option_text = f"  {options[idx]}"

            if len(option_text) > width - 2:
                option_text = option_text[:width-5] + "..."

            if idx == selected_idx:
                self.stdscr.addstr(y, 0, option_text[:width-1], curses.color_pair(1) | curses.A_BOLD)
            else:
                self.stdscr.addstr(y, 0, option_text[:width-1])

        footer_y = height - 2
        self.stdscr.addstr(footer_y, 0, "=" * width, curses.color_pair(3))

        scroll_indicator = f"[{selected_idx + 1}/{len(options)}]"
        footer_with_scroll = f"{footer} {scroll_indicator}"
        self.stdscr.addstr(footer_y + 1, 2, footer_with_scroll[:width-4], curses.color_pair(4) | curses.A_BOLD)

        self.stdscr.refresh()

    def select_from_menu(self, title: str, options: List[str], footer: str = "", allow_search: bool = True) -> Optional[int]:
        current_row = 0
        scroll_offset = 0
        height, width = self.stdscr.getmaxyx()
        visible_height = height - 6

        while True:
            if current_row < scroll_offset:
                scroll_offset = current_row
            elif current_row >= scroll_offset + visible_height:
                scroll_offset = current_row - visible_height + 1

            search_hint = " | / to search" if allow_search else ""
            self.draw_menu(title, options, current_row, scroll_offset, footer + search_hint)
            key = self.stdscr.getch()

            if key == curses.KEY_UP and current_row > 0:
                current_row -= 1
            elif key == curses.KEY_DOWN and current_row < len(options) - 1:
                current_row += 1
            elif key == curses.KEY_PPAGE:
                current_row = max(0, current_row - visible_height)
            elif key == curses.KEY_NPAGE:
                current_row = min(len(options) - 1, current_row + visible_height)
            elif key == curses.KEY_HOME:
                current_row = 0
            elif key == curses.KEY_END:
                current_row = len(options) - 1
            elif key == ord('/') and allow_search:
                search_term = self.get_search_input()
                if search_term:
                    for i, option in enumerate(options):
                        if search_term.lower() in option.lower():
                            current_row = i
                            break
            elif key == ord('\n'):
                return current_row
            elif key == ord('q') or key == 27:
                return None

    def select_university(self) -> Optional[str]:
        options = []
        uni_keys = []

        for key, scraper_class in self.scrapers.items():
            scraper = scraper_class()
            options.append(f"{scraper.get_university_name()} ({key})")
            uni_keys.append(key)

        options.append("Exit")

        idx = self.select_from_menu(
            "Select University",
            options,
            "Use ↑↓ to navigate, ENTER to select, Q to quit",
            allow_search=False
        )

        if idx is None or idx == len(options) - 1:
            return None

        return uni_keys[idx]

    def select_degree_plan(self, university: str) -> Optional[str]:
        scraper_class = self.scrapers[university]
        scraper = scraper_class()

        self.show_loading(f"Fetching degree plans from {scraper.get_university_name()}...")

        try:
            plans = scraper.get_all_degree_plans()
        except Exception as e:
            self.show_message(f"Error: {str(e)}\n\nPress any key to continue", 5)
            self.stdscr.getch()
            return None

        if not plans:
            self.show_message("No degree plans found.\n\nPress any key to continue", 4)
            self.stdscr.getch()
            return None

        options = [f"{plan['title']}" for plan in plans]
        options.append("← Back")

        idx = self.select_from_menu(
            f"{scraper.get_university_name()} - Degree Plans ({len(plans)} total)",
            options,
            "Use ↑↓ to navigate, ENTER to select, Q to go back"
        )

        if idx is None or idx == len(options) - 1:
            return None

        return plans[idx]['url']

    def scrape_plan(self, university: str, plan_url: str) -> Optional[DegreePlan]:
        scraper_class = self.scrapers[university]
        scraper = scraper_class()

        self.show_loading(f"Scraping degree plan...\n{plan_url}")

        try:
            degree_plan = scraper.scrape_degree_plan(plan_url)
            return degree_plan
        except Exception as e:
            self.show_message(f"Error scraping plan:\n{str(e)}\n\nPress any key to continue", 5)
            self.stdscr.getch()
            return None

    def select_visualization(self) -> Optional[str]:
        options = [
            "Graph View (Boxes & Arrows)",
            "Tree View (Prerequisite Levels)",
            "Semester View",
            "Topological Order",
            "Statistics",
            "← Back"
        ]

        view_map = ['graph', 'tree', 'semester', 'topo', 'stats']

        idx = self.select_from_menu(
            "Select Visualization",
            options,
            "Use ↑↓ to navigate, ENTER to select, Q to go back",
            allow_search=False
        )

        if idx is None or idx == len(options) - 1:
            return None

        return view_map[idx]

    def display_tree_view(self, visualizer: DegreePlanVisualizer):
        self.stdscr.clear()
        height, width = self.stdscr.getmaxyx()

        lines = []
        lines.append(f"{visualizer.degree_plan.degree_name} ({visualizer.degree_plan.degree_type})")
        lines.append(f"{visualizer.degree_plan.university}")
        lines.append(f"Total Credit Hours: {visualizer.degree_plan.total_hours}")
        lines.append("=" * min(80, width))
        lines.append("")

        cycles = visualizer.find_cycles()
        if cycles:
            lines.append(f"WARNING: Found {len(cycles)} prerequisite cycle(s)")
            lines.append("")

        levels = visualizer.get_courses_by_level()
        for level, courses in sorted(levels.items()):
            lines.append(f"Level {level}:")
            for course_code in sorted(courses):
                course = visualizer.degree_plan.get_course_by_code(course_code)
                if course:
                    prereqs = ", ".join(sorted(course.prerequisites)) if course.prerequisites else "None"
                    line = f"  {course.code:12} | {course.credit_hours}hrs | {course.name[:30]:30} | {prereqs[:20]}"
                    lines.append(line)
            lines.append("")

        self._display_scrollable(lines, "Tree View - Prerequisite Levels")

    def display_semester_view(self, visualizer: DegreePlanVisualizer):
        self.stdscr.clear()
        height, width = self.stdscr.getmaxyx()

        lines = []
        lines.append(f"{visualizer.degree_plan.degree_name}")
        lines.append("Semester-by-Semester View")
        lines.append("=" * min(80, width))
        lines.append("")

        by_semester = {}
        for course in visualizer.degree_plan.courses:
            semester = course.semester if course.semester else "Unknown"
            if semester not in by_semester:
                by_semester[semester] = []
            by_semester[semester].append(course)

        for semester, courses in sorted(by_semester.items()):
            total_hours = sum(c.credit_hours for c in courses)
            lines.append(f"{semester} ({total_hours} hours):")
            lines.append("-" * min(80, width))
            for course in sorted(courses, key=lambda c: c.code):
                prereqs = ", ".join(sorted(course.prerequisites)) if course.prerequisites else "None"
                line = f"  {course.code:12} | {course.credit_hours}hrs | {course.name[:30]:30} | {prereqs[:20]}"
                lines.append(line)
            lines.append("")

        self._display_scrollable(lines, "Semester View")

    def display_topo_order(self, visualizer: DegreePlanVisualizer):
        lines = []
        lines.append("Topological Order (suggested course sequence)")
        lines.append("=" * 80)
        lines.append("")

        order = visualizer.get_topological_order()
        if not order:
            lines.append("Cannot determine topological order (graph contains cycles)")
        else:
            for i, course_code in enumerate(order, 1):
                course = visualizer.degree_plan.get_course_by_code(course_code)
                if course:
                    prereqs = ", ".join(sorted(course.prerequisites)) if course.prerequisites else "None"
                    line = f"{i:3}. {course.code:12} | {course.credit_hours}hrs | {course.name[:30]:30} | {prereqs[:20]}"
                    lines.append(line)

        self._display_scrollable(lines, "Topological Order")

    def display_statistics(self, visualizer: DegreePlanVisualizer):
        stats = visualizer.get_statistics()

        lines = []
        lines.append("Degree Plan Statistics")
        lines.append("=" * 80)
        lines.append(f"Total Courses: {stats['total_courses']}")
        lines.append(f"Total Credit Hours: {stats['total_hours']}")
        lines.append(f"Average Hours per Course: {stats['avg_hours_per_course']:.1f}")
        lines.append(f"Graph Nodes: {stats['num_nodes']}")
        lines.append(f"Graph Edges (Prerequisites): {stats['num_edges']}")
        lines.append(f"Is DAG (No Cycles): {stats['is_dag']}")
        lines.append(f"Number of Cycles: {stats['num_cycles']}")
        lines.append(f"Maximum Prerequisite Depth: {stats['max_depth']}")
        lines.append("=" * 80)

        self._display_scrollable(lines, "Statistics")

    def display_graph_view(self, visualizer: DegreePlanVisualizer):
        cycles = visualizer.find_cycles()
        levels = visualizer.get_courses_by_level()

        if not levels:
            self._display_scrollable(["No courses to display"], "Graph View")
            return

        BOX_WIDTH = 18
        BOX_HEIGHT = 5
        LEVEL_SPACING = 8
        VERTICAL_SPACING = 2

        course_positions = {}
        canvas = {}

        max_courses_in_level = max(len(courses) for courses in levels.values())
        canvas_height = max_courses_in_level * (BOX_HEIGHT + VERTICAL_SPACING) + 10

        for level_num, courses in sorted(levels.items()):
            courses_sorted = sorted(courses)
            x_pos = level_num * (BOX_WIDTH + LEVEL_SPACING)

            for idx, course_code in enumerate(courses_sorted):
                y_pos = idx * (BOX_HEIGHT + VERTICAL_SPACING) + 5
                course_positions[course_code] = (x_pos, y_pos)

                course = visualizer.degree_plan.get_course_by_code(course_code)
                if not course:
                    continue

                code_short = course_code[:16] if len(course_code) > 16 else course_code
                name_short = course.name[:16] if len(course.name) > 16 else course.name

                self._draw_box(canvas, x_pos, y_pos, BOX_WIDTH, BOX_HEIGHT,
                              [code_short, name_short, f"{course.credit_hours}hr"])

        for course_code, (x2, y2) in course_positions.items():
            course = visualizer.degree_plan.get_course_by_code(course_code)
            if not course or not course.prerequisites:
                continue

            y2_center = y2 + BOX_HEIGHT // 2

            for prereq in course.prerequisites:
                if prereq in course_positions:
                    x1, y1 = course_positions[prereq]
                    y1_center = y1 + BOX_HEIGHT // 2
                    x1_end = x1 + BOX_WIDTH

                    self._draw_arrow(canvas, x1_end, y1_center, x2, y2_center)

        lines = []
        lines.append(f"{visualizer.degree_plan.degree_name}")
        lines.append(f"Total: {visualizer.degree_plan.total_hours} hours | Levels: {len(levels)}")
        if cycles:
            lines.append(f"WARNING: {len(cycles)} cycle(s) detected!")
        lines.append("=" * 150)
        lines.append("")

        max_width = max(x + BOX_WIDTH for x, y in course_positions.values()) + 5

        for y in range(canvas_height):
            line = ""
            for x in range(max_width):
                line += canvas.get((x, y), " ")
            lines.append(line.rstrip())

        self._display_scrollable(lines, "Graph View - Course Dependencies")

    def _draw_box(self, canvas, x, y, width, height, texts):
        canvas[(x, y)] = "┌"
        canvas[(x + width - 1, y)] = "┐"
        canvas[(x, y + height - 1)] = "└"
        canvas[(x + width - 1, y + height - 1)] = "┘"

        for i in range(1, width - 1):
            canvas[(x + i, y)] = "─"
            canvas[(x + i, y + height - 1)] = "─"

        for i in range(1, height - 1):
            canvas[(x, y + i)] = "│"
            canvas[(x + width - 1, y + i)] = "│"

        for idx, text in enumerate(texts[:height - 2]):
            text_y = y + 1 + idx
            text_centered = text.center(width - 2)
            for i, char in enumerate(text_centered):
                canvas[(x + 1 + i, text_y)] = char

    def _draw_arrow(self, canvas, x1, y1, x2, y2):
        mid_x = x1 + (x2 - x1) // 2

        for x in range(x1, mid_x):
            if canvas.get((x, y1)) == " " or canvas.get((x, y1)) is None:
                canvas[(x, y1)] = "─"

        if y1 < y2:
            for y in range(y1, y2 + 1):
                if canvas.get((mid_x, y)) in [" ", None, "─"]:
                    canvas[(mid_x, y)] = "│"
        elif y1 > y2:
            for y in range(y2, y1 + 1):
                if canvas.get((mid_x, y)) in [" ", None, "─"]:
                    canvas[(mid_x, y)] = "│"

        for x in range(mid_x, x2):
            if canvas.get((x, y2)) == " " or canvas.get((x, y2)) is None:
                canvas[(x, y2)] = "─"

        if canvas.get((x2 - 1, y2)) == "─":
            canvas[(x2 - 1, y2)] = "→"

    def _display_scrollable(self, lines: List[str], title: str):
        height, width = self.stdscr.getmaxyx()
        scroll_y = 0
        scroll_x = 0
        visible_height = height - 4
        max_scroll_y = max(0, len(lines) - visible_height)

        max_line_width = max(len(line) for line in lines) if lines else 0
        max_scroll_x = max(0, max_line_width - width + 1)

        while True:
            self.stdscr.clear()

            self.stdscr.addstr(0, 2, title[:width-4], curses.color_pair(2) | curses.A_BOLD | curses.A_REVERSE)
            self.stdscr.addstr(1, 0, "=" * width, curses.color_pair(3))

            visible_lines = lines[scroll_y:scroll_y + visible_height]
            for i, line in enumerate(visible_lines):
                display_line = line[scroll_x:scroll_x + width - 1]
                try:
                    self.stdscr.addstr(2 + i, 0, display_line)
                except:
                    pass

            footer_y = height - 2
            self.stdscr.addstr(footer_y, 0, "=" * width, curses.color_pair(3))
            footer = f"↑↓←→ scroll | / search | [{scroll_y+1}-{min(scroll_y+visible_height, len(lines))}/{len(lines)}] Col:{scroll_x} | Q back"
            self.stdscr.addstr(footer_y + 1, 2, footer[:width-4], curses.color_pair(4) | curses.A_BOLD)

            self.stdscr.refresh()

            key = self.stdscr.getch()

            if key == curses.KEY_UP and scroll_y > 0:
                scroll_y -= 1
            elif key == curses.KEY_DOWN and scroll_y < max_scroll_y:
                scroll_y += 1
            elif key == curses.KEY_LEFT and scroll_x > 0:
                scroll_x = max(0, scroll_x - 5)
            elif key == curses.KEY_RIGHT and scroll_x < max_scroll_x:
                scroll_x = min(max_scroll_x, scroll_x + 5)
            elif key == curses.KEY_PPAGE:
                scroll_y = max(0, scroll_y - visible_height)
            elif key == curses.KEY_NPAGE:
                scroll_y = min(max_scroll_y, scroll_y + visible_height)
            elif key == curses.KEY_HOME:
                scroll_y = 0
                scroll_x = 0
            elif key == curses.KEY_END:
                scroll_y = max_scroll_y
            elif key == ord('/'):
                search_term = self.get_search_input()
                if search_term:
                    for i, line in enumerate(lines[scroll_y:], start=scroll_y):
                        if search_term.lower() in line.lower():
                            scroll_y = max(0, min(i, max_scroll_y))
                            break
            elif key == ord('q') or key == 27:
                break

    def run(self):
        while True:
            university = self.select_university()
            if university is None:
                break

            while True:
                plan_url = self.select_degree_plan(university)
                if plan_url is None:
                    break

                degree_plan = self.scrape_plan(university, plan_url)
                if degree_plan is None:
                    continue

                visualizer = DegreePlanVisualizer(degree_plan)

                while True:
                    view = self.select_visualization()
                    if view is None:
                        break

                    if view == 'graph':
                        self.display_graph_view(visualizer)
                    elif view == 'tree':
                        self.display_tree_view(visualizer)
                    elif view == 'semester':
                        self.display_semester_view(visualizer)
                    elif view == 'topo':
                        self.display_topo_order(visualizer)
                    elif view == 'stats':
                        self.display_statistics(visualizer)


def main(stdscr):
    tui = DegreePlanTUI(stdscr)
    tui.run()


if __name__ == '__main__':
    curses.wrapper(main)
