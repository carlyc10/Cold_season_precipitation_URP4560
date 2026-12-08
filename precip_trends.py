# Author: Carly Campbell, carlyc10@iastate.edu
# Date: December 2026
# Purpose: Calculate precipitation trends per decade
# and determine statistical significance.

import csv
import os
import numpy as np
from scipy.stats import kendalltau

input_csv = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "Station_Seasonal_Results.csv"
)

# Read individual seasonal results from CSV
all_season_results = {}

with open(input_csv, "r") as file:
    reader = csv.DictReader(file)

    for row in reader:
        station = row["Station"]

        if station not in all_season_results:
            all_season_results[station] = []

        # Convert CSV values to numbers
        values = []

        for field in ["Early_Hours", "Late_Hours",
                      "Hour_Change", "Early_Percent",
                      "Late_Percent", "Percent_Change"]:

            if row[field].strip() == "":
                values.append(None)
            else:
                values.append(float(row[field]))

        all_season_results[station].append([
            int(row["Season_Year"]),
            row["Precip_Type"]
        ] + values)
        
# Calculate precipitation trends for each station
trend_results = []

# Identify variables and their column positions
trend_variables = {
    "Early_Hours": 2,
    "Late_Hours": 3,
    "Hour_Change": 4,
    "Early_Percent": 5,
    "Late_Percent": 6,
    "Percent_Change": 7
}

for station in all_season_results:

    for precip_type in ["Rain", "Snow", "Frozen", "Mixed"]:

        for variable, index in trend_variables.items():

            years = []
            values = []

            # Collect valid seasonal observations
            for row in all_season_results[station]:

                if row[1] == precip_type:

                    if row[index] is not None:
                        if np.isfinite(row[index]):
                            years.append(row[0])
                            values.append(row[index])

            # Calculate slope and statistical significance
            if len(years) >= 3:

                slope = np.polyfit(years, values, 1)[0]
                slope_decade = slope * 10

                if len(set(values)) == 1:
                    p_value = 1.0
                else:
                    tau, p_value = kendalltau(years, values)

                if p_value < 0.05:
                    significant = "Yes"
                else:
                    significant = "No"

            else:
                slope_decade = None
                p_value = None
                significant = "Insufficient Data"

            # Store trend results
            trend_results.append([
                station,
                precip_type,
                variable,
                len(years),
                slope_decade,
                p_value,
                significant
            ])

# Create output CSV for trends
trend_csv = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "Station_Precip_Trends.csv"
)

# Write trend results
with open(trend_csv, "w", newline="") as outfile:

    writer = csv.writer(outfile)

    writer.writerow([
        "Station",
        "Precip_Type",
        "Variable",
        "Number_Seasons",
        "Slope_Per_Decade",
        "P_Value",
        "Significant"
    ])

    writer.writerows(trend_results)

print("Trend results saved to:", trend_csv)
