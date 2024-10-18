import streamlit as st
import pandas as pd
import requests
import json
import io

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

# Function to filter data based on user input
def filter_data(df, filters):
    for column, value in filters.items():
        if value:
            if column in ['token', 'symbol', 'name', 'expiry']:
                df = df[df[column].str.contains(str(value), case=False, na=False)]
            elif column in ['instrumenttype', 'exch_seg']:
                df = df[df[column].isin(value)]
            elif column in ['strike', 'lotsize']:
                min_val, max_val = value
                df = df[(df[column].astype(float) >= min_val) & (df[column].astype(float) <= max_val)]
    return df

# New function to process unique options without loading the full dataframe
def process_unique_options(data):
    unique_options = {
        'instrumenttype': sorted(set(item['instrumenttype'] for item in data)),
        'exch_seg': sorted(set(item['exch_seg'] for item in data))
    }
    return unique_options

# Update the existing process_data function to only return the dataframe
def process_data(data):
    return pd.DataFrame(data)

# New function to export data in different formats
def export_data(df, format):
    if format == 'csv':
        return df.to_csv(index=False)
    elif format == 'json':
        return df.to_json(orient='records')
    elif format == 'excel':
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Sheet1')
        return output.getvalue()
    else:
        raise ValueError(f"Unsupported format: {format}")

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
        
        # Range filters for numeric fields
        st.sidebar.subheader("Range Filters")
        strike_range = st.sidebar.slider("Strike Range", 0.0, 100000.0, (0.0, 100000.0), 1.0)
        lotsize_range = st.sidebar.slider("Lot Size Range", 0, 10000, (0, 10000), 1)
        filters['strike'] = strike_range
        filters['lotsize'] = lotsize_range

        # Multi-select for categorical fields
        st.sidebar.subheader("Multi-select Filters")
        filters['instrumenttype'] = st.sidebar.multiselect("Instrument Type", unique_options['instrumenttype'])
        filters['exch_seg'] = st.sidebar.multiselect("Exchange Segment", unique_options['exch_seg'])

        # Check if any filter is applied
        if any(filters.values()):
            # Process and filter data only when filters are applied
            df = pd.DataFrame(data)
            filtered_df = filter_data(df, filters)

            # Display results
            st.subheader("Filtered Results")
            st.write(f"Total records: {len(filtered_df)}")
            st.dataframe(filtered_df)

            # Export options
            st.subheader("Export Data")
            export_format = st.selectbox("Select export format", ['csv', 'json', 'excel'])
            
            if st.button(f"Download filtered data as {export_format.upper()}"):
                exported_data = export_data(filtered_df, export_format)
                
                if export_format == 'csv':
                    st.download_button(
                        label=f"Download {export_format.upper()}",
                        data=exported_data,
                        file_name=f"filtered_financial_data.{export_format}",
                        mime="text/csv",
                    )
                elif export_format == 'json':
                    st.download_button(
                        label=f"Download {export_format.upper()}",
                        data=exported_data,
                        file_name=f"filtered_financial_data.{export_format}",
                        mime="application/json",
                    )
                elif export_format == 'excel':
                    st.download_button(
                        label=f"Download {export_format.upper()}",
                        data=exported_data,
                        file_name=f"filtered_financial_data.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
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
