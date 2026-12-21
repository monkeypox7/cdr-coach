"""CE section definitions and rule profiles (docs/CE-RULES.md). Plain data, plus use() to pick the active profile."""
import os
from pathlib import Path

LINE_WORDS = 12  # one printed line is taken as about 12 words (used to turn "N lines" into words)

SECTIONS = [
    {"key": "intro", "label": "Introduction",
     "hint": "Give the project title, location and duration. Say whether you worked solo or in a team, and name "
             "the university or organisation from your CV.",
     "starters": ["This career episode describes", "The project was carried out at",
                  "The duration of the project was", "I worked on this project individually",
                  "I worked on this project as a member of a team of"]},
    {"key": "background", "label": "Background",
     "hint": "Write two paragraphs. Paragraph 1 explains the project topic in present tense, at least 5 lines. "
             "Paragraph 2 lists the works done in order, in past tense and passive voice.",
     "starters": ["The basic idea of the topic is", "In this project, the following works were carried out",
                  "At first, the literature was reviewed. Then,"]},
    {"key": "objectives", "label": "Objectives",
     "hint": "Write one main objective, then at least 2 specific objectives, one per line. The specific objectives "
             "read as the benefits you get after finishing the project.",
     "starters": ["The main objective of the project was to", "The specific objectives of the project were to",
                  "To obtain", "To reduce"]},
    {"key": "nature_of_work", "label": "Nature of Work",
     "hint": "Describe your working area in the project, such as design, analysis, reports and gathering "
             "resources. First person, past tense, about 100 words.",
     "starters": ["I was responsible for", "My work in the project included", "I worked on"]},
    {"key": "org_chart", "label": "Organizational Chart",
     "hint": "Show your position and the other people on the project. Add a figure slot that points to your own "
             "chart file. It must match solo or team work.",
     "starters": []},
    {"key": "duties", "label": "Duties",
     "hint": "Write 6 to 7 points, one line per PEA part, each starting with 'To'. Put each point on its own line.",
     "starters": ["To perform a literature review of", "To select the parameters and resources for",
                  "To design", "To simulate", "To test", "To analyze the results of"]},
    {"key": "pea", "label": "Personal Engineering Activity (PEA)",
     "hint": "The main part. Describe the work you did, in order, in first person and past tense. At least 150 "
             "words in total (Mech template); keep it near 150 to 200 so the six counted sections add up to about 700.",
     "starters": ["I started the work by", "After that, I", "Then, I", "Finally, I"]},
    {"key": "problems", "label": "Technical Problems and Solutions",
     "hint": "Describe each documented problem, investigation, confirmed cause, action and observed result. "
             "Include only stages supported by the evidence.",
     "starters": ["The problem I faced was", "This problem affected the project because",
                  "I found that the cause was", "I researched", "I implemented the solution by",
                  "After the implementation, I observed"]},
    {"key": "creative", "label": "Creative Works",
     "hint": "Describe a creative idea or new approach you used, taken from one of your solutions, without "
             "mentioning the problem. At least 3 lines, about 100 words.",
     "starters": ["I introduced", "I came up with the idea of", "I modified"]},
    {"key": "team", "label": "Team Management",
     "hint": "For team projects, explain how you personally coordinated the work where evidence supports it.",
     "starters": ["I managed the tasks by", "I assigned tasks to", "I prepared the methodology for",
                  "I guided and supervised", "I attended meetings with", "I coordinated with",
                  "I prepared reports on"]},
    {"key": "codes", "label": "Codes and Ethics",
     "hint": "Name the codes or standards you actually followed, with their numbers when known.",
     "starters": ["I followed", "The project followed", "I referred to the standard"]},
    {"key": "summary", "label": "Summary",
     "hint": "Write two paragraphs. Paragraph 1: how the project was completed and its conclusions, third person, "
             "past tense, at least 5 lines. Paragraph 2: what you gained personally, first person, past tense.",
     "starters": ["The project was completed", "The outcomes of the project were",
                  "Through this project, I improved my", "I gained knowledge and understanding of"]},
]

# The five PEA parts. `keywords` are lowercase fragments used by the rule checker to see if a part is covered.
PEA_PARTS = [
    {"key": "literature", "label": "Literature review",
     "starters": ["I learned about", "I studied about", "I became familiar with", "I enhanced my knowledge regarding",
                  "I referred to various research papers and articles related to"],
     "keywords": ["literature review", "research paper", "learned about", "studied about", "familiar with",
                  "knowledge regarding", "referred to"]},
    {"key": "parameters", "label": "Parameter or resource selection",
     "starters": ["I selected", "I assumed the", "I decided to use", "The components and resources I needed were"],
     "keywords": ["parameter", "selected", "selection", "assumed", "specification", "resources"]},
    {"key": "design", "label": "Design, calculation or experimental setup",
     "starters": ["I designed", "I used the command", "I calculated", "I prepared the experimental setup"],
     "keywords": ["design", "calculat", "experimental setup", "experiment", "assembl", "procedure"]},
    {"key": "simulation", "label": "Simulation or testing",
     "starters": ["I imported the design into", "I applied the boundary conditions", "I performed the simulation",
                  "I tested"],
     "keywords": ["simulat", "testing", "analys", "meshing", "boundary condition"]},
    {"key": "results", "label": "Results and conclusion",
     "starters": ["I obtained", "I observed that", "I compared the results", "I concluded that"],
     "keywords": ["result", "obtained", "observed", "conclu", "output"]},
]

