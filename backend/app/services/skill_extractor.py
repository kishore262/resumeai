"""Skill extraction against the skills taxonomy stored in MongoDB.

Technical skills are found with alias-aware regular expressions (handles tokens such as
"C++", "C#", "Node.js", "scikit-learn"). Ambiguous one-letter skills ("C", "R") are
flagged `strict` in the dataset and only count when they appear inside a list.

Soft skills are detected two ways:
  1. keyword/phrase evidence (e.g. "led a team of 4" -> Leadership)
  2. semantic similarity of resume sentences to soft-skill prototype sentences using
     Sentence Transformers (when the model is available).
"""
import re
from collections import defaultdict

from . import nlp_models

# Prototype sentences describing each soft skill, used for semantic detection.
SOFT_SKILL_PROTOTYPES = {
    "Leadership": "Led a team of students and coordinated the members to deliver the project.",
    "Communication": "Presented the work to stakeholders and wrote clear technical documentation.",
    "Teamwork": "Collaborated closely with teammates in a group to build the application together.",
    "Problem Solving": "Solved complex algorithmic problems and debugged difficult issues.",
    "Time Management": "Managed multiple deadlines and delivered tasks on schedule.",
    "Critical Thinking": "Analysed trade-offs and evaluated different approaches before deciding.",
    "Adaptability": "Quickly learned new technologies and adapted to changing requirements.",
    "Creativity": "Designed an innovative and original solution to the problem.",
    "Mentoring": "Mentored and taught junior students, conducting workshops and sessions.",
    "Project Management": "Planned the project roadmap, tracked milestones and managed the scope.",
}
SEMANTIC_THRESHOLD = 0.52


class SkillExtractor:
    def __init__(self, skills: list[dict]):
        """`skills` are taxonomy documents: {name, category, type, aliases, strict?}."""
        self.skills = {s["name"]: s for s in skills}
        self._patterns = []
        for s in skills:
            aliases = {s["name"], *s.get("aliases", [])}
            for alias in aliases:
                alias = alias.strip()
                if not alias:
                    continue
                if s.get("strict"):
                    # Case-sensitive, must sit inside a list: "Languages: C, C++, Java"
                    pat = re.compile(r"(?:^|[,:;|•/(]\s*)" + re.escape(alias) + r"(?=\s*(?:[,;|/)]|$))", re.M)
                else:
                    pat = re.compile(r"(?<![A-Za-z0-9+#])" + re.escape(alias) + r"(?![A-Za-z0-9+#])", re.I)
                self._patterns.append((s["name"], pat))

    # ------------------------------------------------------------------
    def extract(self, text: str, sections: dict | None = None) -> dict:
        """Return detected skills with frequency, evidence and grouping by category."""
        sections = sections or {}
        counts = defaultdict(int)
        for name, pat in self._patterns:
            n = len(pat.findall(text))
            if n:
                counts[name] += n

        skills_section = sections.get("skills", "")
        detected = []
        for name, freq in counts.items():
            meta = self.skills[name]
            in_skills_section = bool(skills_section) and any(
                p.search(skills_section) for n, p in self._patterns if n == name
            )
            # Proficiency signal: mentioned in skills section AND used elsewhere (projects/experience).
            used_in_context = freq > (1 if in_skills_section else 0)
            level = "Advanced" if freq >= 4 else "Intermediate" if (freq >= 2 or used_in_context) else "Beginner"
            detected.append(
                {
                    "name": name,
                    "category": meta.get("category", "Other"),
                    "type": meta.get("type", "technical"),
                    "frequency": freq,
                    "level": level,
                    "source": "keyword",
                }
            )

        # Semantic soft-skill detection on resume sentences.
        found = {d["name"] for d in detected}
        for skill_name, score in self._semantic_soft_skills(text).items():
            if skill_name in found or skill_name not in self.skills:
                continue
            meta = self.skills[skill_name]
            detected.append(
                {
                    "name": skill_name,
                    "category": meta.get("category", "Soft Skills"),
                    "type": "soft",
                    "frequency": 1,
                    "level": "Intermediate" if score > 0.6 else "Beginner",
                    "source": "semantic",
                    "confidence": round(score, 2),
                }
            )

        detected.sort(key=lambda d: (-d["frequency"], d["name"]))
        return self.summarize(detected)

    def _semantic_soft_skills(self, text: str) -> dict:
        sentences = [s.strip(" •-*\t") for s in re.split(r"[\n.;]+", text)]
        sentences = [s for s in sentences if 6 <= len(s.split()) <= 60][:150]
        names = list(SOFT_SKILL_PROTOTYPES)
        matrix = nlp_models.sentence_similarity_matrix(sentences, [SOFT_SKILL_PROTOTYPES[n] for n in names])
        if matrix is None:
            return {}
        best = matrix.max(axis=0)
        return {names[i]: float(best[i]) for i in range(len(names)) if best[i] >= SEMANTIC_THRESHOLD}

    @staticmethod
    def summarize(detected: list[dict]) -> dict:
        by_category = defaultdict(list)
        for d in detected:
            by_category[d["category"]].append(d["name"])
        technical = [d for d in detected if d["type"] == "technical"]
        soft = [d for d in detected if d["type"] == "soft"]
        return {
            "all": detected,
            "technical": [d["name"] for d in technical],
            "soft": [d["name"] for d in soft],
            "programming_languages": by_category.get("Programming Languages", []),
            "frameworks_tools": sorted(
                {
                    d["name"]
                    for d in technical
                    if d["category"] not in {"Programming Languages", "CS Fundamentals", "Soft Skills"}
                }
            ),
            "by_category": {k: v for k, v in sorted(by_category.items(), key=lambda kv: -len(kv[1]))},
            "counts": {"technical": len(technical), "soft": len(soft), "total": len(detected)},
        }

    def extract_names(self, text: str) -> list[str]:
        """Just the matched skill names (used for job descriptions)."""
        names = set()
        for name, pat in self._patterns:
            if pat.search(text):
                names.add(name)
        return sorted(names)
