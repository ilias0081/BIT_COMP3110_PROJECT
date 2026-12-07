from math import isqrt
from typing import Sequence


def landing_distance(commands: Sequence[int]) -> int:
    vertical_step = 2
    x = y = 0

    for command in commands:
        if command == 2:
            x -= 1
            y -= vertical_step
        elif command == 0:
            x += 1
            y += vertical_step
        elif command == 1:
            x += 1
            y -= vertical_step
        else:
            x -= 1
            y += vertical_step

    return isqrt(
        x**2 + y**2
    )
