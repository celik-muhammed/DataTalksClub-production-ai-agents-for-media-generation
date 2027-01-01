"""Read the recordings from the bucket. All runs share one store, so nothing is paid twice.

Notes
-----
For users: each recording has its own folder in the bucket, with ``voice.wav`` and ``result.json``.

For developers: this file never writes. Only the worker writes, and ``result.json`` comes last. A
result that cannot be read counts as missing, and it is named on the screen.

See Also
--------
worker.py : Writes the store.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable, Mapping
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING

from pydantic import BaseModel

from .checks import Result

if TYPE_CHECKING:
    from batch_jobs import SpotBatch

__all__ = ["STORE", "Store"]

STORE = "stores/studio-voices"
READERS = 16


class Store:
    """The finished recordings in the bucket.

    Parameters
    ----------
    batch : SpotBatch
        The bucket, from the course.
    folder, file : str, optional
        The folder of all pieces, and the name of the finished file in each one.
    form : type, optional
        The form of ``result.json``. It needs `key` and `sha256`.
    """

    def __init__(
        self,
        batch: SpotBatch,
        folder: str = STORE,
        file: str = "voice.wav",
        form: type[BaseModel] = Result,
    ) -> None:
        self._s3, self._bucket = batch.s3, batch.bucket
        self.folder, self.file, self._form = folder, file, form
        self._found: dict[str, Result] = {}
        self._bad: set[str] = set()
        self.files: dict[str, str] = {}  # key -> when its file was written

    def _read(self, name: str) -> bytes:
        with self._s3.get_object(Bucket=self._bucket, Key=name)["Body"] as stream:
            return stream.read()

    def _result(self, key: str) -> Result | None:
        from pydantic import ValidationError

        try:
            result = self._form.model_validate_json(self._read(f"{self.folder}/{key}/result.json"))
        except ValidationError:
            result = None
        if result and result.key == key:
            return result
        if key not in self._bad:
            self._bad.add(key)
            print(f"The result of {key} cannot be read, it counts as missing")
        return None

    def look(self, wanted: Iterable[str]) -> Mapping[str, Result]:
        """Return the results that exist now, for the wanted keys.

        A result never changes, so each one is read once. Only the list of names is new each time.
        """
        wanted = set(wanted)
        ready = set()
        pages = self._s3.get_paginator("list_objects_v2")
        for page in pages.paginate(Bucket=self._bucket, Prefix=f"{self.folder}/"):
            for item in page.get("Contents", []):
                key, file = item["Key"].removeprefix(f"{self.folder}/").split("/", 1)
                if key in wanted and file == "result.json":
                    ready.add(key)
                elif key in wanted and file == self.file:
                    self.files[key] = item["LastModified"].isoformat()
        new = sorted(ready - self._found.keys())
        with ThreadPoolExecutor(READERS) as pool:
            for key, result in zip(new, pool.map(self._result, new), strict=True):
                if result:
                    self._found[key] = result
        return {key: self._found[key] for key in wanted & self._found.keys()}

    def extra(self, key: str, name: str) -> bytes:
        """Return another file of a piece. It has no fingerprint."""
        return self._read(f"{self.folder}/{key}/{name}")

    def sound(self, key: str) -> bytes:
        """Return the finished file of a piece, for example the sound of a recording.

        Raises
        ------
        ValueError
            If the file is not the one that the worker saved.
        """
        data = self._read(f"{self.folder}/{key}/{self.file}")
        if hashlib.sha256(data).hexdigest() != self._found[key].sha256:
            raise ValueError(f"The file of {key} has changed after it was made")
        return data
