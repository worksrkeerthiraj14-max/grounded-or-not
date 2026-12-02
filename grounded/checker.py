from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from decimal import Decimal

# The first fixed paraphrase control retains 7/8 claim terms (0.875); 0.8
# leaves a small margin while rejecting low-coverage invented clauses.
MIN_CLAIM_COVERAGE = 0.8
MIN_SHARED_TERMS = 2

STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by",
    "for", "from", "has", "have", "if", "in", "into", "is", "it", "of", "on",
    "or", "our", "that", "the", "their", "there", "this", "to", "was", "were",
    "we", "will", "with", "you", "your",
    # These are compared as structured fact markers below, not topic words.
    "not", "no", "never", "must", "may", "can", "required", "have", "has",
    "all", "some", "any", "only", "none", "every", "each", "unless", "provided",
}
WORD_RE = re.compile(r"[a-z]+(?:'[a-z]+)?|\d+(?:\.\d+)?")
SENTENCE_RE = re.compile(r"(?<=[.!?])\s+|\n+")
NUMBER_RE = re.compile(
    r"(?P<currency>\$|\bUSD\b|\bEUR\b|\bGBP\b)?\s*"
    r"(?P<value>\d+(?:\.\d+)?)\s*"
    r"(?P<unit>days?|weeks?|months?|years?|hours?|minutes?|%|percent|"
    r"dollars?|euros?|pounds?)?", re.I
)
MODAL_GROUPS = {
    "obligation": re.compile(r"\bmust(?!\s+not)\b|\brequired\s+to\b|\bhave\s+to\b|\bhas\s+to\b", re.I),
    "permission": re.compile(r"\bmay(?!\s+not)\b|\bcan(?!not|\s+not)\b|\ballowed\s+to\b", re.I),
    "prohibition": re.compile(r"\bmust\s+not\b|\bcannot\b|\bcan\s+not\b|\bmay\s+not\b", re.I),
}
QUANTIFIERS = ("all", "some", "any", "only", "none", "every", "each")
CONDITIONS = ("only if", "unless", "if", "provided that")


@dataclass(frozen=True)
class Verdict:
    claim: str
    verdict: str
    reason: str
    evidence: str

    def as_dict(self) -> dict[str, str]:
        return asdict(self)


def _terms(text: str) -> set[str]:
    return {w for w in WORD_RE.findall(text.lower()) if w not in STOP_WORDS}


def split_claims(answer: str) -> list[str]:
    """Split into sentences and simple independent clauses; keep conditions intact."""
    claims: list[str] = []
    for sentence in SENTENCE_RE.split(answer.strip()):
        sentence = sentence.strip()
        if not sentence:
            continue
        # A clause after and/but is independent when it begins with a subject.
        parts = re.split(
            r"\s+(?:and|but)\s+(?=(?:we|you|customers?|support|refunds?|digital\s+items|the\s+order)\s+"
            r"(?:are|is|can|may|must|will|receive|require|include|contact|request|provide|offer|issue)\b)",
            sentence,
            flags=re.I,
        )
        claims.extend(part.strip(" ,") for part in parts if part.strip(" ,"))
    return claims


def _numbers(text: str) -> set[tuple[str, str]]:
    found: set[tuple[str, str]] = set()
    for match in NUMBER_RE.finditer(text):
        value = match.group("value")
        if value is None:
            continue
        currency = (match.group("currency") or "").lower()
        unit = (match.group("unit") or "").lower().rstrip("s")
        if currency:
            unit = {"$": "usd", "usd": "usd", "eur": "eur", "gbp": "gbp"}.get(currency, currency)
        if unit:
            unit = {"percent": "%", "dollar": "usd", "euro": "eur", "pound": "gbp"}.get(unit, unit)
        found.add((unit, format(Decimal(value).normalize(), "f")))
    return found


def _modal_groups(text: str) -> set[str]:
    return {group for group, pattern in MODAL_GROUPS.items() if pattern.search(text)}


