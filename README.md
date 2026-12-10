# What happened to the American car?
Michael Odemena · CS 7510

Explore U.S. new vehicles from 1975 through 2024. Start with a 100-mile trip. Compare a pickup with a sedan/wagon in the same model year, then change the year. The estimate divides miles by EPA category MPG. Individual vehicles and driving conditions vary.

Choose Presentation in the sidebar to follow the 21-slide deck. Other pages explore production, fuel economy, purchase prices, loan payments and MPG forecasts. See DATASETS.md and SOURCES.md for sources. Keep all CSV files beside app.py.

## Streamlit Community Cloud
1. Upload the extracted contents to GitHub with app.py and requirements.txt at the root of main.
2. Sign in at https://share.streamlit.io with GitHub. Choose Create app and select the existing repository option.
3. Select this repository, main and app.py. Under Advanced settings choose Python 3.12. Deploy.
4. Check app sharing before sending the URL. Test in a private window.

## Local use with Python 3.12
From the repository folder run

    python -m pip install -r requirements.txt
    python -m streamlit run app.py

Open Auto_Financing.html in a browser for the offline trip calculator and presentation charts. Regenerate it with python offline.py.
