#include "Router.hpp"
#include "Packager.hpp"
#include <cmath>
#include <algorithm>
#include <iostream>
#include <cstdlib>
#include <ctime>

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

void DistanceMatrix::initialize_from_matrix(const std::vector<double>& flat_matrix, int num_locs) {
    matrix = flat_matrix;
    num_locations = num_locs;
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
    route.eco_weight = this->eco_weight;
    route.scope3_emissions = 0.0;

    if (node_sequence.empty()) {
        route.valid = false;
        return route;
    }

    size_t len = node_sequence.size();
    route.arrival_times.resize(len, 0.0);
    route.departure_times.resize(len, 0.0);

    route.arrival_times[0] = 0.0;
    route.departure_times[0] = 0.0;

    double current_time = 0.0;
    double current_dist = 0.0;
    double route_weight = 0.0;

    std::vector<Package> route_packages;

    // Collect packages starting at the depot (Node 0) / starting location
    int start_node = node_sequence[0];
    const Location* start_loc = nullptr;
    for (const auto& loc : locations) {
        if (loc.id == start_node) {
            start_loc = &loc;
            break;
        }
    }
    if (start_loc != nullptr) {
        for (int pkg_id : start_loc->package_ids) {
            if (const Package* pkg = find_package(pkg_id, packages)) {
                route_weight += pkg->weight;
                route_packages.push_back(*pkg);
            }
        }
    }

    for (size_t i = 1; i < len; ++i) {
        int prev = node_sequence[i - 1];
        int curr = node_sequence[i];

        double dist = dist_matrix.get_distance(prev, curr);
        current_dist += dist;
        double travel_t = dist_matrix.get_travel_time(prev, curr);
        double arrival_t = current_time + travel_t;

        const Location& curr_loc = locations[curr];

        // Time window check (Soft Time Window with late penalty)
        if (arrival_t > curr_loc.due_time) {
            double delay = arrival_t - curr_loc.due_time;
            route.late_penalty += delay * 50.0; // Penalty of 50.0 units per second late
        }

        double start_service_t = std::max(arrival_t, curr_loc.ready_time);
        double depart_t = start_service_t + curr_loc.service_time;

        route.arrival_times[i] = arrival_t;
        route.departure_times[i] = depart_t;
        current_time = depart_t;

        // Weight collection (only count customer nodes)
        if (curr != 0) {
            for (int pkg_id : curr_loc.package_ids) {
                if (const Package* pkg = find_package(pkg_id, packages)) {
                    route_weight += pkg->weight;
                    route_packages.push_back(*pkg);
                }
            }
        }
    }

    route.total_distance = current_dist;
    route.total_weight = route_weight;

    if (route_weight > vehicle.max_weight) {
        route.valid = false; // Exceeds weight capacity
    }

    // Coupled 3D Packing check
    if (route.valid && !route_packages.empty()) {
        CornerPointPacker packer;
        LoadingPlan pack_plan = packer.pack_coupled(vehicle, route_packages, node_sequence, locations);
        if (!pack_plan.placed_success) {
            route.valid = false;
        } else {
            // Calculate package LIFO violations
            std::map<int, int> package_delivery_order;
            int seq_idx = 0;
            for (int node_id : node_sequence) {
                if (node_id == 0) continue;
                seq_idx++;
                for (const auto& loc : locations) {
                    if (loc.id == node_id) {
                        for (int pkg_id : loc.package_ids) {
                            package_delivery_order[pkg_id] = seq_idx;
                        }
                    }
                }
            }

            std::map<int, int> package_violations;
            int total_lifo_violations = 0;
            for (const auto& pl : pack_plan.placements) {
                int v = packer.count_lifo_violations(pl, pack_plan.placements, package_delivery_order);
                if (v > 0) {
                    package_violations[pl.package_id] = v;
                    total_lifo_violations += v;
                }
            }

            // If there are LIFO violations, apply service time penalties and cost penalties
            route.rehandling_penalty = total_lifo_violations * 1.0; // 1.0 distance units equivalent cost penalty
            if (this->eco_weight > 0.5) {
                // In Eco mode, rehandling penalty represents idle engine carbon emissions
                route.rehandling_penalty = total_lifo_violations * 2.0; 
            }

            // Recalculate arrival/departure times and late penalties with extra rehandling time
            route.late_penalty = 0.0;
            double re_curr_time = 0.0;
            route.arrival_times[0] = 0.0;
            route.departure_times[0] = 0.0;

            double current_onboard_cargo_weight = route_weight;
            double total_hybrid_cost = 0.0;
            double total_eco_cost = 0.0;

            for (size_t i = 1; i < len; ++i) {
                int prev = node_sequence[i - 1];
                int curr = node_sequence[i];

                double dist = dist_matrix.get_distance(prev, curr);
                double travel_t = dist_matrix.get_travel_time(prev, curr);
                
                // Calculate congestion multiplier
                double mult = (dist > 1e-4) ? (travel_t / dist) : 1.0;
                
                // Calculate Eco cost and Traditional Cost
                double cargo_ratio = current_onboard_cargo_weight / std::max(vehicle.max_weight, 1.0);
                double weight_factor = 1.0 + 0.5 * cargo_ratio; // full load burns 50% more fuel
                double jam_factor = 1.0 + 1.0 * (mult - 1.0);   // stop-and-go penalty
                double leg_eco_cost = dist * mult * weight_factor * jam_factor;
                double leg_traditional_cost = dist * mult;
                
                double leg_hybrid_cost = (1.0 - this->eco_weight) * leg_traditional_cost + this->eco_weight * leg_eco_cost;
                total_hybrid_cost += leg_hybrid_cost;
                total_eco_cost += leg_eco_cost;

                double arrival_t = re_curr_time + travel_t;
                const Location& curr_loc = locations[curr];

                // Time window check (Soft Time Window with late penalty)
                if (arrival_t > curr_loc.due_time) {
                    double delay = arrival_t - curr_loc.due_time;
                    route.late_penalty += delay * 50.0;
                }

                double extra_service_time = 0.0;
                if (curr != 0) {
                    for (int pkg_id : curr_loc.package_ids) {
                        if (package_violations.find(pkg_id) != package_violations.end()) {
                            extra_service_time += package_violations[pkg_id] * 2.0; // 2.0 units shifting penalty (~6 mins) per blocking package
                        }
                    }
                }

                double start_service_t = std::max(arrival_t, curr_loc.ready_time);
                double depart_t = start_service_t + curr_loc.service_time + extra_service_time;

                route.arrival_times[i] = arrival_t;
                route.departure_times[i] = depart_t;
                re_curr_time = depart_t;

                // Subtract delivered weight
                if (curr != 0) {
                    for (int pkg_id : curr_loc.package_ids) {
                        if (const Package* pkg = find_package(pkg_id, packages)) {
                            current_onboard_cargo_weight -= pkg->weight;
                        }
                    }
                    if (current_onboard_cargo_weight < 0.0) {
                        current_onboard_cargo_weight = 0.0;
                    }
                }
            }
            route.total_distance = total_hybrid_cost;
            route.scope3_emissions = total_eco_cost * 0.232; // 0.232 kg CO2 per km
            route.eco_weight = this->eco_weight;
        }
    }

    return route;
}

