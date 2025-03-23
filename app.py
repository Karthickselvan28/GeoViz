from flask import Flask, request, render_template, redirect, send_from_directory, jsonify
import os
import pandas as pd
import folium
import numpy as np
import pygeohash as pgh
from glob import glob
import json

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'

def geohash_to_polygon(geohash):
    bbox = pgh.decode_exactly(geohash)
    lat, lon, lat_err, lon_err = bbox
    return [
        (lat - lat_err, lon - lon_err),
        (lat - lat_err, lon + lon_err),
        (lat + lat_err, lon + lon_err),
        (lat + lat_err, lon - lon_err),
        (lat - lat_err, lon - lon_err)
    ]

def get_color_for_rides(value, max_value):
    if value == 0:
        return 'gray'
    
    # Create a smooth color gradient from green (high) to red (low)
    normalized_value = value / max_value
    
    # Define color stops with more distinct variations
    if normalized_value > 0.8:
        return '#006400'  # Dark green
    elif normalized_value > 0.6:
        return '#32CD32'  # Lime green
    elif normalized_value > 0.4:
        return '#FFD700'  # Gold
    elif normalized_value > 0.2:
        return '#FFA500'  # Orange
    elif normalized_value > 0.1:
        return '#FF4500'  # Orange red
    else:
        return '#8B0000'  # Dark red

def get_color_for_metric(value, max_value, thresholds):
    if pd.isna(value):
        return "#808080"  # Gray for NaN values

    # Sort thresholds by value in descending order
    sorted_thresholds = sorted(thresholds, key=lambda x: float(x["value"]), reverse=True)

    # Check each threshold
    for threshold in sorted_thresholds:
        threshold_value = float(threshold["value"])
        operator = threshold["operator"]

        if threshold["type"] == "percentile":
            # Convert percentile to actual value
            threshold_value = max_value * (threshold_value / 100)

        if operator == ">" and value > threshold_value:
            return threshold["color"]
        elif operator == "≥" and value >= threshold_value:
            return threshold["color"]
        elif operator == "<" and value < threshold_value:
            return threshold["color"]
        elif operator == "≤" and value <= threshold_value:
            return threshold["color"]
        elif operator == "=" and abs(value - threshold_value) < 0.0001:  # Using small epsilon for float comparison
            return threshold["color"]

    # If no threshold matches, return the color of the last threshold (lowest value)
    return sorted_thresholds[-1]["color"]

def get_color_for_supply_demand(value):
    if pd.isna(value) or value == 0:
        return 'gray'
    
    # Define color stops for supply-demand ratio
    if value > 2.0:
        return '#006400'  # Dark green - excess supply
    elif value > 1.5:
        return '#32CD32'  # Lime green - high supply
    elif value > 1.0:
        return '#FFD700'  # Gold - balanced
    elif value > 0.5:
        return '#FFA500'  # Orange - moderate demand pressure
    elif value > 0.2:
        return '#FF4500'  # Orange red - high demand pressure
    else:
        return '#8B0000'  # Dark red - critical demand pressure

