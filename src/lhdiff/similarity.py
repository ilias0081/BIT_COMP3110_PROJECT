"""SimHash fingerprints and contextual similarity for LHDiff."""

import math
import re
from collections import Counter
from collections.abc import Iterable
from hashlib import shake_256

DEFAULT_SIMHASH_WIDTH = 32
_TOKEN_PATTERN = re.compile(r"\w+|[^\w\s]")


def content_fingerprint(line: str, *, width: int = DEFAULT_SIMHASH_WIDTH) -> int:
    """Return the unsigned SimHash fingerprint of one normalized source line.

    Use the same positive bit width when comparing fingerprints from two files.
    The integer represents a width-bit value with implicit leading zeroes.
    Empty or whitespace-only content returns zero.
    """
    return _simhash((line,), width)


def context_fingerprint(
    context_lines: Iterable[str], *, width: int = DEFAULT_SIMHASH_WIDTH
) -> int:
    """Return the unsigned SimHash fingerprint of the supplied normalized neighbors.

    Pass only surrounding lines, excluding the line whose context is being
    fingerprinted. A string is treated as one block of context. Tokens are
    counted across neighbors, independent of their order. The width and
    empty-input behavior match ``content_fingerprint``.
    """
    if isinstance(context_lines, str):
        context_lines = (context_lines,)
    return _simhash(context_lines, width)


def _simhash(lines: Iterable[str], width: int) -> int:
    if isinstance(width, bool) or not isinstance(width, int):
        raise TypeError("width must be an integer")
    if width <= 0:
        raise ValueError("width must be positive")

    token_counts = Counter(
        match.group() for line in lines for match in _TOKEN_PATTERN.finditer(line)
    )
    if not token_counts:
        return 0

    byte_width = (width + 7) // 8
    votes = [0] * width
    for token, count in token_counts.items():
        digest = shake_256(token.encode("utf-8")).digest(byte_width)
        for bit in range(width):
            byte_index, offset = divmod(bit, 8)
            if digest[byte_index] & (1 << offset):
                votes[bit] += count
            else:
                votes[bit] -= count

    fingerprint = bytearray(byte_width)
    for bit, vote in enumerate(votes):
        if vote > 0:
            byte_index, offset = divmod(bit, 8)
            fingerprint[byte_index] |= 1 << offset
    return int.from_bytes(fingerprint, "little")


# Using cosine similarity for conflicts

def extract_context(lines, line_index, *, window: int = 4):
    if isinstance(window, bool) or not isinstance(window, int):
        raise TypeError("window must be an integer")
    if window < 0:
        raise ValueError("window must be non-negative")

    preceding_lines = lines[max(0, line_index - window):line_index]
    following_lines = lines[
        line_index + 1:min(line_index + window + 1, len(lines))
    ]

    return preceding_lines, following_lines

#receive a list of lines and vocabulary words
#count how many words appear in context then return an list of numbers
def create_vector(context, vocabulary):

    text = " ".join(context).lower()
    words = text.split()

    vector = []

    for word in vocabulary:
        count = words.count(word)
        vector.append(count)

    return vector


# cosine similarity = vect1 * vect2 / ||vect1|| * ||vec2||
def cosine_similarity(vector1, vector2):
    dot_product = 0

    for i in range(len(vector1)):
        dot_product += vector1[i] * vector2[i]

    norm1 = math.sqrt(sum(x ** 2 for x in vector1))
    norm2 = math.sqrt(sum(x ** 2 for x in vector2))

    if norm1 == 0 or norm2 == 0:
        return 0.0
    else:
        return dot_product / (norm1 * norm2)

# shared vocabulary
# make sures that both contexts are measured against the same vocabulary
def create_vocabulary(context1, context2):

    combined_context = context1 + context2
    unique_words = set()
    for line in combined_context:
        words = line.lower().split()
        unique_words.update(words)
    return list(unique_words)

#make sure to use the same vocabulary for both contexts when creating vectors.
#This ensures that the cosine similarity calculation is accurate and reflects the true similarity between the two contexts.
def contextual_similarity(lines1, index1, lines2, index2, *, window: int = 4):

    preceding1, following1 = extract_context(lines1, index1, window=window)
    preceding2, following2 = extract_context(lines2, index2, window=window)

    context1 = preceding1 + following1
    context2 = preceding2 + following2

    vocabulary = create_vocabulary(context1, context2)

    vector1 = create_vector(context1, vocabulary)
    vector2 = create_vector(context2, vocabulary)

    return cosine_similarity(vector1, vector2)

#combined similarity score
def combined_similarity(content_score, context_score):

    combined_score = 0.6 * content_score + 0.4 * context_score

    return combined_score

"""context1 = [
    "Connect to Database",
    "Initialize Server",
    "Load Configuration"
]

context2 = [
    "Connect to Database",
    "Start Server",
    "Load Settings"
]

vocabulary = ["connect", "database", "server", "load", "configuration"]
# this uses the vocabulary as an vector to count how many occurrences of the word in the list
# then makes an seperate lists of numbers for each word it returns

print(create_vector(context1, vocabulary))
print(create_vector(context2, vocabulary))
print(cosine_similarity(create_vector(context1, vocabulary), create_vector(context2, vocabulary)))
"""
