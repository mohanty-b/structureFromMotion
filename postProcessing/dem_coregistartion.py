

import geopandas as gpd
from osgeo import gdal
import subprocess
import math

import xdem
import numpy as np


resampling_method = "med"  # Options: 'near', 'bilinear', 'cubic', 'cubicspline', 'lanczos', 'average', 'mode', 'med'
buffer_distance = 0  # buffer distance in the same units as the shapefile's CRS


# ref_dtm_path = "D:\\datasets\\wcmc\\dtm\\wales_dtm_32bit_cog.tif"
# co_reg_line_path = "D:\\DoD\\co_registartion\\6946_OS69_341\\6946_OS69_341_coregistartion_polygon_1.shp"
# aoi_path = "D:\\DoD\\co_registartion\\6946_OS69_341\\6946_OS69_341_aoi.shp"
# co_reg_line_buffered_path = co_reg_line_path.replace(".shp", "_buffered.shp")
# co_reg_line_buffered_raster_path = co_reg_line_buffered_path.replace(".shp", ".tif")

# sfm_dem_path = "D:\\OpenDroneMap\\6946_OS69_341\\dataset\\run_2\\outputs\\6946_OS69_341_run_2_odm_georeferenced_model_cc_filtered_filled.tif"
# ref_dem_croped_path = "D:\\OpenDroneMap\\6946_OS69_341\\dataset\\run_2\\outputs\\6946_OS69_341_ref_dtm_cropped.tif"
# sfm_dem_resampled_path = "D:\\OpenDroneMap\\6946_OS69_341\\dataset\\run_2\\outputs\\6946_OS69_341_run_2_odm_georeferenced_model_cc_filtered_filled_resampled.tif"



ref_dtm_path = "D:\\datasets\\wcmc\\dtm\\wales_dtm_32bit_cog.tif"
co_reg_line_path = "D:\\DoD\\co_registartion\\8101_JAS_part_1\\8101_JAS_part_1_coregistartion_polygon_1.shp"
# aoi_path = "D:\\DoD\\co_registartion\\6946_OS69_341\\6946_OS69_341_aoi.shp"
co_reg_line_buffered_path = co_reg_line_path.replace(".shp", "_buffered.shp")
co_reg_line_buffered_raster_path = co_reg_line_buffered_path.replace(".shp", ".tif")

sfm_dem_path = "D:\\OpenDroneMap\\8101_JAS_part_1\\dataset\\run_1\\outputs\\8101_JAS_part_1_run_1_odm_georeferenced_model_cc_filtered_filled.tif"
ref_dem_croped_path = "D:\\OpenDroneMap\\8101_JAS_part_1\\dataset\\run_1\\outputs\\8101_JAS_part_1_ref_dtm_cropped.tif"
sfm_dem_resampled_path = "D:\\OpenDroneMap\\8101_JAS_part_1\\dataset\\run_1\\outputs\\8101_JAS_part_1_run_1_odm_georeferenced_model_cc_filtered_filled_resampled.tif"



def get_raster_extent(raster_path):
    ds = gdal.Open(raster_path)
    if ds is None:
        raise RuntimeError(f"Could not open {raster_path}")
    gt = ds.GetGeoTransform()
    # Origin
    xmin = gt[0]
    ymax = gt[3]
    # Pixel size
    # xres = abs(gt[1])
    # yres = abs(gt[5])
    xres = gt[1]
    yres = gt[5]
    # Raster dimensions
    cols = ds.RasterXSize
    rows = ds.RasterYSize
    # Calculate extent
    xmax = xmin + cols * xres
    ymin = ymax + rows * yres
    extent = (xmin, xmax, ymin, ymax)
    return extent, xres, yres, cols, rows


#  --------------------------------------- process the rasters

#  get the extent of the reference DTM
ref_dtm_extent, ref_dtm_xres, ref_dtm_yres, ref_dtm_cols, ref_dtm_rows = get_raster_extent(ref_dtm_path)
ref_dtm_origin_x = ref_dtm_extent[0]
ref_dtm_origin_y = ref_dtm_extent[3]

