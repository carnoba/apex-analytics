import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from datetime import datetime, timedelta

# Set page config with dark mode aesthetic settings
st.set_page_config(
    page_title="ApexRetail Analytics",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inject custom Dark Glassmorphism CSS theme matching exact color requirements
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    /* Apply Inter font throughout the application */
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
        background-color: #0B0F19 !important;
        color: #F3F4F6 !important;
    }
    
    /* Force main app background color */
    .stApp {
        background-color: #0B0F19 !important;
    }
    
    /* Sidebar styling overrides */
    [data-testid="stSidebar"] {
        background-color: #111827 !important;
        border-right: 1px solid rgba(255, 255, 255, 0.05);
    }
    
    [data-testid="stSidebar"] .stMarkdown, [data-testid="stSidebar"] p {
        color: #F3F4F6 !important;
    }
    
    /* Styled container for glassmorphism headers */
    .header-container {
        padding: 1.5rem 0rem;
        margin-bottom: 1.5rem;
    }
    .main-title {
        font-size: 2.2rem;
        font-weight: 800;
        background: linear-gradient(90deg, #6366F1 0%, #8B5CF6 50%, #EC4899 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
        letter-spacing: -0.02em;
    }
    .sub-title {
        color: #9CA3AF;
        font-size: 1rem;
        margin-top: 0.25rem;
        margin-bottom: 0;
        font-weight: 400;
    }
    
    /* Buttons customization */
    .stButton>button {
        background-color: #6366F1 !important;
        color: #FFFFFF !important;
        border: 1px solid rgba(99, 102, 241, 0.4) !important;
        border-radius: 8px !important;
        padding: 10px 20px !important;
        font-weight: 600 !important;
        transition: all 0.3s ease !important;
        width: 100%;
    }
    
    .stButton>button:hover {
        background-color: #4F46E5 !important;
        box-shadow: 0 0 15px rgba(99, 102, 241, 0.45) !important;
        border-color: #6366F1 !important;
    }
    
    /* Tabs selector spacing & colors */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: transparent !important;
    }
    
    .stTabs [data-baseweb="tab"] {
        background-color: #161B26 !important;
        color: #9CA3AF !important;
        border: 1px solid rgba(255, 255, 255, 0.03) !important;
        padding: 10px 24px !important;
        border-radius: 8px !important;
        font-weight: 500 !important;
        transition: all 0.2s ease;
    }
    
    .stTabs [data-baseweb="tab"]:hover {
        background-color: rgba(99, 102, 241, 0.1) !important;
        color: #F3F4F6 !important;
    }
    
    .stTabs [aria-selected="true"] {
        background-color: #6366F1 !important;
        color: #FFFFFF !important;
        border-color: #6366F1 !important;
        box-shadow: 0 4px 12px rgba(99, 102, 241, 0.25) !important;
    }
    
    /* Hide default Streamlit cards to use our custom KPI glassmorphism cards */
    div[data-testid="metric-container"] {
        display: none !important;
    }
    </style>