// --- ALNS Destroy Operators ---

std::vector<int> VRPTWSolver::random_destroy(
    std::vector<std::vector<int>>& sequences,
    int num_to_remove
) {
    std::vector<int> customer_nodes;
    for (const auto& seq : sequences) {
        for (size_t i = 1; i < seq.size() - 1; ++i) {
            customer_nodes.push_back(seq[i]);
        }
    }

    std::random_shuffle(customer_nodes.begin(), customer_nodes.end());
    
    int to_remove_count = std::min(num_to_remove, static_cast<int>(customer_nodes.size()));
    std::vector<int> removed(customer_nodes.begin(), customer_nodes.begin() + to_remove_count);

    // Remove them from current sequences
    for (auto& seq : sequences) {
        std::vector<int> clean_seq = {0};
        for (size_t i = 1; i < seq.size() - 1; ++i) {
            int node = seq[i];
            if (std::find(removed.begin(), removed.end(), node) == removed.end()) {
                clean_seq.push_back(node);
            }
        }
        clean_seq.push_back(0);
        seq = clean_seq;
    }

    return removed;
}

std::vector<int> VRPTWSolver::worst_cost_destroy(
    std::vector<std::vector<int>>& sequences,
    int num_to_remove,
    const std::vector<Vehicle>& vehicles,
    const std::vector<Location>& locations,
    const std::vector<Package>& packages,
    const DistanceMatrix& dist_matrix
) {
    struct WorstCostNode {
        int node_id;
        double cost_saving;
    };
    std::vector<WorstCostNode> cost_list;

    for (size_t r = 0; r < sequences.size(); ++r) {
        const auto& seq = sequences[r];
        if (seq.size() <= 2) continue;

        Vehicle v = vehicles[std::min(r, vehicles.size() - 1)];
        Route full_route = evaluate_route(seq, v.id, v, locations, packages, dist_matrix);
        double full_dist = full_route.get_cost();

        for (size_t i = 1; i < seq.size() - 1; ++i) {
            std::vector<int> reduced_seq = seq;
            reduced_seq.erase(reduced_seq.begin() + i);

            Route reduced_route = evaluate_route(reduced_seq, v.id, v, locations, packages, dist_matrix);
            double reduced_dist = (reduced_seq.size() <= 2) ? 0.0 : reduced_route.get_cost();

            double saving = full_dist - reduced_dist;
            cost_list.push_back({seq[i], saving});
        }
    }

    // Sort descending by savings
    std::sort(cost_list.begin(), cost_list.end(), [](const WorstCostNode& a, const WorstCostNode& b) {
        return a.cost_saving > b.cost_saving;
    });

    int to_remove_count = std::min(num_to_remove, static_cast<int>(cost_list.size()));
    std::vector<int> removed;
    for (int i = 0; i < to_remove_count; ++i) {
        removed.push_back(cost_list[i].node_id);
    }

    // Remove from sequences
    for (auto& seq : sequences) {
        std::vector<int> clean_seq = {0};
        for (size_t i = 1; i < seq.size() - 1; ++i) {
            int node = seq[i];
            if (std::find(removed.begin(), removed.end(), node) == removed.end()) {
                clean_seq.push_back(node);
            }
        }
        clean_seq.push_back(0);
        seq = clean_seq;
    }

    return removed;
}