#  get the extent of the sfm_dem
sfm_dem_extent, sfm_dem_xres, sfm_dem_yres, sfm_dem_cols, sfm_dem_rows = get_raster_extent(sfm_dem_path)
sfm_dem_xmin, sfm_dem_xmax, sfm_dem_ymin, sfm_dem_ymax = sfm_dem_extent

# GDAL's targetAlignedPixels snaps to a multiple of resolution, not necessarily to ref's origin. Therefore compute aligned bounds manually relative to ref's origin.

aligned_xmin = ref_dtm_origin_x + math.floor((sfm_dem_xmin - ref_dtm_origin_x) / ref_dtm_xres) * ref_dtm_xres
aligned_xmax = ref_dtm_origin_x + math.ceil((sfm_dem_xmax - ref_dtm_origin_x) / ref_dtm_xres) * ref_dtm_xres
aligned_ymin = ref_dtm_origin_y - math.ceil((ref_dtm_origin_y - sfm_dem_ymin) / ref_dtm_yres) * ref_dtm_yres
aligned_ymax = ref_dtm_origin_y - math.floor((ref_dtm_origin_y - sfm_dem_ymax) / ref_dtm_yres) * ref_dtm_yres

# resample the SFM DEM to match the resolution and extent of the reference DTM
gdal_warp_command = f"gdalwarp -tr {ref_dtm_xres} {ref_dtm_xres} -te {aligned_xmin} {aligned_ymin} {aligned_xmax} {aligned_ymax} -r {resampling_method} {sfm_dem_path} {sfm_dem_resampled_path} -co COMPRESS=DEFLATE -co TILED=YES -co BIGTIFF=YES -overwrite"
subprocess.run(gdal_warp_command, shell=True, check=True)

#  crop the reference DTM to the extent of the SFM DEM
gdal_warp_command = f"gdalwarp -te  {aligned_xmin} {aligned_ymin} {aligned_xmax} {aligned_ymax} {ref_dtm_path} {ref_dem_croped_path} -co COMPRESS=DEFLATE -co TILED=YES -co BIGTIFF=YES -overwrite"
subprocess.run(gdal_warp_command, shell=True, check=True)


# #  crop both raster to the AOI extent
# gdal_warp_command = f"gdalwarp -cutline {aoi_path} -crop_to_cutline {ref_dem_croped_path} {ref_dem_croped_path.replace('.tif', '_aoi.tif')} -co COMPRESS=DEFLATE -co TILED=YES -co BIGTIFF=YES -overwrite"
# subprocess.run(gdal_warp_command, shell=True, check=True)
# gdal_warp_command = f"gdalwarp -cutline {aoi_path} -crop_to_cutline {sfm_dem_resampled_path} {sfm_dem_resampled_path.replace('.tif', '_aoi.tif')} -co COMPRESS=DEFLATE -co TILED=YES -co BIGTIFF=YES -overwrite"
# subprocess.run(gdal_warp_command, shell=True, check=True)


#  --------------------------------------- process the co-reg line

#  open the shapefile using geopandas
co_reg_line_gdf = gpd.read_file(co_reg_line_path)
co_reg_line_buffered_gdf = co_reg_line_gdf.copy()

#  create a buffered polygon around the co-reg line
# buffered_polygon = co_reg_line_gdf.buffer(buffer_distance)
# co_reg_line_buffered_gdf = co_reg_line_gdf.copy()
# co_reg_line_buffered_gdf['geometry'] = buffered_polygon

#  save the buffered polygon to a new shapefile

co_reg_line_buffered_gdf.to_file(co_reg_line_buffered_path)

