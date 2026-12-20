"""Fastest run-length encoder for one line of lowercase letters.

Reads the single case file in /input and writes its encoding to the
matching file in /output: each maximal run of equal letters becomes
the letter followed by its decimal length (aaabbc -> a3b2c1).

The encoder adapts to the run-length regime, sampled from the start
and the middle of the line, because no single method wins everywhere:

- Very short runs on a long line: interleave every letter with "1"
  by strided slice assignment (one C-level pass), then let a single
  regular expression collapse each repeated letter-plus-one sequence
  into the true count.  Importing re is only worth it here.
- Medium runs: a tight byte loop appending to a bytearray, writing
  one-digit counts as a single byte and longer counts from a small
  precomputed table.
- Long runs: itertools.groupby, whose C scanner skips whole runs,
  with a Python step only once per run.
"""

import os
from itertools import groupby

# Decimal spellings for counts of ten or more, up to 999; longer
# counts (rare) fall back to str().  Built once at import.
COUNTS = [str(i).encode() for i in range(1000)]


def encode_plain(data):
    """Byte loop: best when runs average a few letters."""
    out = bytearray()
    append = out.append
    extend = out.extend
    counts = COUNTS
    prev = data[0]
    count = 1
    for ch in data[1:]:
        if ch == prev:
            count += 1
        else:
            append(prev)
            if count < 10:
                append(48 + count)
            elif count < 1000:
                extend(counts[count])
            else:
                extend(str(count).encode())
            prev = ch
            count = 1
    append(prev)
    if count < 10:
        append(48 + count)
    elif count < 1000:
        extend(counts[count])
    else:
        extend(str(count).encode())
    return bytes(out)


def encode_grouped(data):
    """groupby: best when runs are long and few."""
    text = data.decode()
    return "".join(
        letter + str(len(list(group))) for letter, group in groupby(text)
    ).encode()


def encode_expanded(data):
    """Interleave with "1", then collapse repeats: best for runs of
    mostly one letter on a long line."""
    import re

    out = bytearray(2 * len(data))
    out[::2] = data
    out[1::2] = b"1" * len(data)
    pattern = re.compile(rb"(?P<c>[a-z])1(?:(?P=c)1)++")
    return pattern.sub(
        lambda match: match[1] + str(len(match[0]) // 2).encode(),
        bytes(out),
    )


def average_run(data):
    """Estimate the mean run length from two samples."""
    n = len(data)
    sample = data[:4096] + data[n // 2 : n // 2 + 4096]
    runs = 1
    prev = sample[0]
    for ch in sample[1:]:
        if ch != prev:
            runs += 1
            prev = ch
    return len(sample) / runs


def encode(data):
    if not data:
        return b""
    if len(data) < 20000:
        return encode_plain(data)
    avg = average_run(data)
    if avg > 28:
        return encode_grouped(data)
    if avg < 1.6 and len(data) >= 200000:
        return encode_expanded(data)
    return encode_plain(data)


def main():
    names = os.listdir("/input")
    name = names[0]
    with open("/input/" + name, "rb") as handle:
        # Strip only the line end, never a letter of the line itself.
        data = handle.read().rstrip(b"\r\n")
    result = encode(data)
    stem = name[:-3] if name.endswith(".in") else name
    os.makedirs("/output", exist_ok=True)
    with open("/output/" + stem + ".out", "wb") as handle:
        handle.write(result + b"\n")


if __name__ == "__main__":
    main()
