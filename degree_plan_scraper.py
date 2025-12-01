#!/usr/bin/env python3

import argparse
import sys
from scrapers import SCRAPERS
from visualizer import DegreePlanVisualizer


def list_universities():
    print("\nAvailable universities:")
    for key, scraper_class in SCRAPERS.items():
        scraper = scraper_class()
        print(f"  {key:10} - {scraper.get_university_name()}")
    print()


def list_degree_plans(university: str):
    if university not in SCRAPERS:
        print(f"Error: Unknown university '{university}'")
        list_universities()
        sys.exit(1)

    scraper_class = SCRAPERS[university]
    scraper = scraper_class()

    print(f"\nFetching degree plans from {scraper.get_university_name()}...")
    try:
        plans = scraper.get_all_degree_plans()
        print(f"Found {len(plans)} degree plans:\n")

        for i, plan in enumerate(plans, 1):
            print(f"{i:4}. {plan['title']}")
            print(f"       {plan['url']}\n")

    except Exception as e:
        print(f"Error fetching degree plans: {e}")
        sys.exit(1)


def scrape_and_visualize(university: str, plan_url: str, view: str = 'tree', export: str = None):
    if university not in SCRAPERS:
        print(f"Error: Unknown university '{university}'")
        list_universities()
        sys.exit(1)

    scraper_class = SCRAPERS[university]
    scraper = scraper_class()

    print(f"\nScraping degree plan from {plan_url}...")
    try:
        degree_plan = scraper.scrape_degree_plan(plan_url)
        print(f"Successfully scraped {len(degree_plan.courses)} courses")

        visualizer = DegreePlanVisualizer(degree_plan)

        if view == 'tree':
            visualizer.print_tree_structure()
        elif view == 'semester':
            visualizer.print_semester_view()
        elif view == 'topo':
            visualizer.print_topological_order()
        elif view == 'stats':
            visualizer.print_statistics()
        elif view == 'all':
            visualizer.print_statistics()
            visualizer.print_tree_structure()
            visualizer.print_semester_view()
            visualizer.print_topological_order()

        if export:
            visualizer.export_graph_image(export)

    except Exception as e:
        print(f"Error scraping degree plan: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description='Scrape and visualize university degree plans with prerequisite graphs',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  List available universities:
    %(prog)s --list-universities

  List all degree plans from TAMU:
    %(prog)s --university tamu --list-plans

  Scrape and visualize a specific degree plan:
    %(prog)s --university tamu --url "https://catalog.tamu.edu/undergraduate/engineering/computer-science/bs/" --view tree

  View topological order (recommended course sequence):
    %(prog)s --university ut --url "https://catalog.utexas.edu/.../bs-computer-science/..." --view topo

  Export graph as image:
    %(prog)s --university tamu --url "..." --view all --export graph.png
        """
    )

    parser.add_argument('--list-universities', action='store_true',
                       help='List all available universities')

    parser.add_argument('-u', '--university', type=str,
                       help='University code (e.g., tamu, ut)')

    parser.add_argument('--list-plans', action='store_true',
                       help='List all degree plans for the specified university')

    parser.add_argument('--url', type=str,
                       help='URL of the specific degree plan to scrape')

    parser.add_argument('-v', '--view', type=str,
                       choices=['tree', 'semester', 'topo', 'stats', 'all'],
                       default='tree',
                       help='Visualization view (default: tree)')

    parser.add_argument('-e', '--export', type=str,
                       help='Export graph as image to specified filename')

    args = parser.parse_args()

    if args.list_universities:
        list_universities()
    elif args.university and args.list_plans:
        list_degree_plans(args.university)
    elif args.university and args.url:
        scrape_and_visualize(args.university, args.url, args.view, args.export)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == '__main__':
    main()
