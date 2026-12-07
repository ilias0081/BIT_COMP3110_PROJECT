def minimum_carousel_cost(slot_count, pickup_slot, contents):
    if slot_count <= 0:
        return 0
    labels = ('A', 'B', 'C')
    contents = contents.ljust(slot_count, '-')
    costs = [[float('inf')] * slot_count for _ in labels]

    def distance(start, end):
        counterclockwise = (start - end) % slot_count
        clockwise = (end - start) % slot_count
        return min(2 * clockwise, counterclockwise)

    for current_slot in range(slot_count):
        if contents[current_slot] == labels[0]:
            costs[0][current_slot] = distance(pickup_slot, current_slot)

    for stage in range(1, len(labels)):
        for current_slot in range(slot_count):
            if contents[current_slot] != labels[stage]:
                continue
            for previous_slot in range(slot_count):
                cost = costs[stage - 1][previous_slot] + distance(previous_slot, current_slot)
                costs[stage][current_slot] = min(
                    costs[stage][current_slot],
                    cost)

    return min(costs[-1])
