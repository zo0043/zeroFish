from __future__ import annotations

from enum import Enum


class EventKind(str, Enum):
    POLICY = "policy"
    GEOPOLITICAL = "geopolitical"
    COMPOSITE = "composite"


class EventStatus(str, Enum):
    DETECTED = "detected"
    TRIAGED = "triaged"
    ACTIVE = "active"
    MONITORING = "monitoring"
    REPLAY_REQUIRED = "replay_required"
    FROZEN = "frozen"
    ARCHIVED = "archived"


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class UncertaintyLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Horizon(str, Enum):
    T1D = "T1D"
    T3D = "T3D"
    T2W = "T2W"
    T1M = "T1M"


class OutputMode(str, Enum):
    RESEARCH = "research"
    INVESTMENT_COMMITTEE = "investment_committee"
    RISK_CONTROL = "risk_control"


class AdviceType(str, Enum):
    OPPORTUNITY = "opportunity"
    DEFENSE = "defense"
    WATCH = "watch"
    ABSTAIN = "abstain"


class ReviewStatus(str, Enum):
    DRAFT = "draft"
    REVIEW_REQUIRED = "review_required"
    APPROVED = "approved"
    REJECTED = "rejected"


class BranchKind(str, Enum):
    BASE = "base"
    ESCALATION = "escalation"
    DEESCALATION = "deescalation"
    DELAYED = "delayed"
    SECONDARY_SHOCK = "secondary_shock"
    TAIL = "tail"


class AssetClass(str, Enum):
    RATES = "rates"
    FX = "fx"
    EQUITY = "equity"
    COMMODITY = "commodity"
    GOLD = "gold"
    CREDIT = "credit"
    REGIONAL_RISK_ASSET = "regional_risk_asset"


class OperationStatus(str, Enum):
    ACCEPTED = "accepted"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class EvidenceSourceType(str, Enum):
    OFFICIAL = "official"
    NEWS = "news"
    SOCIAL = "social"
    MARKET_TICK = "market_tick"
    RESEARCH = "research"
    MANUAL_INPUT = "manual_input"


class EvidenceRiskFlag(str, Enum):
    NORMAL = "normal"
    HIGH_NOISE = "high_noise"
    RESTRICTED = "restricted"


class EvidenceClaimType(str, Enum):
    SUPPORTING = "supporting"
    COUNTER = "counter"
    UNVERIFIED = "unverified"
    RETRACTED = "retracted"
    CONTEXTUAL = "contextual"


class EvidenceSubjectType(str, Enum):
    EVENT = "event"
    ACTOR = "actor"
    ASSET = "asset"
    NARRATIVE = "narrative"
    SUPPLY_CHAIN = "supply_chain"


class EvidenceRelationType(str, Enum):
    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"
    SUPERSEDES = "supersedes"
    DUPLICATES = "duplicates"


class MacroRegime(str, Enum):
    DISINFLATION = "disinflation"
    STAGFLATION_RISK = "stagflation_risk"
    GROWTH_SCARE = "growth_scare"
    POLICY_EASING = "policy_easing"
    POLICY_TIGHTENING = "policy_tightening"
    UNKNOWN = "unknown"


class PricingStateHint(str, Enum):
    UNPRICED = "unpriced"
    PARTIALLY_PRICED = "partially_priced"
    PRICED = "priced"
    OVERPRICED = "overpriced"
    UNKNOWN = "unknown"


class OutboxEventType(str, Enum):
    EVENT_CREATED = "event.created"
    EVENT_VERSION_CREATED = "event.version.created"
    EVENT_STATE_CHANGED = "event.state.changed"
    BRANCH_UPDATED = "branch.updated"
    EVENT_AUDIT_LOGGED = "event.audit.logged"
    GROUP_REACTION_CREATED = "group.reaction.created"
    PRICING_ASSESSMENT_CREATED = "pricing.assessment.created"
    ADVICE_REVIEW_CHANGED = "advice.review.changed"
    OPERATION_PROGRESS = "operation.progress"
    OPERATION_COMPLETED = "operation.completed"
