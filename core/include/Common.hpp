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
};

struct LoadingPlan {
    std::string vehicle_id;
    std::vector<Placement> placements;
    double vol_utilization = 0.0;
    double weight_utilization = 0.0;
    bool placed_success = false;
};

} // namespace SmartLogistics
