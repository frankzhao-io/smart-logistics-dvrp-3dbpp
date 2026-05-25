#pragma once
#include "Common.hpp"
#include <vector>

namespace SmartLogistics {

class CornerPointPacker {
public:
    CornerPointPacker() = default;

    // Packs a set of packages into a vehicle. Returns the LoadingPlan.
    LoadingPlan pack(const Vehicle& vehicle, const std::vector<Package>& packages);

private:
    // Checks if a box of size (dx, dy, dz) placed at (x, y, z) overlaps with any already placed boxes
    bool check_overlap(const Placement& new_box, const std::vector<Placement>& placed_boxes) const;

    // Helper to generate the 6 possible orientations of a package
    std::vector<std::vector<double>> get_orientations(double dx, double dy, double dz) const;
};

} // namespace SmartLogistics
