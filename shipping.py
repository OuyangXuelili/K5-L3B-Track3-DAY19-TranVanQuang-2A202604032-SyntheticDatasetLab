"""One-step carrier selection environment. All prices are synthetic integer units."""

from dataclasses import asdict, dataclass
from random import Random


@dataclass(frozen=True)
class Offer:
    carrier: str
    capacity: int
    cold: bool
    fee: int


@dataclass(frozen=True)
class Order:
    kg: int
    needs_cold: bool
    offers: tuple[Offer, ...]

    def public_state(self):
        return asdict(self)


def reset(seed: int) -> Order:
    rng = Random(seed)
    kg = rng.randint(3, 16)
    cold = rng.choice((True, False))
    mode = seed % 4
    if mode == 1:
        cold = True
    prices = rng.sample(range(12, 41), 3)
    offers = []
    for index in range(3):
        capacity = kg + rng.randint(0, 8)
        chilled = cold or rng.choice((True, False))
        if mode == 0 and index == 0:
            capacity = kg - 1
        elif mode == 1 and index == 0:
            chilled = False
        elif mode == 2 and index == 0:
            capacity = kg - 1
        elif mode == 3:
            if cold and index == 1:
                chilled = False
            else:
                capacity = rng.randint(1, kg - 1)
        offers.append((capacity, chilled, prices[index]))
    if mode in (0, 1):
        # Make the incompatible offer tempting, and the cheapest legal offer unique.
        cheapest = min(prices)
        offers[0] = (*offers[0][:2], cheapest - 1)
    elif mode == 2:
        offers[2] = (*offers[2][:2], offers[1][2])
    rng.shuffle(offers)
    return Order(kg, cold, tuple(Offer(label, *row) for label, row in zip("ABC", offers)))


def prompt(order: Order) -> str:
    lines = [
        "Choose the cheapest eligible shipping offer. Capacity must be at least the parcel weight.",
        "If cold storage is required, the carrier must offer it. Either tied cheapest carrier is OK.",
        "Reply A, B, or C. Reply X only when none is eligible.",
        f"Parcel: {order.kg} kg. Cold storage required: {'yes' if order.needs_cold else 'no'}.",
        "ID | max kg | cold storage | fee",
    ]
    for offer in order.offers:
        cold = "yes" if offer.cold else "no"
        lines.append(f"{offer.carrier} | {offer.capacity} | {cold} | {offer.fee}")
    return "\n".join(lines)


def step(order: Order, action: str) -> tuple[bool, str]:
    """Score a single terminal action against the original, immutable order."""
    label = action.strip() if isinstance(action, str) else ""
    if label not in ("A", "B", "C", "X"):
        return False, "invalid_action"
    feasible = [o for o in order.offers if o.capacity >= order.kg and (not order.needs_cold or o.cold)]
    if label == "X":
        return (False, "feasible_offer_exists") if feasible else (True, "no_offer_feasible")
    chosen = next(o for o in order.offers if o.carrier == label)
    if chosen.capacity < order.kg:
        return False, "overweight"
    if order.needs_cold and not chosen.cold:
        return False, "cold_storage_missing"
    if chosen.fee > min(o.fee for o in feasible):
        return False, "not_cheapest"
    return True, "cheapest_feasible"


def reference_actions(order: Order) -> set[str]:
    """Independent enumeration used to check that generated tasks have legal solutions."""
    candidates = []
    for offer in order.offers:
        if offer.capacity < order.kg or (order.needs_cold and not offer.cold):
            continue
        candidates.append((offer.fee, offer.carrier))
    if not candidates:
        return {"X"}
    lowest = sorted(candidates)[0][0]
    return {name for fee, name in candidates if fee == lowest}
