"""Item NBT <-> JSON, keeping every tag's exact type (byte/short/int matter for enchantments and damage)."""

from endstone.nbt import (
    ByteArrayTag,
    ByteTag,
    CompoundTag,
    DoubleTag,
    FloatTag,
    IntArrayTag,
    IntTag,
    ListTag,
    LongTag,
    ShortTag,
    StringTag,
)

_SCALARS = (
    (ByteTag, "b"), (ShortTag, "s"), (IntTag, "i"), (LongTag, "l"),
    (FloatTag, "f"), (DoubleTag, "d"), (StringTag, "str"),
)
_MAKE = {"b": ByteTag, "s": ShortTag, "i": IntTag, "l": LongTag, "f": FloatTag, "d": DoubleTag, "str": StringTag}


def encode(tag) -> list:
    """Tag -> [type, value] (nested for lists and compounds)."""
    if isinstance(tag, CompoundTag):
        return ["c", {key: encode(value) for key, value in tag.items()}]
    if isinstance(tag, ListTag):
        return ["list", [encode(tag[i]) for i in range(len(tag))]]
    if isinstance(tag, ByteArrayTag):
        return ["ba", [tag[i] for i in range(len(tag))]]
    if isinstance(tag, IntArrayTag):
        return ["ia", [tag[i] for i in range(len(tag))]]
    for cls, code in _SCALARS:
        if isinstance(tag, cls):
            return [code, tag.value]
    raise TypeError(f"unknown tag {type(tag)}")


def decode(data: list):
    kind, value = data
    if kind == "c":
        tag = CompoundTag()
        for key, inner in value.items():
            tag[key] = decode(inner)
        return tag
    if kind == "list":
        tag = ListTag()
        for inner in value:
            tag.append(decode(inner))
        return tag
    if kind == "ba":
        return ByteArrayTag(list(value))
    if kind == "ia":
        return IntArrayTag(list(value))
    return _MAKE[kind](value)