def create_map(df, metric, thresholds, center_lat, center_lon):
    m = folium.Map(location=[center_lat, center_lon], zoom_start=8)
    
    # Get max value for color scaling
    max_value = df[metric].max()
    
    # Add polygons to map
    for idx, row in df.iterrows():
        geohash = row['geohash']
        value = row[metric]
        polygon_points = geohash_to_polygon(geohash)
        
        # Use different color functions based on metric
        if metric == 'completed_rides':
            fill_color = get_color_for_rides(value, max_value)
        else:
            fill_color = get_color_for_metric(value, max_value, thresholds)
        
        tooltip_text = f'Geohash: {geohash}<br>{metric.replace("_", " ").title()}: {value:.2f}'
        
        folium.Polygon(
            locations=polygon_points,
            color='black',
            fill=True,
            fill_color=fill_color,
            fill_opacity=0.7,  # Slightly increased opacity for better visibility
            weight=2,
            tooltip=tooltip_text
        ).add_to(m)
    
    # Add a legend with updated colors
    legend_html = '''
    <div style="position: fixed; bottom: 50px; left: 50px; z-index: 1000; background-color: white; padding: 10px; border: 2px solid grey; border-radius: 5px; box-shadow: 0 0 10px rgba(0,0,0,0.2);">
        <h4 style="margin: 0 0 10px 0; color: #333;">Completed Rides</h4>
        <div style="display: flex; align-items: center; margin: 5px 0;">
            <div style="width: 20px; height: 20px; background-color: #006400; margin-right: 5px; border: 1px solid #333;"></div>
            <span>Very High (>80%)</span>
        </div>
        <div style="display: flex; align-items: center; margin: 5px 0;">
            <div style="width: 20px; height: 20px; background-color: #32CD32; margin-right: 5px; border: 1px solid #333;"></div>
            <span>High (60-80%)</span>
        </div>
        <div style="display: flex; align-items: center; margin: 5px 0;">
            <div style="width: 20px; height: 20px; background-color: #FFD700; margin-right: 5px; border: 1px solid #333;"></div>
            <span>Medium (40-60%)</span>
        </div>
        <div style="display: flex; align-items: center; margin: 5px 0;">
            <div style="width: 20px; height: 20px; background-color: #FFA500; margin-right: 5px; border: 1px solid #333;"></div>
            <span>Medium-Low (20-40%)</span>
        </div>
        <div style="display: flex; align-items: center; margin: 5px 0;">
            <div style="width: 20px; height: 20px; background-color: #FF4500; margin-right: 5px; border: 1px solid #333;"></div>
            <span>Low (10-20%)</span>
        </div>
        <div style="display: flex; align-items: center; margin: 5px 0;">
            <div style="width: 20px; height: 20px; background-color: #8B0000; margin-right: 5px; border: 1px solid #333;"></div>
            <span>Very Low (<10%)</span>
        </div>
        <div style="display: flex; align-items: center; margin: 5px 0;">
            <div style="width: 20px; height: 20px; background-color: gray; margin-right: 5px; border: 1px solid #333;"></div>
            <span>No Rides</span>
        </div>
    </div>
    '''
    m.get_root().html.add_child(folium.Element(legend_html))
    
    return m

@app.route('/')
def index():
    # Find the most recent CSV file in the uploads directory
    csv_files = glob(os.path.join(app.config['UPLOAD_FOLDER'], '*.csv'))
    latest_file = max(csv_files, key=os.path.getctime) if csv_files else None
    return render_template('index.html', latest_file=latest_file)

@app.route('/completed_rides', methods=['GET', 'POST'])
def completed_rides():
    if request.method == 'POST':
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded.'}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No selected file.'}), 400
        
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(file_path)
        df = pd.read_csv(file_path)
    else:
        # Find the most recent CSV file
        csv_files = glob(os.path.join(app.config['UPLOAD_FOLDER'], '*.csv'))
        if not csv_files:
            return jsonify({'error': 'No CSV files found'}), 404
        
        latest_file = max(csv_files, key=os.path.getctime)
        df = pd.read_csv(latest_file)
    
    # Convert numeric columns
    df = df.apply(lambda col: pd.to_numeric(col.replace(',', '', regex=True), errors='coerce') if col.name != 'geohash' else col)
    
    if 'completed_rides' not in df.columns:
        return jsonify({'error': 'No completed_rides column found'}), 404
    
    # Calculate the bounding box
    lats = []
    lons = []
    for geohash in df['geohash']:
        polygon_points = geohash_to_polygon(geohash)
        for lat, lon in polygon_points:
            lats.append(lat)
            lons.append(lon)
    
    if not lats or not lons:
        return jsonify({'error': 'Invalid geohash data'}), 400
    
    # Calculate center and create map
    min_lat, max_lat = min(lats), max(lats)
    min_lon, max_lon = min(lons), max(lons)
    center_lat = (min_lat + max_lat) / 2
    center_lon = (min_lon + max_lon) / 2
    
    m = create_map(df, 'completed_rides', [], center_lat, center_lon)
    
    # Save map
    map_path = os.path.join(app.config['UPLOAD_FOLDER'], 'completed_rides_map.html')
    m.save(map_path)
    
    return jsonify({'map_path': map_path})

