import streamlit as st
import pandas as pd
import requests
import json
from functools import lru_cache

# Function to fetch JSON data from URL
@st.cache_data(ttl=3600)  # Cache for 1 hour
def fetch_data(url):
    try:
        with st.spinner("Fetching data..."):
            response = requests.get(url)
            response.raise_for_status()
            try:
                return response.json()
            except json.JSONDecodeError as e:
                st.error(f"Error parsing JSON: {e}")
                return None
    except requests.RequestException as e:
        st.error(f"Error fetching data: {e}")
        return None

# Function to filter data based on user input
def filter_data(df, filters):
    for column, value in filters.items():
        if value:
            if column in ['token', 'symbol', 'name', 'expiry']:
                df = df[df[column].str.contains(str(value), case=False, na=False)]
            elif column in ['instrumenttype', 'exch_seg']:
                df = df[df[column].isin(value)]  # Changed to support multi-select
            elif column in ['strike', 'lotsize']:
                if isinstance(value, tuple) and len(value) == 2:
                    df = df[(df[column].astype(float) >= value[0]) & (df[column].astype(float) <= value[1])]
                elif isinstance(value, (int, float)):
                    df = df[df[column].astype(float) == float(value)]
                else:
                    st.warning(f"Invalid input for {column}. Please enter a numeric value or range.")
    return df

# New function to process unique options without loading the full dataframe
@st.cache_data(ttl=3600)  # Cache for 1 hour
def process_unique_options(data):
    unique_options = {
        'instrumenttype': sorted(set(item['instrumenttype'] for item in data)),
        'exch_seg': sorted(set(item['exch_seg'] for item in data))
    }
    return unique_options

# Update the existing process_data function to use caching
@st.cache_data(ttl=3600)  # Cache for 1 hour
def process_data(data):
    return pd.DataFrame(data)

# LRU cache for faster repeated access to filtered data
@lru_cache(maxsize=100)
def get_filtered_data(filters_tuple):
    filters = dict(filters_tuple)
    df = process_data(fetch_data("https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"))
    return filter_data(df, filters)

# Main Streamlit app
def main():
    st.title("Financial Instrument Data Explorer")

    # Fetch data (keep this outside to maintain caching)
    url = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"
    data = fetch_data(url)

    if data:
        # Process unique options without loading the full dataframe
        unique_options = process_unique_options(data)

        # Sidebar for filters
        st.sidebar.header("Filters")
        
        filters = {}
        filters['token'] = st.sidebar.text_input("Token")
        filters['symbol'] = st.sidebar.text_input("Symbol")
        filters['name'] = st.sidebar.text_input("Name")
        filters['expiry'] = st.sidebar.text_input("Expiry")
        
        # Range filter for strike
        strike_range = st.sidebar.slider("Strike Range", 0.0, 100000.0, (0.0, 100000.0), 100.0)
        filters['strike'] = strike_range if strike_range != (0.0, 100000.0) else None
        
        # Range filter for lotsize
        lotsize_range = st.sidebar.slider("Lot Size Range", 1, 10000, (1, 10000))
        filters['lotsize'] = lotsize_range if lotsize_range != (1, 10000) else None
        
        # Multi-select for instrumenttype and exch_seg
        filters['instrumenttype'] = st.sidebar.multiselect("Instrument Type", unique_options['instrumenttype'])
        filters['exch_seg'] = st.sidebar.multiselect("Exchange Segment", unique_options['exch_seg'])

        # Check if any filter is applied
        if any(filters.values()):
            # Process and filter data only when filters are applied
            filtered_df = get_filtered_data(tuple(filters.items()))

            # Display results
            st.subheader("Filtered Results")
            st.write(f"Total records: {len(filtered_df)}")
            st.dataframe(filtered_df)

            # Download button for filtered data
            csv = filtered_df.to_csv(index=False)
            st.download_button(
                label="Download filtered data as CSV",
                data=csv,
                file_name="filtered_financial_data.csv",
                mime="text/csv",
            )
        else:
            st.info("Apply filters to see the data.")

        # Display unique options
        st.subheader("Unique Options")
        for key, values in unique_options.items():
            st.write(f"{key.capitalize()}: {', '.join(values)}")

    else:
        st.warning("No data available. Please check the data source.")

if __name__ == "__main__":
    main()
