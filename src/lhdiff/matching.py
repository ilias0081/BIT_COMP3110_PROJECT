"""Resolve candidate conflicts using textual similarity (to be implemented)."""
# Using levenshtein distance to resolve conflicts. similarlity = 1 - (distance/maxlength)

# essentially were gonna make s1 and s2 into an matrix so s1 is row and s2 is column
def levenshtein_distance(s1, s2):

    rows = len(s1) + 1 # counts empty string
    cols = len(s2) + 1

    matrix = [[0 for x in range(cols)] for x in range(rows)]

    for i in range(rows):
        matrix[i][0] = i

    for j in range(cols):
        matrix[0][j] = j

# operations deletion, insertion, substitution
    for i in range(1, rows):
        for j in range(1, cols):

            if s1[i - 1] == s2[j - 1]:
                cost = 0
            else:
                cost = 1

            deletion = matrix[i - 1][j] + 1
            insertion = matrix[i][j - 1] + 1
            substitution = matrix[i - 1][j - 1] + cost

            matrix[i][j] = min(deletion, insertion, substitution)

    return matrix[rows - 1][cols - 1]

def content_similarity(s1, s2):

    distance = levenshtein_distance(s1, s2)

    max_length = max(len(s1), len(s2))

    if max_length == 0:
        return 1.0

    return 1 - (distance / max_length)

def meets_threshold(score, threshold=0.75):

    return score >= threshold

def select_best_match(matches, threshold=0.75):

    best_matches = [
        match for match in matches
        if meets_threshold(match[1], threshold)
    ]

    if not best_matches:
        return None

    return max(best_matches, key=lambda match: match[1])

# testing

# s1 = "cat"
# s2 = "bat"

# print("distance:", levenshtein_distance(s1, s2))
# print("similarity:", content_similarity(s1, s2))

#content_score = content_similarity("hello", "hallo") if we have main