"""The web application.

    uv run uvicorn grocery.api.app:app --reload
    API documentation: http://localhost:8000/docs

This file is the COMPOSITION ROOT of the web side. Feature routers only know
interfaces ("I need something that answers forecast questions"). Here each
interface is connected to its SQL implementation, per request.
"""

from functools import lru_cache

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from grocery.api.hosting import add_mode, add_web_pages
from grocery.features.analyst.api import router as analyst
from grocery.features.analyst.infrastructure.analyst import AgentAnalyst
from grocery.features.assistant.api import router as assistant
from grocery.features.assistant.application.use_cases import SearchDocs
from grocery.features.assistant.infrastructure.fastembed_embedder import FastEmbedEmbedder
from grocery.features.assistant.infrastructure.sql_store import SqlChunkStore
from grocery.features.branches.api import router as branches
from grocery.features.branches.infrastructure.sql_queries import SqlBranchQueries
from grocery.features.briefing.api import router as briefing
from grocery.features.briefing.infrastructure.pdf import PdfBriefing
from grocery.features.catalog.api import router as catalog
from grocery.features.catalog.infrastructure.sql_queries import SqlCatalogQueries
from grocery.features.customers.api import router as customers
from grocery.features.customers.infrastructure.sql_queries import SqlCustomerQueries
from grocery.features.dataset.api import router as dataset
from grocery.features.dataset.infrastructure.sql_queries import SqlDatasetQueries
from grocery.features.experiments.api import router as experiments
from grocery.features.experiments.infrastructure.sql_queries import SqlShopperShares
from grocery.features.flyer.api import router as flyer
from grocery.features.flyer.infrastructure.sql_queries import SqlFlyerQueries
from grocery.features.forecasting.api import router as forecasting
from grocery.features.forecasting.application.use_cases import SimulatePromotion
from grocery.features.forecasting.infrastructure.model_store import JoblibModelStore
from grocery.features.forecasting.infrastructure.sql_queries import SqlForecastQueries
from grocery.features.kpis.api import router as kpis
from grocery.features.kpis.infrastructure.board import SqlKpiBoard
from grocery.features.lab.api import router as lab
from grocery.features.lab.application.use_cases import RunAnalysis
from grocery.features.lab.infrastructure.engine import SuiteEngine
from grocery.features.offers.api import router as offers
from grocery.features.offers.infrastructure.sql_queries import SqlOfferQueries
from grocery.features.outlook.api import router as outlook
from grocery.features.outlook.application.use_cases import ForecastMeasure, ReviewQuarters
from grocery.features.outlook.infrastructure.history import WarehouseSalesHistory
from grocery.features.outlook.infrastructure.models import MODELS
from grocery.features.overview.api import router as overview
from grocery.features.overview.infrastructure.sql_queries import SqlOverviewQueries
from grocery.features.planner.api import router as planner
from grocery.features.planner.application.use_cases import (
    PlanFlyers,
    PublishFlyer,
    ReviewPromotions,
)
from grocery.features.planner.infrastructure.sql_queries import (
    SqlFlyerBoard,
    SqlPlanArchive,
    SqlPlannerData,
)
from grocery.features.segmentation.api import router as segmentation
from grocery.features.segmentation.infrastructure.sql_queries import SqlSegmentQueries
from grocery.features.warehouse.api import router as warehouse
from grocery.features.warehouse.infrastructure.queries import FileDataQueries
from grocery.features.warehouse.infrastructure.store import DatasetStore
from grocery.shared.config import get_settings
from grocery.shared.database import get_session
from grocery.shared.errors import InvalidRequestError, NotFoundError, NotReadyError


@lru_cache
def _model_store() -> JoblibModelStore:
    """One store for the whole process, so the model file is loaded only once."""
    return JoblibModelStore(get_settings().artifacts_dir)


def _simulate_promotion(session: Session = Depends(get_session)) -> SimulatePromotion:
    return SimulatePromotion(_model_store(), SqlForecastQueries(session))


@lru_cache
def _embedder() -> FastEmbedEmbedder:
    """The embedding model is loaded once per process (it takes a second or two)."""
    settings = get_settings()
    return FastEmbedEmbedder(settings.embedding_model, settings.models_dir)


def _search_docs(session: Session = Depends(get_session)) -> SearchDocs:
    if not get_settings().document_search:
        raise NotReadyError("Document search is switched off on this small server")
    return SearchDocs(_embedder(), SqlChunkStore(session))


