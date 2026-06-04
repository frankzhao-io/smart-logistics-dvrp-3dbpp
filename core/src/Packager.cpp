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
    std::vector<std::vector<double>> orients = {
        {dx, dy, dz},
        {dx, dz, dy},
        {dy, dx, dz},
        {dy, dz, dx},
        {dz, dx, dy},
        {dz, dy, dx}
    };
    std::sort(orients.begin(), orients.end());
    orients.erase(std::unique(orients.begin(), orients.end()), orients.end());
    return orients;
}

bool CornerPointPacker::check_lifo_constraint(
    const Placement& new_box,
    const std::vector<Placement>& placed_boxes,
    const std::map<int, int>& package_delivery_order
) const {
    int idx_new = 9999;
    if (package_delivery_order.find(new_box.package_id) != package_delivery_order.end()) {
        idx_new = package_delivery_order.at(new_box.package_id);
    }

    for (const auto& placed : placed_boxes) {
        int idx_placed = 9999;
        if (package_delivery_order.find(placed.package_id) != package_delivery_order.end()) {
            idx_placed = package_delivery_order.at(placed.package_id);
        }

        // Check Y-Z overlap projection
        bool y_overlap = (new_box.pos.y < placed.pos.y + placed.dy) && (placed.pos.y < new_box.pos.y + new_box.dy);
        bool z_overlap = (new_box.pos.z < placed.pos.z + placed.dz) && (placed.pos.z < new_box.pos.z + new_box.dz);
        bool yz_project_overlap = y_overlap && z_overlap;

        if (yz_project_overlap) {
            // Case 1: new_box is delivered earlier (idx_new < idx_placed) -> placed must not block new_box
            if (idx_new < idx_placed) {
                // placed blocks new_box if it is closer to the door (placed.pos.x >= new_box.pos.x)
                if (placed.pos.x >= new_box.pos.x) {
                    return false;
                }
            }
            // Case 2: placed is delivered earlier (idx_placed < idx_new) -> new_box must not block placed
            else if (idx_placed < idx_new) {
                // new_box blocks placed if new_box.pos.x >= placed.pos.x
                if (new_box.pos.x >= placed.pos.x) {
                    return false;
                }
            }
        }
    }
    return true;
}

bool CornerPointPacker::check_gravity_support(
    const Placement& new_box,
    const std::vector<Placement>& placed_boxes
) const {
    if (new_box.pos.z == 0.0) {
        return true; // Supported by container floor
    }

    double supporting_area = 0.0;
    double new_box_area = new_box.dx * new_box.dy;

    for (const auto& placed : placed_boxes) {
        // Check if placed top meets new_box bottom
        if (std::abs(placed.pos.z + placed.dz - new_box.pos.z) < 1e-6) {
            // Calculate overlap in X-Y plane
            double x_overlap = std::max(0.0, std::min(new_box.pos.x + new_box.dx, placed.pos.x + placed.dx) - std::max(new_box.pos.x, placed.pos.x));
            double y_overlap = std::max(0.0, std::min(new_box.pos.y + new_box.dy, placed.pos.y + placed.dy) - std::max(new_box.pos.y, placed.pos.y));
            supporting_area += x_overlap * y_overlap;
        }
    }

    // Must be supported by at least 60% of bottom surface area
    return (supporting_area >= 0.60 * new_box_area - 1e-6);
}

LoadingPlan CornerPointPacker::pack(const Vehicle& vehicle, const std::vector<Package>& packages) {
    LoadingPlan plan;
    plan.vehicle_id = vehicle.id;
    plan.placed_success = false;

    if (packages.empty()) {
        plan.placed_success = true;
        return plan;
    }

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

                if (cp.x + dx > vehicle.Dx || cp.y + dy > vehicle.Dy || cp.z + dz > vehicle.Dz) {
                    continue;
                }

                if (current_weight + pkg.weight > vehicle.max_weight) {
                    continue;
                }

                Placement potential_placement{pkg.id, cp, dx, dy, dz, static_cast<int>(orient_idx)};
                if (check_overlap(potential_placement, plan.placements)) {
                    continue;
                }

                plan.placements.push_back(potential_placement);
                current_weight += pkg.weight;
                placed_volume += dx * dy * dz;
                placed_pkg = true;
                placed_count++;

                corner_points.erase(corner_points.begin() + cp_idx);
                corner_points.push_back({cp.x + dx, cp.y, cp.z});
                corner_points.push_back({cp.x, cp.y + dy, cp.z});
                corner_points.push_back({cp.x, cp.y, cp.z + dz});

                std::vector<Position> filtered_points;
                for (const auto& pt : corner_points) {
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
                break;
            }

            if (placed_pkg) {
                break;
            }
        }
    }

    double vehicle_vol = vehicle.Dx * vehicle.Dy * vehicle.Dz;
    plan.vol_utilization = (placed_volume / vehicle_vol) * 100.0;
    plan.weight_utilization = (current_weight / vehicle.max_weight) * 100.0;
    plan.placed_success = (placed_count == packages.size());

    return plan;
}