# ---------- rule profiles ----------
# Two rule sets, one active at a time (the active one is copied into SECTION_RULES / OPTIONAL / TOTAL in place, so every
# module that imported those names sees the change). Set CE_RULES in .env; default is "guidelines".
#   guidelines  Career Episode Guidelines.docx (SOP): CE 2,000-2,500 words, PEA 750+ words in 5+ paragraphs.
#   mech        Mech Template (1) - Copy.docx: six counted sections about 700 words, PEA 150+.
# Machine parameters per section, from docs/CE-RULES.md. Keys (all optional):
#   min_paragraphs / max_paragraphs   number of body paragraphs (error)
#   min_words                         words in the whole section (error), "above N words"
#   about_words (lo, hi)              "about N words" (warn)
#   min_items / max_items             lines (bullets) in the section; fewer -> error, more -> warn
#   item_prefix                       every item must start with this word (mech Duties: "To")
#   item_start "to_or_past"           every item starts with "To" or a past-tense verb, one style (guidelines Duties)
#   max_item_words                    longest item, in words (warn): "one line each"
#   min_codes                         distinct code/standard numbers named (warn, regex based)
#   person "first"|"third", tense "past"|"present", passive   heuristics, warn only
#   per_paragraph                     list of dicts with person, tense, passive, min_lines, min_sentences for paragraph 1, 2, ...
_MECH = {
    "rules": {
        "background": {"min_paragraphs": 2, "max_paragraphs": 2,
                       "per_paragraph": [{"tense": "present", "min_lines": 5}, {"tense": "past"}]},
        "objectives": {"min_items": 3},  # 1 main + at least 2 specific
        "nature_of_work": {"person": "first", "tense": "past", "about_words": (80, 130)},
        "duties": {"min_items": 5, "max_items": 7, "item_prefix": "To"},  # one per PEA part; Mech template has 6-7
        "pea": {"person": "first", "tense": "past", "min_words": 150},
        "problems": {"person": "first", "tense": "past", "about_words": (120, 180)},
        "creative": {"about_words": (80, 130)},
        "team": {"about_words": (80, 130)},
        "codes": {"about_words": (80, 130)},
        "summary": {"min_paragraphs": 2, "max_paragraphs": 2,
                    "per_paragraph": [{"person": "third", "tense": "past", "min_lines": 5},
                                      {"person": "first", "tense": "past", "min_sentences": 2}]},
    },
    "optional": {"problems", "creative", "team", "codes"},
    "total": {"keys": ("nature_of_work", "pea", "problems", "creative", "team", "codes"), "min": 600, "max": 800,
              "consistent": False,
              "what": "The six sections with a word count (Nature of Work, PEA, Problems, Creative Works, Team "
                      "Management, Codes) have {n} words; the Mech template target is about 700 ({lo} to {hi})."},
    "hints": {},
}

