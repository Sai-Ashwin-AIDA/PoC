"""Dormant B2 campaign composition. No route, operational root or automatic path."""

from .local_agent_v2_policy import AggregateBudget
from .local_agent_v2_validation import require


def create_campaign(store, campaign_id, fence, *, frozen, ceilings, evaluation_reserves):
    require(type(fence) is str and bool(fence), "Explicit private owner fence required.")
    budget = AggregateBudget(ceilings, evaluation_reserves=evaluation_reserves)
    return store.create(campaign_id, fence, frozen, budget)
