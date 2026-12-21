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
import numpy as np
import pandas as pd
import pydeck as pdk
import streamlit as st

st.set_page_config(
    layout="wide", page_title="Pakistan Ridesharing Demo", page_icon=":taxi:"
)

# MAP CENTER FOR EACH CITY [latitude, longitude]
CITY_CENTERS = {
    "Karachi": [24.87, 67.08],
    "Lahore": [31.50, 74.33],
    "Islamabad": [33.69, 73.03],
}

# SAMPLE DATA: CHANGE THE LAST NUMBER TO CHANGE THE RIDES FOR AN AREA
# city, area, latitude, longitude, rides per day
AREAS = [
    ["Karachi", "Clifton", 24.820, 67.030, 900],
    ["Karachi", "Saddar", 24.856, 67.022, 1200],
    ["Karachi", "Gulshan-e-Iqbal", 24.920, 67.092, 1000],
    ["Karachi", "North Nazimabad", 24.937, 67.042, 700],
    ["Karachi", "Nazimabad", 24.910, 67.030, 600],
    ["Karachi", "DHA Karachi", 24.800, 67.065, 800],
    ["Karachi", "Korangi", 24.830, 67.130, 400],
    ["Karachi", "Malir", 24.893, 67.200, 300],
    ["Lahore", "Gulberg", 31.516, 74.349, 1100],
    ["Lahore", "DHA Lahore", 31.470, 74.410, 900],
    ["Lahore", "Johar Town", 31.469, 74.272, 800],
    ["Lahore", "Model Town", 31.483, 74.325, 700],
    ["Lahore", "Anarkali", 31.565, 74.309, 600],
    ["Lahore", "Iqbal Town", 31.510, 74.285, 450],
    ["Lahore", "Cantt", 31.530, 74.380, 350],
    ["Islamabad", "Blue Area", 33.710, 73.060, 1000],
    ["Islamabad", "F-7", 33.721, 73.057, 850],
    ["Islamabad", "G-9", 33.689, 73.033, 700],
    ["Islamabad", "F-10", 33.695, 73.013, 600],
    ["Islamabad", "I-8", 33.668, 73.075, 550],
    ["Islamabad", "Faizabad", 33.662, 73.085, 650],
    ["Islamabad", "E-11", 33.699, 72.976, 400],
    ["Islamabad", "G-13", 33.650, 72.965, 300],
]

# COLOUR FOR EACH LEVEL [red, green, blue]
COLOURS = {
    "High": [220, 40, 40],  # red
    "Average": [60, 180, 75],  # green
    "Low": [255, 105, 180],  # pink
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
    df["r"] = df["level"].map(lambda level: COLOURS[level][0])
    df["g"] = df["level"].map(lambda level: COLOURS[level][1])
    df["b"] = df["level"].map(lambda level: COLOURS[level][2])
    return df


# FUNCTION FOR MAPS
def show_map(df, lat, lon, zoom, radius, height):
    st.pydeck_chart(
        pdk.Deck(
            map_style=None,
            initial_view_state={
                "latitude": lat,
                "longitude": lon,
                "zoom": zoom,
                "pitch": 50,
            },
            layers=[
                pdk.Layer(
                    "ColumnLayer",
                    data=df,
                    get_position="[lon, lat]",
                    get_elevation="rides",
                    elevation_scale=height,
                    radius=radius,
                    get_fill_color="[r, g, b]",
                    pickable=True,
                    auto_highlight=True,
                ),
            ],
            tooltip={"text": "{name}\n{rides} rides this hour\nLevel: {level}"},
        )
    )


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
    Hover on a bar to see the exact count. This app uses sample data made for a class demo.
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
areas["name"] = areas["area"]

# COLOUR EACH AREA BY COMPARING WITH ITS OWN CITY AVERAGE
areas = add_levels(areas, areas.groupby("city")["rides"].transform("mean"))

# ONE BAR PER CITY FOR THE BIG MAP
cities = areas.groupby("city", as_index=False)["rides"].sum()
cities["name"] = cities["city"]
cities["lat"] = cities["city"].map(lambda city: CITY_CENTERS[city][0])
cities["lon"] = cities["city"].map(lambda city: CITY_CENTERS[city][1])
cities = add_levels(cities, cities["rides"].mean())

# MIDDLE SECTION WITH THE MAPS
row2_1, row2_2, row2_3, row2_4 = st.columns((2, 1, 1, 1))

with row2_1:
    st.write(
        f"""**All Pakistan from {hour_selected}:00 and {(hour_selected + 1) % 24}:00**"""
    )
    st.metric("Total rides this hour", int(cities["rides"].sum()))
    show_map(cities, 30.0, 70.5, 4, 25000, 600)

for column, city in zip([row2_2, row2_3, row2_4], ["Karachi", "Lahore", "Islamabad"]):
    with column:
        city_areas = areas[areas["city"] == city]
        st.write(f"**{city}**")
        st.metric("Rides this hour", int(city_areas["rides"].sum()))
        show_map(city_areas, CITY_CENTERS[city][0], CITY_CENTERS[city][1], 10, 500, 60)

# BOTTOM CHART: RIDES FOR EVERY AREA
st.write(
    f"""**Rides by area between {hour_selected}:00 and {(hour_selected + 1) % 24}:00**"""
)

st.altair_chart(
    alt.Chart(areas)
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