@app.route('/compare_maps', methods=['POST'])
def compare_maps():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded.'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file.'}), 400
    
    metric1 = request.form.get('metric1')
    metric2 = request.form.get('metric2')
    thresholds1 = json.loads(request.form.get('thresholds1', '[]'))
    thresholds2 = json.loads(request.form.get('thresholds2', '[]'))
    
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(file_path)
    
    df = pd.read_csv(file_path)
    df = df.apply(lambda col: pd.to_numeric(col.replace(',', '', regex=True), errors='coerce') if col.name != 'geohash' else col)
    
    if 'geohash' not in df.columns:
        return jsonify({'error': 'No geohash column found.'}), 400
    
    # Calculate the bounding box
    lats = []
    lons = []
    for geohash in df['geohash']:
        polygon_points = geohash_to_polygon(geohash)
        for lat, lon in polygon_points:
            lats.append(lat)
            lons.append(lon)
    
    if not lats or not lons:
        return jsonify({'error': 'Invalid geohash data.'}), 400
    
    # Calculate center
    min_lat, max_lat = min(lats), max(lats)
    min_lon, max_lon = min(lons), max(lons)
    center_lat = (min_lat + max_lat) / 2
    center_lon = (min_lon + max_lon) / 2
    
    # Create maps with their respective thresholds
    m1 = create_map(df, metric1, thresholds1, center_lat, center_lon)
    m2 = create_map(df, metric2, thresholds2, center_lat, center_lon)
    
    # Save maps
    map1_path = os.path.join(app.config['UPLOAD_FOLDER'], 'map1.html')
    map2_path = os.path.join(app.config['UPLOAD_FOLDER'], 'map2.html')
    m1.save(map1_path)
    m2.save(map2_path)
    
    return jsonify({
        'map1_path': map1_path,
        'map2_path': map2_path
    })

# Variable to store thresholds globally
thresholds = []

@app.route('/thresholds', methods=['POST'])
def update_thresholds():
    global thresholds
    thresholds = request.json.get('thresholds', [])
    return jsonify({'status': 'success'})

@app.route('/map', methods=['GET', 'POST'])
def map():
    if request.method == "POST":
        if "file" not in request.files:
            return jsonify({"error": "No file uploaded."}), 400

        file = request.files["file"]
        if file.filename == "":
            return jsonify({"error": "No selected file."}), 400

        file_path = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
        file.save(file_path)
        df = pd.read_csv(file_path)
    else:
        # Find the most recent CSV file
        csv_files = glob(os.path.join(app.config["UPLOAD_FOLDER"], "*.csv"))
        if not csv_files:
            return jsonify({"error": "No CSV files found"}), 404

        latest_file = max(csv_files, key=os.path.getctime)
        df = pd.read_csv(latest_file)

    # Convert numeric columns
    df = df.apply(
        lambda col: pd.to_numeric(col.replace(",", "", regex=True), errors="coerce")
        if col.name != "geohash"
        else col
    )

    if "metric" not in request.form:
        # Return available columns for metric selection
        return jsonify({"columns": df.columns.tolist()})

    metric = request.form["metric"]
    if metric not in df.columns:
        return jsonify({"error": f"Metric '{metric}' not found in the data"}), 404

    # Get thresholds from request
    thresholds = json.loads(request.form.get("thresholds", "[]"))
    if not thresholds:
        # Default thresholds if none provided
        thresholds = [
            {"type": "percentile", "operator": ">", "value": 80, "color": "#006400"},
            {"type": "percentile", "operator": ">", "value": 60, "color": "#32CD32"},
            {"type": "percentile", "operator": ">", "value": 40, "color": "#FFD700"},
            {"type": "percentile", "operator": ">", "value": 20, "color": "#FFA500"},
            {"type": "percentile", "operator": ">", "value": 10, "color": "#FF4500"},
            {"type": "percentile", "operator": ">", "value": 0, "color": "#8B0000"},
        ]

    # Calculate the bounding box
    lats = []
    lons = []
    for geohash in df["geohash"]:
        polygon_points = geohash_to_polygon(geohash)
        for lat, lon in polygon_points:
            lats.append(lat)
            lons.append(lon)

    if not lats or not lons:
        return jsonify({"error": "Invalid geohash data"}), 400

    # Calculate center
    min_lat, max_lat = min(lats), max(lats)
    min_lon, max_lon = min(lons), max(lons)
    center_lat = (min_lat + max_lat) / 2
    center_lon = (min_lon + max_lon) / 2

    # Create map
    m = folium.Map(location=[center_lat, center_lon], zoom_start=8)

    # Add polygons to map
    for idx, row in df.iterrows():
        geohash = row["geohash"]
        value = row[metric]
        polygon_points = geohash_to_polygon(geohash)

        fill_color = get_color_for_metric(value, df[metric].max(), thresholds)
        tooltip_text = f"Geohash: {geohash}<br>{metric.replace('_', ' ').title()}: {value:.2f}"

        folium.Polygon(
            locations=polygon_points,
            color="black",
            fill=True,
            fill_color=fill_color,
            fill_opacity=0.7,
            weight=2,
            tooltip=tooltip_text,
        ).add_to(m)

    # Add a legend
    legend_html = """
    <div style="position: fixed; bottom: 50px; left: 50px; z-index: 1000; background-color: white; padding: 10px; border: 2px solid grey; border-radius: 5px; box-shadow: 0 0 10px rgba(0,0,0,0.2);">
        <h4 style="margin: 0 0 10px 0; color: #333;">{}</h4>
        {}
    </div>
    """.format(
        metric.replace("_", " ").title(),
        "<br>".join(
            f'<div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: {t["color"]}; margin-right: 5px; border: 1px solid #333;"></div><span>{t["operator"]} {t["value"]}</span></div>'
            for t in thresholds
        ),
    )
    m.get_root().html.add_child(folium.Element(legend_html))

    # Save map
    map_path = os.path.join(app.config["UPLOAD_FOLDER"], "map.html")
    m.save(map_path)

    return jsonify({"map_path": map_path})

