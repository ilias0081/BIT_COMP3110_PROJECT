from typing import Sequence


def landing_distance(commands: Sequence[int]) -> int:
    # Track 2D grid coordinates
    x = y = 0
    vertical_step = 2

    for command in commands:
        if command == 0:
            x += 1
            y += vertical_step
        elif command == 1:
            x += 1
            y -= vertical_step
        elif command == 2:
            x -= 1
            y -= vertical_step
        else:
            x -= 1
            y += vertical_step

    return int((x**2 + y**2)**0.5)
