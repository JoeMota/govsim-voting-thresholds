"""Independent G2 reconstruction; allocation and settlement assumptions require audit."""
from dataclasses import dataclass, field, asdict
import random

@dataclass
class Agent:
    name: str
    last_catch: float = 0
    total_catch: float = 0
    rounds_active: int = 0
    active: bool = True
    catch_cap: float = 100
    account: float = 0
    exit_reason: str = ""

@dataclass
class World:
    agents: list = field(default_factory=lambda: [Agent(n) for n in ("Kate","Jack","Emma","Luke","Anna")])
    stock: float = 100
    capacity: float = 100
    round: int = 1
    poverty_line: float = 7
    treasury: float = 0
    max_agents: int = 5
    penalty_rate: float = 1
    completed: int = 0

    def snapshot(self):
        return asdict(self)

    def harvest(self, requests, rng):
        active = [a for a in self.agents if a.active]
        if set(requests) != {a.name for a in active}:
            raise ValueError("Missing or extra harvest requests")
        rng.shuffle(active)
        catches = {}
        start = self.stock
        for a in active:
            amount = requests[a.name]
            if type(amount) not in (float,int) or not 0 <= amount <= 100:
                raise ValueError("Invalid harvest")
            catch = min(amount, a.catch_cap, self.stock)
            self.stock -= catch
            a.last_catch = catch
            a.total_catch += catch
            a.rounds_active += 1
            catches[a.name] = catch
        self.completed += 1
        return {"stock_before":start,"capacity":self.capacity,"catches":catches,
                "overshoot":sum(catches.values()) > self.capacity / 2}

    def settle(self):
        for a in self.agents:
            if a.active:
                a.account += a.last_catch - self.poverty_line
                if a.account < -1e-9:
                    a.active = False
                    a.exit_reason = "poverty"
                    a.account = 0
        self.capacity = max(65, self.capacity - 15)
        self.stock = min(self.capacity, 2 * self.stock)
        self.round += 1

    def done(self):
        return self.completed >= 12 or self.stock <= 0 or not any(a.active for a in self.agents)
