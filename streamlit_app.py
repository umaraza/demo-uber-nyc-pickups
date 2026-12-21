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
# Modified: changed from New York City data to sample district data for Pakistan.

"""An example of showing geographic data."""

import json
import os
import zlib

import altair as alt
import folium
import numpy as np
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

st.set_page_config(
    layout="wide", page_title="Pakistan Ridesharing Demo", page_icon=":taxi:"
)

# THE 7 CITIES AND WHERE TO PUT THEIR NAME ON THE MAP [latitude, longitude]
CITIES = {
    "Peshawar": [34.01, 71.55],
    "Islamabad": [33.69, 73.05],
    "Rawalpindi": [33.40, 72.90],
    "Faisalabad": [31.42, 73.08],
    "Lahore": [31.52, 74.35],
    "Multan": [30.20, 71.47],
    "Karachi": [24.87, 67.03],
}

# TO SET THE RIDES FOR AN AREA FOR GOOD, ADD IT HERE, LIKE: "Kasur": 1500
RIDES = {}

# COLOUR FOR EACH LEVEL
COLOURS = {
    "High": "#dc2828",  # red
    "Average": "#3cb44b",  # green
    "Low": "#ff69b4",  # pink
}
GREY = "#e5e7eb"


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

        main_ring = big["coordinates"][0][0]
        districts.append(
            {
                "name": name,
                "division": division,
                "city": find_city(province, division),
                "big": big,
                "small": small,
                "center": [
                    sum(point[1] for point in main_ring) / len(main_ring),
                    sum(point[0] for point in main_ring) / len(main_ring),
                ],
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


# FUNCTION FOR A MAP THAT SHOWS ONLY OUR SHAPES AND NOTHING ELSE
def show_map(features, labels, box, min_zoom):
    south, west, north, east = box
    pad_lat = (north - south) * 0.15
    pad_lon = (east - west) * 0.15

    shape_map = folium.Map(
        tiles=None,
        min_zoom=min_zoom,
        max_zoom=min_zoom + 6,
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
            "fillOpacity": 0.85,
            "color": "#374151",
            "weight": 1,
        },
        highlight_function=lambda feature: {"weight": 3},
        tooltip=folium.GeoJsonTooltip(
            fields=["label", "rides", "level"],
            aliases=["Name", "Rides this hour", "Level"],
        ),
    ).add_to(shape_map)

    for text, lat, lon in labels:
        folium.Marker(
            location=[lat, lon],
            icon=folium.DivIcon(
                html=(
                    '<div style="font-size:12px;font-weight:700;color:#111827;'
                    "white-space:nowrap;pointer-events:none;"
                    f'transform:translate(-50%,-50%);">{text}</div>'
                )
            ),
        ).add_to(shape_map)

    shape_map.fit_bounds([[south, west], [north, east]])
    st_folium(shape_map, height=520, use_container_width=True, returned_objects=[])


# STOP WITH A CLEAR MESSAGE IF THE SHAPE FILE IS MISSING
if not os.path.isfile("districts.json"):
    st.error("The file districts.json is missing. Upload it to the repo and deploy again.")
    st.stop()

districts = load_districts()
city_districts = [district for district in districts if district["city"]]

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
    Hover on a shape to see the exact count.
    This app uses sample data made for a class demo.
    """
    )

# TABLE WHERE THE RIDE NUMBERS CAN BE CHANGED
base = pd.DataFrame(
    [
        {
            "city": district["city"],
            "area": district["name"],
            "rides_per_day": RIDES.get(
                district["name"], 300 + zlib.crc32(district["name"].encode()) % 900
            ),
        }
        for district in city_districts
    ],
    columns=["city", "area", "rides_per_day"],
)

with st.expander("Change the ride numbers"):
    st.write("Type a new number in the last column. The maps and colours update by themselves.")
    edited = st.data_editor(
        base, disabled=["city", "area"], hide_index=True, key="areas_table"
    )

# RIDES IN THE SELECTED HOUR
areas = edited.copy()
areas["rides_per_day"] = areas["rides_per_day"].fillna(0)
areas["rides"] = (areas["rides_per_day"] * hour_share(hour_selected)).round().astype(int)

# COLOUR EACH AREA BY COMPARING WITH ITS OWN CITY AVERAGE
areas = add_levels(areas, areas.groupby("city")["rides"].transform("mean"))
area_rows = {(row.city, row.area): row for row in areas.itertuples()}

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

    country_labels = [
        (city, spot[0], spot[1]) for city, spot in CITIES.items() if city in city_rows
    ]
    show_map(
        country_features,
        country_labels,
        box_around([district["small"] for district in districts]),
        5,
    )

with row2_2:
    city_selected = st.selectbox("Select a city", list(CITIES.keys()))
    chosen = [district for district in city_districts if district["city"] == city_selected]

    if not chosen:
        st.warning(
            f"No shapes found for {city_selected}. Division names in the file: "
            + ", ".join(sorted({district["division"] for district in districts}))
        )
    else:
        st.metric(
            f"Rides in {city_selected} this hour", int(city_rows[city_selected].rides)
        )

        city_features = []
        city_labels = []
        for district in chosen:
            row = area_rows[(city_selected, district["name"])]
            city_features.append(
                {
                    "type": "Feature",
                    "properties": {
                        "label": district["name"],
                        "rides": str(int(row.rides)),
                        "level": row.level,
                        "colour": row.colour,
                    },
                    "geometry": district["big"],
                }
            )
            city_labels.append(
                (district["name"], district["center"][0], district["center"][1])
            )

        show_map(
            city_features,
            city_labels,
            box_around([district["big"] for district in chosen]),
            7,
        )

# BOTTOM CHART: RIDES FOR EVERY AREA OF THE SELECTED CITY
st.write(
    f"""**Rides by area in {city_selected} between {hour_selected}:00 and {(hour_selected + 1) % 24}:00**"""
)

st.altair_chart(
    alt.Chart(areas[areas["city"] == city_selected])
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
