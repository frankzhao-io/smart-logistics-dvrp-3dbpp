#pragma once
#include "Common.hpp"
#include <vector>
#include <map>

namespace SmartLogistics {

class CornerPointPacker {
public:
    CornerPointPacker() = default;

    // Phase 1: Packs a set of packages into a vehicle. Returns the LoadingPlan.
    LoadingPlan pack(const Vehicle& vehicle, const std::vector<Package>& packages);

    // Phase 3: Coupled Packing with LIFO and Gravity constraints
    LoadingPlan pack_coupled(
        const Vehicle& vehicle,
        const std::vector<Package>& packages,
        const std::vector<int>& delivery_sequence,
        const std::vector<Location>& locations
    );

    int count_lifo_violations(
        const Placement& box,
        const std::vector<Placement>& placements,
        const std::map<int, int>& package_delivery_order
    ) const;

private:
    // Checks if a box of size (dx, dy, dz) placed at (x, y, z) overlaps with any already placed boxes
    bool check_overlap(const Placement& new_box, const std::vector<Placement>& placed_boxes) const;

    // Helper to generate the 6 possible orientations of a package
    std::vector<std::vector<double>> get_orientations(double dx, double dy, double dz) const;

    // Checks LIFO constraint for a potential placement
    bool check_lifo_constraint(
        const Placement& new_box,
        const std::vector<Placement>& placed_boxes,
        const std::map<int, int>& package_delivery_order
    ) const;

    // Checks Gravity Support constraint for a potential placement
    bool check_gravity_support(
        const Placement& new_box,
        const std::vector<Placement>& placed_boxes
    ) const;
};

} // namespace SmartLogistics
