from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from app.domain.enums import Horizon
from app.infrastructure.db.repositories.group_templates import GroupTemplateRepository


@dataclass(frozen=True, slots=True)
class GroupTemplateSeed:
    group_code: str
    name: str
    objective: str
    risk_preference: str
    information_access: str
    reaction_lag: Horizon
    constraints: tuple[str, ...]
    error_patterns: tuple[str, ...]
    amplifier_role: str | None
    template_version: int = 1
    is_active: bool = True


@dataclass(frozen=True, slots=True)
class GroupTemplateSeedResult:
    created: int
    updated: int


GROUP_TEMPLATE_SEEDS: tuple[GroupTemplateSeed, ...] = (
    GroupTemplateSeed(
        group_code="policy_regulators",
        name="Policy / regulators",
        objective="Stabilize financial conditions and preserve policy credibility.",
        risk_preference="very_low",
        information_access="official channels and privileged supervisory data",
        reaction_lag=Horizon.T1D,
        constraints=("committee process", "communication discipline"),
        error_patterns=("signal lag", "credibility overhang"),
        amplifier_role="anchors macro narrative",
    ),
    GroupTemplateSeed(
        group_code="macro_fast_money",
        name="Macro fast money",
        objective="Capture repricing speed across rates, FX, and index beta.",
        risk_preference="high",
        information_access="cross-asset flow and intraday macro signals",
        reaction_lag=Horizon.T1D,
        constraints=("tight stop discipline", "crowding sensitivity"),
        error_patterns=("overshoot on momentum", "crowded reversal"),
        amplifier_role="accelerates first repricing wave",
    ),
    GroupTemplateSeed(
        group_code="long_only_allocators",
        name="Long-only allocators",
        objective="Protect medium-term portfolio allocations without over-trading noise.",
        risk_preference="medium",
        information_access="research, policy interpretation, allocator networks",
        reaction_lag=Horizon.T3D,
        constraints=("committee approval", "tracking error budget"),
        error_patterns=("slow adaptation", "benchmark anchoring"),
        amplifier_role="sets medium-horizon capital rotation",
    ),
    GroupTemplateSeed(
        group_code="cta_quant_trend",
        name="CTA / quant / trend",
        objective="Exploit realized trend persistence and volatility regime shifts.",
        risk_preference="rule_based",
        information_access="price action, volatility, model state transitions",
        reaction_lag=Horizon.T1D,
        constraints=("model thresholds", "position limits"),
        error_patterns=("whipsaw", "late reversal recognition"),
        amplifier_role="mechanically reinforces trend extension",
    ),
    GroupTemplateSeed(
        group_code="market_makers",
        name="Market makers / liquidity providers",
        objective="Manage inventory risk while preserving market quality.",
        risk_preference="low_intraday",
        information_access="order flow, dealer inventory, client inquiry patterns",
        reaction_lag=Horizon.T1D,
        constraints=("inventory cap", "balance sheet usage"),
        error_patterns=("liquidity pullback", "spread over-widening"),
        amplifier_role="translates uncertainty into liquidity conditions",
    ),
    GroupTemplateSeed(
        group_code="corporate_hedgers",
        name="Corporate hedgers / real economy",
        objective="Reduce operational earnings volatility and input-cost uncertainty.",
        risk_preference="defensive",
        information_access="procurement plans, financing schedules, customer demand",
        reaction_lag=Horizon.T2W,
        constraints=("hedge accounting", "board policy"),
        error_patterns=("under-hedging", "reaction lag to shock persistence"),
        amplifier_role="creates slower but sticky hedge demand",
    ),
    GroupTemplateSeed(
        group_code="media_sellside",
        name="Media / sell-side / information intermediaries",
        objective="Frame the narrative and distribute interpreted signal quickly.",
        risk_preference="narrative_sensitive",
        information_access="official briefings, channel checks, market chatter",
        reaction_lag=Horizon.T1D,
        constraints=("verification threshold", "distribution incentives"),
        error_patterns=("headline oversimplification", "consensus lock-in"),
        amplifier_role="amplifies and standardizes the dominant narrative",
    ),
    GroupTemplateSeed(
        group_code="retail_social",
        name="Retail / social sentiment",
        objective="Chase salient narratives and asymmetric payoff stories.",
        risk_preference="very_high",
        information_access="social feeds, influencers, public market tape",
        reaction_lag=Horizon.T3D,
        constraints=("fragmented capital", "limited information quality"),
        error_patterns=("recency bias", "reflexive overreaction"),
        amplifier_role="extends tail moves through sentiment feedback",
    ),
)


async def seed_group_templates(
    repository: GroupTemplateRepository,
    seeds: Iterable[GroupTemplateSeed] = GROUP_TEMPLATE_SEEDS,
) -> GroupTemplateSeedResult:
    created = 0
    updated = 0
    for seed in seeds:
        result = await repository.upsert(
            group_code=seed.group_code,
            name=seed.name,
            objective=seed.objective,
            risk_preference=seed.risk_preference,
            information_access=seed.information_access,
            reaction_lag=seed.reaction_lag,
            constraints=seed.constraints,
            error_patterns=seed.error_patterns,
            amplifier_role=seed.amplifier_role,
            template_version=seed.template_version,
            is_active=seed.is_active,
        )
        if result.created:
            created += 1
        else:
            updated += 1
    return GroupTemplateSeedResult(created=created, updated=updated)
