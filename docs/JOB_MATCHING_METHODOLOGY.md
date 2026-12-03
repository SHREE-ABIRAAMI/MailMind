# Job Matching & Ranking Methodology (Phase 3)

## Overview

MailMind's Phase 3 matching engine ranks discovered job listings against the candidate's editable profile using a transparent, deterministic multi-factor scoring formula (`0.0` to `100.0`).

> **Important Semantic Constraint:** The relevance score quantifies **profile-to-listing alignment**, **not** the probability of being shortlisted, interviewed, or hired.

## Documented Factor Weights (Sum = 1.00)

| Factor | Weight | Rationale & Computation |
|---|---|---|
| **Skill Overlap** | `0.40` | Primary signal for technical eligibility. Mandatory skills carry weight `1.0`, preferred ("nice-to-have") skills carry weight `0.5`, matched using canonical aliases (`postgres` ↔ `PostgreSQL`, `k8s` ↔ `Kubernetes`) and `RapidFuzz` (`>= 92`). If a listing has zero recognized skill tokens, falls back strictly to text TF-IDF overlap (capped at `0.65`) so unrelated domains do not receive inflated base scores. |
| **Role & Content Similarity** | `0.25` | Captures title and domain alignment beyond exact skill tags: `0.55 * RapidFuzz(target_roles, job.title)` + `0.45 * TF-IDF cosine_similarity(profile_corpus, job_corpus)`. |
| **Experience Compatibility** | `0.15` | Compares candidate years & level against extracted min/max years or seniority level (`1.0` when met, `0.70` within 1 year, `0.45`–`0.20` when significantly under, `0.75` neutral when unspecified). |
| **Location & Work Mode** | `0.10` | Evaluates alignment between `preferred_work_modes` (`remote`/`hybrid`/`onsite`) and `preferred_locations` (recognizing `Worldwide`/`Anywhere` remote listings when `remote` is preferred). |
| **Employment & Education** | `0.10` | Equal `0.05` weight for employment type alignment (`full_time`, `internship`, `contract`) and `0.05` weight for degree compatibility (`bachelor`/`master`/`phd`, neutral `0.85` when unspecified). |

## Evaluation Results

Benchmark metrics stored in `ml_artifacts/job_matching_eval.json`:
- **JD Skill Extraction:** Precision `1.0`, Recall `1.0`, F1 `1.0`, Mandatory/Preferred split accuracy `1.0` across labeled benchmark JDs.
- **Ranking Relevance:** `NDCG@4 = 1.0` across ideal/good/partial/poor ground-truth pairs.

