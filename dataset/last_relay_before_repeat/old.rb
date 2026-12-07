def follow_relays(start_id, source_ids, destination_ids, hop_budget)
    routes = {}

    for i in 0...source_ids.length
        routes[source_ids[i]] = destination_ids[i]
    end

    remaining_hops = hop_budget
    visited = {}
    current_relay = start_id

    while remaining_hops > 0 && routes.key?(current_relay)
        visited[current_relay] = true
        next_relay = routes[current_relay]

        if visited.key?(next_relay)
            return current_relay
        end

        current_relay = next_relay
        remaining_hops -= 1
    end

    return current_relay
end
