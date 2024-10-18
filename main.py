import streamlit as st
import pandas as pd
import requests
import json

# Function to fetch JSON data from URL
@st.cache_data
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

# Function to process data and extract unique options
def process_data(data):
    df = pd.DataFrame(data)
    unique_options = {
        'name': sorted(df['name'].unique()),
        'instrumenttype': sorted(df['instrumenttype'].unique()),
        'exch_seg': sorted(df['exch_seg'].unique())
    }
    return df, unique_options

# Function to filter data based on user input
def filter_data(df, filters):
    for column, value in filters.items():
        if value:
            if column in ['token', 'symbol', 'name', 'expiry']:
                df = df[df[column].str.contains(str(value), case=False, na=False)]
            elif column in ['instrumenttype', 'exch_seg']:
                df = df[df[column] == value]
            elif column in ['strike', 'lotsize']:
                try:
                    df = df[df[column].astype(float) == float(value)]
                except ValueError:
                    st.warning(f"Invalid input for {column}. Please enter a numeric value.")
    return df

# Main Streamlit app
def main():
    st.title("Financial Instrument Data Explorer")

    # Fetch data
    url = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"
    data = fetch_data(url)

    if data:
        df, unique_options = process_data(data)

        # Sidebar for filters
        st.sidebar.header("Filters")
        
        filters = {}
        filters['token'] = st.sidebar.text_input("Token")
        filters['symbol'] = st.sidebar.text_input("Symbol")
        filters['name'] = st.sidebar.text_input("Name")
        filters['expiry'] = st.sidebar.text_input("Expiry")
        filters['strike'] = st.sidebar.text_input("Strike")
        filters['lotsize'] = st.sidebar.text_input("Lot Size")
        filters['instrumenttype'] = st.sidebar.selectbox("Instrument Type", [''] + unique_options['instrumenttype'])
        filters['exch_seg'] = st.sidebar.selectbox("Exchange Segment", [''] + unique_options['exch_seg'])

        # Apply filters
        filtered_df = filter_data(df, filters)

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

        # Display unique options
        st.subheader("Unique Options")
        for key, values in unique_options.items():
            st.write(f"{key.capitalize()}: {', '.join(values)}")

    else:
        st.warning("No data available. Please check the data source.")

if __name__ == "__main__":
    main()
