# -*- coding: utf-8 -*-
# Copyright 2018-2022 Streamlit Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
# Modified: changed from New York City data to sample area data for Pakistan.

"""An example of showing geographic data."""

import altair as alt
import folium
import numpy as np
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

st.set_page_config(
    layout="wide", page_title="Pakistan Ridesharing Demo", page_icon=":taxi:"
)

# MAP CENTER FOR EACH CITY [latitude, longitude]
CITIES = {
    "Islamabad": [33.69, 73.04],
    "Rawalpindi": [33.60, 73.06],
    "Peshawar": [34.00, 71.53],
    "Lahore": [31.50, 74.33],
    "Karachi": [24.87, 67.09],
    "Faisalabad": [31.42, 73.09],
    "Multan": [30.20, 71.47],
}

# THE MAP CANNOT MOVE OUTSIDE THIS BOX [south, west, north, east]
PAKISTAN_BOX = [23.0, 60.0, 37.5, 78.5]

# SAMPLE DATA: CHANGE THE LAST NUMBER TO CHANGE THE RIDES FOR AN AREA
# city, area, latitude, longitude, rides per day
AREAS = [
    ["Islamabad", "Blue Area", 33.710, 73.060, 1000],
    ["Islamabad", "F-7", 33.721, 73.057, 850],
    ["Islamabad", "G-9", 33.689, 73.033, 700],
    ["Islamabad", "F-10", 33.695, 73.013, 600],
    ["Islamabad", "I-8", 33.668, 73.075, 550],
    ["Islamabad", "Faizabad", 33.662, 73.085, 650],
    ["Islamabad", "E-11", 33.699, 72.976, 400],
    ["Islamabad", "G-13", 33.650, 72.965, 300],
    ["Rawalpindi", "Saddar Rawalpindi", 33.596, 73.052, 900],
    ["Rawalpindi", "Raja Bazaar", 33.612, 73.058, 800],
    ["Rawalpindi", "Satellite Town", 33.640, 73.065, 650],
    ["Rawalpindi", "Chaklala", 33.600, 73.100, 500],
    ["Rawalpindi", "Westridge", 33.607, 73.020, 350],
    ["Rawalpindi", "Bahria Town", 33.530, 73.110, 450],
    ["Peshawar", "Saddar Peshawar", 34.000, 71.545, 800],
    ["Peshawar", "Qissa Khwani", 34.008, 71.572, 650],
    ["Peshawar", "University Town", 34.000, 71.490, 600],
    ["Peshawar", "Hayatabad", 33.985, 71.445, 500],
    ["Peshawar", "Gulbahar", 34.017, 71.590, 300],
    ["Lahore", "Gulberg", 31.516, 74.349, 1100],
    ["Lahore", "DHA Lahore", 31.470, 74.410, 900],
    ["Lahore", "Johar Town", 31.469, 74.272, 800],
    ["Lahore", "Model Town", 31.483, 74.325, 700],
    ["Lahore", "Anarkali", 31.565, 74.309, 600],
    ["Lahore", "Iqbal Town", 31.510, 74.285, 450],
    ["Lahore", "Cantt Lahore", 31.530, 74.380, 350],
    ["Karachi", "Clifton", 24.820, 67.030, 900],
    ["Karachi", "Saddar Karachi", 24.856, 67.022, 1200],
    ["Karachi", "Gulshan-e-Iqbal", 24.920, 67.092, 1000],
    ["Karachi", "North Nazimabad", 24.937, 67.042, 700],
    ["Karachi", "Nazimabad", 24.910, 67.030, 600],
    ["Karachi", "DHA Karachi", 24.800, 67.065, 800],
    ["Karachi", "Korangi", 24.830, 67.130, 400],
    ["Karachi", "Malir", 24.893, 67.200, 300],
    ["Faisalabad", "Clock Tower", 31.418, 73.079, 750],
    ["Faisalabad", "D Ground", 31.410, 73.110, 650],
    ["Faisalabad", "Madina Town", 31.420, 73.120, 550],
    ["Faisalabad", "Peoples Colony", 31.400, 73.100, 500],
    ["Faisalabad", "Ghulam Muhammad Abad", 31.450, 73.050, 350],
    ["Faisalabad", "Samanabad", 31.390, 73.060, 300],
    ["Multan", "Hussain Agahi", 30.200, 71.475, 700],
    ["Multan", "Cantt Multan", 30.180, 71.440, 600],
    ["Multan", "Gulgasht Colony", 30.225, 71.470, 550],
    ["Multan", "Bosan Road", 30.240, 71.490, 400],
    ["Multan", "Shah Rukn-e-Alam", 30.170, 71.480, 350],
    ["Multan", "Kumharanwala Chowk", 30.215, 71.505, 250],
]

# COLOUR FOR EACH LEVEL
COLOURS = {
    "High": "#dc2828",  # red
    "Average": "#3cb44b",  # green
    "Low": "#ff69b4",  # pink
}