_GUIDE = {
    "rules": {
        "intro": {"about_words": (80, 120)},
        "background": {"min_paragraphs": 2, "max_paragraphs": 2, "about_words": (180, 230),
                       "per_paragraph": [{"person": "third", "min_lines": 5},
                                         {"person": "third", "tense": "past", "passive": True}]},
        "objectives": {"min_items": 3, "about_words": (50, 80)},  # 1 primary + at least 2 secondary
        "nature_of_work": {"person": "first", "tense": "past", "about_words": (100, 150)},
        "duties": {"min_items": 5, "max_items": 10, "item_start": "to_or_past", "max_item_words": 30,
                   "about_words": (80, 120)},
        "pea": {"person": "first", "tense": "past", "min_paragraphs": 5, "min_words": 750},
        "problems": {"person": "first", "tense": "past", "min_paragraphs": 2, "about_words": (260, 350)},
        "creative": {"about_words": (40, 70), "per_paragraph": [{"min_lines": 3}]},
        "team": {"about_words": (100, 150)},
        "codes": {"about_words": (50, 80), "min_codes": 2},
        "summary": {"min_paragraphs": 2, "max_paragraphs": 2, "about_words": (120, 180),
                    "per_paragraph": [{"person": "third", "tense": "past", "min_lines": 5},
                                      {"person": "first", "tense": "past", "min_sentences": 2}]},
    },
    "optional": set(),  # the Guidelines ask for every section; an applicant who truly lacks one says so (completion.py)
    "total": {"keys": tuple(s["key"] for s in SECTIONS if s["key"] != "org_chart"), "min": 2000, "max": 2500,
              "consistent": True,  # Guidelines: PEA, Duties, Problems and Summary must agree (rules._consistency)
              "what": "The Career Episode has {n} words (the Organizational Chart is not counted); the Guidelines ask "
                      "for {lo} to {hi}."},
    "hints": {
        "intro": "Give the project title, location and duration. Say whether you worked solo or in a team, state your "
                 "own designation or position, and name the university or organisation from your CV that matches the "
                 "source (Bachelor's, Master's or work). About 80 to 120 words.",
        "background": "Write two paragraphs, about 180 to 230 words. Paragraph 1: third person, at least 5 lines, the "
                      "project topic, its significance and the basic concepts, only as far as your project facts and "
                      "verified sources give them. Paragraph 2: third person, past tense, passive voice, the works "
                      "done in their real order and the overall approach.",
        "objectives": "Write one primary objective tied to the project title, then at least 2 specific objectives, one "
                      "per line, that read as the benefits or outcomes of the project. About 50 to 80 words.",
        "nature_of_work": "Describe your own working areas in the project, such as research, selecting resources, "
                          "design, calculations, simulation or testing, data and reports. First person, past tense, "
                          "about 100 to 150 words.",
        "org_chart": "Show your position and the other people on the project (supervisor, manager, team members, "
                     "client), as they really were, with your own position highlighted. Name only people your facts "
                     "give. Add a figure slot that points to your own chart file if you have one.",
        "duties": "Write bullet points, one line each and one major responsibility per point, in the same order as the "
                  "PEA. Start each point with 'To' or with a past-tense verb and keep one style. About 80 to 120 words.",
        "pea": "The most important section. First person, past tense, in the order you did the work. At least 750 "
               "words in at least 5 paragraphs (5 to 10 is best). As your facts allow: literature review; parameter "
               "or resource selection; design, calculation or experimental setup; simulation or testing; results and "
               "analysis. Say what you did, how, with which method and what came out. No software versions.",
        "problems": "At least 2 technical problems, about 130 words each, first person, past tense. In order: problem, "
                    "influence on the project, cause, research for solutions, implementation, results. Technical "
                    "problems only, and only the stages your evidence supports.",
        "creative": "At least 3 lines (about 40 to 70 words): your own idea or improvement, taken from one of your "
                    "solutions, without repeating the problem.",
        "team": "Team project: how you assigned tasks, prepared the methodology, guided members, coordinated, attended "
                "meetings and prepared reports. Individual project: how you planned, scheduled, organised resources, "
                "monitored progress, coordinated with your supervisor and prepared documents. Only what your evidence "
                "says. About 100 to 150 words.",
        "codes": "Name at least 2 codes or standards you actually followed, and say where and how each was applied. "
                 "Only standards from your facts. About 50 to 80 words.",
        "summary": "Two paragraphs, about 120 to 180 words. Paragraph 1: third person, past tense, at least 5 lines: "
                   "what was completed, the major activities, the findings, whether the objectives were met and the "
                   "conclusion. Paragraph 2: first person, past tense: what you personally gained, only what your "
                   "facts say.",
    },
}

PROFILES = {"guidelines": _GUIDE, "mech": _MECH}
DEFAULT_PROFILE = "guidelines"
SECTION_RULES, OPTIONAL, TOTAL, PROFILE = {}, set(), {}, {"name": ""}
_BASE_HINT = {s["key"]: s["hint"] for s in SECTIONS}


def use(name):
    """Make one rule profile the active one (in place). ValueError for an unknown name."""
    name = (name or DEFAULT_PROFILE).strip().lower()
    if name not in PROFILES:
        raise ValueError(f"CE_RULES must be one of {', '.join(PROFILES)}; got {name!r}.")
    p = PROFILES[name]
    SECTION_RULES.clear()
    SECTION_RULES.update(p["rules"])
    OPTIONAL.clear()
    OPTIONAL.update(p["optional"])
    TOTAL.clear()
    TOTAL.update(p["total"])
    PROFILE["name"] = name
    for s in SECTIONS:
        s["hint"] = p["hints"].get(s["key"], _BASE_HINT[s["key"]])


def _env_profile():
    from dotenv import load_dotenv  # llm.py loads the same file; this runs earlier when templates is imported first
    load_dotenv(Path(__file__).resolve().parents[2] / ".env")
    return os.getenv("CE_RULES", DEFAULT_PROFILE)


use(_env_profile())