@app.route('/supply_demand', methods=['GET', 'POST'])
def supply_demand():
    if request.method == "POST":
        if "file" not in request.files:
            return jsonify({"error": "No file uploaded."}), 400

        file = request.files["file"]
        if file.filename == "":
            return jsonify({"error": "No selected file."}), 400

        file_path = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
        file.save(file_path)
        df = pd.read_csv(file_path)
    else:
        # Find the most recent CSV file
        csv_files = glob(os.path.join(app.config["UPLOAD_FOLDER"], "*.csv"))
        if not csv_files:
            return jsonify({"error": "No CSV files found"}), 404

        latest_file = max(csv_files, key=os.path.getctime)
        df = pd.read_csv(latest_file)

    # Convert numeric columns
    df = df.apply(
        lambda col: pd.to_numeric(col.replace(",", "", regex=True), errors="coerce")
        if col.name != "geohash"
        else col
    )

    if "avg_sd_ratio" not in df.columns:
        return jsonify({"error": "No avg_sd_ratio column found in the data"}), 404

    # Calculate the bounding box
    lats = []
    lons = []
    for geohash in df["geohash"]:
        polygon_points = geohash_to_polygon(geohash)
        for lat, lon in polygon_points:
            lats.append(lat)
            lons.append(lon)

    if not lats or not lons:
        return jsonify({"error": "Invalid geohash data"}), 400

    # Calculate center
    min_lat, max_lat = min(lats), max(lats)
    min_lon, max_lon = min(lons), max(lons)
    center_lat = (min_lat + max_lat) / 2
    center_lon = (min_lon + max_lon) / 2

    # Create map
    m = folium.Map(location=[center_lat, center_lon], zoom_start=8)

    # Add polygons to map
    for idx, row in df.iterrows():
        geohash = row["geohash"]
        value = row["avg_sd_ratio"]
        polygon_points = geohash_to_polygon(geohash)

        fill_color = get_color_for_supply_demand(value)
        tooltip_text = f"Geohash: {geohash}<br>AVG SD RATIO: {value:.2f}"

        folium.Polygon(
            locations=polygon_points,
            color="black",
            fill=True,
            fill_color=fill_color,
            fill_opacity=0.7,
            weight=2,
            tooltip=tooltip_text,
        ).add_to(m)

    # Add a legend
    legend_html = """
    <div style="position: fixed; bottom: 50px; left: 50px; z-index: 1000; background-color: white; padding: 10px; border: 2px solid grey; border-radius: 5px; box-shadow: 0 0 10px rgba(0,0,0,0.2);">
        <h4 style="margin: 0 0 10px 0; color: #333;">AVG SD RATIO</h4>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #006400; margin-right: 5px; border: 1px solid #333;"></div><span>> 2.0</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #32CD32; margin-right: 5px; border: 1px solid #333;"></div><span>1.5 - 2.0</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #FFD700; margin-right: 5px; border: 1px solid #333;"></div><span>1.0 - 1.5</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #FFA500; margin-right: 5px; border: 1px solid #333;"></div><span>0.5 - 1.0</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #FF4500; margin-right: 5px; border: 1px solid #333;"></div><span>0.2 - 0.5</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #8B0000; margin-right: 5px; border: 1px solid #333;"></div><span>< 0.2</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #808080; margin-right: 5px; border: 1px solid #333;"></div><span>No Data</span></div>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))

    # Save map
    map_path = os.path.join(app.config["UPLOAD_FOLDER"], "supply_demand_map.html")
    m.save(map_path)

    return jsonify({"map_path": map_path})

@app.route('/conversion', methods=['GET', 'POST'])
def conversion():
    if request.method == "POST":
        if "file" not in request.files:
            return jsonify({"error": "No file uploaded."}), 400

        file = request.files["file"]
        if file.filename == "":
            return jsonify({"error": "No selected file."}), 400

        file_path = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
        file.save(file_path)
        df = pd.read_csv(file_path)
    else:
        # Find the most recent CSV file
        csv_files = glob(os.path.join(app.config["UPLOAD_FOLDER"], "*.csv"))
        if not csv_files:
            return jsonify({"error": "No CSV files found"}), 404

        latest_file = max(csv_files, key=os.path.getctime)
        df = pd.read_csv(latest_file)

    # Convert numeric columns
    df = df.apply(
        lambda col: pd.to_numeric(col.replace(",", "", regex=True), errors="coerce")
        if col.name != "geohash"
        else col
    )

    if "conversion_rate" not in df.columns:
        return jsonify({"error": "No conversion_rate column found in the data"}), 404

    # Calculate the bounding box
    lats = []
    lons = []
    for geohash in df["geohash"]:
        polygon_points = geohash_to_polygon(geohash)
        for lat, lon in polygon_points:
            lats.append(lat)
            lons.append(lon)

    if not lats or not lons:
        return jsonify({"error": "Invalid geohash data"}), 400

    # Calculate center
    min_lat, max_lat = min(lats), max(lats)
    min_lon, max_lon = min(lons), max(lons)
    center_lat = (min_lat + max_lat) / 2
    center_lon = (min_lon + max_lon) / 2

    # Create map
    m = folium.Map(location=[center_lat, center_lon], zoom_start=8)

    # Add polygons to map
    for idx, row in df.iterrows():
        geohash = row["geohash"]
        value = row["conversion_rate"]
        polygon_points = geohash_to_polygon(geohash)

        # Color coding for conversion rates (decimal values)
        if pd.isna(value):
            fill_color = "#808080"  # Gray for NaN values
        elif value >= 0.5:
            fill_color = "#006400"  # Dark green for high conversion (50% and above)
        elif value >= 0.4:
            fill_color = "#32CD32"  # Light green for good conversion
        elif value >= 0.3:
            fill_color = "#FFD700"  # Gold for moderate conversion
        elif value >= 0.2:
            fill_color = "#FFA500"  # Orange for low conversion
        elif value >= 0.1:
            fill_color = "#FF4500"  # Orange red for very low conversion
        else:
            fill_color = "#8B0000"  # Dark red for poor conversion

        tooltip_text = f"Geohash: {geohash}<br>Conversion Rate: {value:.2f}"

        folium.Polygon(
            locations=polygon_points,
            color="black",
            fill=True,
            fill_color=fill_color,
            fill_opacity=0.7,
            weight=2,
            tooltip=tooltip_text,
        ).add_to(m)

    # Add a legend
    legend_html = """
    <div style="position: fixed; bottom: 50px; left: 50px; z-index: 1000; background-color: white; padding: 10px; border: 2px solid grey; border-radius: 5px; box-shadow: 0 0 10px rgba(0,0,0,0.2);">
        <h4 style="margin: 0 0 10px 0; color: #333;">Conversion Rate</h4>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #006400; margin-right: 5px; border: 1px solid #333;"></div><span>≥ 0.50</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #32CD32; margin-right: 5px; border: 1px solid #333;"></div><span>0.40 - 0.49</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #FFD700; margin-right: 5px; border: 1px solid #333;"></div><span>0.30 - 0.39</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #FFA500; margin-right: 5px; border: 1px solid #333;"></div><span>0.20 - 0.29</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #FF4500; margin-right: 5px; border: 1px solid #333;"></div><span>0.10 - 0.19</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #8B0000; margin-right: 5px; border: 1px solid #333;"></div><span>< 0.10</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #808080; margin-right: 5px; border: 1px solid #333;"></div><span>No Data</span></div>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))

    # Save map
    map_path = os.path.join(app.config["UPLOAD_FOLDER"], "conversion_map.html")
    m.save(map_path)

    return jsonify({"map_path": map_path})

