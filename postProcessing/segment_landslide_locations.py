
import sys
import subprocess
from osgeo import gdal
import numpy as np
sys.path.append("C:\\Users\\c25045127\\OneDrive - Cardiff University\\data_analysis\\structureFromMotion\\utils\\")
import common_python_functions as cpf


ref_raster_path = f"D:\\OpenDroneMap\\8101_JAS_part_1\\dataset\\run_1\\outputs\\8101_JAS_part_1_ref_dtm_cropped.tif"
sfm_raster_path = f"D:\\OpenDroneMap\\8101_JAS_part_1\\dataset\\run_1\\outputs\\8101_JAS_part_1_run_1_odm_georeferenced_model_cc_filtered_filled_resampled_sub_1_54.tif"
diff_raster_path = f"D:\\OpenDroneMap\\8101_JAS_part_1\\dataset\\run_1\\outputs\\8101_JAS_part_1_run_1_odm_georeferenced_model_cc_filtered_filled_resampled_sub_1_54_diff_ref.tif"
stable_mask_tif = f"D:\\DoD\\co_registartion\\8101_JAS_part_1\\8101_JAS_part_1_coregistartion_polygon_1_buffered.tif"

slope_raster_path = f"D:\\OpenDroneMap\\8101_JAS_part_1\\dataset\\run_1\\outputs\\8101_JAS_part_1_ref_dtm_cropped_slope.tif"
slope_mask_expanded_raster_path = f"D:\\OpenDroneMap\\8101_JAS_part_1\\dataset\\run_1\\outputs\\8101_JAS_part_1_ref_dtm_cropped_slope_mask_expanded.tif"
classified_raster_path = f"D:\\OpenDroneMap\\8101_JAS_part_1\\dataset\\run_1\\outputs\\8101_JAS_part_1_run_1_odm_georeferenced_model_cc_filtered_filled_resampled_sub_1_54_diff_ref_classified.tif"

slope_trehsold = 30  # slope threshold in degrees



def nmad(data):
    data = np.asarray(data)
    med = np.nanmedian(data)
    return 1.4826 * np.nanmedian(np.abs(data - med))


#  create slope raster from the reference DTM
gdaldem_slope_command = f'gdaldem slope "{ref_raster_path}" "{slope_raster_path}" -co "COMPRESS=DEFLATE" -co "TILED=YES"'
subprocess.run(gdaldem_slope_command, shell=True, check=True)


#  read the slope raster and get the slope values
slope_dataset = gdal.Open(slope_raster_path)
slope_array = slope_dataset.ReadAsArray()
slope_nodata_value = slope_dataset.GetRasterBand(1).GetNoDataValue()
# creat a mask of location where slope is greater than the threshold and not nodata
slope_mask = (slope_array > slope_trehsold) & (slope_array != slope_nodata_value)
# expand the slope mask to include neighboring pixels within a 5x5 window
from scipy.ndimage import binary_dilation
slope_mask_expanded = binary_dilation(slope_mask, structure=np.ones((5, 5))).astype(slope_mask.dtype)
#  save the expanded slope mask as a new raster
cpf.write_geotiff(slope_mask_expanded.astype(np.uint8), slope_mask_expanded_raster_path, xmin=slope_dataset.GetGeoTransform()[0], ymax=slope_dataset.GetGeoTransform()[3], res=slope_dataset.GetGeoTransform()[1], data_type='uint8', crs=slope_dataset.GetProjection(), nodata=0)


#  read the stable mask raster and get the mask values
stable_mask_dataset = gdal.Open(stable_mask_tif)
stable_mask_array = stable_mask_dataset.ReadAsArray()
stable_mask_nodata_value = stable_mask_dataset.GetRasterBand(1).GetNoDataValue()
#  change the stable mask value locations to 1 and otherwise 0
stable_locations = (stable_mask_array != stable_mask_nodata_value).astype(int)