""", unsafe_allow_html=True)


# ----------------- DATA GENERATION (MULTI-YEAR CACHED) -----------------
@st.cache_data
def get_ecommerce_dataset(seed):
    np.random.seed(seed)
    n_rows = 5500
    
    # Range of dates: Jan 1, 2024 to Dec 31, 2026
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2026, 12, 31)
    delta_days = (end_date - start_date).days
    
    # Introduce seasonality weights (higher volumes on weekends and Q4)
    all_dates = [start_date + timedelta(days=i) for i in range(delta_days + 1)]
    weights = []
    for d in all_dates:
        w = 1.0
        if d.weekday() >= 5:  # Weekend bias
            w *= 1.3
        if d.month in [11, 12]:  # Holiday sales season
            w *= 1.6
        if d.year == 2025:  # Model gradual year-over-year expansion
            w *= 1.15
        elif d.year == 2026:
            w *= 1.3
        weights.append(w)
        
    weights = np.array(weights) / sum(weights)
    order_dates = np.random.choice(all_dates, size=n_rows, p=weights)
    
    # Categoral choices
    regions = ["Asia-Pacific", "Europe", "Latin America", "North America"]
    region_countries = {
        "North America": ["USA", "Canada"],
        "Europe": ["United Kingdom", "Germany", "France", "Italy", "Spain"],
        "Asia-Pacific": ["Japan", "Australia", "India", "Singapore", "South Korea"],
        "Latin America": ["Brazil", "Mexico", "Argentina", "Colombia"]
    }
    categories = ["Beauty", "Electronics", "Fashion", "Home & Kitchen"]
    statuses = ["Delivered", "Processing", "Returned", "Shipped"]
    status_weights = [0.81, 0.11, 0.05, 0.03]
    
    # Revenue boundaries based on categorization
    cat_revenue_ranges = {
        "Electronics": (250, 1500),
        "Home & Kitchen": (80, 1000),
        "Fashion": (35, 350),
        "Beauty": (20, 250)
    }
    
    # Margin models by category
    cat_margin_ranges = {
        "Beauty": (35.0, 75.0),
        "Electronics": (8.0, 25.0),
        "Fashion": (20.0, 55.0),
        "Home & Kitchen": (15.0, 45.0)
    }
    
    data = []
    for i in range(n_rows):
        order_id = f"ORD-{100001 + i}"
        date = order_dates[i]
        region = np.random.choice(regions)
        country = np.random.choice(region_countries[region])
        category = np.random.choice(categories)
        status = np.random.choice(statuses, p=status_weights)
        
        # Calculate revenue based on category and randomized skew
        rev_bounds = cat_revenue_ranges[category]
        revenue = np.random.uniform(rev_bounds[0], rev_bounds[1])
        # Force strict limits $20 to $1,500
        revenue = round(float(np.clip(revenue, 20.0, 1500.0)), 2)
        
        # Retrieve profit margins
        margin_bounds = cat_margin_ranges[category]
        margin = np.random.uniform(margin_bounds[0], margin_bounds[1])
        
        # Adjust margins based on status
        if status == "Returned":
            margin = np.random.uniform(-35.0, -10.0)
            
        margin = round(float(margin), 2)
        profit = round(float(revenue * (margin / 100.0)), 2)
        
        # Ratings logic (2.50 to 5.00 stars)
        rating_mean = 4.25
        if status == "Returned":
            rating_mean = 2.85
        elif status == "Processing":
            rating_mean = 3.90
            
        rating = np.random.normal(rating_mean, 0.4)
        rating = round(float(np.clip(rating, 2.50, 5.00)), 2)
        
        data.append({
            "Order_ID": order_id,
            "Date": date,
            "Region": region,
            "Country": country,
            "Category": category,
            "Shipping_Status": status,
            "Revenue": revenue,
            "Profit_Margin": margin,
            "Profit": profit,
            "Rating": rating
        })
        
    df_gen = pd.DataFrame(data)
    df_gen = df_gen.sort_values(by="Date").reset_index(drop=True)
    return df_gen


# Initialize session state cache trigger seed
if 'db_seed' not in st.session_state:
    st.session_state.db_seed = 101

df = get_ecommerce_dataset(st.session_state.db_seed)

# Define dataset date bounds
min_db_date = df["Date"].min().date()
max_db_date = df["Date"].max().date()


# ----------------- SIDEBAR INTERACTIVE FILTERS -----------------
st.sidebar.markdown("### Filter Controls")

# Date range selection
default_start = max(min_db_date, datetime(2026, 1, 1).date())
date_bounds = st.sidebar.date_input(
    "Select Date Range",
    value=(default_start, max_db_date),
    min_value=min_db_date,
    max_value=max_db_date
)

# Standardize date picker outputs
if isinstance(date_bounds, tuple) and len(date_bounds) == 2:
    start_dt, end_dt = date_bounds
elif isinstance(date_bounds, tuple) and len(date_bounds) == 1:
    start_dt = end_dt = date_bounds[0]
else:
    start_dt = min_db_date
    end_dt = max_db_date

# Category drop-downs
selected_regions = st.sidebar.multiselect(
    "Regions",
    options=sorted(df["Region"].unique()),
    default=sorted(df["Region"].unique())
)

selected_categories = st.sidebar.multiselect(
    "Categories",
    options=sorted(df["Category"].unique()),
    default=sorted(df["Category"].unique())
)

selected_statuses = st.sidebar.multiselect(
    "Shipping Status",
    options=sorted(df["Shipping_Status"].unique()),
    default=sorted(df["Shipping_Status"].unique())
)

# Bounds selections
min_revenue_slider = float(df["Revenue"].min())
max_revenue_slider = float(df["Revenue"].max())
selected_revenue = st.sidebar.slider(
    "Order Revenue Bounds",
    min_value=min_revenue_slider,
    max_value=max_revenue_slider,
    value=(min_revenue_slider, max_revenue_slider)
)

selected_rating = st.sidebar.slider(
    "Customer Rating Bounds",
    min_value=2.50,
    max_value=5.00,
    value=(2.50, 5.00),
    step=0.1
)

st.sidebar.markdown("---")

# Force reload button
if st.sidebar.button("Regenerate Fresh Dataset", use_container_width=True):
    st.session_state.db_seed += 1
    st.rerun()


# ----------------- APPLYING FILTERING LOGIC -----------------
filtered_df = df[
    (df["Date"].dt.date >= start_dt) & 
    (df["Date"].dt.date <= end_dt)
]
filtered_df = filtered_df[filtered_df["Region"].isin(selected_regions)]
filtered_df = filtered_df[filtered_df["Category"].isin(selected_categories)]
filtered_df = filtered_df[filtered_df["Shipping_Status"].isin(selected_statuses)]
filtered_df = filtered_df[
    (filtered_df["Revenue"] >= selected_revenue[0]) & 
    (filtered_df["Revenue"] <= selected_revenue[1])
]
filtered_df = filtered_df[
    (filtered_df["Rating"] >= selected_rating[0]) & 
    (filtered_df["Rating"] <= selected_rating[1])
]


# ----------------- DYNAMIC BADGES & METRIC RENDERER -----------------
def make_kpi_card(label, current_val, pct_delta, prefix="", suffix="", delta_mode="percent", prior_available=True):
    # When no prior period data exists, render a neutral N/A badge
    if not prior_available:
        badge_color = "#9CA3AF"
        badge_str = "N/A (Full History)"
    else:
        # Growth direction color configuration
        if pct_delta > 0:
            badge_color = "#10B981"
            sign = "+"
        elif pct_delta < 0:
            badge_color = "#EF4444"
            sign = ""
        else:
            badge_color = "#9CA3AF"
            sign = ""

        # Format labels appropriately
        if delta_mode == "percent":
            badge_str = f"{sign}{pct_delta:.2f}% vs last period"
        else:
            badge_str = f"{sign}{pct_delta:.2f} pp vs last period"

    return f"""
    <div style="
        background-color: #161B26;
        border: 1px solid rgba(99, 102, 241, 0.15);
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 4px 20px 0 rgba(0, 0, 0, 0.25);
        backdrop-filter: blur(8px);
        -webkit-backdrop-filter: blur(8px);
        margin-bottom: 15px;
    ">
        <div style="color: #9CA3AF; font-size: 0.85rem; font-weight: 500; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 6px;">
            {label}
        </div>
        <div style="color: #F3F4F6; font-size: 1.7rem; font-weight: 700; margin-bottom: 10px;">
            {prefix}{current_val}{suffix}
        </div>
        <div style="
            display: inline-block;
            background-color: {badge_color}1a;
            color: {badge_color};
            border: 1px solid {badge_color}35;
            padding: 3px 9px;
            border-radius: 6px;
            font-size: 0.78rem;
            font-weight: 600;
        ">
            {badge_str}
        </div>
    </div>
    """


# ----------------- BUSINESS MATHEMATICS FOR PREVIOUS PERIODS -----------------
def calculate_prior_metrics(filtered, full, start, end):
    # Selected cohort totals
    rev_curr = filtered["Revenue"].sum()
    orders_curr = filtered["Order_ID"].nunique()
    profit_curr = filtered["Profit"].sum()
    margin_curr = (profit_curr / rev_curr * 100.0) if rev_curr > 0 else 0.0
    rating_curr = filtered["Rating"].mean() if not filtered.empty else 0.0
    
    # Calculate previous equivalent interval
    duration = (end - start).days + 1
    prior_end = start - timedelta(days=1)
    prior_start = prior_end - timedelta(days=duration) + timedelta(days=1)
    
    # Slice baseline data
    prior_raw = full[
        (full["Date"].dt.date >= prior_start) & 
        (full["Date"].dt.date <= prior_end)
    ]
    
    # Re-apply matching category/region selection filters to prior dataset
    prior_filtered = prior_raw[
        (prior_raw["Region"].isin(selected_regions)) &
        (prior_raw["Category"].isin(selected_categories)) &
        (prior_raw["Shipping_Status"].isin(selected_statuses)) &
        (prior_raw["Revenue"] >= selected_revenue[0]) & 
        (prior_raw["Revenue"] <= selected_revenue[1]) &
        (prior_raw["Rating"] >= selected_rating[0]) & 
        (prior_raw["Rating"] <= selected_rating[1])
    ]
    
    prior_available = not prior_filtered.empty

    if prior_available:
        rev_prev = prior_filtered["Revenue"].sum()
        orders_prev = prior_filtered["Order_ID"].nunique()
        profit_prev = prior_filtered["Profit"].sum()
        margin_prev = (profit_prev / rev_prev * 100.0) if rev_prev > 0 else 0.0
        rating_prev = prior_filtered["Rating"].mean()
        
        # Metric Deltas calculations
        rev_delta = ((rev_curr - rev_prev) / rev_prev * 100.0) if rev_prev > 0 else 0.0
        orders_delta = ((orders_curr - orders_prev) / orders_prev * 100.0) if orders_prev > 0 else 0.0
        margin_delta = margin_curr - margin_prev  # absolute percentage point difference
        rating_delta = ((rating_curr - rating_prev) / rating_prev * 100.0) if rating_prev > 0 else 0.0
    else:
        rev_delta = orders_delta = margin_delta = rating_delta = 0.0
        
    return {
        "revenue": (rev_curr, rev_delta),
        "orders": (orders_curr, orders_delta),
        "margin": (margin_curr, margin_delta),
        "rating": (rating_curr, rating_delta),
        "prior_available": prior_available
    }


# ----------------- MAIN PRESENTATION CONTAINER -----------------
st.markdown("""
<div class="header-container">
    <div class="main-title">ApexRetail Analytics</div>
    <div class="sub-title">Enterprise Sales Performance Dashboard & Operational Intelligence Portal</div>
