#pragma once
#include <string>
#include <vector>

namespace SmartLogistics {

struct Package {
    int id;
    double dx; // Length along X
    double dy; // Width along Y
    double dz; // Height along Z
    double weight;
};

struct Position {
    double x;
    double y;
    double z;
};

struct Placement {
    int package_id;
    Position pos;
    double dx; // Placed length along X
    double dy; // Placed width along Y
    double dz; // Placed height along Z
    int orient; // Orientation index (e.g. 0: original, 1..5: rotated versions)
};

struct Vehicle {
    std::string id;
    double Dx; // Container Length along X
    double Dy; // Container Width along Y
    double Dz; // Container Height along Z
    double max_weight;
    double capacity = 0.0; // Max package quantity or general capacity metric if needed
    double empty_weight = 100.0; // Default empty truck weight for fuel/energy calculation
};

struct LoadingPlan {
    std::string vehicle_id;
    std::vector<Placement> placements;
    double vol_utilization = 0.0;
    double weight_utilization = 0.0;
    bool placed_success = false;
};

// VRPTW Structures
struct Location {
    int id;
    double x;
    double y;
    double ready_time;
    double due_time;
    double service_time;
    std::vector<int> package_ids; // Packages related to this customer
};

struct Route {
    std::string vehicle_id;
    std::vector<int> node_sequence;       // e.g. [0, 3, 5, 0] where 0 is depot
    std::vector<double> arrival_times;    // arrival time at each node in sequence
    std::vector<double> departure_times;  // departure time at each node
    double total_distance = 0.0;
    double total_weight = 0.0;            // sum of package weights on this route
    bool valid = true;
    double late_penalty = 0.0;            // late arrival penalty cost
    double rehandling_penalty = 0.0;      // cargo LIFO shifting rehandling penalty cost
    double scope3_emissions = 0.0;        // Scope 3 Carbon emissions (kg CO2)
    double eco_weight = 0.0;              // Optimization weight (0.0: cost, 1.0: eco)

    inline double get_cost() const {
        return total_distance + late_penalty + rehandling_penalty;
    }
};

} // namespace SmartLogistics
