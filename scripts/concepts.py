"""Concept metadata, graph validation and source-relative Markdown links."""
from dataclasses import dataclass
from datetime import date
from graphlib import CycleError, TopologicalSorter
import json
import posixpath
import re
from urllib.parse import unquote, urlsplit


DOMAINS = {"Mathematics", "Computer science", "Software engineering", "Distributed systems",
           "Cloud architecture", "Artificial intelligence", "Business and economics", "Technology"}
ARCHETYPES = {"Full Arc", "Micro Arc", "Implementation Arc", "Decision Arc", "Mathematical Exploration Arc"}
MATURITY = {"Draft", "Reviewed", "Verified", "Needs revision", "Outdated"}
RELATIONS = {"Requires", "Enables", "Application of", "Generalization of", "Specialization of",
             "Alternative to", "Analogous to", "Extends", "Contrasts with", "Contradicts",
             "Implemented by", "Limited by"}
BLOCK = re.compile(r"^~~~concept-json\n(.*?)^~~~[ \t]*$", re.M | re.S)


def metadata(path):
    source = path.read_text(encoding="utf-8")
    matches = list(BLOCK.finditer(source))
    if len(matches) != 1:
        raise ValueError(f"{path}: expected one concept-json block")
    match = matches[0]
    return json.loads(match[1]), source[:match.start()] + source[match.end():]


def relative_target(source, href):
    parts = urlsplit(href)
    if parts.scheme or parts.netloc or parts.query or parts.path.startswith("/"):
        raise ValueError(f"{source}: expected a relative Markdown link, got {href}")
    name = unquote(parts.path)
    if name:
        name = posixpath.normpath(posixpath.join(posixpath.dirname(source), name))
        name = name.removesuffix(".md")
    return name or source, unquote(parts.fragment)


def resolve(source, href, routes, anchors):
    name, fragment = relative_target(source, href)
    if name not in routes or (fragment and fragment not in anchors[name]):
        raise ValueError(f"{source}: broken target {href}")
    return routes[name] + ("#" + fragment if fragment else "")


@dataclass
class Concept:
    data: dict
    source: str
    fragment: str
    url: str


def graph(entries, routes, headings):
    concepts, incoming = {}, {}
    identities = {field: set() for field in ("id", "slug", "canonical", "title")}
    for data, source, target in entries:
        key, slug = data["id"], data["slug"]
        if key == "c-000000" or not re.fullmatch(r"c-[0-9]{6}", key) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            raise ValueError(f"{key}: invalid id or slug {slug}")
        name, fragment = relative_target(source, target)
        url = resolve(source, target, routes, headings)
        for field, value in (("id", key), ("slug", slug), ("canonical", url), ("title", data["title"].strip().casefold())):
            if not value or value in identities[field]:
                raise ValueError(f"{key}: duplicate or empty {field}: {value}")
            identities[field].add(value)
        secondary = data.get("secondary_domains", [])
        if data["primary_domain"] not in DOMAINS or not isinstance(secondary, list) or set(secondary) - DOMAINS:
            raise ValueError(f"{key}: invalid domain")
        if data["archetype"] not in ARCHETYPES or data["maturity"] not in MATURITY:
            raise ValueError(f"{key}: invalid archetype or maturity")
        for field in ("aliases", "objectives"):
            values = data.get(field, [])
            if not isinstance(values, list) or any(not isinstance(v, str) or not v.strip() for v in values):
                raise ValueError(f"{key}: invalid {field}")
        if "evidence" in data and not isinstance(data["evidence"], str):
            raise ValueError(f"{key}: evidence must describe the scope of verification")
        if "last_verified" in data:
            value = data["last_verified"]
            if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
                raise ValueError(f"{key}: last_verified must use YYYY-MM-DD")
        if not data.get("objectives") or (data["maturity"] == "Verified" and not data.get("evidence", "").strip()):
            raise ValueError(f"{key}: missing objective or verification evidence")
        concepts[key] = Concept(data, name, fragment, url)
        incoming[key] = []

    prerequisites = TopologicalSorter()
    for key, concept in concepts.items():
        seen = set()
        for edge in concept.data.get("relationships", []):
            kind, other = edge["type"], edge["target"]
            if kind not in RELATIONS or other not in concepts or not edge["explanation"].strip():
                raise ValueError(f"{key}: invalid relationship {edge}")
            if (kind, other) in seen:
                raise ValueError(f"{key}: duplicate relationship")
            seen.add((kind, other))
            incoming[other].append((key, edge))
            if kind == "Requires":
                prerequisites.add(key, other)
    try:
        prerequisites.prepare()
    except CycleError as error:
        raise ValueError(f"Prerequisite cycle: {error.args[1]}") from error
    return concepts, incoming
