# Simba — Employment Law AI Assistant

## Research Dossier

**Project:** conversational + agentic AI assistant for HR employment-law work
**Status:** Phase 0 — state-of-the-art research and requirements inputs
**Date:** 2026-12-03
**Owner:** (you)

## Why this dossier exists

The product question is not "can an LLM answer HR questions." It can, badly and
confidently. The product question is: *what would make an HR generalist trust a
machine with employment-law work, and what has to be true operationally for that
trust to survive an audit, a termination, or a lawsuit?*

This dossier answers that from four directions — competitors, academic evidence,
MBA/curriculum content models, and open-source building blocks — and converts
each finding into a requirement or an explicit open question.

## Read in this order

| File | What it settles |
|---|---|
| `01-competitive-landscape.md` | Who sells what, to whom, with which architecture, and where the gaps are |
| `02-academic-literature.md` | What is measured, what is known about accuracy/failure, and what benchmark we must build |
| `03-mba-curriculum-and-textbooks.md` | The content model MBA programs teach, mapped to a knowledge schema |
| `04-open-source-and-reference-architectures.md` | What we can reuse instead of build, and the reference architecture |
| `05-regulatory-landscape.md` | The compliance surface the product itself must satisfy (not just advise on) |
| `06-core-requirements.md` | Personas, jobs, functional/non-functional requirements, agentic action tiers |
| `07-infrastructure-and-middleware.md` | Free-first stack, API middleware, data model, security, scaling |
| `08-evaluation-and-benchmarking.md` | How we prove accuracy and action safety, and what "good" means numerically |
| `09-roadmap-and-risks.md` | Phased build plan, risk register, decisions needed |
| `10-smb-segment.md` | Segment definition for 1–500 employees and what it changes |

## Code

The benchmark lives outside `research/`:

- `bench/` — ELAB-MVP harness, 37-item seed set, scorers, tests
- `docs/lean/BML-PLAN.md` — build-measure-learn hypotheses and experiments

## Evidence standard

Every externally sourced claim carries a numbered citation resolved in each
file's `Sources:` block. Vendor pages are labelled **vendor-published** — they
are evidence of positioning and feature claims, not of accuracy or efficacy.
Independent measurements (Stanford RegLab, peer-reviewed work, court records)
are labelled as such. Where no source exists, the text says so or the claim is
marked `[unverified]`.

## The one-paragraph thesis

The market has split into (a) compliance-content businesses that own
multi-state law and document templates but treat AI as a merge/drafting
convenience, (b) general legal-AI platforms that are strong at reasoning over
documents but do not own employment-law content or HR workflow, and (c) HRIS
vendors bolting assistants onto their own data. Nobody credibly owns the
intersection — *cited multi-state employment-law answers plus executed
follow-through work, for a non-lawyer, with auditable provenance* — and nobody
publishes independent accuracy evidence. That intersection, plus a public
evaluation harness, is the wedge.