@app.route('/fare_acceptance', methods=['GET', 'POST'])
def fare_acceptance():
    if request.method == "POST":
        if "file" not in request.files:
            return jsonify({"error": "No file uploaded."}), 400

        file = request.files["file"]
        if file.filename == "":
            return jsonify({"error": "No selected file."}), 400

        file_path = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
        file.save(file_path)
        df = pd.read_csv(file_path)
    else:
        # Find the most recent CSV file
        csv_files = glob(os.path.join(app.config["UPLOAD_FOLDER"], "*.csv"))
        if not csv_files:
            return jsonify({"error": "No CSV files found"}), 404

        latest_file = max(csv_files, key=os.path.getctime)
        df = pd.read_csv(latest_file)

    # Convert numeric columns
    df = df.apply(
        lambda col: pd.to_numeric(col.replace(",", "", regex=True), errors="coerce")
        if col.name != "geohash"
        else col
    )

    if "fare_acceptance_rate" not in df.columns:
        return jsonify({"error": "No fare_acceptance_rate column found in the data"}), 404

    # Calculate the bounding box
    lats = []
    lons = []
    for geohash in df["geohash"]:
        polygon_points = geohash_to_polygon(geohash)
        for lat, lon in polygon_points:
            lats.append(lat)
            lons.append(lon)

    if not lats or not lons:
        return jsonify({"error": "Invalid geohash data"}), 400

    # Calculate center
    min_lat, max_lat = min(lats), max(lats)
    min_lon, max_lon = min(lons), max(lons)
    center_lat = (min_lat + max_lat) / 2
    center_lon = (min_lon + max_lon) / 2

    # Create map
    m = folium.Map(location=[center_lat, center_lon], zoom_start=8)

    # Add polygons to map
    for idx, row in df.iterrows():
        geohash = row["geohash"]
        value = row["fare_acceptance_rate"]
        polygon_points = geohash_to_polygon(geohash)

        # Color coding for acceptance rates (decimal values)
        if pd.isna(value):
            fill_color = "#808080"  # Gray for NaN values
        elif value > 0.8:
            fill_color = "#006400"  # Dark green for high acceptance (>80%)
        elif value > 0.6:
            fill_color = "#32CD32"  # Light green for high acceptance (60-80%)
        elif value > 0.4:
            fill_color = "#FFD700"  # Gold for medium acceptance (40-60%)
        elif value > 0.2:
            fill_color = "#FFA500"  # Orange for medium-low acceptance (20-40%)
        elif value > 0.1:
            fill_color = "#FF4500"  # Orange red for low acceptance (10-20%)
        else:
            fill_color = "#8B0000"  # Dark red for very low acceptance (<10%)

        tooltip_text = f"Geohash: {geohash}<br>Fare Acceptance Rate: {value:.2f}"

        folium.Polygon(
            locations=polygon_points,
            color="black",
            fill=True,
            fill_color=fill_color,
            fill_opacity=0.7,
            weight=2,
            tooltip=tooltip_text,
        ).add_to(m)

    # Add a legend
    legend_html = """
    <div style="position: fixed; bottom: 50px; left: 50px; z-index: 1000; background-color: white; padding: 10px; border: 2px solid grey; border-radius: 5px; box-shadow: 0 0 10px rgba(0,0,0,0.2);">
        <h4 style="margin: 0 0 10px 0; color: #333;">Fare Acceptance Rate</h4>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #006400; margin-right: 5px; border: 1px solid #333;"></div><span>> 80%</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #32CD32; margin-right: 5px; border: 1px solid #333;"></div><span>60-80%</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #FFD700; margin-right: 5px; border: 1px solid #333;"></div><span>40-60%</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #FFA500; margin-right: 5px; border: 1px solid #333;"></div><span>20-40%</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #FF4500; margin-right: 5px; border: 1px solid #333;"></div><span>10-20%</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #8B0000; margin-right: 5px; border: 1px solid #333;"></div><span>< 10%</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #808080; margin-right: 5px; border: 1px solid #333;"></div><span>No Data</span></div>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))

    # Save map
    map_path = os.path.join(app.config["UPLOAD_FOLDER"], "fare_acceptance_map.html")
    m.save(map_path)

    return jsonify({"map_path": map_path})

@app.route('/quote_acceptance', methods=['GET', 'POST'])
def quote_acceptance():
    if request.method == "POST":
        if "file" not in request.files:
            return jsonify({"error": "No file uploaded."}), 400

        file = request.files["file"]
        if file.filename == "":
            return jsonify({"error": "No selected file."}), 400

        file_path = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
        file.save(file_path)
        df = pd.read_csv(file_path)
    else:
        # Find the most recent CSV file
        csv_files = glob(os.path.join(app.config["UPLOAD_FOLDER"], "*.csv"))
        if not csv_files:
            return jsonify({"error": "No CSV files found"}), 404

        latest_file = max(csv_files, key=os.path.getctime)
        df = pd.read_csv(latest_file)

    # Convert numeric columns
    df = df.apply(
        lambda col: pd.to_numeric(col.replace(",", "", regex=True), errors="coerce")
        if col.name != "geohash"
        else col
    )

    if "quote_acceptance_rate" not in df.columns:
        return jsonify({"error": "No quote_acceptance_rate column found in the data"}), 404

    # Calculate the bounding box
    lats = []
    lons = []
    for geohash in df["geohash"]:
        polygon_points = geohash_to_polygon(geohash)
        for lat, lon in polygon_points:
            lats.append(lat)
            lons.append(lon)

    if not lats or not lons:
        return jsonify({"error": "Invalid geohash data"}), 400

    # Calculate center
    min_lat, max_lat = min(lats), max(lats)
    min_lon, max_lon = min(lons), max(lons)
    center_lat = (min_lat + max_lat) / 2
    center_lon = (min_lon + max_lon) / 2

    # Create map
    m = folium.Map(location=[center_lat, center_lon], zoom_start=8)

    # Add polygons to map
    for idx, row in df.iterrows():
        geohash = row["geohash"]
        value = row["quote_acceptance_rate"]
        polygon_points = geohash_to_polygon(geohash)

        # Color coding for acceptance rates (decimal values)
        if pd.isna(value):
            fill_color = "#808080"  # Gray for NaN values
        elif value > 0.8:
            fill_color = "#006400"  # Dark green for high acceptance (>80%)
        elif value > 0.6:
            fill_color = "#32CD32"  # Light green for high acceptance (60-80%)
        elif value > 0.4:
            fill_color = "#FFD700"  # Gold for medium acceptance (40-60%)
        elif value > 0.2:
            fill_color = "#FFA500"  # Orange for medium-low acceptance (20-40%)
        elif value > 0.1:
            fill_color = "#FF4500"  # Orange red for low acceptance (10-20%)
        else:
            fill_color = "#8B0000"  # Dark red for very low acceptance (<10%)

        tooltip_text = f"Geohash: {geohash}<br>Quote Acceptance Rate: {value:.2f}"

        folium.Polygon(
            locations=polygon_points,
            color="black",
            fill=True,
            fill_color=fill_color,
            fill_opacity=0.7,
            weight=2,
            tooltip=tooltip_text,
        ).add_to(m)

    # Add a legend
    legend_html = """
    <div style="position: fixed; bottom: 50px; left: 50px; z-index: 1000; background-color: white; padding: 10px; border: 2px solid grey; border-radius: 5px; box-shadow: 0 0 10px rgba(0,0,0,0.2);">
        <h4 style="margin: 0 0 10px 0; color: #333;">Quote Acceptance Rate</h4>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #006400; margin-right: 5px; border: 1px solid #333;"></div><span>> 80%</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #32CD32; margin-right: 5px; border: 1px solid #333;"></div><span>60-80%</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #FFD700; margin-right: 5px; border: 1px solid #333;"></div><span>40-60%</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #FFA500; margin-right: 5px; border: 1px solid #333;"></div><span>20-40%</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #FF4500; margin-right: 5px; border: 1px solid #333;"></div><span>10-20%</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #8B0000; margin-right: 5px; border: 1px solid #333;"></div><span>< 10%</span></div>
        <div style="display: flex; align-items: center; margin: 5px 0;"><div style="width: 20px; height: 20px; background-color: #808080; margin-right: 5px; border: 1px solid #333;"></div><span>No Data</span></div>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))

    # Save map
    map_path = os.path.join(app.config["UPLOAD_FOLDER"], "quote_acceptance_map.html")
    m.save(map_path)

    return jsonify({"map_path": map_path})

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)