</div>
""", unsafe_allow_html=True)

# Graceful Empty State Warning Handling
if filtered_df.empty:
    st.warning("No data available matching the selected filters. Please adjust your criteria on the sidebar.")
else:
    # Perform math calculations
    metrics = calculate_prior_metrics(filtered_df, df, start_dt, end_dt)
    
    # Standard transparent dark styling template maps for all Plotly graphics
    plotly_layout_defaults = dict(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#D1D5DB"),
        xaxis=dict(
            showgrid=True,
            gridcolor="rgba(255, 255, 255, 0.05)",
            color="#D1D5DB",
            zeroline=False
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor="rgba(255, 255, 255, 0.05)",
            color="#D1D5DB",
            zeroline=False
        ),
        margin=dict(l=10, r=10, t=50, b=10)
    )
    
    # Define primary tabs (Fixed tab unpack definition to resolve NameError bug)
    tab1, tab2, tab3 = st.tabs([
        "Executive Overview",
        "Deep Dive Analysis",
        "Raw Data & Export"
    ])
    
    # ----------------- TAB 1: EXECUTIVE OVERVIEW -----------------
    with tab1:
        # Display KPI Grid
        kpi_cols = st.columns(4)
        
        has_prior = metrics["prior_available"]

        with kpi_cols[0]:
            st.markdown(make_kpi_card(
                label="Total Revenue",
                current_val=f"${metrics['revenue'][0]:,.2f}",
                pct_delta=metrics['revenue'][1],
                prefix="",
                prior_available=has_prior
            ), unsafe_allow_html=True)
            
        with kpi_cols[1]:
            st.markdown(make_kpi_card(
                label="Total Orders",
                current_val=f"{metrics['orders'][0]:,}",
                pct_delta=metrics['orders'][1],
                prefix="",
                prior_available=has_prior
            ), unsafe_allow_html=True)
            
        with kpi_cols[2]:
            st.markdown(make_kpi_card(
                label="Avg. Profit Margin",
                current_val=f"{metrics['margin'][0]:.2f}%",
                pct_delta=metrics['margin'][1],
                delta_mode="percentage_point",
                prior_available=has_prior
            ), unsafe_allow_html=True)
            
        with kpi_cols[3]:
            st.markdown(make_kpi_card(
                label="Avg. Customer Rating",
                current_val=f"{metrics['rating'][0]:.2f}",
                pct_delta=metrics['rating'][1],
                suffix=" Stars",
                prior_available=has_prior
            ), unsafe_allow_html=True)
            
        st.markdown("<br>", unsafe_allow_html=True)
        
        # Row 2: Trend Double Line & Donut
        chart_col1, chart_col2 = st.columns([2, 1])
        
        with chart_col1:
            # Group daily data points chronologically
            daily_stats = filtered_df.groupby("Date")[["Revenue", "Profit"]].sum().reset_index()
            daily_stats = daily_stats.rename(columns={"Date": "Order Date"})
            
            fig_trend = px.line(
                daily_stats,
                x="Order Date",
                y=["Revenue", "Profit"],
                title="Daily Revenue vs Net Profit Trend",
                color_discrete_sequence=["#6366F1", "#10B981"]
            )
            fig_trend.update_layout(plotly_layout_defaults)
            fig_trend.update_layout(
                hovermode="x unified",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            st.plotly_chart(fig_trend, use_container_width=True)
            
        with chart_col2:
            region_totals = filtered_df.groupby("Region")["Revenue"].sum().reset_index()
            
            fig_donut = px.pie(
                region_totals,
                values="Revenue",
                names="Region",
                hole=0.48,
                title="Revenue Share by Region",
                color_discrete_sequence=["#6366F1", "#8B5CF6", "#EC4899", "#10B981"]
            )
            fig_donut.update_layout(plotly_layout_defaults)
            fig_donut.update_traces(
                textposition='inside',
                textinfo='percent+label',
                hovertemplate="Region: %{label}<br>Sales: $%{value:,.2f}<br>Contribution: %{percent}"
            )
            fig_donut.update_layout(
                legend=dict(orientation="h", yanchor="top", y=-0.08, xanchor="center", x=0.5)
            )
            st.plotly_chart(fig_donut, use_container_width=True)
            
        st.markdown("<br>", unsafe_allow_html=True)
        
        # Dynamic Automated business Insights Card
        top_category = filtered_df.groupby("Category")["Revenue"].sum().idxmax()
        top_cat_rev = filtered_df.groupby("Category")["Revenue"].sum().max()
        top_country = filtered_df.groupby("Country")["Revenue"].sum().idxmax()
        top_country_rev = filtered_df.groupby("Country")["Revenue"].sum().max()
        avg_rev = filtered_df["Revenue"].mean()
        delivered_count = len(filtered_df[filtered_df["Shipping_Status"] == "Delivered"])
        delivery_rate = (delivered_count / len(filtered_df) * 100.0) if len(filtered_df) > 0 else 0.0
        
        st.markdown(f"""
        <div style="background-color: #161B26; border-left: 5px solid #6366F1; padding: 20px; border-radius: 4px 12px 12px 4px; margin-bottom: 25px;">
            <h4 style="color: #6366F1; margin-top: 0; margin-bottom: 12px; font-weight: 700; font-size: 1.1rem; text-transform: uppercase; letter-spacing: 0.05em;">Executive Insights Summary</h4>
            <ul style="color: #D1D5DB; line-height: 1.6; margin: 0; padding-left: 20px;">
                <li style="margin-bottom: 8px;">The leading category is <strong>{top_category}</strong>, contributing <strong>${top_cat_rev:,.2f}</strong> to total sales.</li>
                <li style="margin-bottom: 8px;">Geographically, <strong>{top_country}</strong> generated the highest volume of sales at <strong>${top_country_rev:,.2f}</strong>.</li>
                <li style="margin-bottom: 8px;">The cohort shows an average transaction size of <strong>${avg_rev:,.2f}</strong> per order.</li>
                <li style="margin-bottom: 0;">Operational success rate stands at <strong>{delivery_rate:.2f}%</strong> of total orders delivered.</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
        
    # ----------------- TAB 2: DEEP DIVE ANALYSIS -----------------
    with tab2:
        deep_col1, deep_col2 = st.columns(2)
        
        with deep_col1:
            category_segment_sales = filtered_df.groupby(["Category", "Region"])["Revenue"].sum().reset_index()
            
            fig_bar = px.bar(
                category_segment_sales,
                x="Category",
                y="Revenue",
                color="Region",
                barmode="group",
                title="Revenue by Category & Region Allocation",
                color_discrete_sequence=["#6366F1", "#8B5CF6", "#EC4899", "#10B981"],
                labels={"Revenue": "Cumulative Sales ($)"}
            )
            fig_bar.update_layout(plotly_layout_defaults)
            fig_bar.update_layout(xaxis=dict(showgrid=False))
            st.plotly_chart(fig_bar, use_container_width=True)
            
        with deep_col2:
            fig_scatter = px.scatter(
                filtered_df,
                x="Revenue",
                y="Profit_Margin",
                color="Region",
                size="Rating",
                hover_name="Order_ID",
                hover_data=["Country", "Profit", "Category"],
                title="Order Revenue vs. Profit Margin by Region",
                color_discrete_sequence=["#6366F1", "#8B5CF6", "#EC4899", "#10B981"],
                labels={"Revenue": "Order Revenue ($)", "Profit_Margin": "Profit Margin (%)"}
            )
            fig_scatter.update_layout(plotly_layout_defaults)
            st.plotly_chart(fig_scatter, use_container_width=True)
            
        st.markdown("<br><hr><br>", unsafe_allow_html=True)
        
        deep_col3, deep_col4 = st.columns(2)
        
        with deep_col3:
            fig_box = px.box(
                filtered_df,
                x="Category",
                y="Rating",
                color="Category",
                title="Customer Rating Distribution by Product Category",
                color_discrete_sequence=["#6366F1", "#8B5CF6", "#EC4899", "#10B981"],
                labels={"Rating": "Rating Score (2.50-5.00)"}
            )
            fig_box.update_layout(plotly_layout_defaults)
            fig_box.update_layout(xaxis=dict(showgrid=False), showlegend=False)
            st.plotly_chart(fig_box, use_container_width=True)
            
        with deep_col4:
            heatmap_pivot = filtered_df.pivot_table(
                index="Category",
                columns="Region",
                values="Profit_Margin",
                aggfunc="mean"
            )
            
            fig_heatmap = px.imshow(
                heatmap_pivot,
                text_auto=".2f",
                color_continuous_scale="Viridis",
                title="Average Profit Margin (%) by Region & Category Pairs",
                labels=dict(x="Corporate Region", y="Product Segment", color="Avg Margin (%)")
            )
            fig_heatmap.update_layout(plotly_layout_defaults)
            st.plotly_chart(fig_heatmap, use_container_width=True)
            
    # ----------------- TAB 3: RAW DATA & DATA EXPORT -----------------
    with tab3:
        st.markdown("### Filtered Transaction Logs")
        st.write(f"Displaying {len(filtered_df)} transactions out of {len(df)} total rows.")
        
        # Display styled dataframe
        st.dataframe(
            filtered_df,
            column_config={
                "Order_ID": "Order ID",
                "Date": st.column_config.DateColumn("Date", format="YYYY-MM-DD"),
                "Revenue": st.column_config.NumberColumn("Revenue", format="$%.2f"),
                "Profit_Margin": st.column_config.NumberColumn("Profit Margin", format="%.2f%%"),
                "Profit": st.column_config.NumberColumn("Net Profit", format="$%.2f"),
                "Rating": st.column_config.NumberColumn("Rating", format="%.2f Stars")
            },
            use_container_width=True,
            hide_index=True
        )
        
        # Setup CSV string buffer for download
        csv_data = filtered_df.to_csv(index=False).encode('utf-8')
        
        st.download_button(
            label="Download Filtered Dataset as CSV",
            data=csv_data,
            file_name=f"apex_retail_export_{datetime.now().strftime('%Y%m%d%H%M%S')}.csv",
            mime="text/csv",
            use_container_width=True
        )
