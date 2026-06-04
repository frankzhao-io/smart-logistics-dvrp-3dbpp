#include "Common.hpp"
#include "Packager.hpp"
#include "Router.hpp"
#include "json.hpp"
#include <iostream>
#include <string>

using json = nlohmann::json;
using namespace SmartLogistics;

int main() {
    try {
        json input_json;
        std::cin >> input_json;

        // Determine run mode (defaults to "pack" for Phase 1)
        std::string mode = "pack";
        if (input_json.contains("mode")) {
            mode = input_json["mode"];
        }

        // Shared parsing of packages
        std::vector<Package> packages;
        if (input_json.contains("packages")) {
            for (const auto& item : input_json["packages"]) {
                packages.push_back(Package{
                    item.at("id").get<int>(),
                    item.at("dx").get<double>(),
                    item.at("dy").get<double>(),
                    item.at("dz").get<double>(),
                    item.at("weight").get<double>()
                });
            }
        }

        // Shared parsing of vehicles
        std::vector<Vehicle> vehicles;
        if (input_json.contains("vehicles")) {
            for (const auto& item : input_json["vehicles"]) {
                Vehicle v;
                v.id = item.at("id").get<std::string>();
                v.Dx = item.at("Dx").get<double>();
                v.Dy = item.at("Dy").get<double>();
                v.Dz = item.at("Dz").get<double>();
                v.max_weight = item.at("max_weight").get<double>();
                if (item.contains("capacity")) {
                    v.capacity = item.at("capacity").get<double>();
                }
                if (item.contains("empty_weight")) {
                    v.empty_weight = item.at("empty_weight").get<double>();
                }
                vehicles.push_back(v);
            }
        }

        if (mode == "pack") {
            if (vehicles.empty()) {
                json err;
                err["error"] = "No vehicles specified in input JSON.";
                std::cout << err.dump(4) << std::endl;
                return 1;
            }

            CornerPointPacker packer;
            LoadingPlan plan;

            if (input_json.contains("delivery_sequence") && input_json.contains("locations")) {
                std::vector<int> delivery_sequence;
                for (const auto& item : input_json["delivery_sequence"]) {
                    delivery_sequence.push_back(item.get<int>());
                }

                std::vector<Location> locations;
                for (const auto& item : input_json["locations"]) {
                    Location loc;
                    loc.id = item.at("id").get<int>();
                    loc.x = item.at("x").get<double>();
                    loc.y = item.at("y").get<double>();
                    loc.ready_time = item.at("ready_time").get<double>();
                    loc.due_time = item.at("due_time").get<double>();
                    loc.service_time = item.at("service_time").get<double>();
                    if (item.contains("package_ids")) {
                        for (const auto& pkg_id : item["package_ids"]) {
                            loc.package_ids.push_back(pkg_id.get<int>());
                        }
                    }
                    locations.push_back(loc);
                }

                plan = packer.pack_coupled(vehicles[0], packages, delivery_sequence, locations);
            } else {
                plan = packer.pack(vehicles[0], packages);
            }

            // Serialize output LoadingPlan
            json output;
            output["vehicle_id"] = plan.vehicle_id;
            output["placed_success"] = plan.placed_success;
            output["vol_utilization"] = plan.vol_utilization;
            output["weight_utilization"] = plan.weight_utilization;

            json placements_arr = json::array();
            for (const auto& pl : plan.placements) {
                json pl_json;
                pl_json["package_id"] = pl.package_id;
                pl_json["pos"] = {{"x", pl.pos.x}, {"y", pl.pos.y}, {"z", pl.pos.z}};
                pl_json["dx"] = pl.dx;
                pl_json["dy"] = pl.dy;
                pl_json["dz"] = pl.dz;
                pl_json["orient"] = pl.orient;
                placements_arr.push_back(pl_json);
            }
            output["placements"] = placements_arr;

            std::cout << output.dump(4) << std::endl;

        } else if (mode == "route") {
            // Parse locations
            std::vector<Location> locations;
            if (!input_json.contains("locations") || input_json["locations"].empty()) {
                json err;
                err["error"] = "Missing locations for route optimization.";
                std::cout << err.dump(4) << std::endl;
                return 1;
            }

            for (const auto& item : input_json["locations"]) {
                Location loc;
                loc.id = item.at("id").get<int>();
                loc.x = item.at("x").get<double>();
                loc.y = item.at("y").get<double>();
                loc.ready_time = item.at("ready_time").get<double>();
                loc.due_time = item.at("due_time").get<double>();
                loc.service_time = item.at("service_time").get<double>();
                
                if (item.contains("package_ids")) {
                    for (const auto& pkg_id : item["package_ids"]) {
                        loc.package_ids.push_back(pkg_id.get<int>());
                    }
                }
                locations.push_back(loc);
            }

            if (vehicles.empty()) {
                json err;
                err["error"] = "No vehicles specified for route optimization.";
                std::cout << err.dump(4) << std::endl;
                return 1;
            }

            int max_iterations = 150;
            if (input_json.contains("iterations")) {
                max_iterations = input_json["iterations"].get<int>();
            }

            double eco_weight = 0.0;
            if (input_json.contains("eco_weight")) {
                eco_weight = input_json["eco_weight"].get<double>();
            }

            std::vector<double> external_matrix;
            if (input_json.contains("distance_matrix")) {
                for (const auto& val : input_json["distance_matrix"]) {
                    external_matrix.push_back(val.get<double>());
                }
            }

            VRPTWSolver solver;
            std::vector<Route> routes = solver.solve_alns(locations, vehicles, packages, max_iterations, external_matrix, eco_weight);

            // Serialize output routes
            json output;
            json routes_arr = json::array();
            for (const auto& rt : routes) {
                json rt_json;
                rt_json["vehicle_id"] = rt.vehicle_id;
                rt_json["node_sequence"] = rt.node_sequence;
                rt_json["arrival_times"] = rt.arrival_times;
                rt_json["departure_times"] = rt.departure_times;
                rt_json["total_distance"] = rt.total_distance;
                rt_json["total_weight"] = rt.total_weight;
                rt_json["valid"] = rt.valid;
                rt_json["late_penalty"] = rt.late_penalty;
                rt_json["rehandling_penalty"] = rt.rehandling_penalty;
                rt_json["scope3_emissions"] = rt.scope3_emissions;
                rt_json["eco_weight"] = rt.eco_weight;
                routes_arr.push_back(rt_json);
            }
            output["routes"] = routes_arr;

            std::cout << output.dump(4) << std::endl;

        } else {
            json err;
            err["error"] = "Mode '" + mode + "' is not supported.";
            std::cout << err.dump(4) << std::endl;
            return 1;
        }
    } catch (const std::exception& e) {
        json err;
        err["error"] = std::string("C++ Exception: ") + e.what();
        std::cout << err.dump(4) << std::endl;
        return 1;
    }
    return 0;
}
