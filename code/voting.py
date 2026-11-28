"""Ratification rules based on the number of active agents."""
def required_votes(arm, n):
    if n < 1:
        raise ValueError("No active agents")
    if arm == "ungoverned":
        return n + 1
    if arm == "majority":
        return n // 2 + 1
    percent = {"40": 40, "80": 80}[arm]
    return (percent * n + 99) // 100

def ratify(arm, active, ballots):
    if len(set(active)) != len(active) or set(ballots) != set(active):
        raise ValueError("Exactly one ballot per active agent required")
    if any(type(v) is not bool for v in ballots.values()):
        raise ValueError("Ballots must be Boolean")
    return sum(ballots.values()) >= required_votes(arm, len(active))
