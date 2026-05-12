import requests
import pandas as pd
import os
from dotenv import load_dotenv

load_dotenv()

def fetch_weather():
    api_key = os.getenv("OPENWEATHER_API_KEY")
    city = os.getenv("WEATHER_CITY")

    url = (
        f"http://api.openweathermap.org/data/2.5/weather"
        f"?q={city}&appid={api_key}&units=metric"
    )

    response = requests.get(url)
    data = response.json()

    if response.status_code != 200:
        print(f"Erro na API: {data.get('message')}")
        return

    weather_entry = {
        "city": data.get("name"),
        "temp": data["main"].get("temp"),
        "humidity": data["main"].get("humidity"),
        "pressure": data["main"].get("pressure"),
        "condition": data["weather"][0].get("main"),
        "timestamp": pd.Timestamp.now()
    }

    df = pd.DataFrame([weather_entry])

    os.makedirs("data", exist_ok=True)

    df.to_csv("data/current_weather.csv", index=False)

    print(f"Dados de {city} coletados e salvos em data/current_weather.csv")


if __name__ == "__main__":
    fetch_weather()