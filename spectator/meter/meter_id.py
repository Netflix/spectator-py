import logging
import re

from spectator.common_tags import validate_tags


class MeterId:
    """The name and tags which uniquely identify a Meter instance. The tags are key-value pairs of
    strings. This class should NOT be used directly. Instead, use the Registry.new_id() method, to
    ensure that any extra common tags are properly applied to the Meter."""

    _INVALID_CHARS = re.compile("[^-._A-Za-z0-9~^]")

    def __init__(self, name: str, tags: dict[str, str] | None = None) -> None:
        if tags is None:
            tags = {}
        self._name = name
        self._tags = self._validate_tags(tags)
        self._spectatord_id = self._to_spectatord_id(self._name, self._tags)

    def _validate_tags(self, tags: dict[str, str]) -> dict[str, str]:
        valid_tags = validate_tags(tags)

        if valid_tags != tags:
            msg = (
                "MeterId(name=%s, tags=%s) is invalid due to tag keys or values which are not strings "
                "or are zero-length strings; proceeding with truncated tags MeterId(name=%s, tags=%s)"
            )
            # fetched only here, because getLogger takes a lock and an id is often built per update
            logging.getLogger(__name__).warning(
                msg, self._name, tags, self._name, valid_tags
            )

        return valid_tags

    def _replace_invalid_chars(self, s: str) -> str:
        return self._INVALID_CHARS.sub("_", s)

    def _to_spectatord_id(self, name: str, tags: dict[str, str] | None) -> str:
        if tags is None:
            tags = {}

        result = self._replace_invalid_chars(name)

        for k, v in sorted(tags.items()):
            k = self._replace_invalid_chars(k)
            v = self._replace_invalid_chars(v)
            result += f",{k}={v}"

        return result

    def name(self) -> str:
        return self._name

    def tags(self) -> dict[str, str]:
        return self._tags.copy()

    @property
    def spectatord_id(self) -> str:
        """The name and sorted tags, with invalid characters replaced, as written in protocol
        lines. It is read-only, because the hash and every meter built from this id depend on it."""
        return self._spectatord_id

    def with_tag(self, k: str, v: str) -> "MeterId":
        new_tags = self._tags.copy()
        new_tags[k] = v
        return MeterId(self._name, new_tags)

    def with_tags(self, tags: dict[str, str]) -> "MeterId":
        if len(tags) == 0:
            return self
        new_tags = self._tags.copy()
        new_tags.update(tags)
        return MeterId(self._name, new_tags)

    def __hash__(self) -> int:
        # equal ids have equal spectatord_ids, and a str caches its own hash
        return hash(self._spectatord_id)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, MeterId):
            return NotImplemented
        return self._name == other._name and self._tags == other._tags

    def __str__(self) -> str:
        return f"MeterId(name={self._name}, tags={self._tags})"
