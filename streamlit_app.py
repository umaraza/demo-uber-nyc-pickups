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
# Modified: changed from New York City data to sample data for Pakistan.

"""An example of showing geographic data."""

import altair as alt
import numpy as np
import pandas as pd
import pydeck as pdk
import streamlit as st

# SETTING PAGE CONFIG TO WIDE MODE AND ADDING A TITLE AND FAVICON
st.set_page_config(
    layout="wide", page_title="Pakistan Ridesharing Demo", page_icon=":taxi:"
)

# CITY LOCATIONS [latitude, longitude]
karachi = [24.8607, 67.0011]
lahore = [31.5204, 74.3587]
islamabad = [33.6844, 73.0479]


# MAKE SAMPLE DATA ONCE (NOT REAL DATA)
@st.cache_resource
def load_data():
    rng = np.random.default_rng(42)

    # MORE PICKUPS IN THE MORNING (9) AND EVENING (18)
    hours = np.arange(24)
    weights = (
        1
        + 3 * np.exp(-((hours - 9) ** 2) / 8)
        + 4 * np.exp(-((hours - 18) ** 2) / 8)
    )
    weights = weights / weights.sum()

    frames = []
    for lat, lon in [karachi, lahore, islamabad]:
        n = 20000
        hour = rng.choice(hours, n, p=weights)
        minute = rng.integers(0, 60, n)
        frames.append(
            pd.DataFrame(
                {
                    "date/time": pd.Timestamp("2026-01-01")
                    + pd.to_timedelta(hour, unit="h")
                    + pd.to_timedelta(minute, unit="m"),
                    "lat": rng.normal(lat, 0.04, n),
                    "lon": rng.normal(lon, 0.04, n),
                }
            )
        )

    return pd.concat(frames, ignore_index=True)


# FUNCTION FOR MAPS
def map(data, lat, lon, zoom, radius=200, elevation_scale=4):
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
                    "HexagonLayer",
                    data=data[["lon", "lat"]],
                    get_position=["lon", "lat"],
                    radius=radius,
                    elevation_scale=elevation_scale,
                    elevation_range=[0, 1000],
                    pickable=True,
                    extruded=True,
                ),
            ],
        )
    )


# FILTER DATA FOR A SPECIFIC HOUR, CACHE
@st.cache_data
def filterdata(df, hour_selected):
    return df[df["date/time"].dt.hour == hour_selected]


# CALCULATE MIDPOINT FOR GIVEN SET OF DATA
@st.cache_data
def mpoint(lat, lon):
    return (np.average(lat), np.average(lon))


# FILTER DATA BY HOUR
@st.cache_data
def histdata(df, hr):
    filtered = df[
        (df["date/time"].dt.hour >= hr) & (df["date/time"].dt.hour < (hr + 1))
    ]

    hist = np.histogram(filtered["date/time"].dt.minute, bins=60, range=(0, 60))[0]

    return pd.DataFrame({"minute": range(60), "pickups": hist})


# STREAMLIT APP LAYOUT
data = load_data()

# LAYING OUT THE TOP SECTION OF THE APP
row1_1, row1_2 = st.columns((2, 3))

# SEE IF THERE'S A QUERY PARAM IN THE URL (e.g. ?pickup_hour=2)
if not st.session_state.get("url_synced", False):
    try:
        pickup_hour = int(st.query_params["pickup_hour"])
        st.session_state["pickup_hour"] = pickup_hour
        st.session_state["url_synced"] = True
    except KeyError:
        pass


# IF THE SLIDER CHANGES, UPDATE THE QUERY PARAM
def update_query_params():
    hour_selected = st.session_state["pickup_hour"]
    st.query_params["pickup_hour"] = hour_selected


with row1_1:
    st.title("Pakistan Ridesharing Data v2")
    hour_selected = st.slider(
        "Select hour of pickup", 0, 23, key="pickup_hour", on_change=update_query_params
    )


with row1_2:
    st.write(
        """
    ##
    Examining how ride pickups vary over time in Pakistan and in its major cities.
    By sliding the slider on the left you can view different slices of time and explore different transportation trends.
    This app uses sample data made for a class demo.
    """
    )

# LAYING OUT THE MIDDLE SECTION OF THE APP WITH THE MAPS
row2_1, row2_2, row2_3, row2_4 = st.columns((2, 1, 1, 1))

# SETTING THE ZOOM LEVEL FOR THE CITIES
zoom_level = 10
midpoint = mpoint(data["lat"], data["lon"])
hour_data = filterdata(data, hour_selected)

with row2_1:
    st.write(
        f"""**All Pakistan from {hour_selected}:00 and {(hour_selected + 1) % 24}:00**"""
    )
    map(hour_data, midpoint[0], midpoint[1], 4, radius=4000, elevation_scale=150)

with row2_2:
    st.write("**Karachi**")
    map(hour_data, karachi[0], karachi[1], zoom_level)

with row2_3:
    st.write("**Lahore**")
    map(hour_data, lahore[0], lahore[1], zoom_level)

with row2_4:
    st.write("**Islamabad**")
    map(hour_data, islamabad[0], islamabad[1], zoom_level)

# CALCULATING DATA FOR THE HISTOGRAM
chart_data = histdata(data, hour_selected)

# LAYING OUT THE HISTOGRAM SECTION
st.write(
    f"""**Breakdown of rides per minute between {hour_selected}:00 and {(hour_selected + 1) % 24}:00**"""
)

st.altair_chart(
    alt.Chart(chart_data)
    .mark_area(
        interpolate="step-after",
    )
    .encode(
        x=alt.X("minute:Q", scale=alt.Scale(nice=False)),
        y=alt.Y("pickups:Q"),
        tooltip=["minute", "pickups"],
    )
    .configure_mark(opacity=0.2, color="red")
)
