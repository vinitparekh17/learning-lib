# SDE Foundations

Static Markdown documentation. The original notes live in `content/`. Pandoc
renders the Markdown and MathML, and the build adds navigation and a local
search index. Browser storage records personal study levels.

## Regenerate the site

Requirements are Pandoc and Python 3 with lxml. Run `python3 scripts/build.py`
from the project root, then serve the generated `dist/` folder. Sites deploys
that directory as a private static site. The original Markdown is checked in
separately and stays the source of truth.

## Author a concept

Search the curriculum first. To index a precise existing explanation, append a record to the fenced JSON array in [the concept index](content/concept-index.md). Its `canonical` field is a relative Markdown path and a rendered heading fragment. The site sends readers directly there. To author an independent note, copy one of the [five templates](templates/) into `content/concepts/` and replace its prompts. That directory is discovered recursively. Use a descriptive kebab-case filename. The note's H1 supplies its title and its slug determines its published route at `/concepts/<slug>.html`. Keep published slugs stable.

Each standalone file has one `~~~concept-json` block containing one JSON object. Indexed entries use the same fields plus a title and canonical link. These blocks are the only authoritative concept records. The visible site metadata, backlinks and search catalog are derived during the build.

| Field | Authoring rule |
| --- | --- |
| `id` | Allocate the next unused six-digit `c-` number, starting at one. Keep it through renaming, relocation and reclassification. Never reuse retired IDs. |
| `slug`, `primary_domain`, `archetype` | Use a unique lowercase kebab-case slug. Choose a domain and archetype from [the schema](scripts/concepts.py). Classify by the capability taught. |
| `objectives` | Supply a list of observable outcomes. Give a required capability in the explanation on each prerequisite edge. |
| `secondary_domains`, `aliases` | Optional lists of applied domains and genuine search synonyms. |
| `relationships` | Outgoing edges. The enclosing record's ID is the source. Each object has `type`, `target` (stable concept ID) and `explanation`. Use `Requires` for a strict prerequisite. Omit manually maintained reverse edges. For an unindexed prerequisite, provide a bridge or name the needed capability in prose. |
| `maturity`, `evidence`, `last_verified` | Choose Draft, Reviewed, Verified, Needs revision or Outdated. Summarize the verified passage, calculation or execution and its limit in the evidence field. Evidence is required for Verified. Use an ISO date for a time-sensitive check and cite sources in the body. |

Markdown links are relative to their source file. Check fragments against rendered heading IDs. Put solutions inside a Pandoc fenced div opened with `::: solution` and closed with `:::` for an accessible disclosure. Update the affected passage and references when a source, implementation or assumption changes. Report the claims checked, outstanding questions and verification limits. [Governing learning framework](AGENTS.md)

## Verify changes

Run `python scripts/build.py` followed by `python -m unittest discover -s tests -v`. Tests exercise real Markdown rendering in an isolated copy and check the generated site. To review interactively, run `python -m http.server --bind 127.0.0.1 --directory dist` and open the local site. Select **Concept index** or search for **expected loss**. F02 links to X04's experiment comparison, and X04 links back to the derivation.
