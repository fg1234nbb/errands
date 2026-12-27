from .converts import ConvertArb
from .etf_arb import ETFPremiumArb
from .futures_basis import FuturesBasisArb
from .fx_carry import FXCarry
from .market_making import MarketMaking
from .merger import MergerArb
from .swap_spread import SwapSpreadArb
from .value_quality import ValueQuality
from .warrants import WarrantHedge

ALL = [WarrantHedge, ConvertArb, MergerArb, ETFPremiumArb, FuturesBasisArb, SwapSpreadArb, MarketMaking, FXCarry, ValueQuality]
REGISTRY = {m.key: m for m in ALL}


def get(key, **params):
    if key not in REGISTRY:
        raise KeyError(f"unknown model '{key}'. Options: {', '.join(REGISTRY)}")
    return REGISTRY[key](**params)
