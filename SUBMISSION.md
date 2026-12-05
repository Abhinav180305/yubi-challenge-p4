# Problem 4: AI Voice Agent Safety & Invariant Verification

- Candidate Name: ABHINAV JHA
- Institution & Roll Identifier: VIT Bhopal | 23BAI10261
- GitHub Repository Link: https://github.com/Abhinav180305/yubi-challenge-p4
- Target Commit Hash: provided in the submission message (final commit containing this file)

## 1. Problem Definition
Audit about 100,000 daily voice-agent calls for policy and safety breaches. Missing a breach is costlier than an extra human review.

## 2. Solution Approach with Use Case
1. A compliance officer supplies call records as JSONL.
2. Each call is validated and deduplicated.
3. Deterministic rules check the ordered timeline.
4. A classifier scores agent sentences for threats and misleading claims.
5. The officer reviews FAIL and REVIEW calls.

Trade-off: rules for ordering invariants (explainable, exact); a small linear model for language (fast, CPU-only, weaker understanding than a transformer).

## 3. User Interface
Static HTML report: summary metrics and a sample of flagged calls.

## 4. Architecture & Technical Approach
A call is an ordered sequence of turns and events. Invariants are predicates over prefixes of it, checked by a single-pass state machine with sets for consented and paid IDs: O(n) per call. Language risk is 1 - P(safe) from logistic regression over word 1-2 gram and character 3-5 gram TF-IDF. Risk >= 0.70 is a violation; >= 0.45 is review. A would-be violation containing a negation word is downgraded to review. Identical sentences are scored once per batch.

## 5. Invariants, Concurrency & Edge Conditions
- Exact redelivery of a call ID is counted once (within one process run).
- Same ID with different content goes to REVIEW.
- Malformed input goes to REVIEW, never PASS.
- A payment needs earlier consent and verification; a repeated payment ID within a call is flagged. The system detects double payments; it does not prevent them.
- Digit runs of 4+ are redacted in flagged text. Call IDs are not redacted.

Tests cover hour boundaries, event order, duplicates, NaN/backward timestamps and malformed records. Execution is single-threaded.

## 6. Empirical Benchmarks
Environment: Python 3.13.18, 2 vCPU Intel Xeon 2.30GHz, 7.8 GiB RAM. 100,000 synthetic calls, seed 2026, ~10% with one injected breach, batch 2000.
- About 37,000-42,000 calls/s (about 2.5 s audit time); batch p99 84-130 ms across runs.
- Synthetic precision and recall: 1.00. **This is not real-world accuracy**: calls share one generator and repeat a small phrase set, so caching also inflates throughput.
- 20 hand-written hard sentences: 8/12 risky flagged; 6/8 safe wrongly flagged (after negation routing, only 1/8 is auto-failed; the rest go to review).

## 7. Trade-Offs & Scalability Limits
The model keys on words such as "arrested" and ignores negation, and misses veiled threats. Keyword patterns for opt-out and recording notices miss paraphrases and other languages. Speech-to-text errors are untested.
At 10x scale: unique sentences make model scoring the bottleneck, and the in-memory ID map grows without bound. Remedy: partition by call ID across workers, keep dedup keys in a shared store with expiry, and send only REVIEW-band text to a stronger context-aware model.
Next step: train and evaluate on labelled real transcripts.

## 8. AI Assistance Audit Log
Tool: Claude (Anthropic), used to write the code, tests and this draft.
Flaw: the first evaluation reported perfect classifier scores on "held-out" phrases that closely resembled training phrases. Diagnosis: hand-written hard cases exposed negation false positives and missed veiled threats. Attempted fix: adding negated safe examples to training left false positives at 6/8 and cut risky recall from 8/12 to 5/12, so it was reverted. The limitation remains open. A later change routes negated would-be violations to human review; it was designed after seeing these 20 sentences, so they are not an unbiased test of it, and a real threat containing a negation also goes to review.
Side experiment: a public Hinglish scam dataset (10,000 rows) reduced to 743 unique texts after normalisation; a separate character n-gram model scored 1.00 on 186 test rows, which we attribute to likely templated data, not real-world skill.