#  read the difference raster and get the difference values
diff_dataset = gdal.Open(diff_raster_path)
diff_array = diff_dataset.ReadAsArray()
diff_nodata_value = diff_dataset.GetRasterBand(1).GetNoDataValue()
#  make nodata as nan
diff_array[diff_array == diff_nodata_value] = np.nan
#  get the values over stable mask excluding the nodata values
diff_value_over_stable_mask = diff_array[stable_locations == 1]

#  calculate the Normalized Median Absolute Deviation of the difference values over stable mask
nmad_diff = nmad(diff_value_over_stable_mask)
#  calculate Level of Detection (LoD) as 95% confidence interval of the NMAD, keeping it at 1 instead of 1.96 for a more conservative estimate
lod95 = 1 * nmad_diff

#  threshold based on the LoD
errosion_locations = diff_array > lod95
deposition_locations = diff_array < -lod95
#  apply the slope mask to the erosion locations
errosion_locations_on_slope = errosion_locations & slope_mask_expanded


#  make empty array of same dimension as the difference array to store the classified values
classified_array = np.zeros_like(diff_array, dtype=np.int8)
#  classify the locations
classified_array[errosion_locations_on_slope] = 1
# classified_array[deposition_locations] = 2
#  write the classified array to a new raster
cpf.write_geotiff(classified_array, classified_raster_path, xmin=diff_dataset.GetGeoTransform()[0], ymax=diff_dataset.GetGeoTransform()[3], res=diff_dataset.GetGeoTransform()[1], data_type='int8', crs=diff_dataset.GetProjection(), nodata=0)

#  polygonize the classified raster to get the polygons of the erosion locations
gdal_polygonize_command = f'gdal_polygonize "{classified_raster_path}" "{classified_raster_path.replace(".tif", ".shp")}" -f "ESRI Shapefile"'
subprocess.run(gdal_polygonize_command, shell=True, check=True)






# ----------------------------------------

# errosion_count_from_lod = np.count_nonzero(errosion_locations)
# errosion_count_from_lod_on_slope_before = np.count_nonzero(errosion_locations_on_slope)
# #  np.int64(11422), np.int64(135535), np.int64(139152), np.int64(142167), np.int64(145102), np.int64(147702), np.int64(150027), np.int64(152281)

# # i = 772
# # j = 607
# errosion_count_from_lod_on_slope_after = -1
# while errosion_count_from_lod_on_slope_before != errosion_count_from_lod_on_slope_after:
#     print(f"Before: {errosion_count_from_lod_on_slope_before}, After: {errosion_count_from_lod_on_slope_after}")
#     errosion_count_from_lod_on_slope_before = np.count_nonzero(errosion_locations_on_slope)
#     #  loop  over all errosion locations
#     for i in range(errosion_locations.shape[0]):
#         for j in range(errosion_locations.shape[1]):
#             if errosion_locations[i, j]:
#                 # Do something with each erosion location
#                 if errosion_locations_on_slope[i, j]:
#                     # print(f"Erosion location at ({i}, {j}) is alrerady on slope.")
#                     pass
#                 #  take a 3x3 window around the location and get the values from errosion_locations_on_slope
#                 window = errosion_locations_on_slope[max(0, i-1):min(errosion_locations_on_slope.shape[0], i+2), max(0, j-1):min(errosion_locations_on_slope.shape[1], j+2)]
#                 #  if any true in the window, change the location to true in errosion_locations_on_slope
#                 if np.any(window):
#                     errosion_locations_on_slope[i, j] = True
#                     # print(f"Erosion location at ({i}, {j}) is now on slope due to neighboring slope locations.")
#     errosion_count_from_lod_on_slope_after = np.count_nonzero(errosion_locations_on_slope)


# sieve_threshold = 5  # minimum number of pixels to keep a cluster
#  remove isolated pixels with gdal_sieve.py, keeping only clusters of 5 or more pixels
# gdal_sieve_command = f'gdal_sieve.py -st 5 -4 -co "COMPRESS=DEFLATE" -co "TILED=YES" "{classified_raster_path}" "{classified_raster_path.replace(".tif", "_sieved.tif")}"'
# subprocess.run(gdal_sieve_command, shell=True, check=True)
