#!/usr/bin/env python3
"""Keep the geoportal site, its web map and its editable app in step.

  portal.py build ZIP    put a zip from Experience Builder into website/
  portal.py map ID       switch the site to another web map
  portal.py save-map     save the current web map's JSON into webmap/
  portal.py bump         raise the build number, after going back to an earlier version
  portal.py check        confirm that everything matches

build and map also save the web map and copy the editable app. Nothing is committed for you.
Set EXB_DIR if Experience Builder is not in the usual folder.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SITE = REPO / "website"
BUILD = SITE / "build"
APP = REPO / "app"
EXB = Path(os.environ.get(
    "EXB_DIR", Path.home() / "current_work/long_term/geoportal/geoportal_devel/ArcGISExperienceBuilder"))
EXB_APP = EXB / "server/public/apps/0"

CONFIGS = ("config.json", "resources/config/config.json")
MAP_DATA = REPO / "webmap/akoakoa_webmap_data.json"
MAP_INFO = REPO / "webmap/akoakoa_webmap_description.json"
ITEM_URL = "https://www.arcgis.com/sharing/rest/content/items/"

BASE = re.compile(r'(<base href="\./cdn/)(\d+)(/")')
NUMBER = re.compile(r'("buildNumber": ")(\d+)(")')


class PortalError(Exception):
    pass


def map_id(folder: Path) -> str:
    """The web map used by the site or app in a folder. Its config files must agree."""
    ids = set()
    for name in CONFIGS:
        sources = json.loads((folder / name).read_text("utf-8"))["dataSources"].values()
        ids |= {s["itemId"] for s in sources if s["type"] == "WEB_MAP"}
    if len(ids) != 1:
        raise PortalError(f"Expected one web map in {folder}, found: {', '.join(sorted(ids)) or 'none'}")
    return ids.pop()


def build_number(html: str) -> int:
    numbers = {m[1] for pattern in (BASE, NUMBER) for m in pattern.findall(html)}
    if len(numbers) != 1:
        raise PortalError(f"index.html should have one build number, found: {sorted(numbers) or 'none'}")
    return int(numbers.pop())


def committed_number(ref: str) -> int:
    run = subprocess.run(["git", "show", f"{ref}:website/index.html"], cwd=REPO, capture_output=True, check=True)
    return build_number(run.stdout.decode("utf-8"))


def highest_number() -> int:
    """The highest build number in any commit on any branch, including releases since undone."""
    run = subprocess.run(["git", "log", "--all", "--format=", "-p", "-m", "--", "website/index.html"],
                         cwd=REPO, capture_output=True, check=True)
    return max(int(m[1]) for m in NUMBER.findall(run.stdout.decode("utf-8")))


def write_index(html: str) -> None:
    """Save index.html with the next build number, so browsers drop their cached files."""
    build_number(html)
    number = highest_number() + 1
    for pattern in (BASE, NUMBER):
        html = pattern.sub(rf"\g<1>{number}\g<3>", html)
    (SITE / "index.html").write_bytes(html.encode("utf-8"))
    print(f"Build number: {number}")


def fetch_map(item: str) -> dict[Path, str]:
    """The text to save for a web map. It has to be public, since the portal's visitors need it."""
    found = {}
    for path, url in ((MAP_DATA, f"{ITEM_URL}{item}/data?f=json"), (MAP_INFO, f"{ITEM_URL}{item}?f=json")):
        with urllib.request.urlopen(url, timeout=60) as reply:
            content = json.load(reply)
        if "error" in content:
            raise PortalError(f"Could not read web map {item}: {content['error'].get('message')} Is it shared with Everyone?")
        if path == MAP_INFO:
            if content["type"] != "Web Map":
                raise PortalError(f"{item} is a {content['type']}, not a web map")
            for counter in ("numViews", "lastViewed"):  # these change on every visit
                content.pop(counter, None)
        found[path] = json.dumps(content, indent=2, ensure_ascii=False) + "\n"
    return found


