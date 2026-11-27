"""HTTP endpoints of the flyer planner."""

from fastapi import APIRouter, Depends, Response

from grocery.features.planner.api.schemas import (
    OptionsOut,
    PlanOut,
    PublishedFlyerOut,
    ReviewOut,
    SavedPlanOut,
    SavePlanIn,
    SettingsIn,
)
from grocery.features.planner.application.ports import PlanArchive
from grocery.features.planner.application.use_cases import (
    PlanFlyers,
    PublishFlyer,
    ReviewPromotions,
)
from grocery.features.planner.domain.planning import Ban, Pin, Settings

router = APIRouter(prefix="/api/planner", tags=["flyer planner"])


def planner() -> PlanFlyers:
    """Placeholder. The real implementation is plugged in by grocery/api/app.py."""
    raise NotImplementedError


def promotions() -> ReviewPromotions:
    raise NotImplementedError


def publisher() -> PublishFlyer:
    raise NotImplementedError


def archive() -> PlanArchive:
    raise NotImplementedError


def _settings(body: SettingsIn) -> Settings:
    values = body.model_dump()
    values["pins"] = tuple(Pin(**p) for p in values["pins"])
    values["bans"] = tuple(Ban(**b) for b in values["bans"])
    values["event_lifts"] = {k: min(max(v, 0.0), 1.0) for k, v in values["event_lifts"].items()}
    return Settings(**values)


@router.get("/options", response_model=OptionsOut)
def options(p: PlanFlyers = Depends(planner)):
    """Weeks that can be planned, default settings, forecast accuracy and the year's events."""
    out = p.options()
    defaults = out["defaults"]
    out["defaults"] = SettingsIn.model_validate(defaults, from_attributes=True)
    return out


@router.post("/plan", response_model=PlanOut)
def plan(body: SettingsIn, p: PlanFlyers = Depends(planner)):
    """Draft the next flyers with these settings. Nothing is saved."""
    return p.plan(_settings(body))


@router.get("/promotions", response_model=ReviewOut)
def past_promotions(review: ReviewPromotions = Depends(promotions)):
    """What the promotions in the sales history did: uplift, dip, cannibalisation, margin."""
    return review.execute()


@router.get("/published", response_model=PublishedFlyerOut | None)
def published(p: PublishFlyer = Depends(publisher)):
    """The draft published for next week, or null when shoppers see the standard flyer."""
    return p.current()


@router.post("/published", response_model=PublishedFlyerOut, status_code=201)
def publish(body: SettingsIn, p: PublishFlyer = Depends(publisher)):
    """Show the next week of this draft on the shopper flyer. Prices are recalculated here."""
    return p.execute(_settings(body))


@router.delete("/published", status_code=204)
def withdraw(p: PublishFlyer = Depends(publisher)):
    """Go back to the standard flyer."""
    p.withdraw()
    return Response(status_code=204)


@router.get("/plans", response_model=list[SavedPlanOut])
def saved_plans(store: PlanArchive = Depends(archive)):
    """Plans kept earlier, newest first."""
    return store.list()


@router.post("/plans", response_model=SavedPlanOut, status_code=201)
def save_plan(
    body: SavePlanIn,
    p: PlanFlyers = Depends(planner),
    store: PlanArchive = Depends(archive),
):
    """Keep a plan: its settings and the totals it gives now."""
    totals = p.plan(_settings(body.settings))["totals"]
    return store.add(body.name, body.settings.model_dump(mode="json"), totals)


@router.delete("/plans/{plan_id}", status_code=204)
def delete_plan(plan_id: int, store: PlanArchive = Depends(archive)):
    store.remove(plan_id)
    return Response(status_code=204)
