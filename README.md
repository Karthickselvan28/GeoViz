# GeoViz by Ben

GeoViz by Ben is a geohash visualizer built with Flask and Folium. It allows users to visualize geospatial data on an interactive map. By inputting a dataset with a `geohash` column and additional metrics, users can set custom color thresholds to visually represent those metrics across geographic regions.

![Screenshot of GeoViz](images/geoviz_interface.png)

## Features

- Upload datasets with geohash-based data
- Visualize metrics across geohashes on a Folium map
- Customize color thresholds for different metrics
- Interactive map with zoom and pan functionalities
- Specialized completed rides visualization with automatic color scaling
- Automatic detection of the most recent data file

## Prerequisites

Make sure you have the following installed:

- Python 3.7 or higher
- Pip (Python package manager)

## Installation

Follow these steps to set up the project locally:

### 1. Clone the Repository

```bash
git clone https://github.com/BenRoshan100/GeoViz.git
cd GeoViz
```

### 2. Set Up Virtual Environment

Create and activate a virtual environment to isolate project dependencies:

```bash
# Create a virtual environment
python3 -m venv venv

# Activate the virtual environment
source venv/bin/activate  # On macOS/Linux
# or
.\venv\Scripts\activate  # On Windows
```

### 3. Install Dependencies

Install all required Python packages by running:

```bash
pip install -r requirements.txt
```

### 4. Run the Application

Start the Flask server locally:

```bash
python3 app.py
```

By default, the app will run on http://localhost:5000.

## How to Use GeoViz

### 1. Data Format

Your dataset should be a CSV file with:

- A `geohash` column containing geohash values
- One or more metric columns with numerical values
- For completed rides visualization, include a `completed_rides` column

### 2. Visualization Options

#### Custom Visualization

- Upload your dataset
- Select the metric you want to visualize
- Define color thresholds for different ranges
- View the output on an interactive Folium map

#### Completed Rides Visualization

- Switch to the "Completed Rides" tab
- Click "Generate Completed Rides Map"
- View the automatic color-scaled visualization:
  - Green: Areas with highest number of rides
  - Yellow: Areas with medium number of rides
  - Red: Areas with lowest number of rides
  - Gray: Areas with no rides

### 3. Sample Data

Sample data files are available in the `sample_data` directory for testing purposes.

## Project Structure

```
GeoViz/
├── app.py              # Main Flask application
├── requirements.txt    # Python dependencies
├── templates/         # HTML templates
├── uploads/          # Directory for uploaded files and generated maps
├── sample_data/      # Sample data files
└── images/           # Project images and screenshots
```

## Troubleshooting

### Port Already in Use

If you encounter an error stating that the address is already in use, the port 5000 may be occupied by another process. You can either stop that process or start the app on a different port.

a. Find the process using port 5000:

```bash
lsof -i :5000
```

b. Stop the process:

```bash
kill -9 <PID>
```

### Access Denied

If you encounter access denied errors:

1. Make sure the `uploads` directory has proper write permissions
2. Run the application with appropriate user permissions

## Contributing

Feel free to fork this repository and submit pull requests to contribute to the project.

## License

This project is licensed under the MIT License. See the LICENSE file for details.
