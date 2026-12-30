"""Explicit model registry; never infer a decoder from a shared UUID."""

from dataclasses import dataclass
from typing import Callable

from .framing import guid_from_name
from .m10_plus import Reading, decode


@dataclass(frozen=True)
class Model:
    name: str
    parse: Callable[[bytes, bytes], Reading | None]
    guid: Callable[[str], bytes]


MODELS = {"M10+": Model("M10+", decode, guid_from_name)}


def model_for_name(name: str) -> Model | None:
    model = MODELS.get(name.partition("_")[0])
    if model is not None:
        try:
            model.guid(name)
        except ValueError:
            return None
    return model
