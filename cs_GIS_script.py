# Author: Carly Campbell, carlyc10@iastate.edu
# Date: December 2026
# Purpose: Create station point features and use IDW
# to interpolate precipitation trends across Iowa.

import urllib.request
import json
import os
import arcpy
import csv
from datetime import datetime

# IEM station networks for the study area
networks = ["IA_ASOS", "NE_ASOS", "MN_ASOS",
            "MO_ASOS", "WI_ASOS", "SD_ASOS"]
# Stations included in the analysis
stations = ["SUX", "OMA", "SPW", "EST", "LWD",
            "DSM", "AMW", "OTM", "MCW", "MIW",
            "ALO", "CID", "IOW", "BRL", "DVN",
            "DBQ", "IRK", "MCI", "MSN", "MSP",
            "STL", "FSD"]
station_coordinates = {}
# Download station metadata from IEM
for network in networks:
    url = "https://mesonet.agron.iastate.edu/geojson/network/" + network + ".geojson"
    with urllib.request.urlopen(url) as response:
        data = json.load(response)
    for feature in data["features"]:
        station = feature["properties"]["sid"]

        if station in stations:
            lon, lat = feature["geometry"]["coordinates"]
            station_coordinates[station]=lon, lat


results_file = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "Station_Precip_Trends.csv"
)

print("Stations downloaded:", len(station_coordinates))
print("Missing stations:", set(stations) - set(station_coordinates))

precip_results = []
with open(results_file, "r") as infile:
    reader = csv.DictReader(infile)

    for row in reader:
        precip_results.append(row)


# Match precipitation trends with station coordinates
combined_results = []

for row in precip_results:
    station = row["Station"].strip().upper()

    if station in station_coordinates:
        lon, lat = station_coordinates[station]

        row["Longitude"] = lon
        row["Latitude"] = lat

        combined_results.append(row)

    else:
        print("Missing coordinates:", station)



#Create GIS Point class

# Set workspace
folder = os.path.dirname(os.path.abspath(__file__))
arcpy.env.workspace = folder
arcpy.env.overwriteOutput = True

# Save combined results to CSV
combined_csv = os.path.join(
    folder, "Station_Trends_Coordinates.csv"
)

with open(combined_csv, "w", newline="") as outfile:
    writer = csv.DictWriter(
        outfile, fieldnames=combined_results[0].keys()
    )
    writer.writeheader()
    writer.writerows(combined_results)

# Create geodatabase to store GIS outputs
gdb = os.path.join(folder, "Precipitation.gdb")

if not arcpy.Exists(gdb):
    arcpy.management.CreateFileGDB(
        folder, "Precipitation.gdb"
    )

# Define geographic coordinate system
spatial_ref = arcpy.SpatialReference(4326)

# Create point feature class
output_points = os.path.join(gdb, "Precip_Trends")

arcpy.management.XYTableToPoint(
    combined_csv,
    output_points,
    "Longitude",
    "Latitude",
    coordinate_system=spatial_ref
)

# Verify point features
print("Point features created:", output_points)
print("Number of features:",
      arcpy.management.GetCount(output_points))


# Project points into a coordinate system suitable for Iowa
projected_points = os.path.join(gdb, "Precip_Trends_Projected")

arcpy.management.Project(
    output_points,
    projected_points,
    arcpy.SpatialReference(26915)
)

# Separate percentage difference trends by precipitation type
precip_types = ["Rain", "Snow", "Frozen", "Mixed"]

for precip_type in precip_types:

    output_fc = os.path.join(
        gdb, precip_type + "_Percent_Change"
    )

    expression = (
        "Precip_Type = '" + precip_type +
        "' AND Variable = 'Percent_Change'"
    )

    arcpy.analysis.Select(
        projected_points,
        output_fc,
        expression
    )

    print(precip_type, "features:",
          arcpy.management.GetCount(output_fc))


# Check availability of Spatial Analyst
if arcpy.CheckExtension("Spatial") == "Available":

    arcpy.CheckOutExtension("Spatial")

    try:
        # Perform IDW for each precipitation type
        for precip_type in precip_types:

            input_fc = os.path.join(
                gdb, precip_type + "_Percent_Change"
            )

            output_raster = os.path.join(
                gdb, precip_type + "_IDW"
            )

            # Interpolate trendline slopes
            idw_result = arcpy.sa.Idw(
                input_fc,
                "Slope_Per_Decade",
                5000,
                2
            )

            idw_result.save(output_raster)

            print("IDW completed:", precip_type)

    finally:
        arcpy.CheckInExtension("Spatial")

else:
    print("Spatial Analyst is unavailable")
