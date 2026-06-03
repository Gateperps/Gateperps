"""Shared singleton service instances so all blueprints share gateway state."""
from app.services.market_data import MarketDataService
from app.services.venue_router import VenueRouter
from app.services.order_gateway import OrderGateway
from app.services.liq_defense import LiqDefense
from app.services.strategy_composer import StrategyComposer

market = MarketDataService()
router = VenueRouter()
gateway = OrderGateway(market_data=market, router=router)
defense = LiqDefense(market_data=market)
composer = StrategyComposer()
