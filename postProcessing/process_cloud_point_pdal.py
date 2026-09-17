# date: 30-08-2026
# author: MohantyB
# topic: historic aerial image processing
# description: script to process the cloud point using PDAL and generate DTM


import pdal
import json
import subprocess


project = "6946_OS69_341"

# # define the input cloud file path
# in_cloud_file_path = r"D:\OpenDroneMap\\" + project + r"\\" + project + r"_odm_georeferenced_model_cc.laz"
# # define the output cloud file path
# out_cloud_file_path = r"D:\OpenDroneMap\\" + project + r"\\" + project + r"_odm_georeferenced_model_cc_filtered.laz"
# out_dtm_file_path = r"D:\OpenDroneMap\\" + project + r"\\" + project + r"_odm_georeferenced_model_cc_filtered.tif"
# out_filled_dtm_file_path = r"D:\OpenDroneMap\\" + project + r"\\" + project + r"_odm_georeferenced_model_cc_filtered_filled.tif"

in_cloud_file_path = r"D:\OpenDroneMap\6946_OS69_341\dataset\run_1\outputs\6946_OS69_341_run_1_odm_georeferenced_model_cc.laz"
out_cloud_file_path = r"D:\OpenDroneMap\6946_OS69_341\dataset\run_1\outputs\6946_OS69_341_run_1_odm_georeferenced_model_cc_filtered.laz"
out_dtm_file_path = r"D:\OpenDroneMap\6946_OS69_341\dataset\run_1\outputs\6946_OS69_341_run_1_odm_georeferenced_model_cc_filtered.tif"
out_filled_dtm_file_path = r"D:\OpenDroneMap\6946_OS69_341\dataset\run_1\outputs\6946_OS69_341_run_1_odm_georeferenced_model_cc_filtered_filled.tif"

def get_metadata(cloud_file_path):
    info_pipeline_json = {"pipeline": [cloud_file_path]}
    info_pipeline = pdal.Pipeline(json.dumps(info_pipeline_json))
    info_pipeline.execute()
    metadata = info_pipeline.metadata
    m = metadata["metadata"]["readers.las"]
    print("name:", cloud_file_path)
    print("Number of points in the cloud:", m["count"])
    print("Projection of the cloud:", m["srs"]["proj4"])
    print("Min X, Max X:", m["minx"], m["maxx"])
    print("Min Y, Max Y:", m["miny"], m["maxy"])
    print("Min Z, Max Z:", m["minz"], m["maxz"])
    print("Width of the cloud:", m["maxx"] - m["minx"])
    print("Height of the cloud:", m["maxy"] - m["miny"])
    print("Relief of the cloud:", m["maxz"] - m["minz"])
    print("Area of the cloud:", (m["maxx"] - m["minx"]) * (m["maxy"] - m["miny"]))
    density = m["count"] / ((m["maxx"] - m["minx"]) * (m["maxy"] - m["miny"]))
    print("Density of the cloud:", density)
    return {
        "count": m["count"],
        "srs": m["srs"]["proj4"],
        "minx": m["minx"],
        "maxx": m["maxx"],
        "miny": m["miny"],
        "maxy": m["maxy"],
        "minz": m["minz"],
        "maxz": m["maxz"],
        "density": density
    }



in_metadata = get_metadata(in_cloud_file_path)


#  statistical outlier removal parameters - https://pdal.io/en/2.9.0/stages/filters.outlier.html#statistical-method
statistical_outlier_mean_k = 12 # k nearest neighbors
statistical_outlier_multiplier = 2.5 # mean distance multiplier
#  radius outlier removal parameters - https://pdal.io/en/2.9.0/stages/filters.outlier.html#radius-method
radius_outlier_radius = 2.0 # search radius
radius_outlier_min_k = 4 # minimum number of neighbors
# smrf parameters - https://pdal.io/en/2.9.0/stages/filters.smrf.html#filters-smrf
# Simple Morphological Filter (SMRF)
smrf_window = 10 # max window size
smrf_slope = 1.2 # slope threshold
smrf_threshold = 1.0 # elevation threshold (Maximum vertical distance above the estimated ground surface for a point to still be considered ground)
smrf_scalar = 1.25 # elevation scalar (elevation threshold tollerance)


pipeline_json = {
    "pipeline": [
        in_cloud_file_path,
        {
            "type": "filters.outlier",
            "method": "statistical",
            "mean_k": statistical_outlier_mean_k,
            "multiplier": statistical_outlier_multiplier
        },
        {
            "type": "filters.outlier",
            "method": "radius",
            "radius": radius_outlier_radius,
            "min_k": radius_outlier_min_k
        },
        # {
        #     "type":"filters.range",
        #     "limits":"Classification![7:7]"
        # },
        {
            "type": "filters.smrf",
            "window": smrf_window,
            "slope": smrf_slope,
            "threshold": smrf_threshold,
            "scalar": smrf_scalar
        },
        {
        "type":"filters.expression",
        "expression":"Classification == 2"
        },
        {
            "type": "filters.reprojection",
            "out_srs": "EPSG:27700"
        },
        out_cloud_file_path
    ]
}

pipeline = pdal.Pipeline(json.dumps(pipeline_json))
num_points = pipeline.execute()

print(f"Ground points retained: {num_points}")

out_metadata = get_metadata(out_cloud_file_path)

print(f"Filtered cloud metadata: {out_metadata}")


# ----------------------- generate the DTM from the filtered point cloud using IDW interpolation

pipeline_json = {
    "pipeline": [
        out_cloud_file_path,
        {
            "type": "writers.gdal",
            "filename": out_dtm_file_path,
            "resolution": 0.5,
            "radius": 1.5,
            "output_type": "idw",
            "gdaldriver": "GTiff",
            "data_type": "float32",
            "nodata": -9999,
            "gdalopts": "COMPRESS=DEFLATE,TILED=YES"
        }
    ]
}

pipeline = pdal.Pipeline(json.dumps(pipeline_json))
pipeline.execute()

print(f"DTM saved as {out_dtm_file_path}")


# ----------------------- fill the DTM using GDAL FillNodata
distance = 5 # maximum distance to search for valid data to fill nodata pixels

gdal_fill_nodata_command = f'gdal_fillnodata -md {distance} -of GTiff -co "COMPRESS=DEFLATE" -co "TILED=YES" "{out_dtm_file_path}" "{out_filled_dtm_file_path}"'
subprocess.run(gdal_fill_nodata_command, shell=True, check=True)

print(f"Filled DTM saved as {out_filled_dtm_file_path}")
