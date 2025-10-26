import streamlit as st
import requests
import json
import datetime
import pytz 
import pandas as pd
import plotly.express as px

API_KEY ='36ad34e1a4d255b4695c8e0dbe3b6f17'
BASE_URL = "http://api.openweathermap.org/data/2.5/weather?"
FORECAST_URL = "http://api.openweathermap.org/data/2.5/forecast?"

def get_current_weather(city, units='metric'):
    if API_KEY == 'YOUR_OPENWEATHERMAP_API_KEY':
        st.error("Please set your OpenWeatherMap API key in the script.")
        return None
    
    url = f"{BASE_URL}appid={API_KEY}&q={city}&units={units}"
    
    try:  
        response = requests.get(url)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        if response.status_code == 404:
            st.error(f"City '{city}' not found. Please check the spelling.")
        elif response.status_code == 401:
            st.error("Invalid API key.")
        else:
            st.error(f"Error fetching data: {e}")
        return None
    except requests.exceptions.RequestException as e:
        st.error(f"Network error: {e}")
        return None

def get_forecast_data(city, units='metric'):
    url = f"{FORECAST_URL}appid={API_KEY}&q={city}&units={units}"

    try:
        response = requests.get(url)
        response.raise_for_status()
        return response.json()
    except:
        return None

def format_time(timestamp, timezone_offset):
    utc_dt = datetime.datetime.utcfromtimestamp(timestamp)
    local_dt = utc_dt + datetime.timedelta(seconds=timezone_offset)
    return local_dt.strftime('%I:%M %p')


def display_current_weather(data, unit_symbol):
    timezone_offset = data.get('timezone', 0)

    main_description = data['weather'][0]['description'].title()
    temp = data['main']['temp']

    weather_emoji = "☀️" if "clear" in main_description.lower() else \
                    "☁️" if "cloud" in main_description.lower() else \
                    "🌧️" if "rain" in main_description.lower() or "drizzle" in main_description.lower() else \
                    "⛈️" if "thunderstorm" in main_description.lower() else \
                    "🌫️" if "fog" in main_description.lower() or "mist" in main_description.lower() else\
                    "🌡️"

    st.markdown(f"## {weather_emoji} {temp:.1f}°{unit_symbol}")
    st.subheader(f"Status: {main_description}")
    st.markdown("---")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(label="Humidity", value=f"{data['main']['humidity']}%", help="Percentage of moisture in the air.")
        st.metric(label="Pressure", value=f"{data['main']['pressure']} hPa", help="Atmospheric pressure.")

    with col2:
        speed_unit = "m/s" if unit_symbol == 'C' else "mph"
        st.metric(label="Wind Speed", value=f"{data['wind']['speed']} {speed_unit}")
        visibility_km = data.get('visibility', 0) / 1000
        st.metric(label="Visibility", value=f"{visibility_km:.1f} km")

    sunrise_ts = data['sys']['sunrise']
    sunset_ts = data['sys']['sunset']

    with col3:
        st.metric(label="Sunrise 🌅", value=format_time(sunrise_ts, timezone_offset))
        st.metric(label="Sunset 🌇", value=format_time(sunset_ts, timezone_offset))

    st.markdown('---')

def display_forecast(forecast_data, unit_symbol):
    if not forecast_data or not forecast_data.get('list'):
        st.warning("Could not fetch 5-day forecast data.")
        return
    
    st.subheader("5-Day (3-Hour Interval) Temperature Forecast")

    data_list = []
    for item in forecast_data['list']:
        data_list.append({
            'Time': datetime.datetime.fromtimestamp(item['dt']),
            'Temperature' : item['main']['temp'],
            'Condition' : item['weather'][0]['description'].title()
        })

    df = pd.DataFrame(data_list)

    fig = px.line(
        df, 
        x='Time', 
        y='Temperature',
        color_discrete_sequence=['#FF5733'],
        labels={'Temperature': f"Temperature (°{unit_symbol})", 'Time': 'Date and Time'},
        hover_data={'Condition': True, 'Temperature': ':.1f'}
    )

    fig.update_traces(mode='lines+markers', marker=dict(size=6))
    fig.update_layout(hovermode="x unified", title_text="Temperature Forecast Over Time")

    st.plotly_chart(fig, use_container_width=True)


st.sidebar.header("Settings")
unit_choice = st.sidebar.radio(
    "Select Temperature Units",
    ('Celcius', 'Fahrenheit')
    )

units_param = 'metric' if unit_choice == 'Celcius' else 'imperial'
unit_symbol = 'C' if unit_choice == 'Celcius' else 'F'

st.title("☀️ Weather App")
st.markdown("---")

city_name = st.text_input("Enter City Name", "Pune", help="e.g., London, Tokyo, New York")

if st.button("Get Weather"):
    if city_name:
        st.info(f"Fetching weather for {city_name} in {unit_choice}...")

        weather_data = get_current_weather(city_name, units=units_param)

        if weather_data and weather_data.get("cod") != "404":
            st.subheader(f"Current Weather in {weather_data['name']}, {weather_data['sys']['country']}")
            display_current_weather(weather_data, unit_symbol)
            forecast_data = get_forecast_data(city_name, units=units_param)
            display_forecast(forecast_data, unit_symbol)
        elif weather_data and weather_data.get("cod") == "404":
            st.error(f"City '{city_name}' not found. Please try again.")
        
    else:
        st.warning("Please enter a city name.")
