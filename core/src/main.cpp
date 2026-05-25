#include "Common.hpp"
#include "Packager.hpp"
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

        if (mode == "pack") {
            // Parse packages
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

            // Parse vehicles (we use the first vehicle for packing-only tasks)
            if (!input_json.contains("vehicles") || input_json["vehicles"].empty()) {
                json err;
                err["error"] = "No vehicles specified in input JSON.";
                std::cout << err.dump(4) << std::endl;
                return 1;
            }

            const auto& v_item = input_json["vehicles"][0];
            Vehicle vehicle{
                v_item.at("id").get<std::string>(),
                v_item.at("Dx").get<double>(),
                v_item.at("Dy").get<double>(),
                v_item.at("Dz").get<double>(),
                v_item.at("max_weight").get<double>()
            };

            CornerPointPacker packer;
            LoadingPlan plan = packer.pack(vehicle, packages);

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
        } else {
            json err;
            err["error"] = "Mode '" + mode + "' is not supported in Phase 1.";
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
