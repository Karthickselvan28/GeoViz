# GeoViz

GeoViz is a geohash visualizer built with Flask and Folium. It allows users to visualize geospatial data on an interactive map. By inputting a dataset with a `geohash` column and additional metrics, users can set custom color thresholds to visually represent those metrics across geographic regions.

![Screenshot of GeoViz](images/geoviz_interface.png)

## Features

- Upload datasets with geohash-based data
- Visualize metrics across geohashes on a Folium map
- Customize color thresholds for different metrics
- Interactive map with zoom and pan functionalities
- Specialized visualizations for:
  - Completed rides with automatic color scaling
  - Supply-demand ratios
  - Conversion rates
  - Quote acceptance rates
  - Fare acceptance rates
- Automatic detection of the most recent data file

## Prerequisites

Before you begin, ensure you have the following installed:

- Python 3.7 or higher
- Git
- pip (Python package manager)

To check your Python version, run:

```bash
python3 --version
```

To check your pip version, run:

```bash
pip --version
```

## Installation

Follow these steps to set up the project locally:

### 1. Clone the Repository

```bash
# Clone the repository
git clone https://github.com/your-org/GeoViz.git

# Navigate to the project directory
cd GeoViz
```

### 2. Set Up Virtual Environment

Create and activate a virtual environment to isolate project dependencies:

```bash
# Create a virtual environment
python3 -m venv venv

# Activate the virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
.\venv\Scripts\activate

# Verify you're in the virtual environment
# You should see (venv) at the start of your command prompt
```

### 3. Install Dependencies

Install all required Python packages:

```bash
# Upgrade pip to the latest version
pip install --upgrade pip

# Install the required packages
pip install -r requirements.txt
```

### 4. Project Structure Setup

Ensure the following directories exist:

```bash
# Create necessary directories if they don't exist
mkdir -p uploads static/images sample_data
```

### 5. Run the Application

Start the Flask server:

```bash
# Make sure your virtual environment is activated
python3 app.py
```

The application will be available at http://localhost:8080

## How to Use GeoViz

### 1. Data Format Requirements

Your input dataset must be a CSV file with the following structure:

- Required column:

  - `geohash`: Contains geohash values for geographic areas

- Optional columns (depending on visualization type):
  - `completed_rides`: Number of completed rides per area
  - `avg_sd_ratio`: Supply-demand ratio
  - `conversion_rate`: Conversion rate (0.00 to 0.99)
  - `quote_acceptance_rate`: Quote acceptance rate (0-100%)
  - `fare_acceptance_rate`: Fare acceptance rate (0-100%)

Example CSV structure:

```csv
geohash,completed_rides,conversion_rate,quote_acceptance_rate
u4p,150,0.75,85.5
u4q,200,0.82,92.3
...
```

### 2. Visualization Options

#### Custom Visualization

1. Open http://localhost:8080 in your browser
2. Upload your CSV file
3. Select the metric you want to visualize
4. Define color thresholds for different ranges
5. Click "Generate Map" to view the visualization

#### Specialized Visualizations

1. **Completed Rides**

   - Switch to the "Completed Rides" tab
   - Upload your dataset with `completed_rides` column
   - Click "Generate Completed Rides Map"
   - View the automatic color-scaled visualization

2. **Supply-Demand Ratio**

   - Switch to the "Supply-Demand" tab
   - Upload your dataset with `avg_sd_ratio` column
   - View the color-coded map showing supply-demand balance

3. **Conversion Rate**

   - Switch to the "Conversion" tab
   - Upload your dataset with `conversion_rate` column
   - View the color-coded map showing conversion rates

4. **Quote Acceptance**

   - Switch to the "Quote Acceptance" tab
   - Upload your dataset with `quote_acceptance_rate` column
   - View the color-coded map showing quote acceptance rates

5. **Fare Acceptance**
   - Switch to the "Fare Acceptance" tab
   - Upload your dataset with `fare_acceptance_rate` column
   - View the color-coded map showing fare acceptance rates

### 3. Sample Data

A sample data file (`sample_data.csv`) is available in the `sample_data` directory for testing purposes. This file demonstrates the correct format for all types of visualizations. You can use this file to test the application's features and understand the expected data structure.

## Project Structure

```
GeoViz/
├── app.py              # Main Flask application
├── requirements.txt    # Python dependencies
├── templates/         # HTML templates
│   └── index.html     # Main application template
├── static/           # Static files
│   ├── css/         # Stylesheets
│   ├── js/          # JavaScript files
│   └── images/      # Application images
├── uploads/          # Directory for uploaded files and generated maps
├── sample_data/      # Sample data files
└── images/           # Project images and screenshots
```

## Troubleshooting

### Common Issues

1. **Port Already in Use**
   If you see "Address already in use" error:

   ```bash
   # Find the process using port 8080
   lsof -i :8080

   # Kill the process
   kill -9 <PID>
   ```

2. **Module Not Found Errors**
   If you see "ModuleNotFoundError":

   ```bash
   # Make sure you're in the virtual environment
   # You should see (venv) in your prompt

   # Reinstall requirements
   pip install -r requirements.txt
   ```

3. **Permission Issues**
   If you encounter permission errors:

   ```bash
   # Fix uploads directory permissions
   chmod 755 uploads
   ```

4. **Browser Issues**
   - Clear your browser cache
   - Try a different browser
   - Ensure JavaScript is enabled

### Debug Mode

For development purposes, you can run the application in debug mode:

```bash
export FLASK_ENV=development
python3 app.py
```

## Contributing

1. Fork the repository
2. Create a new branch for your feature
3. Make your changes
4. Submit a pull request

## License

This project is licensed under the MIT License. See the LICENSE file for details.

## Support

For support, please:

1. Check the troubleshooting section
2. Review existing issues
3. Create a new issue if needed