// --- ALNS Repair Operators ---

void VRPTWSolver::greedy_repair(
    std::vector<std::vector<int>>& sequences,
    const std::vector<int>& removed_nodes,
    const std::vector<Vehicle>& vehicles,
    const std::vector<Location>& locations,
    const std::vector<Package>& packages,
    const DistanceMatrix& dist_matrix
) {
    for (int node : removed_nodes) {
        double best_increase = 1e9;
        int best_route_idx = -1;
        int best_insert_pos = -1;

        for (size_t r = 0; r < sequences.size(); ++r) {
            const auto& seq = sequences[r];
            Vehicle v = vehicles[std::min(r, vehicles.size() - 1)];

            double old_dist = 0.0;
            if (seq.size() > 2) {
                Route old_r = evaluate_route(seq, v.id, v, locations, packages, dist_matrix);
                old_dist = old_r.get_cost();
            }

            for (size_t i = 1; i < seq.size(); ++i) {
                std::vector<int> cand_seq = seq;
                cand_seq.insert(cand_seq.begin() + i, node);

                Route eval = evaluate_route(cand_seq, v.id, v, locations, packages, dist_matrix);
                if (eval.valid) {
                    double increase = eval.get_cost() - old_dist;
                    if (increase < best_increase) {
                        best_increase = increase;
                        best_route_idx = static_cast<int>(r);
                        best_insert_pos = static_cast<int>(i);
                    }
                }
            }
        }

        // Insert at best position
        if (best_route_idx != -1) {
            sequences[best_route_idx].insert(sequences[best_route_idx].begin() + best_insert_pos, node);
        } else {
            // Create a new route if we have empty vehicles
            if (sequences.size() < vehicles.size()) {
                sequences.push_back({0, node, 0});
            }
        }
    }
}