#  rasterize the buffered polygon to create a mask raster
gdal_rasterize_command = f"gdal_rasterize -a accuracy -tr {ref_dtm_xres} {ref_dtm_xres} -te {aligned_xmin} {aligned_ymin} {aligned_xmax} {aligned_ymax} -a_nodata -9999 -co COMPRESS=DEFLATE -co TILED=YES {co_reg_line_buffered_path} {co_reg_line_buffered_raster_path}"
subprocess.run(gdal_rasterize_command, shell=True, check=True)
# crop the mask raster to the AOI extent
# gdal_warp_command = f"gdalwarp -cutline {aoi_path} -crop_to_cutline {co_reg_line_buffered_raster_path} {co_reg_line_buffered_raster_path.replace('.tif', '_aoi.tif')} -co COMPRESS=DEFLATE -co TILED=YES -co BIGTIFF=YES -overwrite"
# subprocess.run(gdal_warp_command, shell=True, check=True)


#  --------------------------------------- read data with xedm and create stable mask



reference_dem = xdem.DEM(ref_dem_croped_path)
derived_dem = xdem.DEM(sfm_dem_resampled_path)
# stable_mask = xdem.DEM(co_reg_line_buffered_raster_path).data != -9999
mask_dem = xdem.DEM(co_reg_line_buffered_raster_path)
mask_array = mask_dem.data
# True where the raster is valid, False where it is NoData
stable_mask = ~np.ma.getmaskarray(mask_array)
# stable_mask = np.asarray(stable_mask, dtype=bool)

n_true = np.count_nonzero(stable_mask)
n_total = stable_mask.size
print("Mask shape:", stable_mask.shape)
print("Mask dtype:", stable_mask.dtype)
print("True pixels:", np.count_nonzero(stable_mask))
print("False pixels:", stable_mask.size - np.count_nonzero(stable_mask))
print("Percentage True:", 100 * stable_mask.mean())
print("True pixels:", n_true)
print("False pixels:", n_total - n_true)
print("Percentage True:", 100 * n_true / n_total)
print("Mask raster NoData:", mask_dem.nodata)
print("Masked pixels:", np.ma.getmaskarray(mask_dem.data).sum())
print("Valid pixels:", mask_dem.data.count())
print("Valid minimum:", mask_dem.data.min())
print("Valid maximum:", mask_dem.data.max())


# reference_valid = ~np.ma.getmaskarray(reference_dem.data)
# derived_valid = ~np.ma.getmaskarray(derived_dem.data)

stable_mask_final = (
    stable_mask
    & ~np.ma.getmaskarray(reference_dem.data)
    & ~np.ma.getmaskarray(derived_dem.data)
)

print("Corridor pixels:", stable_mask.sum())
print("Usable pixels:", stable_mask_final.sum())
print(
    "Percentage of corridor retained:",
    100 * stable_mask_final.sum() / stable_mask.sum()
)

print("Final mask shape:", stable_mask_final.shape)
print("Reference DEM shape:", reference_dem.shape)
print("Derived DEM shape:", derived_dem.shape)
print("Shapes match:", stable_mask_final.shape == reference_dem.shape == derived_dem.shape)
print("Final mask dtype:", stable_mask_final.dtype == bool)



# ------------------------------

dh = reference_dem - derived_dem
vals = dh.data[stable_mask_final]
print(np.nanmedian(vals))
print("NMAD:", xdem.spatialstats.nmad(vals))


#  --------------------------------------- co-registartion as per hsfm paper


pipeline = (
    xdem.coreg.NuthKaab()
)

pipeline.fit(
    reference_dem,
    derived_dem,
    inlier_mask=stable_mask_final
)

print(type(pipeline))
print(pipeline.is_affine)
print(pipeline.to_matrix())


print("Shift X:", pipeline.meta.get("outputs").get("affine").get("shift_x", 0.0))
print("Shift Y:", pipeline.meta.get("outputs").get("affine").get("shift_y", 0.0))
print("Shift Z:", pipeline.meta.get("outputs").get("affine").get("shift_z", 0.0))

aligned_dem = pipeline.apply(derived_dem)

#  save the aligned DEM to a new file
aligned_dem.to_file(sfm_dem_resampled_path.replace(".tif", "_coregistarted_hsfm.tif"))




import matplotlib.pyplot as plt

plt.imshow(stable_mask_final)
plt.show()


