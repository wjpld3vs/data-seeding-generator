from __future__ import annotations

from dataclasses import dataclass, field

try:
    from faker import Faker
except ImportError:  # pragma: no cover - optional dependency
    Faker = None


MALE_FIRST_NAMES = [
    "James", "John", "Robert", "Michael", "David", "William", "Daniel", "Thomas", "Joseph", "Carlos",
    "Luis", "Jorge", "Victor", "Andres", "Eduardo", "Kevin", "Brian", "Martin", "Anthony", "Samuel",
]
FEMALE_FIRST_NAMES = [
    "Mary", "Patricia", "Jennifer", "Linda", "Elizabeth", "Maria", "Ana", "Laura", "Sophia", "Emma",
    "Camila", "Olivia", "Daniela", "Valeria", "Carla", "Andrea", "Melissa", "Elena", "Natalie", "Mia",
]
LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Miller", "Davis", "Garcia", "Rodriguez", "Wilson",
    "Martinez", "Anderson", "Taylor", "Thomas", "Hernandez", "Moore", "Martin", "Jackson", "Thompson", "White",
]


@dataclass(slots=True)
class NameProvider:
    seed: int
    _faker: object | None = field(init=False, default=None, repr=False)

    def __post_init__(self):
        if Faker is not None:
            faker = Faker("en_US")
            faker.seed_instance(self.seed)
            self._faker = faker

    def person(self, index: int, gender: str, realistic_names: bool = True) -> tuple[str, str]:
        if realistic_names and self._faker is not None:
            first_name = self._faker.first_name_male() if gender == "M" else self._faker.first_name_female()
            last_name = self._faker.last_name()
            return first_name, last_name

        pool = MALE_FIRST_NAMES if gender == "M" else FEMALE_FIRST_NAMES
        first_name = pool[index % len(pool)]
        last_name = LAST_NAMES[(index // len(pool)) % len(LAST_NAMES)]
        return first_name, last_name
