"""Causal, staged BTC inventory strategy for agent-fun/bars-replay/v1.

All market inputs come from closed bars and reported account/fills. No randomness,
clock, network, environment values, or external data files are used.
"""
from collections import deque
from pathlib import Path
import statistics
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / 'vendor'))
import makefun_bars


class Strategy:
    """Trend/pullback opportunities with slow execution and bounded exposure."""

    FAST = 16
    SLOW = 96
    ENTRY_VOL = 3
    EXIT_BPS = 20
    PROFIT_ARM_BPS = 60
    RUNNER_EXIT_BPS = -30
    TRAIL_BPS = 120
    DIP_BPS = 50
    WEIGHT_BPS = 6500
    TICKET = 120_000_000
    ACTIVITY_TICKET = 110_000_000
    BLOCK = 240
    ACTIVITY_START = 190
    FILLS_TARGET = 22

    def __init__(self):
        self.closes = deque(maxlen=96)
        self.returns = deque(maxlen=32)
        self.fast = self.slow = None
        self.active = None
        self.trend_armed = True
        self.winner = False
        self.entry = self.high = 0
        self.age = 0
        self.block_fills = 0
        self.peak_equity = 0
        self.risk_off = False

    def on_batch(self, state, batch):
        elapsed = state.seq - state.warmup_bars
        if elapsed >= 0 and elapsed % self.BLOCK == 0:
            self.block_fills = 0
        self.block_fills += sum(f['status'] == 'filled' for f in batch['fills'])
        bar = next((b for b in batch['bars'] if b['symbol'] == 'CBBTC'), None)
        if bar is None:
            return []
        close = int(bar['c'])
        if self.closes:
            self.returns.append((close / self.closes[-1] - 1) * 10000)
        self.closes.append(close)
        self.fast = close if self.fast is None else self.fast + 2 / (self.FAST + 1) * (close - self.fast)
        self.slow = close if self.slow is None else self.slow + 2 / (self.SLOW + 1) * (close - self.slow)
        if state.warming_up:
            return []
        self.peak_equity = max(self.peak_equity, state.equity)
        if state.equity * 100 < self.peak_equity * 92:
            self.risk_off = True
        signal = (self.fast / self.slow - 1) * 10000
        volatility = statistics.pstdev(self.returns) if len(self.returns) >= 16 else 10
        if self.active is None and signal < 0:
            self.trend_armed = True
        if self.risk_off:
            self.active = None
        elif self.active:
            self.age += 1
            self.high = max(self.high, close)
            retreat = (1 - close / self.high) * 10000
            recovery = (close / self.entry - 1) * 10000
            if (self.high / self.entry - 1) * 10000 > self.PROFIT_ARM_BPS:
                self.winner = True
            exit_level = self.RUNNER_EXIT_BPS if self.winner else self.EXIT_BPS
            if (self.active == 'trend' and (signal < exit_level or retreat > self.TRAIL_BPS)) or (
                self.active == 'dip' and (recovery > 40 or recovery < -80 or self.age >= 40)
            ):
                self.active = None
        elif len(self.closes) >= 24:
            if self.trend_armed and signal > max(8, self.ENTRY_VOL * volatility):
                self.active = 'trend'
                self.trend_armed = False
            elif (statistics.fmean(list(self.closes)[-24:]) / close - 1) * 10000 > self.DIP_BPS:
                self.active = 'dip'
            if self.active:
                self.entry = self.high = close
                self.age = 0
                self.winner = False
        held = state.positions.get('CBBTC')
        qty = held.qty if held else 0
        value = state.value('CBBTC', qty)
        target = state.equity * self.WEIGHT_BPS // 10000 if self.active else 0
        delta = target - value
        minimum = int(state.hello['fees']['min_notional_quote_units'])
        order = None
        if delta >= minimum and state.cash >= minimum:
            amount = min(state.cash, state.weight_room('CBBTC'), delta, self.TICKET)
            if amount >= minimum:
                order = self.buy(amount)
        elif delta <= -minimum and qty:
            amount = min(qty, (-delta) * qty // value, self.TICKET * qty // value)
            if state.value('CBBTC', amount) >= minimum:
                order = self.sell(amount)
        elif target == 0 and qty:
            order = self.sell(qty)
        # Leave most of each block to signal-led staged execution. Only make up
        # an activity shortfall late in a block, using a small, explicit ticket.
        if order is None and elapsed % self.BLOCK >= self.ACTIVITY_START and self.block_fills < self.FILLS_TARGET:
            if value >= self.ACTIVITY_TICKET:
                amount = self.ACTIVITY_TICKET * qty // value
                if state.value('CBBTC', amount) >= minimum:
                    order = self.sell(amount)
            elif state.cash >= self.ACTIVITY_TICKET and state.weight_room('CBBTC') >= self.ACTIVITY_TICKET:
                order = self.buy(self.ACTIVITY_TICKET)
        return [order] if order else []

    @staticmethod
    def buy(amount):
        return {'side': 'buy', 'symbol': 'CBBTC', 'notional_quote_units': amount, 'max_slippage_bps': 100}

    @staticmethod
    def sell(qty):
        return {'side': 'sell', 'symbol': 'CBBTC', 'qty': qty, 'max_slippage_bps': 1000}


if __name__ == '__main__':
    makefun_bars.run(Strategy().on_batch)