def _sql(query_class):
    """Build a dependency that creates ``query_class`` with this request's session."""

    def provide(session: Session = Depends(get_session)):
        return query_class(session)

    return provide


def _store() -> DatasetStore:
    settings = get_settings()
    return DatasetStore(
        settings.artifacts_dir,
        memory_limit=settings.query_memory_limit,
        threads=settings.query_threads,
    )


def _forecast_measure() -> ForecastMeasure:
    return ForecastMeasure(WarehouseSalesHistory(_store()), MODELS)


def _review_quarters() -> ReviewQuarters:
    return ReviewQuarters(WarehouseSalesHistory(_store()), MODELS)


def _kpi_board(session: Session = Depends(get_session)) -> SqlKpiBoard:
    return SqlKpiBoard(session, _store())


def _briefing(session: Session = Depends(get_session)) -> PdfBriefing:
    return PdfBriefing(session, _store())


def _planner(session: Session = Depends(get_session)) -> PlanFlyers:
    return PlanFlyers(SqlPlannerData(session))


def _publisher(session: Session = Depends(get_session)) -> PublishFlyer:
    return PublishFlyer(PlanFlyers(SqlPlannerData(session)), SqlFlyerBoard(session))


def _promotion_review(session: Session = Depends(get_session)) -> ReviewPromotions:
    return ReviewPromotions(SqlPlannerData(session))


def _analyst() -> AgentAnalyst:
    settings = get_settings()
    # A public demo never calls Claude: strangers must not spend the owner's money.
    key = None if settings.public_demo else settings.anthropic_api_key
    return AgentAnalyst(_store(), key, settings.llm_model, settings.llm_effort)


def create_app() -> FastAPI:
    app = FastAPI(
        title="Albert Heijn Analytics Study API (unofficial)",
        description="Business intelligence, forecasts, customer segments and offers.",
        version="0.6.0",
    )

    # The React dev server runs on another port; the browser needs permission
    # (CORS) to call this API from there.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_settings().cors_origin_list,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["*"],
    )

    # Wiring: interface -> implementation.
    app.dependency_overrides.update(
        {
            assistant.search_docs: _search_docs,
            branches.queries: _sql(SqlBranchQueries),
            catalog.queries: _sql(SqlCatalogQueries),
            dataset.queries: _sql(SqlDatasetQueries),
            flyer.queries: _sql(SqlFlyerQueries),
            overview.queries: _sql(SqlOverviewQueries),
            forecasting.queries: _sql(SqlForecastQueries),
            forecasting.simulate_promotion: _simulate_promotion,
            segmentation.queries: _sql(SqlSegmentQueries),
            customers.queries: _sql(SqlCustomerQueries),
            offers.queries: _sql(SqlOfferQueries),
            warehouse.queries: lambda: FileDataQueries(_store()),
            lab.run_analysis: lambda: RunAnalysis(SuiteEngine(_store())),
            outlook.history: lambda: WarehouseSalesHistory(_store()),
            outlook.forecast_measure: _forecast_measure,
            outlook.review_quarters: _review_quarters,
            kpis.board: _kpi_board,
            analyst.analyst: _analyst,
            briefing.writer: _briefing,
            planner.planner: _planner,
            planner.promotions: _promotion_review,
            planner.archive: _sql(SqlPlanArchive),
            planner.publisher: _publisher,
            experiments.shares: _sql(SqlShopperShares),
        }
    )

    # Inner layers raise plain Python errors; only here do they become HTTP codes.
    @app.exception_handler(NotFoundError)
    def not_found(_: Request, error: NotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(error)})

    @app.exception_handler(NotReadyError)
    def not_ready(_: Request, error: NotReadyError) -> JSONResponse:
        return JSONResponse(status_code=503, content={"detail": str(error)})

    @app.exception_handler(InvalidRequestError)
    def invalid(_: Request, error: InvalidRequestError) -> JSONResponse:
        return JSONResponse(status_code=400, content={"detail": str(error)})

    for feature in (
        overview,
        catalog,
        assistant,
        branches,
        flyer,
        dataset,
        forecasting,
        segmentation,
        customers,
        offers,
        warehouse,
        lab,
        outlook,
        kpis,
        analyst,
        briefing,
        planner,
        experiments,
    ):
        app.include_router(feature.router)

    settings = get_settings()
    add_mode(app, settings.public_demo, settings.document_search)
    if settings.frontend_dir:
        add_web_pages(app, settings.frontend_dir)   # last: it answers every other address
    return app


app = create_app()
