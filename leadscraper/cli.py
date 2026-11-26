"""Command-line interface:  python -m leadscraper {collect,enrich,all}"""

import argparse
import logging
import sys

from .collect import run_collect
from .config import load_config
from .enrich import run_enrich


def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--config", default="config.json", help="path to the JSON config (default: config.json)")

    paging = argparse.ArgumentParser(add_help=False)
    paging.add_argument("--start-page", type=int, help="first Clutch listing page (overrides config)")
    paging.add_argument("--pages", type=int, help="number of listing pages to visit (overrides config)")

    parser = argparse.ArgumentParser(prog="leadscraper", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("collect", parents=[common, paging], help="stage 1: collect companies from Clutch.co")
    commands.add_parser("enrich", parents=[common], help="stage 2: find contact emails and social pages")
    commands.add_parser("all", parents=[common, paging], help="run both stages in order")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        cfg = load_config(args.config)
        if args.command in ("collect", "all"):
            run_collect(cfg, start_page=args.start_page, pages=args.pages)
        if args.command in ("enrich", "all"):
            run_enrich(cfg)
    except FileNotFoundError as exc:
        sys.exit(f"File not found: {exc.filename}")
    except KeyError as exc:
        sys.exit(f"Missing key or column in config/input: {exc}")
    except KeyboardInterrupt:
        sys.exit("Interrupted. Progress saved so far is in the output file.")