void VRPTWSolver::regret_repair(
    std::vector<std::vector<int>>& sequences,
    const std::vector<int>& removed_nodes,
    const std::vector<Vehicle>& vehicles,
    const std::vector<Location>& locations,
    const std::vector<Package>& packages,
    const DistanceMatrix& dist_matrix
) {
    struct RegretNode {
        int node_id;
        double regret_value;
        int best_route_idx;
        int best_insert_pos;
    };
    std::vector<RegretNode> regret_list;

    for (int node : removed_nodes) {
        std::vector<double> insertion_costs;
        int best_r_idx = -1;
        int best_ins_pos = -1;
        double best_cost = 1e9;

        for (size_t r = 0; r < sequences.size(); ++r) {
            const auto& seq = sequences[r];
            Vehicle v = vehicles[std::min(r, vehicles.size() - 1)];

            double old_dist = 0.0;
            if (seq.size() > 2) {
                Route old_r = evaluate_route(seq, v.id, v, locations, packages, dist_matrix);
                old_dist = old_r.get_cost();
            }

            double min_route_increase = 1e9;
            int min_route_pos = -1;

            for (size_t i = 1; i < seq.size(); ++i) {
                std::vector<int> cand_seq = seq;
                cand_seq.insert(cand_seq.begin() + i, node);

                Route eval = evaluate_route(cand_seq, v.id, v, locations, packages, dist_matrix);
                if (eval.valid) {
                    double increase = eval.get_cost() - old_dist;
                    if (increase < min_route_increase) {
                        min_route_increase = increase;
                        min_route_pos = static_cast<int>(i);
                    }
                }
            }

            if (min_route_pos != -1) {
                insertion_costs.push_back(min_route_increase);
                if (min_route_increase < best_cost) {
                    best_cost = min_route_increase;
                    best_r_idx = static_cast<int>(r);
                    best_ins_pos = min_route_pos;
                }
            } else {
                insertion_costs.push_back(1e9); // Invalid
            }
        }

        std::sort(insertion_costs.begin(), insertion_costs.end());

        double regret = 0.0;
        if (insertion_costs.size() >= 2) {
            regret = insertion_costs[1] - insertion_costs[0];
        } else if (insertion_costs.size() == 1) {
            regret = 1e6; // High regret for only one valid route
        } else {
            regret = -1.0; // Impossible to insert
        }

        regret_list.push_back({node, regret, best_r_idx, best_ins_pos});
    }

    // Sort descending by regret value
    std::sort(regret_list.begin(), regret_list.end(), [](const RegretNode& a, const RegretNode& b) {
        return a.regret_value > b.regret_value;
    });

    for (const auto& rn : regret_list) {
        if (rn.best_route_idx != -1) {
            // Dynamically verify if still valid at the insertion time
            std::vector<int>& seq = sequences[rn.best_route_idx];
            Vehicle v = vehicles[std::min(static_cast<size_t>(rn.best_route_idx), vehicles.size() - 1)];
            
            std::vector<int> test_seq = seq;
            test_seq.insert(test_seq.begin() + rn.best_insert_pos, rn.node_id);
            
            Route eval = evaluate_route(test_seq, v.id, v, locations, packages, dist_matrix);
            if (eval.valid) {
                seq.insert(seq.begin() + rn.best_insert_pos, rn.node_id);
            } else {
                // Fallback to greedy repair if blocked
                std::vector<int> fallback = {rn.node_id};
                greedy_repair(sequences, fallback, vehicles, locations, packages, dist_matrix);
            }
        } else {
            if (sequences.size() < vehicles.size()) {
                sequences.push_back({0, rn.node_id, 0});
            }
        }
    }
}

int VRPTWSolver::select_operator(const std::vector<double>& weights) {
    double sum = 0.0;
    for (double w : weights) sum += w;
    
    double r = (static_cast<double>(std::rand()) / RAND_MAX) * sum;
    double current = 0.0;
    for (size_t i = 0; i < weights.size(); ++i) {
        current += weights[i];
        if (current >= r) {
            return static_cast<int>(i);
        }
    }
    return 0;
}

struct Saving {
    int i;
    int j;
    double val;
};