aspect = xdem.terrain.aspect(reference_dem)
vals = aspect.data[stable_mask_final]
plt.hist(vals, bins=36)
plt.show()







GCP line ignored (image not found): 309385.939 166870.638 60.33 1303.0 5762.0 6932_OS_69_121_052_br_clahe_padded.tif GCP_4



#  --------------------------------------- co-registartion using xdem nuth-kaab method


reference_dem = xdem.DEM(ref_dem_croped_path.replace('.tif', '_aoi.tif'))
derived_dem = xdem.DEM(sfm_dem_resampled_path.replace('.tif', '_aoi.tif'))
# stable_mask = xdem.DEM(co_reg_line_buffered_raster_path).data != -9999
mask_dem = xdem.DEM(co_reg_line_buffered_raster_path.replace('.tif', '_aoi.tif'))
mask_array = mask_dem.data
# True where the raster is valid, False where it is NoData
stable_mask = ~np.ma.getmaskarray(mask_array)
stable_mask = np.asarray(stable_mask, dtype=bool)

n_true = np.count_nonzero(stable_mask)
n_total = stable_mask.size
print("Mask shape:", stable_mask.shape)
print("Mask dtype:", stable_mask.dtype)
print("True pixels:", np.count_nonzero(stable_mask))
print("False pixels:", stable_mask.size - np.count_nonzero(stable_mask))
print("Percentage True:", 100 * stable_mask.mean())
print("True pixels:", n_true)
print("False pixels:", n_total - n_true)
print("Percentage True:", 100 * n_true / n_total)
print("Mask raster NoData:", mask_dem.nodata)
print("Masked pixels:", np.ma.getmaskarray(mask_dem.data).sum())
print("Valid pixels:", mask_dem.data.count())
print("Valid minimum:", mask_dem.data.min())
print("Valid maximum:", mask_dem.data.max())


reference_valid = ~np.ma.getmaskarray(reference_dem.data)
derived_valid = ~np.ma.getmaskarray(derived_dem.data)

stable_mask_final = (
    stable_mask
    & reference_valid
    & derived_valid
)

print("Corridor pixels:", stable_mask.sum())
print("Usable pixels:", stable_mask_final.sum())
print(
    "Percentage of corridor retained:",
    100 * stable_mask_final.sum() / stable_mask.sum()
)


# coreg = xdem.coreg.NuthKaab()

# coreg.fit(
#     reference_dem,
#     derived_dem,
#     inlier_mask=stable_mask
# )

# print(coreg.meta)

# outputs = coreg.meta.get("outputs")
# affine = outputs.get("affine")
# dx = affine.get("shift_x", 0.0)
# dy = affine.get("shift_y", 0.0)
# dz = affine.get("shift_z", 0.0)
# horizontal_shift = np.hypot(dx, dy)

# print("dx:", dx)
# print("dy:", dy)
# print("dz:", dz)
# print("horizontal magnitude:", horizontal_shift)

# aligned_dem = coreg.apply(derived_dem)

# # save the aligned DEM to a new file
# aligned_dem.to_file(sfm_dem_resampled_path.replace('.tif', '_aoi.tif').replace(".tif", "_coregistarted.tif"))


#  --------------------------------------- co-registartion using vertical shift method

vertical = xdem.coreg.VerticalShift()

vertical.fit(
    reference_dem,
    derived_dem,
    inlier_mask=stable_mask_final
)

dem_after_vertical = vertical.apply(derived_dem)

print("\nVERTICAL SHIFT")
print(vertical.meta)

dem_after_vertical.to_file(sfm_dem_resampled_path.replace('.tif', '_aoi.tif').replace(".tif","_area_vertical.tif"))



#  --------------------------------------- co-registartion using ICP method


icp = xdem.coreg.ICP()

icp.fit(
    reference_dem,
    derived_dem,
    inlier_mask=stable_mask_final
)

dem_after_icp = icp.apply(derived_dem)

print("\nICP")
print(icp.meta)

dem_after_icp.to_file(sfm_dem_resampled_path.replace('.tif', '_aoi.tif').replace(".tif","_area_icp.tif"))


