from dataclasses import dataclass


@dataclass
class Signal:
    direction: str = "EW"
    age: int = 0
    clearance: int = 0

    def tick(self, policy, pressure, request=None):
        """One second per tick, including 3 seconds amber and 2 all-red."""
        if self.clearance:
            self.clearance -= 1
            if not self.clearance:
                self.direction = "NS" if self.direction == "EW" else "EW"
                self.age = 0
        elif self.age >= 12:
            if policy == "fixed":
                change = self.age >= (31 if self.direction == "EW" else 19)
            elif request:
                change = self.direction != request
            else:
                change = (
                    pressure if self.direction == "NS" else -pressure
                ) > 1 or self.age >= 30
            if change or self.age >= 44:
                self.clearance = 5
        if self.clearance:
            return "amber" if self.clearance > 2 else "red"
        self.age += 1
        return self.direction
