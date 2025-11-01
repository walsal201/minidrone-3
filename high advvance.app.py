import streamlit as st
import requests
import json
import logging
import random
from datetime import datetime
import pandas as pd
import pydeck as pdk

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Default Configuration
CONFIG = {
    "gpsApiUrl": "https://mock-gps-api.com/targets",
    "droneControlApiUrl": "https://mock-drone-control.com/execute",
    "reportingApiUrl": "https://mock-reporting.com/report",
    "droneSwarmSize": 50,
    "maxFlightRadius": 5000,
    "eliminationThreshold": 0.85
}

# Sidebar controls
st.sidebar.header("🛠 Simulation Controls")
swarm_size = st.sidebar.slider("Drone Swarm Size", min_value=10, max_value=100, value=CONFIG["droneSwarmSize"])
elimination_threshold = st.sidebar.slider("Elimination Threshold", min_value=0.5, max_value=1.0, value=CONFIG["eliminationThreshold"], step=0.01)
target_filter = st.sidebar.selectbox("Filter Target Type", options=["All", "zombie", "alien"])

CONFIG["droneSwarmSize"] = swarm_size
CONFIG["eliminationThreshold"] = elimination_threshold

# Simulation functions
def get_mock_gps_targets():
    targets = []
    for i in range(random.randint(1, 5)):
        target_type = random.choice(['zombie', 'alien'])
        lat = random.uniform(-60, 60)
        lon = random.uniform(-150, 150)
        targets.append({
            "id": f"target-{i+1}",
            "type": target_type,
            "latitude": lat,
            "longitude": lon
        })
    return targets

def calculate_flight_path(target):
    start_lat, start_lon = 0.0, 0.0
    target_lat, target_lon = target['latitude'], target['longitude']
    distance = ((target_lat - start_lat)**2 + (target_lon - start_lon)**2)**0.5 * 111000
    path = f"Path from (0,0) to ({target_lat},{target_lon}), distance: {distance:.2f} meters"
    return path, distance

def prepare_attack_protocol(target_type):
    if target_type == 'zombie':
        return {
            "attackMode": "explosive",
            "dronePayload": "micro-explosive",
            "detonationRadius": 3,
            "approachDistance": 0.5,
            "safetyProtocol": "kamikaze"
        }
    else:
        return {
            "attackMode": "precision-shooting",
            "dronePayload": "micro-projectile",
            "firingRange": 10,
            "shotsPerTarget": 3,
            "safetyProtocol": "retreat-after-fire"
        }

def execute_attack(protocol, target):
    success = random.random() > (1 - CONFIG['eliminationThreshold'])
    return "eliminated" if success else "failed"

def log_elimination_results(target, protocol, result):
    return {
        "timestamp": datetime.now().isoformat(),
        "target_id": target['id'],
        "target_type": target['type'],
        "attack_mode": protocol['attackMode'],
        "latitude": target['latitude'],
        "longitude": target['longitude'],
        "result": result
    }

def send_mission_report(results):
    report = {
        "mission_id": f"mission-{int(datetime.now().timestamp())}",
        "results": results
    }
    logger.info(f"Sending mission report: {json.dumps(report)}")
    return report

def drone_patrol_job():
    targets = get_mock_gps_targets()
    mission_results = []

    for target in targets:
        path, distance = calculate_flight_path(target)
        protocol = prepare_attack_protocol(target['type'])
        result = execute_attack(protocol, target)
        log_entry = log_elimination_results(target, protocol, result)
        mission_results.append(log_entry)

    report = send_mission_report(mission_results)
    return targets, mission_results, report

# Main UI
st.set_page_config(layout="wide")
st.title("🛸 Smart Mini Drone Swarm System")
st.markdown("Drones: Insect-sized, capable of explosive and shooting attacks. Targets: Zombies and Aliens.")

if st.button("🚀 Run Drone Patrol"):
    targets, results, report = drone_patrol_job()

    if target_filter != "All":
        results = [r for r in results if r["target_type"] == target_filter]

    st.subheader("🎯 Targets Detected")
    st.json(targets)

    st.subheader("📊 Mission Results")
    df_results = pd.DataFrame(results)
    st.dataframe(df_results)

    # Mission success metric
    eliminated = sum(1 for r in results if r["result"] == "eliminated")
    total = len(results)
    success_rate = (eliminated / total) * 100 if total > 0 else 0
    st.metric(label="🎯 Mission Success Rate", value=f"{success_rate:.1f}%", delta=f"{eliminated}/{total} targets")

    # Map visualization
    st.subheader("🗺️ Target Map")
    df_map = df_results.copy()
    df_map['color'] = df_map['target_type'].map(lambda x: [255, 0, 0] if x == 'zombie' else [0, 255, 0])
    df_map['size'] = df_map['result'].map(lambda x: 200 if x == 'eliminated' else 100)

    st.pydeck_chart(pdk.Deck(
        map_style='mapbox://styles/mapbox/dark-v11',
        initial_view_state=pdk.ViewState(
            latitude=0,
            longitude=0,
            zoom=1.5,
            pitch=30,
        ),
        layers=[
            pdk.Layer(
                'ScatterplotLayer',
                data=df_map,
                get_position='[longitude, latitude]',
                get_color='color',
                get_radius='size',
                pickable=True,
                opacity=0.8,
            ),
            pdk.Layer(
                "LineLayer",
                data=df_map,
                get_source_position="[0, 0]",
                get_target_position="[longitude, latitude]",
                get_color='[255, 255, 255]',
                get_width=2,
                pickable=True,
            )
        ],
        tooltip={"text": "Target: {target_type}\nResult: {result}\nLat: {latitude}\nLon: {longitude}"}
    ))

    # Export options
    st.subheader("📤 Export Mission Results")
    csv = df_results.to_csv(index=False).encode('utf-8')
    json_data = df_results.to_json(orient="records", indent=2)

    st.download_button("Download CSV", csv, "mission_results.csv", "text/csv")
    st.download_button("Download JSON", json_data, "mission_results.json", "application/json")

    st.subheader("📝 Mission Report")
    st.json(report)
