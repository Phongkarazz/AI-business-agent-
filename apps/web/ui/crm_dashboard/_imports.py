import streamlit as st
import pandas as pd
from server.database.crm_queries import (
    detect_dashboard_domain,
    fetch_hr_overview_data,
    fetch_hr_dept_management_data,
    fetch_hr_employee_directory,
    fetch_hr_salary_analysis_data,
    fetch_hr_org_structure_data,
    fetch_hr_titles_data,
    fetch_hr_managers_data,
    fetch_sales_overview_data,
    fetch_sales_geo_data,
    fetch_sales_people_data,
    fetch_sales_products_data,
    fetch_sales_trends_data,
    fetch_sales_top_performers_data,
    _get_sales_year_range,
    discover_generic_database_schema,
    fetch_generic_overview_data,
    fetch_generic_table_data,
    _get_northwind_year_range,
    fetch_northwind_overview_data,
    fetch_northwind_products_data,
    fetch_northwind_orders_data,
    fetch_northwind_employees_data,
    fetch_northwind_customers_data,
    fetch_northwind_suppliers_data,
    fetch_crm_kpis,
    fetch_tickets_created_vs_solved,
    fetch_tickets_by_type,
    fetch_new_vs_returned,
    fetch_tickets_by_weekday,
    fetch_latency_wave_data
)
from apps.web.visualization.crm_dashboard_charts import (
    build_latency_wave_chart,
    build_created_vs_solved_chart,
    build_hr_trend_chart,
    build_tickets_by_type_donut,
    build_new_vs_returned_donut,
    build_weekday_bar_chart,
    build_horizontal_bar_chart,
    build_multi_bar_chart,
    build_multi_line_chart,
    build_donut_chart,
    build_sales_dual_axis_chart
)
from apps.web.visualization.chart_modal import render_zoomable_chart_card, show_chart_zoom_dialog
from server.analytics.anomaly import scan_dashboard_anomalies_and_strategies
from server.shared.i18n import t, get_current_language
from typing import Dict, Any

__all__ = [k for k in list(globals()) if not k.startswith("__")]
