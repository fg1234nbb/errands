from .base import Strategy
from .meanrev import PCAStatArb, PairsTrading, ShortTermReversal
from .momentum import CrossSectionalMomentum, DualMomentum, TimeSeriesMomentum, TurtleBreakout
from .multisignal import LowVolBAB, MedallionStyle, PDTEnsemble
from .options import CoveredCall, ShortVolStraddle
from .risk import CurveTrade, RiskParity, VolTargeting


class BuyHold(Strategy):
    """Benchmark: 100% SPY."""
    key = "buyhold"
    name = "Benchmark: buy & hold SPY"
    universe = "spy"
    family = "Benchmark"
    horizon = "-"

    def weights(self, p):
        w = p.copy() * 0.0
        w["SPY"] = 1.0
        return w


# order = the "top 15" list
ALL = [
    TimeSeriesMomentum, CrossSectionalMomentum, ShortTermReversal, PairsTrading, PCAStatArb,
    PDTEnsemble, MedallionStyle, LowVolBAB, RiskParity, VolTargeting,
    TurtleBreakout, ShortVolStraddle, CoveredCall, CurveTrade, DualMomentum,
]
REGISTRY = {cls.key: cls for cls in ALL}
REGISTRY[BuyHold.key] = BuyHold


def get(key, **params):
    if key not in REGISTRY:
        raise KeyError(f"unknown strategy '{key}'. Options: {', '.join(REGISTRY)}")
    return REGISTRY[key](**params)
