#pragma once
#include "Common.hpp"
#include <vector>
#include <string>
#include <memory>

namespace SmartLogistics {

class DistanceMatrix {
public:
    DistanceMatrix() = default;
    void initialize(const std::vector<Location>& locations);
    
    // Fast O(1) flattened query
    inline double get_distance(int from_idx, int to_idx) const {
        return matrix[from_idx * num_locations + to_idx];
    }

    inline double get_travel_time(int from_idx, int to_idx) const {
        // In simple model, travel time equals distance (speed = 1.0)
        return get_distance(from_idx, to_idx);
    }

private:
    std::vector<double> matrix;
    int num_locations = 0;
};

class VRPTWSolver {
public:
    VRPTWSolver() = default;

    // Solves the static VRPTW problem and returns route solutions
    std::vector<Route> solve(
        const std::vector<Location>& locations,
        const std::vector<Vehicle>& vehicles,
        const std::vector<Package>& packages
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
};

} // namespace SmartLogistics