#  --------------------------------------- co-registartion using Nuth and Kaab method

nk = xdem.coreg.NuthKaab(
    max_iterations=3,
    subsample=1.0,
     vertical_shift=True  # Disable vertical shift to avoid double correction,
)

nk.fit(
    reference_dem,
    derived_dem,
inlier_mask=stable_mask_final
)

dem_after_nk = nk.apply(derived_dem)

print("\nNUTH AND KAAB")
print(nk.meta)

dem_after_nk.to_file(sfm_dem_resampled_path.replace('.tif', '_aoi.tif').replace(".tif","_area_nk_v_true.tif"))


#  --------------------------------------- co-registartion using CPD method

cpd = xdem.coreg.CPD()


cpd.fit(
    reference_dem,
    derived_dem,
    inlier_mask=stable_mask_final
)

dem_after_cpd = cpd.apply(derived_dem)

print("\nCPD")
print(cpd.meta)

dem_after_cpd.to_file(sfm_dem_resampled_path.replace('.tif', '_aoi.tif').replace(".tif","_area_cpd.tif"))


#  --------------------------------------- co-registartion using pipeline

vertical = xdem.coreg.VerticalShift()

vertical.fit(
    reference_dem,
    derived_dem,
    inlier_mask=stable_mask_final
)

dem_after_vertical = vertical.apply(derived_dem)

print("\nVERTICAL SHIFT")
print(vertical.meta)

dem_after_vertical.to_file(sfm_dem_resampled_path.replace('.tif', '_aoi.tif').replace(".tif","_area_01_vertical.tif"))


icp = xdem.coreg.ICP()

icp.fit(
    reference_dem,
    dem_after_vertical,
    inlier_mask=stable_mask_final
)

dem_after_icp = icp.apply(dem_after_vertical)

print("\nICP")
print(icp.meta)

dem_after_icp.to_file(sfm_dem_resampled_path.replace('.tif', '_aoi.tif').replace(".tif","area_02_icp.tif"))



nk = xdem.coreg.NuthKaab(
    max_iterations=3,
    subsample=1.0
)

nk.fit(
    reference_dem,
    dem_after_icp,
    inlier_mask=stable_mask_final
)

dem_after_nk = nk.apply(dem_after_icp)

print("\nNUTH AND KAAB")
print(nk.meta)

dem_after_nk.to_file(sfm_dem_resampled_path.replace('.tif', '_aoi.tif').replace(".tif","area_03_nk.tif"))


# # Define a directional bias correction at a certain angle (degrees), for a binning of 1000 bins
# dirbias = xdem.coreg.DirectionalBias(angle=90, fit_or_bin="bin", bin_sizes=1000)
# # Fit and apply
# dem_after_dirbias = dirbias.fit_and_apply(reference_dem, dem_after_nk)

# dem_after_dirbias.to_file(sfm_dem_resampled_path.replace('.tif', '_aoi.tif').replace(".tif","_03_nk_dirbias.tif"))


#  --------------------------------------- co-registartion using bias correction then other methods

# Define a directional bias correction at a certain angle (degrees), for a binning of 1000 bins
#  170

for angle in range(0, 360, 10):
    print(f"Applying directional bias correction at angle: {angle} degrees")
    dirbias = xdem.coreg.DirectionalBias(angle=angle, fit_or_bin="bin", bin_sizes=1000)
    # Fit and apply
    dem_after_dirbias = dirbias.fit_and_apply(reference_dem, derived_dem)
    dem_after_dirbias.to_file(sfm_dem_resampled_path.replace('.tif', '_aoi.tif').replace(".tif", f"_dirbias_a{angle}.tif"))


dirbias = xdem.coreg.DirectionalBias(angle=90, fit_or_bin="bin", bin_sizes=1000)
# Fit and apply
dem_after_dirbias = dirbias.fit_and_apply(reference_dem, derived_dem)

dem_after_dirbias.to_file(sfm_dem_resampled_path.replace('.tif', '_aoi.tif').replace(".tif","_dirbias_a90.tif"))


