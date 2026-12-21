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

import json
import os

import altair as alt
import folium
import numpy as np
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

st.set_page_config(
    layout="wide", page_title="Pakistan Ridesharing Demo", page_icon=":taxi:"
)

# THE 7 CITIES: [latitude, longitude, side of the bar where the name is written]
CITIES = {
    "Peshawar": [34.01, 71.55, "left"],
    "Islamabad": [33.72, 73.10, "right"],
    "Rawalpindi": [33.45, 72.95, "below"],
    "Faisalabad": [31.42, 73.08, "left"],
    "Lahore": [31.52, 74.35, "right"],
    "Multan": [30.20, 71.47, "below"],
    "Karachi": [24.87, 67.03, "below"],
}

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
GREY = "#e5e7eb"
LIGHT = "#f3f4f6"


# KEEP FEWER POINTS SO THE MAP STAYS FAST
def thin(ring, most):
    step = max(1, len(ring) // most)
    points = [[round(point[0], 4), round(point[1], 4)] for point in ring[::step]]
    if points[0] != points[-1]:
        points.append(points[0])
    return points


def simplify(geometry, most):
    if geometry["type"] == "Polygon":
        polygons = [geometry["coordinates"]]
    else:
        polygons = geometry["coordinates"]
    rings = sorted(
        (polygon[0] for polygon in polygons if polygon), key=len, reverse=True
    )
    if not rings:
        return None
    kept = [rings[0]] + [ring for ring in rings[1:] if len(ring) >= 40]
    return {
        "type": "MultiPolygon",
        "coordinates": [[thin(ring, most)] for ring in kept],
    }


# FIND WHICH OF THE 7 CITIES A DISTRICT BELONGS TO
def find_city(province, division):
    for city in CITIES:
        if city.lower() in division.lower():
            return city
    for city in CITIES:
        if city.lower() in province.lower():
            return city
    return ""


# READ THE DISTRICT SHAPES FROM districts.json
@st.cache_resource
def load_districts():
    with open("districts.json", encoding="utf-8") as shape_file:
        data = json.load(shape_file)

    districts = []
    for feature in data.get("features", []):
        geometry = feature.get("geometry")
        if not geometry or geometry.get("type") not in ("Polygon", "MultiPolygon"):
            continue

        props = feature.get("properties") or {}
        province = str(props.get("NAME_1") or "")
        division = str(props.get("NAME_2") or "")
        name = str(props.get("NAME_3") or division)

        big = simplify(geometry, 400)
        small = simplify(geometry, 80)
        if not big or not small:
            continue

        districts.append(
            {
                "name": name,
                "division": division,
                "city": find_city(province, division),
                "big": big,
                "small": small,
            }
        )
    return districts


# FIND THE BOX AROUND SOME SHAPES [south, west, north, east]
def box_around(geometries):
    lats = [p[1] for g in geometries for polygon in g["coordinates"] for p in polygon[0]]
    lons = [p[0] for g in geometries for polygon in g["coordinates"] for p in polygon[0]]
    return [min(lats), min(lons), max(lats), max(lons)]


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


# DRAW ONE BAR WITH ITS NAME AND RIDE COUNT
def bar_html(name, rides, colour, height, side):
    if side == "left":
        spot = "right:12px;top:-16px;"
    elif side == "right":
        spot = "left:12px;top:-16px;"
    else:
        spot = "left:0;top:3px;transform:translateX(-50%);"
    return (
        '<div style="position:relative;">'
        f'<div style="position:absolute;left:-7px;bottom:0;width:14px;height:{height}px;'
        f'background:{colour};border:1px solid #374151;border-radius:3px 3px 0 0;"></div>'
        f'<div style="position:absolute;{spot}white-space:nowrap;font-size:11px;'
        "font-weight:700;color:#111827;"
        'text-shadow:0 0 3px #ffffff,0 0 3px #ffffff;">'
        f"{name}: {rides}</div></div>"
    )


# FUNCTION FOR A LOCKED MAP WITH SHAPES AND BARS
def show_map(features, fields, names, bars, lock_box, view_box, min_zoom, street_map=False):
    south, west, north, east = lock_box
    pad_lat = (north - south) * 0.15
    pad_lon = (east - west) * 0.15

    if street_map:
        tiles = "https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png"
        attr = "&copy; OpenStreetMap contributors &copy; CARTO"
    else:
        tiles = None
        attr = None

    shape_map = folium.Map(
        tiles=tiles,
        attr=attr,
        min_zoom=min_zoom,
        max_zoom=min_zoom + 7,
        max_bounds=True,
        min_lat=south - pad_lat,
        max_lat=north + pad_lat,
        min_lon=west - pad_lon,
        max_lon=east + pad_lon,
        max_bounds_viscosity=1.0,
    )
    shape_map.get_root().html.add_child(
        folium.Element("<style>.leaflet-container{background:#ffffff !important;}</style>")
    )

    folium.GeoJson(
        {"type": "FeatureCollection", "features": features},
        style_function=lambda feature: {
            "fillColor": feature["properties"]["colour"],
            "fillOpacity": feature["properties"].get("opacity", 0.85),
            "color": "#374151",
            "weight": feature["properties"].get("line", 1),
        },
        highlight_function=lambda feature: {"weight": 3},
        tooltip=folium.GeoJsonTooltip(fields=fields, aliases=names),
    ).add_to(shape_map)

    most_rides = max([bar["rides"] for bar in bars] + [1])
    for bar in bars:
        height = int(12 + 60 * bar["rides"] / most_rides)
        folium.Marker(
            location=[bar["lat"], bar["lon"]],
            icon=folium.DivIcon(
                icon_size=(0, 0),
                icon_anchor=(0, 0),
                html=bar_html(bar["name"], bar["rides"], bar["colour"], height, bar["side"]),
            ),
            tooltip=f"{bar['name']}: {bar['rides']} rides ({bar['level']})",
        ).add_to(shape_map)

    shape_map.fit_bounds(
        [[view_box[0], view_box[1]], [view_box[2], view_box[3]]], padding=(30, 30)
    )
    st_folium(shape_map, height=520, use_container_width=True, returned_objects=[])


# STOP WITH A CLEAR MESSAGE IF THE SHAPE FILE IS MISSING
if not os.path.isfile("districts.json"):
    st.error("The file districts.json is missing. Upload it to the repo and deploy again.")
    st.stop()

districts = load_districts()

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
    A taller bar means more rides. The number next to each name is the ride count.
    This app uses sample data made for a class demo.
    """
    )

# TABLE WHERE THE RIDE NUMBERS CAN BE CHANGED
base = pd.DataFrame(AREAS, columns=["city", "area", "lat", "lon", "rides_per_day"])

with st.expander("Change the ride numbers"):
    st.write("Type a new number in the last column. The bars and colours update by themselves.")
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

# COLOUR EACH AREA BY COMPARING WITH ITS OWN CITY AVERAGE
areas = add_levels(areas, areas.groupby("city")["rides"].transform("mean"))

# COLOUR EACH CITY BY COMPARING WITH THE AVERAGE CITY
cities = areas.groupby("city", as_index=False)["rides"].sum()
cities = add_levels(cities, cities["rides"].mean())
city_rows = {row.city: row for row in cities.itertuples()}

# MIDDLE SECTION WITH THE TWO MAPS
row2_1, row2_2 = st.columns(2)

with row2_1:
    st.subheader("Pakistan")
    st.metric(
        f"Total rides from {hour_selected}:00 to {(hour_selected + 1) % 24}:00",
        int(cities["rides"].sum()),
    )

    country_features = []
    for district in districts:
        if district["city"] in city_rows:
            row = city_rows[district["city"]]
            props = {
                "label": district["city"],
                "rides": str(int(row.rides)),
                "level": row.level,
                "colour": row.colour,
            }
        else:
            props = {
                "label": district["name"],
                "rides": "no data",
                "level": "-",
                "colour": GREY,
            }
        country_features.append(
            {"type": "Feature", "properties": props, "geometry": district["small"]}
        )

    country_bars = [
        {
            "name": city,
            "lat": spot[0],
            "lon": spot[1],
            "side": spot[2],
            "rides": int(city_rows[city].rides),
            "level": city_rows[city].level,
            "colour": city_rows[city].colour,
        }
        for city, spot in CITIES.items()
        if city in city_rows
    ]

    country_box = box_around([district["small"] for district in districts])
    show_map(
        country_features,
        ["label", "rides", "level"],
        ["Name", "Rides this hour", "Level"],
        country_bars,
        country_box,
        country_box,
        5,
    )

with row2_2:
    city_selected = st.selectbox("Select a city", list(CITIES.keys()))
    chosen = [district for district in districts if district["city"] == city_selected]
    city_areas = areas[areas["city"] == city_selected]

    st.metric(f"Rides in {city_selected} this hour", int(city_areas["rides"].sum()))

    # ONLY THE BORDER LINE OF THE REGION, SO THE STREET MAP SHOWS THROUGH
    city_features = [
        {
            "type": "Feature",
            "properties": {
                "label": district["name"],
                "colour": LIGHT,
                "opacity": 0,
                "line": 2,
            },
            "geometry": district["big"],
        }
        for district in chosen
    ]

    area_bars = [
        {
            "name": row.area,
            "lat": row.lat,
            "lon": row.lon,
            "side": "below",
            "rides": int(row.rides),
            "level": row.level,
            "colour": row.colour,
        }
        for row in city_areas.itertuples()
    ]

    # START ZOOMED IN ON THE AREAS, WITH ROOM ABOVE FOR THE BARS
    view_box = [
        city_areas["lat"].min() - 0.03,
        city_areas["lon"].min() - 0.03,
        city_areas["lat"].max() + 0.05,
        city_areas["lon"].max() + 0.03,
    ]

    # THE MAP CANNOT MOVE FAR FROM THE CITY
    lock_box = [
        city_areas["lat"].min() - 0.15,
        city_areas["lon"].min() - 0.15,
        city_areas["lat"].max() + 0.15,
        city_areas["lon"].max() + 0.15,
    ]

    show_map(
        city_features,
        ["label"],
        ["District"],
        area_bars,
        lock_box,
        view_box,
        10,
        street_map=True,
    )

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
