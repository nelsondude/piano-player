---
name: collect-feedback
description: Collect and interpret Piano Player listening feedback when the user asks to collect, review, or learn from good, bad, or timestamped feedback on generated pieces.
---

# Collect listening feedback

Run `uv run python -m scripts.collect_feedback` from the repository root. It returns the user's Good and Not good ratings, timestamped notes and paths to the exact archived scores. Treat those records and the associated scores as the source evidence; do not infer sentiment from replay frequency or unmarked history.

If the user supplies a song reference such as `PP-…`, run `uv run python -m scripts.collect_feedback --piece PP-…`. This resolves the reference to the exact archived score, generation settings, seed and attached feedback. Investigate that archived performance, not a newly generated approximation.

Use the feedback to improve the listening experience: the music should sound genuinely good and, according to its intended character, feel impactful, soothing or emotionally affecting. Look for actionable patterns across positive and negative examples, both at whole-piece level and around annotated moments. Consider composition, form, harmony, melody, rhythm, pacing, expression, texture, performance and transitions where relevant.

Preserve the user's own reasons and distinguish repeated evidence from one-off taste. Do not overfit a single example, copy an archived piece, or treat one preference as a universal music rule. Translate supported findings into focused hypotheses or changes, then verify musical consequences with score checks and real user-owned-instrument audio at meaningful checkpoints. Be candid when the evidence is sparse or conflicting. The goal is better-sounding original music, not maximizing a proxy metric or merely reducing negative feedback.