# # apply ICP
# icp = xdem.coreg.ICP(method="point-to-point")
# icp.fit(reference_dem, dem_after_dirbias, inlier_mask=stable_mask)

# dem_after_icp = icp.apply(dem_after_dirbias)

# dem_after_icp.to_file(sfm_dem_resampled_path.replace('.tif', '_aoi.tif').replace(".tif","_dirbias_icp.tif"))


# icp = xdem.coreg.ICP(method="point-to-plane")
# icp.fit(reference_dem, dem_after_dirbias, inlier_mask=stable_mask)

# dem_after_icp = icp.apply(dem_after_dirbias)

# dem_after_icp.to_file(sfm_dem_resampled_path.replace('.tif', '_aoi.tif').replace(".tif","_dirbias_icp_plane.tif"))


# # Define a coregistration based on LZD
# lzd = xdem.coreg.LZD()
# # Fit to data and apply
# dem_after_lzd = lzd.fit_and_apply(reference_dem, dem_after_icp, inlier_mask=stable_mask)

# dem_after_lzd.to_file(sfm_dem_resampled_path.replace('.tif', '_aoi.tif').replace(".tif","_dirbias_icp_plane_lzd.tif"))

# # -----------------------

# # Instantiate a 2nd order 2D deramping
# deramp = xdem.coreg.Deramp(poly_order=2)
# # Fit and apply
# dem_after_deramp = deramp.fit_and_apply(reference_dem, derived_dem)

# dem_after_deramp.to_file(sfm_dem_resampled_path.replace('.tif', '_aoi.tif').replace(".tif","_deramp.tif"))

# # -----------------------

# # Define a coregistration based on LZD
# lzd = xdem.coreg.LZD()
# # Fit to data and apply
# dem_after_lzd = lzd.fit_and_apply(reference_dem, derived_dem, inlier_mask=stable_mask)

# dem_after_lzd.to_file(sfm_dem_resampled_path.replace('.tif', '_aoi.tif').replace(".tif","_lzd.tif"))

# # -----------------------

# # Define a coregistration based on the dh minimization approach
# dh_minimize = xdem.coreg.DhMinimize()
# # Fit to data and apply
# dem_after_dh_minimize = dh_minimize.fit_and_apply(reference_dem, derived_dem, inlier_mask=stable_mask)

# dem_after_dh_minimize.to_file(sfm_dem_resampled_path.replace('.tif', '_aoi.tif').replace(".tif","_dh_minimize.tif"))

# -----------------------
# #  get the extent of the sfm_dem
# sfm_dem_extent, sfm_dem_xres, sfm_dem_yres, sfm_dem_cols, sfm_dem_rows = get_raster_extent(sfm_dem_path)

# #  crop the reference DTM to the extent of the SFM DEM
# gdal_warp_command = f"gdalwarp -te {sfm_dem_extent[0]} {sfm_dem_extent[2]} {sfm_dem_extent[1]} {sfm_dem_extent[3]} {ref_dtm_path} {ref_dem_croped_path} -co COMPRESS=DEFLATE -co TILED=YES -co BIGTIFF=YES"
# subprocess.run(gdal_warp_command, shell=True, check=True)

# #  get the extent of the cropped reference DTM
# ref_dem_croped_extent, ref_dem_croped_xres, ref_dem_croped_yres, ref_dem_croped_cols, ref_dem_croped_rows = get_raster_extent(ref_dem_croped_path)

# #  resample the SFM DEM to match the resolution and extent of the cropped reference DTM
# gdal_warp_command = f"gdalwarp -tr {ref_dem_croped_xres} {ref_dem_croped_yres} -te {ref_dem_croped_extent[0]} {ref_dem_croped_extent[2]} {ref_dem_croped_extent[1]} {ref_dem_croped_extent[3]} -r {resampling_method} {sfm_dem_path} {sfm_dem_resampled_path} -co COMPRESS=DEFLATE -co TILED=YES -co BIGTIFF=YES"
# subprocess.run(gdal_warp_command, shell=True, check=True)

