#include "Router.hpp"
#include <cmath>
#include <algorithm>
#include <iostream>

namespace SmartLogistics {

void DistanceMatrix::initialize(const std::vector<Location>& locations) {
    num_locations = static_cast<int>(locations.size());
    matrix.resize(num_locations * num_locations, 0.0);
    
    for (int i = 0; i < num_locations; ++i) {
        for (int j = 0; j < num_locations; ++j) {
            double dx = locations[i].x - locations[j].x;
            double dy = locations[i].y - locations[j].y;
            matrix[i * num_locations + j] = std::sqrt(dx * dx + dy * dy);
        }
    }
}

const Package* VRPTWSolver::find_package(int pkg_id, const std::vector<Package>& packages) const {
    for (const auto& pkg : packages) {
        if (pkg.id == pkg_id) {
            return &pkg;
        }
    }
    return nullptr;
}

Route VRPTWSolver::evaluate_route(
    const std::vector<int>& node_sequence,
    const std::string& vehicle_id,
    const Vehicle& vehicle,
    const std::vector<Location>& locations,
    const std::vector<Package>& packages,
    const DistanceMatrix& dist_matrix
) const {
    Route route;
    route.vehicle_id = vehicle_id;
    route.node_sequence = node_sequence;
    route.valid = true;

    if (node_sequence.empty()) {
        route.valid = false;
        return route;
    }

    size_t len = node_sequence.size();
    route.arrival_times.resize(len, 0.0);
    route.departure_times.resize(len, 0.0);

    // Node 0 is the depot
    route.arrival_times[0] = 0.0;
    route.departure_times[0] = 0.0;

    double current_time = 0.0;
    double current_dist = 0.0;
    double route_weight = 0.0;

    for (size_t i = 1; i < len; ++i) {
        int prev = node_sequence[i - 1];
        int curr = node_sequence[i];

        double dist = dist_matrix.get_distance(prev, curr);
        current_dist += dist;
        double travel_t = dist_matrix.get_travel_time(prev, curr);
        double arrival_t = current_time + travel_t;

        const Location& curr_loc = locations[curr];

        // Time window check
        if (arrival_t > curr_loc.due_time) {
            route.valid = false; // Violates hard due time
        }

        double start_service_t = std::max(arrival_t, curr_loc.ready_time);
        double depart_t = start_service_t + curr_loc.service_time;

        route.arrival_times[i] = arrival_t;
        route.departure_times[i] = depart_t;
        current_time = depart_t;

        // Weight collection (only count customer nodes, depot packages is empty)
        if (curr != 0) {
            for (int pkg_id : curr_loc.package_ids) {
                if (const Package* pkg = find_package(pkg_id, packages)) {
                    route_weight += pkg->weight;
                }
            }
        }
    }

    route.total_distance = current_dist;
    route.total_weight = route_weight;

    if (route_weight > vehicle.max_weight) {
        route.valid = false; // Exceeds weight capacity
    }

    return route;
}

struct Saving {
    int i;
    int j;
    double val;
};

std::vector<Route> VRPTWSolver::solve(
    const std::vector<Location>& locations,
    const std::vector<Vehicle>& vehicles,
    const std::vector<Package>& packages
) {
    DistanceMatrix dist_matrix;
    dist_matrix.initialize(locations);

    int num_customers = static_cast<int>(locations.size()) - 1;
    if (num_customers <= 0 || vehicles.empty()) {
        return {};
    }

    // 1. Initial routes: 0 -> i -> 0 for each customer i
    std::vector<std::vector<int>> sequences;
    for (int i = 1; i <= num_customers; ++i) {
        sequences.push_back({0, i, 0});
    }

    // 2. Compute Clarke-Wright Savings
    std::vector<Saving> savings;
    for (int i = 1; i <= num_customers; ++i) {
        for (int j = 1; j <= num_customers; ++j) {
            if (i == j) continue;
            double s = dist_matrix.get_distance(0, i) + dist_matrix.get_distance(0, j) - dist_matrix.get_distance(i, j);
            savings.push_back({i, j, s});
        }
    }

    // Sort savings descending
    std::sort(savings.begin(), savings.end(), [](const Saving& a, const Saving& b) {
        return a.val > b.val;
    });

    // We can merge routes as long as weight capacities and time windows are satisfied.
    // Try to assign merged sequences to vehicles sequentially.
    // For simplicity, we merge routes in the sequence list.
    for (const auto& sv : savings) {
        // Find route ending with sv.i and route starting with sv.j
        int r_i_idx = -1;
        int r_j_idx = -1;

        for (size_t r = 0; r < sequences.size(); ++r) {
            const auto& seq = sequences[r];
            if (seq.size() >= 3) {
                if (seq[seq.size() - 2] == sv.i) {
                    r_i_idx = static_cast<int>(r);
                }
                if (seq[1] == sv.j) {
                    r_j_idx = static_cast<int>(r);
                }
            }
        }

        if (r_i_idx != -1 && r_j_idx != -1 && r_i_idx != r_j_idx) {
            // Attempt merging: merge r_j_idx into r_i_idx
            std::vector<int> merged = sequences[r_i_idx];
            merged.pop_back(); // Remove ending 0
            for (size_t k = 1; k < sequences[r_j_idx].size(); ++k) {
                merged.push_back(sequences[r_j_idx][k]);
            }

            // Test validity using the first vehicle specifications (temporary check)
            Route evaluated = evaluate_route(merged, vehicles[0].id, vehicles[0], locations, packages, dist_matrix);
            if (evaluated.valid) {
                // Merge accepted
                sequences[r_i_idx] = merged;
                sequences.erase(sequences.begin() + r_j_idx);
            }
        }
    }

    // 3. Local Search (Relocate and Swap) to optimize the route plan
    bool improved = true;
    int iterations = 0;
    const int MAX_ITER = 50;

    while (improved && iterations < MAX_ITER) {
        improved = false;
        iterations++;

        // Try Relocate: move node C from route R1 to route R2 at position P
        for (size_t r1 = 0; r1 < sequences.size(); ++r1) {
            for (size_t n_idx = 1; n_idx < sequences[r1].size() - 1; ++n_idx) {
                int node = sequences[r1][n_idx];

                for (size_t r2 = 0; r2 < sequences.size(); ++r2) {
                    for (size_t insert_pos = 1; insert_pos < sequences[r2].size(); ++insert_pos) {
                        if (r1 == r2 && (insert_pos == n_idx || insert_pos == n_idx + 1)) continue;

                        // Create candidate sequences
                        std::vector<int> cand_seq1 = sequences[r1];
                        cand_seq1.erase(cand_seq1.begin() + n_idx);

                        std::vector<int> cand_seq2 = sequences[r2];
                        if (r1 == r2) {
                            // If same route, adjust insert position if it shifted
                            size_t adj_pos = insert_pos;
                            if (insert_pos > n_idx) adj_pos--;
                            cand_seq2 = cand_seq1;
                            cand_seq2.insert(cand_seq2.begin() + adj_pos, node);
                        } else {
                            cand_seq2.insert(cand_seq2.begin() + insert_pos, node);
                        }

                        // Evaluate new routes
                        Vehicle v1 = vehicles[std::min(r1, vehicles.size() - 1)];
                        Vehicle v2 = vehicles[std::min(r2, vehicles.size() - 1)];

                        Route eval1 = evaluate_route(cand_seq1, v1.id, v1, locations, packages, dist_matrix);
                        Route eval2 = evaluate_route(cand_seq2, v2.id, v2, locations, packages, dist_matrix);

                        Route old1 = evaluate_route(sequences[r1], v1.id, v1, locations, packages, dist_matrix);
                        Route old2 = evaluate_route(sequences[r2], v2.id, v2, locations, packages, dist_matrix);

                        if ((cand_seq1.size() == 2 || eval1.valid) && eval2.valid) {
                            double old_cost = old1.total_distance + old2.total_distance;
                            double new_cost = (cand_seq1.size() == 2 ? 0.0 : eval1.total_distance) + eval2.total_distance;

                            if (new_cost < old_cost - 1e-4) {
                                // Accept move!
                                if (cand_seq1.size() == 2) {
                                    // Remove empty route
                                    sequences[r2] = cand_seq2;
                                    sequences.erase(sequences.begin() + r1);
                                } else {
                                    sequences[r1] = cand_seq1;
                                    sequences[r2] = cand_seq2;
                                }
                                improved = true;
                                break;
                            }
                        }
                    }
                    if (improved) break;
                }
                if (improved) break;
            }
            if (improved) break;
        }
    }

    // 4. Assign routes to available vehicles and build result
    std::vector<Route> final_routes;
    for (size_t i = 0; i < sequences.size(); ++i) {
        if (i >= vehicles.size()) {
            std::cerr << "Warning: Not enough vehicles to cover all routes." << std::endl;
            break;
        }
        const Vehicle& vehicle = vehicles[i];
        Route route = evaluate_route(sequences[i], vehicle.id, vehicle, locations, packages, dist_matrix);
        final_routes.push_back(route);
    }

    return final_routes;
}

} // namespace SmartLogistics
