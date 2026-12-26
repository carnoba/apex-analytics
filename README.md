# ApexRetail Analytics

<img width="2688" height="1512" alt="apex_Image (1)" src="https://github.com/user-attachments/assets/091c7539-b2e7-4aac-8939-79779125b9b4" />


Retail sales analytics dashboard built with Streamlit and Plotly. Uses synthetic, regeneratable demo data generated in-app (`get_ecommerce_dataset`) for demonstration purposes.

<!-- Add dashboard screenshot here -->

## Features

- KPI cards: revenue, orders, profit margin, average rating (with prior-period deltas)
- Sidebar filters: date range, region, category, shipping status, revenue, rating
- Tabs: Executive Overview, Deep Dive Analysis, Raw Data & Export
- Charts: revenue/profit trend, region share, category/region breakdown, margin scatter, rating distribution, margin heatmap
- CSV export for filtered transactions

## Quick start

```bash
pip install -r requirements.txt
streamlit run app.py
```
