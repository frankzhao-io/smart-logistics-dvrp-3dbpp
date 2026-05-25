#include "Packager.hpp"
#include <algorithm>
#include <cmath>

namespace SmartLogistics {

bool CornerPointPacker::check_overlap(const Placement& new_box, const std::vector<Placement>& placed_boxes) const {
    for (const auto& placed : placed_boxes) {
        bool x_overlap = (new_box.pos.x < placed.pos.x + placed.dx) && (placed.pos.x < new_box.pos.x + new_box.dx);
        bool y_overlap = (new_box.pos.y < placed.pos.y + placed.dy) && (placed.pos.y < new_box.pos.y + new_box.dy);
        bool z_overlap = (new_box.pos.z < placed.pos.z + placed.dz) && (placed.pos.z < new_box.pos.z + new_box.dz);
        if (x_overlap && y_overlap && z_overlap) {
            return true;
        }
    }
    return false;
}

std::vector<std::vector<double>> CornerPointPacker::get_orientations(double dx, double dy, double dz) const {
    // Return all 6 unique orientations of the package (length, width, height)
    // Permutations of {dx, dy, dz}
    std::vector<std::vector<double>> orients = {
        {dx, dy, dz},
        {dx, dz, dy},
        {dy, dx, dz},
        {dy, dz, dx},
        {dz, dx, dy},
        {dz, dy, dx}
    };
    // Remove duplicates to avoid redundant checks
    std::sort(orients.begin(), orients.end());
    orients.erase(std::unique(orients.begin(), orients.end()), orients.end());
    return orients;
}

LoadingPlan CornerPointPacker::pack(const Vehicle& vehicle, const std::vector<Package>& packages) {
    LoadingPlan plan;
    plan.vehicle_id = vehicle.id;
    plan.placed_success = false;

    if (packages.empty()) {
        plan.placed_success = true;
        return plan;
    }

    // Sort packages by volume descending, and break ties by weight descending
    std::vector<Package> sorted_packages = packages;
    std::sort(sorted_packages.begin(), sorted_packages.end(), [](const Package& a, const Package& b) {
        double vol_a = a.dx * a.dy * a.dz;
        double vol_b = b.dx * b.dy * b.dz;
        if (std::abs(vol_a - vol_b) > 1e-6) {
            return vol_a > vol_b;
        }
        return a.weight > b.weight;
    });

    double current_weight = 0.0;
    double placed_volume = 0.0;
    std::vector<Position> corner_points = {{0.0, 0.0, 0.0}};

    size_t placed_count = 0;

    for (const auto& pkg : sorted_packages) {
        bool placed_pkg = false;

        // Sort corner points: lowest Z, then lowest Y, then lowest X
        std::sort(corner_points.begin(), corner_points.end(), [](const Position& a, const Position& b) {
            if (std::abs(a.z - b.z) > 1e-6) return a.z < b.z;
            if (std::abs(a.y - b.y) > 1e-6) return a.y < b.y;
            return a.x < b.x;
        });

        for (size_t cp_idx = 0; cp_idx < corner_points.size(); ++cp_idx) {
            Position cp = corner_points[cp_idx];

            auto orientations = get_orientations(pkg.dx, pkg.dy, pkg.dz);
            for (size_t orient_idx = 0; orient_idx < orientations.size(); ++orient_idx) {
                double dx = orientations[orient_idx][0];
                double dy = orientations[orient_idx][1];
                double dz = orientations[orient_idx][2];

                // 1. Boundary check
                if (cp.x + dx > vehicle.Dx || cp.y + dy > vehicle.Dy || cp.z + dz > vehicle.Dz) {
                    continue;
                }

                // 2. Weight check
                if (current_weight + pkg.weight > vehicle.max_weight) {
                    continue;
                }

                // 3. Overlap check
                Placement potential_placement{pkg.id, cp, dx, dy, dz, static_cast<int>(orient_idx)};
                if (check_overlap(potential_placement, plan.placements)) {
                    continue;
                }

                // Found a valid placement!
                plan.placements.push_back(potential_placement);
                current_weight += pkg.weight;
                placed_volume += dx * dy * dz;
                placed_pkg = true;
                placed_count++;

                // Remove the used corner point
                corner_points.erase(corner_points.begin() + cp_idx);

                // Add 3 new corner points
                corner_points.push_back({cp.x + dx, cp.y, cp.z});
                corner_points.push_back({cp.x, cp.y + dy, cp.z});
                corner_points.push_back({cp.x, cp.y, cp.z + dz});

                // Filter out duplicate or covered corner points
                std::vector<Position> filtered_points;
                for (const auto& pt : corner_points) {
                    // Check if point is strictly inside any placed box
                    bool covered = false;
                    for (const auto& placed : plan.placements) {
                        bool inside_x = (pt.x >= placed.pos.x) && (pt.x < placed.pos.x + placed.dx);
                        bool inside_y = (pt.y >= placed.pos.y) && (pt.y < placed.pos.y + placed.dy);
                        bool inside_z = (pt.z >= placed.pos.z) && (pt.z < placed.pos.z + placed.dz);
                        if (inside_x && inside_y && inside_z) {
                            covered = true;
                            break;
                        }
                    }
                    if (!covered) {
                        // Check for duplicate in filtered list
                        bool duplicate = false;
                        for (const auto& existing : filtered_points) {
                            if (std::abs(existing.x - pt.x) < 1e-6 &&
                                std::abs(existing.y - pt.y) < 1e-6 &&
                                std::abs(existing.z - pt.z) < 1e-6) {
                                duplicate = true;
                                break;
                            }
                        }
                        if (!duplicate) {
                            filtered_points.push_back(pt);
                        }
                    }
                }
                corner_points = filtered_points;
                break; // Orientation loop
            }

            if (placed_pkg) {
                break; // Corner point loop
            }
        }
    }

    double vehicle_vol = vehicle.Dx * vehicle.Dy * vehicle.Dz;
    plan.vol_utilization = (placed_volume / vehicle_vol) * 100.0;
    plan.weight_utilization = (current_weight / vehicle.max_weight) * 100.0;
    plan.placed_success = (placed_count == packages.size());

    return plan;
}

} // namespace SmartLogistics
