# YUJ STUDIO V2.0 — AI Marketing Intelligence & Self-Improving Automation Architecture

## 1. System Overview & Integration
The AI Marketing Intelligence subsystem extends YUJ STUDIO's existing multi-tenant FastAPI, PostgreSQL/RLS, and ARQ scheduler architecture without disconnecting AI from real publishing governance:
- **Strict Brand & Workspace Isolation**: Every strategy, editorial plan, brief, quality score, competitor benchmark, recommendation, and assistant log belongs to a `workspace_id` and `brand_id`, protected by session RBAC + `BrandPermission` checks and PostgreSQL Row-Level Security (`0006_ai_intelligence_v3`).
- **Human-in-the-Loop Guarantee**: AI scoring, briefs, recommendations, and the AI Assistant never bypass `ApprovalService.assert_publish_allowed()` or `Brand.approval_required`.

## 2. Database Models (Added in Migration `0006_ai_intelligence_v3`)
- **`brand_profiles` extensions**: `positioning`, `customer_personas_json`, `marketing_objectives_json`, `geographic_market`, `content_preferences_json`, `automation_level` (1–4), `automation_policy_json` (`min_quality_score`, `allowed_platforms`, `daily_post_cap`, `require_human_strategy_approval`).
- **`marketing_strategies` & `editorial_plans` extensions**: `strategy_spec_json` (10-part actionable strategy specification), `approved_by_user_id`, `approved_at`, `brand_id`, `strategy_id`, `status`.
- **`creative_briefs` extensions**: `creative_spec_json` (composition, palette, typography, image prompt, carousel/video storyboard, thumbnail concept, platform dimensions, guideline evaluation).
- **`competitor_benchmarks`**: Tenant- and brand-isolated benchmark records (`official_api` or `operator_observed`, zero unauthorized scraping).
- **`strategy_recommendations`**: Persisted self-improving recommendations with `evidence_json`, `confidence_level`, and explicit `pending | applied | dismissed` operator audit workflow.
- **`assistant_interactions`**: Audited prompt/intent/action history with estimated token usage.

## 3. AI Provider & Prompt Configuration
- **Provider**: Google Gemini Interactions API (`https://generativelanguage.googleapis.com/v1beta/interactions`), model `gemini-4-hydrogen` (configured via `GEMINI_API_KEY`).
- **Prompt Isolation (`MarketingIntelligenceService._brand_system_prompt`)**: Grounded strictly in the target brand's identity, positioning, personas, geographic market, voice, tone, pillars, USPs, guidelines, preferred language, and `content_restrictions`.
- **Resilient Offline / Unconfigured Fallback**: When `GEMINI_API_KEY` is absent or upstream calls fail/timeout, deterministic brand-grounded synthesis provides structured strategies, multi-style/multi-language copy, and creative briefs without fabricated metrics or generic AI clichés.

## 4. Analytics Feedback Loop & Confidence Calibration
- `compute_learning_summary()` ingests real `InsightsSnapshot` rows linked to published `PublishJob`s and labels output reliability via `confidence_level`:
  - `insufficient` (<2 observed posts), `low` (2–4), `moderate` (5–11), `high` (>=12), plus explicit `data_limitations`.
- **Non-Causal Framing**: All insights carry `CAUSAL_DISCLAIMER` ("Observed insights reflect descriptive historical correlations across available samples and do not establish causal proof.") and never invent guaranteed reach or engagement numbers.
- **Self-Improving Loop (`IntelligenceAutomationService`)**: Produces categorized recommendations (`format_increase`, `format_reduce`, `creative_approach`, `topic_explore`, `posting_time`, `campaign_optimization`) requiring human `apply` or `dismiss` actions.

## 5. Automation Levels (1–4), Rate Limits & Cost Controls
- **Level 1 (`AI Assistance`)**: Advisory outputs only.
- **Level 2 (`AI Content Production`, default)**: Generates strategies, plans, copy, and briefs as unapproved drafts.
- **Level 3 (`Approved Automation`)**: `/api/v1/intelligence/automation/run` schedules *only* `APPROVED` items meeting `min_quality_score` up to `daily_post_cap`.
- **Level 4 (`Controlled Optimization`)**: Synthesizes performance-backed strategy change recommendations requiring human sign-off (`require_human_strategy_approval=True`).
- **Cost & Rate Controls**: Protected by Redis-backed `ai_limiter` (`AuthService`), monthly `ai_generations` quota checks (`BillingService.check_quota`), and token estimation persisted in `assistant_interactions` & `usage_records`.

## 6. Known Limitations
1. When `GEMINI_API_KEY` is unconfigured or unavailable, generation uses deterministic template synthesis rather than LLM reasoning.
2. Competitor intelligence avoids unauthorized scraping and relies on operator-entered public observations unless official API tokens/permissions are supplied.
3. Video/Reel rendering requires an external Engine15 renderer (`RENDERER_BASE_URL`); without it, script/storyboard briefs and Pillow image/carousel/thumbnail rendering remain available while video rendering is explicitly marked unconfigured.
4. Statistical learning confidence remains `insufficient` until at least 2 published posts have synced Insights snapshots.