# SHARE OF THE DAY'S RIDES IN ONE HOUR (BUSY AT 9 AND 18)
def hour_share(hour):
    hours = np.arange(24)
    weights = (
        1
        + 3 * np.exp(-((hours - 9) ** 2) / 8)
        + 4 * np.exp(-((hours - 18) ** 2) / 8)
    )
    return weights[hour] / weights.sum()


# PICK HIGH / AVERAGE / LOW BY COMPARING WITH THE AVERAGE
def add_levels(df, average):
    df = df.copy()
    df["level"] = "Average"
    df.loc[df["rides"] >= average * 1.2, "level"] = "High"
    df.loc[df["rides"] <= average * 0.8, "level"] = "Low"
    df["colour"] = df["level"].map(COLOURS)
    return df


# FUNCTION FOR A LOCKED MAP: IT CAN ZOOM BUT CANNOT LEAVE THE BOX
def show_map(df, center, zoom, box):
    locked_map = folium.Map(
        location=center,
        zoom_start=zoom,
        min_zoom=zoom,
        max_zoom=zoom + 5,
        tiles="OpenStreetMap",
        max_bounds=True,
        min_lat=box[0],
        min_lon=box[1],
        max_lat=box[2],
        max_lon=box[3],
        max_bounds_viscosity=1.0,
    )

    most_rides = max(int(df["rides"].max()), 1)
    for row in df.itertuples():
        folium.CircleMarker(
            location=[row.lat, row.lon],
            radius=8 + 22 * row.rides / most_rides,
            color=row.colour,
            weight=2,
            fill=True,
            fill_color=row.colour,
            fill_opacity=0.7,
            tooltip=f"{row.label}: {row.rides} rides ({row.level})",
        ).add_to(locked_map)

    st_folium(locked_map, height=480, use_container_width=True, returned_objects=[])


# TOP SECTION
row1_1, row1_2 = st.columns((2, 3))

with row1_1:
    st.title("Pakistan Ridesharing Data")
    hour_selected = st.slider("Select hour of pickup", 0, 23, 18)

with row1_2:
    st.write(
        """
    ##
    See how ride pickups change by hour and by area in Pakistan's big cities.
    **Red** = high rides, **green** = average rides, **pink** = low rides.
    A bigger circle means more rides. Hover on a circle to see the exact count.
    This app uses sample data made for a class demo.
    """
    )

# TABLE WHERE THE RIDE NUMBERS CAN BE CHANGED
base = pd.DataFrame(AREAS, columns=["city", "area", "lat", "lon", "rides_per_day"])

with st.expander("Change the ride numbers"):
    st.write("Type a new number in the last column. The maps and colours update by themselves.")
    edited = st.data_editor(
        base,
        disabled=["city", "area", "lat", "lon"],
        hide_index=True,
        key="areas_table",
    )

# RIDES IN THE SELECTED HOUR
areas = edited.copy()
areas["rides_per_day"] = areas["rides_per_day"].fillna(0)
areas["rides"] = (areas["rides_per_day"] * hour_share(hour_selected)).round().astype(int)
areas["label"] = areas["area"]

# COLOUR EACH AREA BY COMPARING WITH ITS OWN CITY AVERAGE
areas = add_levels(areas, areas.groupby("city")["rides"].transform("mean"))

# ONE CIRCLE PER CITY FOR THE PAKISTAN MAP
cities = areas.groupby("city", as_index=False)["rides"].sum()
cities["label"] = cities["city"]
cities["lat"] = cities["city"].map(lambda city: CITIES[city][0])
cities["lon"] = cities["city"].map(lambda city: CITIES[city][1])
cities = add_levels(cities, cities["rides"].mean())

# MIDDLE SECTION WITH THE TWO MAPS
row2_1, row2_2 = st.columns(2)

with row2_1:
    st.subheader("Pakistan")
    st.metric(
        f"Total rides from {hour_selected}:00 to {(hour_selected + 1) % 24}:00",
        int(cities["rides"].sum()),
    )
    show_map(cities, [30.4, 69.3], 5, PAKISTAN_BOX)

with row2_2:
    city_selected = st.selectbox("Select a city", list(CITIES.keys()))
    city_areas = areas[areas["city"] == city_selected]
    st.metric(f"Rides in {city_selected} this hour", int(city_areas["rides"].sum()))
    center = CITIES[city_selected]
    city_box = [center[0] - 0.25, center[1] - 0.25, center[0] + 0.25, center[1] + 0.25]
    show_map(city_areas, center, 11, city_box)

# BOTTOM CHART: RIDES FOR EVERY AREA OF THE SELECTED CITY
st.write(
    f"""**Rides by area in {city_selected} between {hour_selected}:00 and {(hour_selected + 1) % 24}:00**"""
)

st.altair_chart(
    alt.Chart(city_areas)
    .mark_bar()
    .encode(
        x=alt.X("area:N", sort=None, title="Area"),
        y=alt.Y("rides:Q", title="Rides this hour"),
        color=alt.Color(
            "level:N",
            scale=alt.Scale(
                domain=["High", "Average", "Low"],
                range=["#dc2828", "#3cb44b", "#ff69b4"],
            ),
            title="Level",
        ),
        tooltip=["city", "area", "rides", "level"],
    )
)
