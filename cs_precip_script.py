# Author: Carly Campbell, carlyc10@iastate.edu
# Date Started: December 5th, 2026
# Version: Python 3.9.16
# Purpose: This script will the compare changes in the type of precip during
# the begining of winter (Nov-Mid Jan) to later
# in winter (2nd half of January -March 31st) focusing on Iowa.

#Import of Modules for file paths, CSVs, and dates
import os
import csv
from datetime import datetime


#Locate the station data folder
project_folder= os.path.dirname(os.path.abspath(__file__))
station_folder = os.path.join(project_folder, ('station_data'))

#List of stations included in the analysis
stations = ["SUX", "OMA", "SPW", "EST", "LWD",
            "DSM", "AMW", "OTM", "MCW", "MIW",
            "ALO", "CID", "IOW", "BRL", "DVN",
            "DBQ", "IRK", "MCI", "MSN", "MSP", "STL", "FSD"]
#restults for all stations
station_results={}
all_season_results = {}
#Split the cold season into early and late
def winter_period(hour):
    month_day = (hour.month,hour.day)
    if month_day >= (11,1) or month_day <=(1,15):
        return "Early"
    elif (1, 16)<= month_day <= (3,31):
        return "Late"
    else:
        return "None"
    

#Classify Weather Code Data
def class_precip(code):
    
    #Frozen- FZRA, FZDZ, PL
    frozen = "FZRA" in code or "FZDZ" in code or "PL" in code

    #Snow- SN
    snow = "SN" in code.replace('BLSN',"")
    
    #Rain = RA, BR, DZ
    rain_codes = code.replace("FZRA","").replace("FZDZ", "")
    rain = ("RA" in rain_codes or "DZ" in rain_codes) #or("BR" in code and not snow and not frozen))

    #Mixed Precipitaiton
    if (rain and snow) or (rain and frozen) or (snow and frozen):
        return 'Mixed'
    elif rain:
        return 'Rain'
    elif snow:
        return 'Snow'
    elif frozen:
        return 'Frozen'
    else:
        return 'Unclassified'
        
