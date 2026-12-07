def follow_relays(start_id, source_ids, destination_ids, hop_budget)
    return start_id if hop_budget <= 0

    routes = source_ids.zip(destination_ids).to_h
    current_relay = start_id
    remaining_hops = hop_budget
    visited = {}

    while remaining_hops > 0 &&
          routes.key?(current_relay)
        visited[current_relay] = true
        next_relay = routes[current_relay]
        return current_relay if visited.key?(next_relay)

        current_relay = next_relay
        remaining_hops -= 1
    end

    current_relay
end