std::vector<Route> VRPTWSolver::solve_alns(
    const std::vector<Location>& locations,
    const std::vector<Vehicle>& vehicles,
    const std::vector<Package>& packages,
    int max_iterations,
    const std::vector<double>& external_matrix,
    double eco_weight
) {
    this->eco_weight = eco_weight;
    std::srand(101); // Stable random seed for repeatability

    DistanceMatrix dist_matrix;
    if (!external_matrix.empty()) {
        dist_matrix.initialize_from_matrix(external_matrix, static_cast<int>(locations.size()));
    } else {
        dist_matrix.initialize(locations);
    }

    int num_customers = static_cast<int>(locations.size()) - 1;
    if (num_customers <= 0 || vehicles.empty()) {
        return {};
    }

    // 1. Initial solution: Clarke-Wright Savings
    std::vector<std::vector<int>> sequences;
    for (int i = 1; i <= num_customers; ++i) {
        sequences.push_back({0, i, 0});
    }

    std::vector<Saving> savings;
    for (int i = 1; i <= num_customers; ++i) {
        for (int j = 1; j <= num_customers; ++j) {
            if (i == j) continue;
            double s = dist_matrix.get_distance(0, i) + dist_matrix.get_distance(0, j) - dist_matrix.get_distance(i, j);
            savings.push_back({i, j, s});
        }
    }
    std::sort(savings.begin(), savings.end(), [](const Saving& a, const Saving& b) {
        return a.val > b.val;
    });

    for (const auto& sv : savings) {
        int r_i_idx = -1;
        int r_j_idx = -1;
        for (size_t r = 0; r < sequences.size(); ++r) {
            const auto& seq = sequences[r];
            if (seq.size() >= 3) {
                if (seq[seq.size() - 2] == sv.i) r_i_idx = static_cast<int>(r);
                if (seq[1] == sv.j) r_j_idx = static_cast<int>(r);
            }
        }
        if (r_i_idx != -1 && r_j_idx != -1 && r_i_idx != r_j_idx) {
            std::vector<int> merged = sequences[r_i_idx];
            merged.pop_back();
            for (size_t k = 1; k < sequences[r_j_idx].size(); ++k) {
                merged.push_back(sequences[r_j_idx][k]);
            }
            Route evaluated = evaluate_route(merged, vehicles[0].id, vehicles[0], locations, packages, dist_matrix);
            if (evaluated.valid) {
                sequences[r_i_idx] = merged;
                sequences.erase(sequences.begin() + r_j_idx);
            }
        }
    }

    // Clean initial routes to fit within available vehicles count
    while (sequences.size() > vehicles.size()) {
        // Find route with minimum size and merge or remove
        sequences.pop_back();
    }

    // Evaluate initial total distance
    double best_cost = 0.0;
    int initial_placed_nodes = 0;
    for (size_t i = 0; i < sequences.size(); ++i) {
        Vehicle v = vehicles[std::min(i, vehicles.size() - 1)];
        Route r = evaluate_route(sequences[i], v.id, v, locations, packages, dist_matrix);
        best_cost += r.get_cost();
        initial_placed_nodes += static_cast<int>(sequences[i].size()) - 2;
    }
    int initial_unserved = num_customers - initial_placed_nodes;
    best_cost += initial_unserved * 10000.0;

    std::vector<std::vector<int>> best_sequences = sequences;
    std::vector<std::vector<int>> current_sequences = sequences;
    double current_cost = best_cost;

    // 2. ALNS parameter configurations
    std::vector<double> d_weights = {1.0, 1.0}; // 0: random, 1: worst cost
    std::vector<double> r_weights = {1.0, 1.0}; // 0: greedy, 1: regret
    std::vector<double> d_scores = {0.0, 0.0};
    std::vector<double> r_scores = {0.0, 0.0};
    std::vector<int> d_counts = {0, 0};
    std::vector<int> r_counts = {0, 0};

    const double lambda = 0.8; // adaptation rate
    const int decay_period = 10;
    
    // Number of nodes to destroy (around 20-30%)
    int num_to_destroy = std::max(1, static_cast<int>(0.25 * num_customers));

    // 3. ALNS Meta-Heuristic loop
    for (int iter = 0; iter < max_iterations; ++iter) {
        std::vector<std::vector<int>> temp_sequences = current_sequences;

        // Find all currently unserved nodes
        std::vector<bool> served(num_customers + 1, false);
        for (const auto& seq : temp_sequences) {
            for (size_t i = 1; i < seq.size() - 1; ++i) {
                if (seq[i] >= 0 && seq[i] <= num_customers) {
                    served[seq[i]] = true;
                }
            }
        }
        std::vector<int> unserved;
        for (int i = 1; i <= num_customers; ++i) {
            if (!served[i]) {
                unserved.push_back(i);
            }
        }

        // Roulette Wheel Selection
        int op_destroy = select_operator(d_weights);
        int op_repair = select_operator(r_weights);

        // Apply Destroy
        std::vector<int> removed;
        if (op_destroy == 0) {
            removed = random_destroy(temp_sequences, num_to_destroy);
        } else {
            removed = worst_cost_destroy(temp_sequences, num_to_destroy, vehicles, locations, packages, dist_matrix);
        }

        // Add currently unserved nodes to the removed list so they get a chance to be repaired/inserted
        for (int node : unserved) {
            if (std::find(removed.begin(), removed.end(), node) == removed.end()) {
                removed.push_back(node);
            }
        }

        // Apply Repair
        if (op_repair == 0) {
            greedy_repair(temp_sequences, removed, vehicles, locations, packages, dist_matrix);
        } else {
            regret_repair(temp_sequences, removed, vehicles, locations, packages, dist_matrix);
        }

        // Verify validity of temp solution
        bool valid_solution = true;
        double temp_cost = 0.0;
        int placed_nodes = 0;

        for (size_t i = 0; i < temp_sequences.size(); ++i) {
            Vehicle v = vehicles[std::min(i, vehicles.size() - 1)];
            Route r = evaluate_route(temp_sequences[i], v.id, v, locations, packages, dist_matrix);
            if (!r.valid && temp_sequences[i].size() > 2) {
                valid_solution = false;
                break;
            }
            temp_cost += r.get_cost();
            placed_nodes += static_cast<int>(temp_sequences[i].size()) - 2;
        }

        if (valid_solution) {
            // Soft unserved customer penalty (10000.0 per unserved customer)
            int unserved_count = num_customers - placed_nodes;
            temp_cost += unserved_count * 10000.0;

            double score = 0.0;
            if (temp_cost < best_cost - 1e-4) {
                // 1. Found a new global best!
                best_cost = temp_cost;
                best_sequences = temp_sequences;
                current_sequences = temp_sequences;
                current_cost = temp_cost;
                score = 10.0;
            } else if (temp_cost < current_cost - 1e-4) {
                // 2. Found an improved solution
                current_sequences = temp_sequences;
                current_cost = temp_cost;
                score = 5.0;
            } else if (temp_cost < current_cost * 1.05) {
                // 3. Accepted worse solution for search diversity (SA threshold)
                if (std::rand() % 100 < 15) {
                    current_sequences = temp_sequences;
                    current_cost = temp_cost;
                    score = 2.0;
                }
            }

            d_scores[op_destroy] += score;
            r_scores[op_repair] += score;
        }

        d_counts[op_destroy]++;
        r_counts[op_repair]++;

        // 4. Periodically update weights
        if ((iter + 1) % decay_period == 0) {
            for (int i = 0; i < 2; ++i) {
                if (d_counts[i] > 0) {
                    d_weights[i] = lambda * d_weights[i] + (1.0 - lambda) * (d_scores[i] / d_counts[i]);
                }
                if (r_counts[i] > 0) {
                    r_weights[i] = lambda * r_weights[i] + (1.0 - lambda) * (r_scores[i] / r_counts[i]);
                }
                // Reset
                d_scores[i] = 0.0;
                r_scores[i] = 0.0;
                d_counts[i] = 0;
                r_counts[i] = 0;
            }
        }
    }

    // Return the routes corresponding to best_sequences
    std::vector<Route> final_routes;
    for (size_t i = 0; i < best_sequences.size(); ++i) {
        if (i >= vehicles.size()) break;
        const Vehicle& vehicle = vehicles[i];
        Route route = evaluate_route(best_sequences[i], vehicle.id, vehicle, locations, packages, dist_matrix);
        final_routes.push_back(route);
    }

    return final_routes;
}

std::vector<Route> VRPTWSolver::solve(
    const std::vector<Location>& locations,
    const std::vector<Vehicle>& vehicles,
    const std::vector<Package>& packages
) {
    // Standard run uses 150 iterations of the ALNS solver
    return solve_alns(locations, vehicles, packages, 150);
}

} // namespace SmartLogistics
