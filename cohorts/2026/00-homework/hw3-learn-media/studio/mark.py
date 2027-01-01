"""Write into a sound or video file that an AI made it, so that a program can read it.

The mark is a small text (XMP) in a place of the file that players skip. Sound and picture stay exactly
the same, and nothing is encoded again::

    WAV:  RIFF [fmt ] [data] [_PMX = the mark]
    MP4:  [ftyp] [moov] [mdat] [uuid = the mark]

Notes
-----
For users: read the mark with ``exiftool -DigitalSourceType -Description <file>``. Programs that save a
file again, and most social networks, may throw it away. It has no signature, so it is an honest word
and no proof.

For developers: `mark` and `plain` are pure functions of bytes. The same file gives the same mark, and
``plain(mark(data, ...)) == data``, so the fingerprint of the original can always be checked.

References
----------
.. [1] XMP Specification Part 3, WAV and MPEG-4,
   https://developer.adobe.com/xmp/docs/xmp-specifications/
.. [2] IPTC, Digital Source Type, https://cv.iptc.org/newscodes/digitalsourcetype/
"""

from __future__ import annotations

import re
import struct
from collections.abc import Iterator
from pathlib import Path
from uuid import UUID
from xml.sax.saxutils import escape

__all__ = ["FILM", "VOICE", "mark", "mark_file", "origin", "plain"]

VOICE = "trainedAlgorithmicMedia"  # "Created using Generative AI": the whole file
FILM = "compositeSynthetic"  # "Mix of several elements, at least one of which is Generative AI"
CODES = "http://cv.iptc.org/newscodes/digitalsourcetype/"
CHUNK = b"_PMX"  # the name of XMP in a WAV file, written backwards in the standard
BOX = UUID("be7acfcb-97a9-42e8-9c71-999491e3afac").bytes  # the name of XMP in an MP4 file
PACKET = """<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?>
<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
<rdf:Description rdf:about="" xmlns:Iptc4xmpExt="http://iptc.org/std/Iptc4xmpExt/2008-02-29/" xmlns:dc="http://purl.org/dc/elements/1.1/">
<Iptc4xmpExt:DigitalSourceType>{code}</Iptc4xmpExt:DigitalSourceType>
<dc:description><rdf:Alt><rdf:li xml:lang="x-default">{words}</rdf:li></rdf:Alt></dc:description>
</rdf:Description></rdf:RDF></x:xmpmeta>
<?xpacket end="r"?>"""


def _is_wav(data: bytes) -> bool:
    return data[:4] == b"RIFF" and data[8:12] == b"WAVE"


def _is_mp4(data: bytes) -> bool:
    return data[4:8] == b"ftyp"


def _parts(data: bytes) -> Iterator[tuple[int, int, bytes | None]]:
    """Yield start, end and the mark (or None) of each part of a file.

    Raises
    ------
    ValueError
        If the parts do not fill the file, for example because it was cut off.
    """
    wav = _is_wav(data)
    at = 12 if wav else 0
    if wav and struct.unpack_from("<I", data, 4)[0] + 8 != len(data):
        raise ValueError("the WAV file is cut off or has something behind its end")
    while at < len(data):
        head = data[at : at + 8]
        if len(head) < 8:
            raise ValueError("the file ends in the middle of a part")
        if wav:
            name, size = struct.unpack("<4sI", head)
            end, begin = at + 8 + size + size % 2, at + 8
            mine = name == CHUNK
        else:
            size, name = struct.unpack(">I4s", head)
            if size == 1:  # a long part has its size in the next 8 bytes
                size = int.from_bytes(data[at + 8 : at + 16], "big")
            end, begin = at + size, at + 24
            mine = name == b"uuid" and data[at + 8 : at + 24] == BOX
            if size < 8:  # 0 means "up to the end", and then nothing can follow
                raise ValueError("the MP4 file has a part without a size")
        if end > len(data):
            raise ValueError("the file ends in the middle of a part")
        yield at, end, data[begin:end].rstrip(b"\0") if mine else None
        at = end


def origin(data: bytes) -> str:
    """Return the IPTC code in a file, for example ``"trainedAlgorithmicMedia"``, or ``""``.

    It looks only in the right place. The same letters somewhere else, or a damaged file, do not count.
    """
    if not (_is_wav(data) or _is_mp4(data)):
        return ""
    try:
        texts = [text for _, _, text in _parts(data) if text is not None]
    except ValueError:
        return ""
    found = re.search(re.escape(CODES).encode() + rb"(\w+)", b"".join(texts))
    return found[1].decode() if found else ""


def plain(data: bytes) -> bytes:
    """Return a file without the mark, byte by byte as it was before. Other files stay as they are."""
    if not origin(data):
        return data
    wav = _is_wav(data)
    rest = b"".join(data[start:end] for start, end, text in _parts(data) if text is None)
    return b"RIFF" + struct.pack("<I", 4 + len(rest)) + b"WAVE" + rest if wav else rest


def mark(data: bytes, code: str, words: str) -> bytes:
    """Return the file with the mark at its end. An older mark of ours is replaced.

    Parameters
    ----------
    data : bytes
        A WAV or an MP4 file.
    code : str
        `VOICE`, `FILM`, or another code of the list of the IPTC [2]_.
    words : str
        One sentence for people: what an AI made, and what not.

    Raises
    ------
    ValueError
        If it is another kind of file, if it is damaged, or if it holds XMP of somebody else.

    Examples
    --------
    >>> silence = b"RIFF" + bytes([14, 0, 0, 0]) + b"WAVE" + b"data" + bytes([2, 0, 0, 0]) + bytes(2)
    >>> marked = mark(silence, VOICE, "This voice is made by AI.")
    >>> origin(silence), origin(marked), plain(marked) == silence
    ('', 'trainedAlgorithmicMedia', True)
    """
    if not (_is_wav(data) or _is_mp4(data)):
        raise ValueError("only WAV and MP4 files can get the mark")
    if not re.fullmatch(r"\w+", code) or not words:
        raise ValueError("the mark needs a code of the IPTC and a sentence")
    data = plain(data)
    if any(text is not None for _, _, text in _parts(data)):
        raise ValueError("the file already holds data of another program (XMP)")
    text = PACKET.format(code=CODES + code, words=escape(words)).encode()
    if _is_mp4(data):
        return data + struct.pack(">I4s", 24 + len(text), b"uuid") + BOX + text
    body = data[8:] + CHUNK + struct.pack("<I", len(text)) + text + b"\0" * (len(text) % 2)
    return b"RIFF" + struct.pack("<I", len(body)) + body


def mark_file(path: Path, code: str, words: str) -> bytes:
    """Mark a file on the disk and return its bytes. A file with this mark is not written again."""
    old = path.read_bytes()
    new = mark(old, code, words)
    if new != old:
        half = path.with_name(path.name + ".part")
        half.write_bytes(new)
        half.replace(path)
    return new
