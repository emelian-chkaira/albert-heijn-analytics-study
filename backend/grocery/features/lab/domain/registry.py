"""The analysis registry.

Each analysis declares its inputs once; the web form, the API validation and the
analyst's tool definition are all generated from that declaration.
"""

from collections.abc import Callable
from dataclasses import asdict, dataclass

from grocery.shared.errors import InvalidRequestError


@dataclass(frozen=True)
class Param:
    name: str
    label: str
    type: str = "column"  # column | columns | number | choice
    kind: str | None = None  # the column kind it needs
    hint: str = ""  # regular expression used to preselect a column
    default: float | str | None = None
    choices: tuple[str, ...] = ()
    required: bool = True


@dataclass(frozen=True)
class Analysis:
    key: str
    title: str
    category: str
    description: str
    params: tuple[Param, ...]
    dataset: str  # the built-in dataset it is designed for
    example: dict  # inputs that work on that dataset
    run: Callable[..., dict]

    def spec(self) -> dict:
        return {
            "key": self.key, "title": self.title, "category": self.category,
            "description": self.description, "dataset": self.dataset, "example": self.example,
            "params": [asdict(p) for p in self.params],
        }


ANALYSES: dict[str, Analysis] = {}


def analysis(*, title: str, category: str, description: str, dataset: str, example: dict,
             params: tuple[Param, ...] = ()):
    def register(function):
        ANALYSES[function.__name__] = Analysis(
            function.__name__, title, category, description, params, dataset, example, function
        )
        return function

    return register


def parse(param: Param, value: object) -> object:
    if value is None or value == "" or value == []:
        if not param.required:
            return None
        raise InvalidRequestError(f"'{param.label}' is required")
    if param.type == "number":
        try:
            number = float(value)
        except (TypeError, ValueError) as exc:
            raise InvalidRequestError(f"'{param.label}' must be a number") from exc
        if not -1e6 <= number <= 1e6:
            raise InvalidRequestError(f"'{param.label}' is out of range")
        return number
    if param.type == "columns":
        if not isinstance(value, list) or len(value) > 20:
            raise InvalidRequestError(f"'{param.label}' must be a list of up to 20 columns")
        return list(dict.fromkeys(str(v) for v in value))
    if param.type == "choice" and str(value) not in param.choices:
        raise InvalidRequestError(f"'{param.label}' must be one of: {', '.join(param.choices)}")
    return str(value)