def save_map(found: dict[Path, str]) -> None:
    for path, text in found.items():
        path.write_text(text, "utf-8")
    info = json.loads(found[MAP_INFO])
    print(f"Saved web map: {info['title']} ({info['id']})")


def copy_app() -> None:
    if not EXB_APP.is_dir():
        raise PortalError(f"No Experience Builder app at {EXB_APP}. Set EXB_DIR.")
    shutil.rmtree(APP, ignore_errors=True)
    shutil.copytree(EXB_APP, APP, ignore=shutil.ignore_patterns(".DS_Store"))
    print("Copied the editable app")


def build(zip_path: Path) -> None:
    with tempfile.TemporaryDirectory(dir=REPO) as temp:
        new = Path(temp)
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(new)
        folders = list((new / "cdn").glob("*"))
        if len(folders) != 1 or not (new / "index.html").is_file():
            raise PortalError(f"{zip_path.name} does not look like an Experience Builder download")
        if map_id(folders[0]) != map_id(EXB_APP):
            raise PortalError("This zip and the app in Experience Builder use different web maps. Download it again.")
        html = (new / "index.html").read_bytes().decode("utf-8").replace("\r\n", "\n")
        build_number(html)
        web_map = fetch_map(map_id(folders[0]))

        # Everything has been checked, so start replacing files
        shutil.rmtree(BUILD)
        folders[0].rename(BUILD)
        for name in ("service-worker.js", "web.config"):
            shutil.copyfile(new / name, SITE / name)
    write_index(html)
    copy_app()
    save_map(web_map)


def switch_map(new: str) -> None:
    if not re.fullmatch(r"[0-9a-f]{32}", new):
        raise PortalError("A web map ID is 32 letters and numbers, from the end of its AGOL address")
    old = map_id(BUILD)
    if map_id(EXB_APP) not in (old, new):
        raise PortalError(f"Experience Builder's app uses web map {map_id(EXB_APP)}, but the site uses {old}. "
                          "See 'Going back' in the README.")
    web_map = fetch_map(new)
    # Change Experience Builder's copy too, or its next build would bring the old map back
    for folder in (BUILD, EXB_APP):
        for name in CONFIGS:
            path = folder / name
            path.write_bytes(path.read_bytes().replace(old.encode(), new.encode()))
    write_index((SITE / "index.html").read_text("utf-8"))
    copy_app()
    save_map(web_map)


def check() -> None:
    problems = []
    current = map_id(BUILD)
    if map_id(APP) != current:
        problems.append("app/ uses a different web map from website/")
    if json.loads(MAP_INFO.read_text("utf-8"))["id"] != current:
        problems.append("webmap/ holds a different web map from the one the site uses")
    else:
        for path, text in fetch_map(current).items():
            if json.loads(path.read_text("utf-8")) != json.loads(text):
                problems.append(f"The web map in AGOL differs from {path.relative_to(REPO)}")
    number = build_number((SITE / "index.html").read_text("utf-8"))
    changed = subprocess.run(["git", "diff", "--quiet", "origin/main", "--", "website"], cwd=REPO).returncode
    if changed and number <= committed_number("origin/main"):
        problems.append(f"The site changed, but its build number ({number}) is not higher than on main")
    if problems:
        raise PortalError("\n  ".join(["Not ready:", *problems]))
    print("The site, app and web map all match.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build").add_argument("zip", type=Path)
    commands.add_parser("map").add_argument("id")
    commands.add_parser("save-map")
    commands.add_parser("bump")
    commands.add_parser("check")
    args = parser.parse_args()
    if args.command == "build":
        build(args.zip)
    elif args.command == "map":
        switch_map(args.id)
    elif args.command == "save-map":
        save_map(fetch_map(map_id(BUILD)))
    elif args.command == "bump":
        write_index((SITE / "index.html").read_text("utf-8"))
    else:
        check()


if __name__ == "__main__":
    try:
        main()
    except (PortalError, OSError, zipfile.BadZipFile) as err:
        sys.exit(f"ERROR: {err}")