def _markers(text: str, markers: tuple[str, ...]) -> set[str]:
    lowered = text.lower()
    return {marker for marker in markers if re.search(r"\b" + re.escape(marker) + r"\b", lowered)}


def _negated(text: str) -> bool:
    return bool(re.search(r"\b(?:not|no|never|cannot|can't|won't|isn't|aren't|doesn't|don't)\b|\bnon[- ]refundable\b", text, re.I))


def _best_evidence(claim: str, reference_sentences: list[str]) -> tuple[str, float, set[str]]:
    claim_terms = _terms(claim)
    best_sentence, best_coverage, best_shared = "", 0.0, set()
    for sentence in reference_sentences:
        shared = claim_terms & _terms(sentence)
        coverage = len(shared) / len(claim_terms) if claim_terms else 0.0
        if (coverage, len(shared)) > (best_coverage, len(best_shared)):
            best_sentence, best_coverage, best_shared = sentence, coverage, shared
    return best_sentence, best_coverage, best_shared


def _compare(claim: str, evidence: str) -> tuple[str, str]:
    # Numbers contradict only when both sides contain values in the same unit.
    claim_numbers, evidence_numbers = _numbers(claim), _numbers(evidence)
    for unit in {u for u, _ in claim_numbers} & {u for u, _ in evidence_numbers}:
        ref_values = {value for u, value in evidence_numbers if u == unit}
        claim_values = {value for u, value in claim_numbers if u == unit}
        if not claim_values <= ref_values:
            return "contradicted", f"{unit or 'number'} value {sorted(claim_values - ref_values)} differs from evidence."
    claim_units = {unit for unit, _ in claim_numbers}
    evidence_units = {unit for unit, _ in evidence_numbers}
    missing_units = claim_units - evidence_units
    if missing_units:
        return "not_in_reference", f"The evidence has no numeric value in claim unit(s) {sorted(missing_units)}."

    claim_modals, evidence_modals = _modal_groups(claim), _modal_groups(evidence)
    if claim_modals and evidence_modals and claim_modals != evidence_modals:
        return "contradicted", f"Modal group {sorted(claim_modals)} differs from {sorted(evidence_modals)}."

    for label, markers in (("quantifier", QUANTIFIERS), ("condition", CONDITIONS)):
        claimed, cited = _markers(claim, markers), _markers(evidence, markers)
        if claimed and cited and claimed != cited:
            return "contradicted", f"{label.capitalize()} {sorted(claimed)} differs from {sorted(cited)}."

    if _negated(claim) != _negated(evidence):
        return "contradicted", "Negation differs between the claim and its evidence."

    # An additional unit/value, modal, or marker absent from evidence is unbacked.
    if claim_numbers and not evidence_numbers:
        return "not_in_reference", "The claim includes a number, but the evidence has no value in that unit."
    if claim_modals and not evidence_modals:
        return "not_in_reference", "The claim adds a modal that the evidence does not state."
    for label, markers in (("quantifier", QUANTIFIERS), ("condition", CONDITIONS)):
        if _markers(claim, markers) - _markers(evidence, markers):
            return "not_in_reference", f"The claim adds a {label} not stated in the evidence."
    return "supported", "The extracted facts agree with the matched evidence."


def check_answer(reference: str, answer: str) -> list[Verdict]:
    sentences = [s.strip() for s in SENTENCE_RE.split(reference.strip()) if s.strip()]
    results = []
    for claim in split_claims(answer):
        evidence, coverage, shared = _best_evidence(claim, sentences)
        uncovered = sorted(_terms(claim) - shared)
        if not evidence or len(shared) < MIN_SHARED_TERMS or coverage < MIN_CLAIM_COVERAGE:
            reason = "No reference match; uncovered claim words: " + ", ".join(uncovered)
            results.append(Verdict(claim, "not_in_reference", reason, evidence))
            continue
        verdict, reason = _compare(claim, evidence)
        results.append(Verdict(claim, verdict, reason, evidence))
    return results
