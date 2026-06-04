#pragma once
#include "Common.hpp"
#include <vector>
#include <string>
#include <memory>
#include <map>

namespace SmartLogistics {

class DistanceMatrix {
public:
    DistanceMatrix() = default;
    void initialize(const std::vector<Location>& locations);
    void initialize_from_matrix(const std::vector<double>& flat_matrix, int num_locs);
    
    // Fast O(1) flattened query
    inline double get_distance(int from_idx, int to_idx) const {
        return matrix[from_idx * num_locations + to_idx];
    }

    inline double get_travel_time(int from_idx, int to_idx) const {
        return get_distance(from_idx, to_idx);
    }

private:
    std::vector<double> matrix;
    int num_locations = 0;
};

class VRPTWSolver {
public:
    VRPTWSolver() = default;

    // Solves the static VRPTW problem using ALNS adaptive search
    std::vector<Route> solve(
        const std::vector<Location>& locations,
        const std::vector<Vehicle>& vehicles,
        const std::vector<Package>& packages
    );

    // Dynamic execution of ALNS meta-heuristic with configurable iterations
    std::vector<Route> solve_alns(
        const std::vector<Location>& locations,
        const std::vector<Vehicle>& vehicles,
        const std::vector<Package>& packages,
        int max_iterations,
        const std::vector<double>& external_matrix = {},
        double eco_weight = 0.0
    );

    // Evaluates a given route sequence and calculates times, weights, and validity
    Route evaluate_route(
        const std::vector<int>& node_sequence,
        const std::string& vehicle_id,
        const Vehicle& vehicle,
        const std::vector<Location>& locations,
        const std::vector<Package>& packages,
        const DistanceMatrix& dist_matrix
    ) const;

private:
    // Helper to find a package by ID
    const Package* find_package(int pkg_id, const std::vector<Package>& packages) const;

    // --- ALNS Destroy Operators ---
    std::vector<int> random_destroy(
        std::vector<std::vector<int>>& sequences,
        int num_to_remove
    );

    std::vector<int> worst_cost_destroy(
        std::vector<std::vector<int>>& sequences,
        int num_to_remove,
        const std::vector<Vehicle>& vehicles,
        const std::vector<Location>& locations,
        const std::vector<Package>& packages,
        const DistanceMatrix& dist_matrix
    );

    // --- ALNS Repair Operators ---
    void greedy_repair(
        std::vector<std::vector<int>>& sequences,
        const std::vector<int>& removed_nodes,
        const std::vector<Vehicle>& vehicles,
        const std::vector<Location>& locations,
        const std::vector<Package>& packages,
        const DistanceMatrix& dist_matrix
    );

    void regret_repair(
        std::vector<std::vector<int>>& sequences,
        const std::vector<int>& removed_nodes,
        const std::vector<Vehicle>& vehicles,
        const std::vector<Location>& locations,
        const std::vector<Package>& packages,
        const DistanceMatrix& dist_matrix
    );

    // Roulette wheel selection helper
    int select_operator(const std::vector<double>& weights);

    double eco_weight = 0.0; // Dynamic optimization weight (0.0: cost, 1.0: ESG carbon)
};

} // namespace SmartLogistics
