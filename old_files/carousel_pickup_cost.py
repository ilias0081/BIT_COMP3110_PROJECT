def minimum_carousel_cost(slot_count, pickup_slot, contents):
    labels = ('A', 'B', 'C')
    contents = contents.ljust(slot_count, '-')

    def distance(start, end):
        clockwise = (end - start) % slot_count
        counterclockwise = (start - end) % slot_count
        return min(2 * clockwise, counterclockwise)

    costs = []
    for stage in range(len(labels)):
        row = [float('inf')] * slot_count
        costs.append(row)

    for current_slot in range(slot_count):
        if contents[current_slot] == labels[0]:
            costs[0][current_slot] = distance(pickup_slot, current_slot)

    for stage in range(1, len(labels)):
        for current_slot in range(slot_count):
            if contents[current_slot] != labels[stage]:
                continue
            for previous_slot in range(slot_count):
                cost = costs[stage - 1][previous_slot]
                cost += distance(previous_slot, current_slot)
                costs[stage][current_slot] = min(costs[stage][current_slot], cost)

    return min(costs[-1])