#loop through all stations
for station in stations:
    print("Processing station:", station)

    #attempt to read, analyze data
    try:
        station_file = os.path.join(station_folder, station + "_cleaned_hourly.csv")

        #Counting the number of reports, creating a location to store numbers
        early_counts = {"Rain":0,"Snow":0, "Frozen":0, "Mixed":0}
        late_counts = {"Rain":0,"Snow":0, "Frozen":0, "Mixed":0}

        #available ddata for each season
        season_total ={}
        season_wx_reported ={}
        season_both_missing = {}
        #early_amounts = {"Rain":0,"Snow":0, "Frozen":0, "Mixed":0}
        #late_amounts = {"Rain":0,"Snow":0, "Frozen":0, "Mixed":0}

        #Tracking Missing Data for amoutns and codes
        early_missing_precip = 0
        late_missing_precip = 0

        early_missing_code = 0
        late_missing_code = 0

        #Total Obs count
        early_total_obs = 0
        late_total_obs = 0

        #Both Missing
        early_both_miss=0
        late_both_miss=0

        #Track precip hours for indivual cold seasons
        season_precip = {}
        with open(station_file, "r")as file:
            reader = csv.DictReader(file)
            for row in reader:
                #Read Date and time
                date = datetime.strptime(row["Date"], "%Y-%m-%d %H:%M:%S")

                #Read Season Year
                season_year = int(row["SeasonYear"])

                if season_year <2006 or season_year >2025:
                    continue

                #Counters for each cold season
                if season_year not in season_total:
                    season_total[season_year] = 0
                    season_wx_reported[season_year] = 0
                    season_both_missing[season_year] = 0
                    season_precip[season_year] ={
                        "Early":{"Rain":0,"Snow":0, "Frozen":0, "Mixed":0},
                        "Late": {"Rain":0,"Snow":0, "Frozen":0, "Mixed":0}
                    }
                                                            
                #Determine early or late
                period = winter_period(date)
                #Read weather code and amount
                precip = row['Precip'].strip().lower()
                code = row["WeatherCode"].strip().upper()
                
                #Missing amounts
                if precip in ("","null",'nan', 'm'):
                       precip = None
                #else:
                 #precip = float(precip)

                #Missing Codes
                if code in ("","NULL",'NAN', 'M'):
                     code = None

                #Count missing obs during early
                if period == "Early":
                    early_total_obs += 1
                    if precip is None:
                        early_missing_precip += 1
                    if code is None:
                        early_missing_code += 1
                    if precip is None and code is None:
                        early_both_miss += 1
                    
                elif period == "Late":
                    late_total_obs += 1

                    if precip is None:
                         late_missing_precip += 1

                    if code is None:
                        late_missing_code += 1
                    if precip is None and code is None:
                        late_both_miss +=1

                #Classify and cont precip hours and amounts
                if code is not None:
                    precip_type = class_precip(code)
                    
                    if precip_type != "Unclassified":
                        if period =="Early":
                            early_counts[precip_type] += 1
                            season_precip[season_year]["Early"][precip_type] += 1

                            #if precip is not None:
                                #early_amounts[precip_type] += precip
                
                        elif period =="Late":
                            late_counts[precip_type] += 1
                            season_precip[season_year]["Late"][precip_type] += 1

                            #if precip is not None:
                                #late_amounts[precip_type] += precip
                #Count data availability by season
                season_total[season_year] += 1

                if code is not None:
                    season_wx_reported[season_year] += 1

                if code is None and precip is None:
                    season_both_missing[season_year] += 1



        #total classified preciptiation hours
        early_total_hours = sum(early_counts.values())
        late_total_hours = sum(late_counts.values())

        #Calc precip hours and precip by season
        season_results = []

        for year in sorted(season_precip.keys()):
            early_total = sum(season_precip[year]["Early"].values())
            late_total = sum(season_precip[year]["Late"].values())
            for precip_type in ["Rain", "Snow", "Frozen", "Mixed"]:
                early_hours = season_precip[year]["Early"][precip_type]
                late_hours = season_precip[year]["Late"][precip_type]

                if early_total > 0:
                    early_percent = (early_hours / early_total) * 100
                else:
                    early_percent = None

                if late_total > 0:
                    late_percent = (late_hours / late_total) * 100
                else:
                    late_percent = None

                hour_change = late_hours -early_hours

                if early_percent is not None and late_percent is not None:
                    percent_change = late_percent-early_percent
                else:
                    percent_change = None
                # Store results for each cold season
                season_results.append([
                    year,
                    precip_type,
                    early_hours,
                    late_hours,
                    hour_change,
                    early_percent,
                    late_percent,
                    percent_change
                ])
        all_season_results[station] = season_results

        #Precip Percentages
        early_percent = {}
        late_percent={}

        #Calcualte percent
        for precip_type in early_counts:

            if early_total_hours >0:
                early_percent[precip_type] = 100*early_counts[precip_type]/early_total_hours
            else:
                early_percent[precip_type] = None

            if late_total_hours >0:
                late_percent[precip_type] = 100*late_counts[precip_type]/late_total_hours

            else:
                late_percent[precip_type] = None

        #Calcualte the percentage difference bwtween early and late
        percent_change={}
        for precip_type in early_percent:
            if early_percent[precip_type] is not None and late_percent[precip_type] is not None:
                percent_change[precip_type] = late_percent[precip_type]-early_percent[precip_type]
            else:
                percent_change[precip_type]=None
        #determine number of seasons
        num_seasons = len(season_total)
        early_avg = {}
        late_avg = {}
        avg_change= {}

        #Calculate average precipitation hours per season
        for precip_type in early_counts:
            early_avg[precip_type] = early_counts[precip_type] / num_seasons
            late_avg[precip_type] = late_counts[precip_type] / num_seasons
            avg_change[precip_type] = late_avg[precip_type] - early_avg[precip_type]

        #Store calculated results for each station
        station_results[station] = {
            "Early_Counts": early_counts,
            "Late_Counts": late_counts,
            "Early_Percent": early_percent,
            "Late_Percent": late_percent,
            "Percent_Change": percent_change,
            "Early_Average": early_avg,
            "Late_Average": late_avg,
            "Average_Change": avg_change,
            "Number_Seasons": num_seasons
        }

    #Handle erros without stopping
    except (OSError, ValueError, KeyError, ZeroDivisionError) as error:
        print("Error Precessing", station, ":", error)
    #Shows compeletion of each station
    finally:
        print("Finished Processing Attempt:", station)
#make output CSV
output_csv = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Station_Precip_Results.csv")

#Define column headings for the output CSV
headers = ["Station", "Number_Seasons", "Precip_Type",
           "Early_Hours", "Late_Hours",
           "Early_Percent", "Late_Percent", "Percent_Change",
           "Early_Average", "Late_Average", "Average_Change"]

#Write station results to the CSV file
with open(output_csv, "w", newline="") as outfile:
    writer = csv.writer(outfile)
    writer.writerow(headers)

    for station in station_results:
        results = station_results[station]

        for precip_type in results["Early_Counts"]:
            writer.writerow([
                station,
                results["Number_Seasons"],
                precip_type,
                results["Early_Counts"][precip_type],
                results["Late_Counts"][precip_type],
                results["Early_Percent"][precip_type],
                results["Late_Percent"][precip_type],
                results["Percent_Change"][precip_type],
                results["Early_Average"][precip_type],
                results["Late_Average"][precip_type],
                results["Average_Change"][precip_type]
            ])
print("Results saved to:", output_csv)

# Create output CSV for individual cold seasons
season_output_csv = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "Station_Seasonal_Results.csv"
)

# Define column headings
season_headers = [
    "Station", "Season_Year", "Precip_Type",
    "Early_Hours", "Late_Hours", "Hour_Change",
    "Early_Percent", "Late_Percent", "Percent_Change"
]

# Write individual seasonal results to CSV
with open(season_output_csv, "w", newline="") as outfile:
    writer = csv.writer(outfile)
    writer.writerow(season_headers)

    for station in all_season_results:
        for row in all_season_results[station]:
            writer.writerow([station] + row)

print("Seasonal results saved to:", season_output_csv)
