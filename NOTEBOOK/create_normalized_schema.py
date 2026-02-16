"""
Create Normalized Schema from CSV using Python
Splits supply_chain_cleaned.csv into 8 normalized tables (7 dimensions + 1 fact)
Saves as separate CSV files ready for Power BI
"""

import pandas as pd
import os
from datetime import datetime

print("=" * 80)
print("CREATING NORMALIZED SCHEMA FROM CSV")
print("=" * 80)

# Configuration
INPUT_CSV = r'DATA/CLEANED/supply_chain_cleaned.csv'
OUTPUT_DIR = r'DATA/NORMALIZED'
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Step 1: Load CSV
print("\n📖 Step 1: Loading CSV...")
df = pd.read_csv(INPUT_CSV)
print(f"✅ Loaded: {df.shape[0]:,} rows × {df.shape[1]} columns")

# Step 2: Create Dimension Tables
print("\n🔧 Step 2: Creating Dimension Tables...")

# 1. DIM_CUSTOMER
print("   Creating dim_customer...")
dim_customer = df[['customer_id', 'customer_fname', 'customer_lname', 'customer_segment',
                    'customer_city', 'customer_state', 'customer_country', 'customer_street', 
                    'customer_zipcode']].drop_duplicates().reset_index(drop=True)
dim_customer.to_csv(f'{OUTPUT_DIR}/dim_customer.csv', index=False)
print(f"      ✅ {len(dim_customer):,} unique customers")

# 2. DIM_PRODUCT
print("   Creating dim_product...")
dim_product = df[['product_card_id', 'product_name', 'product_price', 'product_status',
                   'category_id', 'category_name', 'department_id', 'department_name']].drop_duplicates().reset_index(drop=True)
dim_product.to_csv(f'{OUTPUT_DIR}/dim_product.csv', index=False)
print(f"      ✅ {len(dim_product):,} unique products")

# 3. DIM_CATEGORY
print("   Creating dim_category...")
dim_category = df[['category_id', 'category_name', 'department_id', 'department_name']].drop_duplicates().reset_index(drop=True)
dim_category.to_csv(f'{OUTPUT_DIR}/dim_category.csv', index=False)
print(f"      ✅ {len(dim_category):,} unique categories")

# 4. DIM_DEPARTMENT
print("   Creating dim_department...")
dim_department = df[['department_id', 'department_name']].drop_duplicates().reset_index(drop=True)
dim_department.to_csv(f'{OUTPUT_DIR}/dim_department.csv', index=False)
print(f"      ✅ {len(dim_department):,} unique departments")

# 5. DIM_LOCATION
print("   Creating dim_location...")
dim_location = df[['order_city', 'order_state', 'order_country', 'order_region', 'market',
                    'latitude', 'longitude']].drop_duplicates().reset_index(drop=True)
dim_location['location_id'] = range(1, len(dim_location) + 1)
dim_location = dim_location[['location_id', 'order_city', 'order_state', 'order_country', 
                              'order_region', 'market', 'latitude', 'longitude']]
dim_location.to_csv(f'{OUTPUT_DIR}/dim_location.csv', index=False)
print(f"      ✅ {len(dim_location):,} unique locations")

# 6. DIM_SHIPPING
print("   Creating dim_shipping...")
dim_shipping = df[['shipping_mode', 'delivery_status', 'late_delivery_risk']].drop_duplicates().reset_index(drop=True)
dim_shipping['shipping_id'] = range(1, len(dim_shipping) + 1)
dim_shipping = dim_shipping[['shipping_id', 'shipping_mode', 'delivery_status', 'late_delivery_risk']]
dim_shipping.to_csv(f'{OUTPUT_DIR}/dim_shipping.csv', index=False)
print(f"      ✅ {len(dim_shipping):,} unique shipping combinations")

# 7. DIM_DATE (create from order dates)
print("   Creating dim_date...")
df['order_date_parsed'] = pd.to_datetime(df['order_date_dateorders'], format='%m/%d/%Y %H:%M', errors='coerce')
df['shipping_date_parsed'] = pd.to_datetime(df['shipping_date_dateorders'], format='%m-%d-%Y %H:%M', errors='coerce')

# Combine all dates
all_dates = pd.concat([
    df['order_date_parsed'].dropna(),
    df['shipping_date_parsed'].dropna()
]).unique()
all_dates = pd.Series(all_dates).sort_values().reset_index(drop=True)

