# Build the Tableau Public dashboard (about 45 minutes)

Tableau Public is free and runs on Mac and Windows. This guide builds a one-page
**US Flight Delay Operations Dashboard** from `dashboard/tableau_extract.csv`
(33,596 rows: one row per month x airline x origin airport x departure time band).

## 1. Connect the data
1. Open Tableau Public, choose **Connect > Text file**, pick `tableau_extract.csv`.
2. On the Data Source page, check the column types:
   - `month_start` = Date
   - `origin_airport` = String. Click the type icon and set **Geographic Role > Airport**
     (Tableau knows the location of every IATA airport code, so you get a map for free).
   - `origin_state` = Geographic Role > State/Province
3. Click **Sheet 1**.

## 2. Create calculated fields (Analysis > Create Calculated Field)
| Name | Formula |
|---|---|
| On-Time Arrival % | `1 - SUM([late_arrivals]) / SUM([completed_flights])` |
| Late Arrival % | `SUM([late_arrivals]) / SUM([completed_flights])` |
| Late Departure % | `SUM([late_departures]) / (SUM([scheduled_flights]) - SUM([cancelled_flights]))` |
| Cancellation % | `SUM([cancelled_flights]) / SUM([scheduled_flights])` |
| Avg Arrival Delay (min) | `SUM([total_arrival_delay_min]) / SUM([completed_flights])` |
| Delay Hours | `(SUM([airline_delay_min]) + SUM([weather_delay_min]) + SUM([nas_delay_min]) + SUM([security_delay_min]) + SUM([late_aircraft_delay_min])) / 60` |
| Late Aircraft Share | `SUM([late_aircraft_delay_min]) / ([Delay Hours] * 60)` |

Format each percentage field as Percentage with 1 decimal (right-click > Default Properties > Number Format).

## 3. Build six sheets
1. **KPIs**: put `scheduled_flights` (SUM), On-Time Arrival %, Cancellation %, Delay Hours on Text.
   Use Measure Names on Columns for a row of big numbers.
2. **Airline scorecard**: `carrier_name` on Rows, Late Arrival % on Columns, sort descending,
   drag Cancellation % to Tooltip. Add a reference line (Average) from the Analytics pane.
3. **Airport map**: double-click `origin_airport` (makes a map), `scheduled_flights` on Size,
   Late Departure % on Color (Blue sequential palette). Filter to airports with 20,000+ flights
   (drag `scheduled_flights` to Filters > At least 20000).
4. **Time of day**: `dep_time_band` on Columns, Late Departure % on Rows (bar chart).
5. **Monthly trend**: `month_start` (Month, continuous) on Columns, Late Arrival % on Rows (line).
6. **Delay causes**: on the Data Source page select the five `*_delay_min` columns, right-click > **Pivot**,
   rename the new columns to Cause and Minutes. Then Cause on Rows, SUM(Minutes) on Columns,
   Quick Table Calculation > Percent of Total.

## 4. Assemble the dashboard
1. **Dashboard > New Dashboard**, size **Automatic** (or 1400 x 900).
2. Title: "US Flight Delays, May-Oct 2026: Where and Why Flights Run Late".
3. KPIs across the top; map and airline scorecard in the middle; time of day, monthly trend and causes along the bottom.
4. Add filters for `month_start`, `carrier_name` and `origin_state`, and **Apply to Worksheets > All Using This Data Source**.
5. Make the map and scorecard act as filters: select each sheet, click the funnel icon ("Use as Filter").
6. Add a caption: "Source: US DOT Bureau of Transportation Statistics. Late = 15+ minutes after schedule."

## 5. Publish
**File > Save to Tableau Public As...**, sign in to your Tableau Public account, name it
"US Flight Delays 2026". Copy the link and paste it into the README where it says
`Dashboard link`. Take a screenshot (`dashboard/dashboard.png`) for the README too.