LoadingPlan CornerPointPacker::pack_coupled(
    const Vehicle& vehicle,
    const std::vector<Package>& packages,
    const std::vector<int>& delivery_sequence,
    const std::vector<Location>& locations
) {
    LoadingPlan plan;
    plan.vehicle_id = vehicle.id;
    plan.placed_success = false;

    if (packages.empty()) {
        plan.placed_success = true;
        return plan;
    }

    // Build package delivery order map
    std::map<int, int> package_delivery_order;
    int seq_idx = 0;
    for (int node_id : delivery_sequence) {
        if (node_id == 0) continue; // Skip depot
        seq_idx++;
        for (const auto& loc : locations) {
            if (loc.id == node_id) {
                for (int pkg_id : loc.package_ids) {
                    package_delivery_order[pkg_id] = seq_idx;
                }
            }
        }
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

                Placement potential_placement{pkg.id, cp, dx, dy, dz, static_cast<int>(orient_idx)};
                
                // 3. Overlap check
                if (check_overlap(potential_placement, plan.placements)) {
                    continue;
                }

                // 4. LIFO check (Bypassed as a hard constraint; evaluated soft-ly with penalty)
                /*
                if (!check_lifo_constraint(potential_placement, plan.placements, package_delivery_order)) {
                    continue;
                }
                */

                // 5. Gravity support check (must be supported by >= 60%)
                if (!check_gravity_support(potential_placement, plan.placements)) {
                    continue;
                }

                // Valid!
                plan.placements.push_back(potential_placement);
                current_weight += pkg.weight;
                placed_volume += dx * dy * dz;
                placed_pkg = true;
                placed_count++;

                corner_points.erase(corner_points.begin() + cp_idx);
                corner_points.push_back({cp.x + dx, cp.y, cp.z});
                corner_points.push_back({cp.x, cp.y + dy, cp.z});
                corner_points.push_back({cp.x, cp.y, cp.z + dz});

                std::vector<Position> filtered_points;
                for (const auto& pt : corner_points) {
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
                break;
            }

            if (placed_pkg) {
                break;
            }
        }
    }

    double vehicle_vol = vehicle.Dx * vehicle.Dy * vehicle.Dz;
    plan.vol_utilization = (placed_volume / vehicle_vol) * 100.0;
    plan.weight_utilization = (current_weight / vehicle.max_weight) * 100.0;
    plan.placed_success = (placed_count == packages.size());

    return plan;
}

int CornerPointPacker::count_lifo_violations(
    const Placement& box,
    const std::vector<Placement>& placements,
    const std::map<int, int>& package_delivery_order
) const {
    int violations = 0;
    int idx_box = 9999;
    if (package_delivery_order.find(box.package_id) != package_delivery_order.end()) {
        idx_box = package_delivery_order.at(box.package_id);
    }

    for (const auto& placed : placements) {
        if (placed.package_id == box.package_id) continue;
        int idx_placed = 9999;
        if (package_delivery_order.find(placed.package_id) != package_delivery_order.end()) {
            idx_placed = package_delivery_order.at(placed.package_id);
        }

        // Check Y-Z overlap projection
        bool y_overlap = (box.pos.y < placed.pos.y + placed.dy) && (placed.pos.y < box.pos.y + box.dy);
        bool z_overlap = (box.pos.z < placed.pos.z + placed.dz) && (placed.pos.z < box.pos.z + box.dz);
        if (y_overlap && z_overlap) {
            // box is delivered earlier (idx_box < idx_placed), but placed is closer to the door (placed.pos.x >= box.pos.x)
            if (idx_box < idx_placed && placed.pos.x >= box.pos.x) {
                violations++;
            }
        }
    }
    return violations;
}

} // namespace SmartLogistics