dim_date = pd.DataFrame({'date_value': all_dates})
dim_date['date_key'] = (dim_date['date_value'].dt.strftime('%Y%m%d')).astype(int)
dim_date['year'] = dim_date['date_value'].dt.year
dim_date['quarter'] = dim_date['date_value'].dt.quarter
dim_date['month'] = dim_date['date_value'].dt.month
dim_date['day'] = dim_date['date_value'].dt.day
dim_date['day_of_week'] = dim_date['date_value'].dt.dayofweek + 1
dim_date['week_of_year'] = dim_date['date_value'].dt.isocalendar().week
dim_date['month_name'] = dim_date['date_value'].dt.strftime('%B')
dim_date['day_name'] = dim_date['date_value'].dt.strftime('%A')
dim_date['is_weekend'] = (dim_date['day_of_week'].isin([6, 7])).astype(int)

dim_date = dim_date[['date_key', 'date_value', 'year', 'quarter', 'month', 'day', 
                      'day_of_week', 'week_of_year', 'month_name', 'day_name', 'is_weekend']]
dim_date.to_csv(f'{OUTPUT_DIR}/dim_date.csv', index=False)
print(f"      ✅ {len(dim_date):,} unique dates")

# Step 3: Create Fact Table
print("\n📊 Step 3: Creating Fact Table...")

# Map location_id to fact table
df = df.merge(dim_location[['location_id', 'order_city', 'order_state', 'order_country']],
              on=['order_city', 'order_state', 'order_country'], how='left')

# Map shipping_id to fact table
df = df.merge(dim_shipping[['shipping_id', 'shipping_mode', 'delivery_status']],
              on=['shipping_mode', 'delivery_status'], how='left')

# Create date keys
df['order_date_key'] = (df['order_date_parsed'].dt.strftime('%Y%m%d')).astype(int, errors='ignore')
df['shipping_date_key'] = (df['shipping_date_parsed'].dt.strftime('%Y%m%d')).astype(int, errors='ignore')

# Create fact table
fact_order_items = df[[
    'order_item_id', 'order_id', 'customer_id', 'product_card_id', 
    'location_id', 'shipping_id', 'order_date_key', 'shipping_date_key',
    'order_item_discount', 'order_item_product_price', 'order_item_profit_ratio',
    'order_item_quantity', 'order_item_total', 'sales', 'benefit_per_order',
    'order_profit_per_order', 'order_status', 'type', 'days_for_shipping_real',
    'days_for_shipment_scheduled'
]].copy()

fact_order_items.to_csv(f'{OUTPUT_DIR}/fact_order_items.csv', index=False)
print(f"✅ {len(fact_order_items):,} fact records created")

# Step 4: Summary
print("\n" + "=" * 80)
print("✅ NORMALIZED SCHEMA CREATED SUCCESSFULLY")
print("=" * 80)
print(f"\nOutput Directory: {OUTPUT_DIR}")
print("\nFiles Created:")
print(f"   1. dim_customer.csv         ({len(dim_customer):,} rows)")
print(f"   2. dim_product.csv          ({len(dim_product):,} rows)")
print(f"   3. dim_category.csv         ({len(dim_category):,} rows)")
print(f"   4. dim_department.csv       ({len(dim_department):,} rows)")
print(f"   5. dim_location.csv         ({len(dim_location):,} rows)")
print(f"   6. dim_shipping.csv         ({len(dim_shipping):,} rows)")
print(f"   7. dim_date.csv             ({len(dim_date):,} rows)")
print(f"   8. fact_order_items.csv     ({len(fact_order_items):,} rows)")

print("\n" + "=" * 80)
print("NEXT STEPS FOR POWER BI:")
print("=" * 80)
print("\n1. Open Power BI Desktop")
print("2. File → Get Data → Folder")
print(f"3. Select: {OUTPUT_DIR}")
print("4. Load all CSV files")
print("5. Create relationships in Power BI:")
print("   - fact_order_items.customer_id ← dim_customer.customer_id")
print("   - fact_order_items.product_card_id ← dim_product.product_card_id")
print("   - fact_order_items.location_id ← dim_location.location_id")
print("   - fact_order_items.shipping_id ← dim_shipping.shipping_id")
print("   - fact_order_items.order_date_key ← dim_date.date_key")
print("6. Build dashboards!")

print("\n" + "=" * 80)
