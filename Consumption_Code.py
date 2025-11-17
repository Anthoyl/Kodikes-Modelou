import pandas as pd
import matplotlib.pyplot as plt
import os
import numpy as np

folder = r'C:/Users/user/Desktop/ΚΑΤΑΝΑΛΩΣΗ ΚΤΙΡΙΟΥ'
os.makedirs(folder, exist_ok=True)

df = pd.read_excel('2019_καθαρό.xlsx')
df['Date'] = pd.to_datetime(df['Date'])
df['kWh'] = df['SUM[W]'] * 0.25 / 1000
df['Month'] = df['Date'].dt.month
df['Day'] = df['Date'].dt.day
df['Year'] = df['Date'].dt.year
df['Week'] = df['Date'].dt.isocalendar().week
df['Weekday'] = df['Date'].dt.dayofweek    # 0=Δευτέρα
df['Hour'] = df['Date'].dt.hour
df = df[df['Year'] == 2019]

monthly_names = [
    'Ιανουάριος', 'Φεβρουάριος', 'Μάρτιος', 'Απρίλιος', 'Μάιος', 'Ιούνιος',
    'Ιούλιος', 'Αύγουστος', 'Σεπτέμβριος', 'Οκτώβριος', 'Νοέμβριος', 'Δεκέμβριος'
]
monthly_abbr = ['Ιαν', 'Φεβ', 'Μαρ', 'Απρ', 'Μάι', 'Ιούν', 'Ιούλ', 'Αύγ', 'Σεπ', 'Οκτ', 'Νοέ', 'Δεκ']
weekday_names = ['Δευτέρα', 'Τρίτη', 'Τετάρτη', 'Πέμπτη', 'Παρασκευή', 'Σάββατο', 'Κυριακή']

# --- Ημερήσια barplot ανά μήνα ---
for month_number in range(1, 13):
    month_data = df[df['Month'] == month_number]
    if month_data.empty:
        continue
    daily_summary = month_data.groupby(month_data['Date'].dt.date)['kWh'].sum()
    plt.figure(figsize=(12, 6))
    plt.bar(daily_summary.index, daily_summary.values, color='#1f77b4')
    plt.xlabel('Ημέρα του Μήνα', fontsize=15)
    plt.ylabel('[kWh]', fontsize=15)
    plt.xticks(rotation=45, fontsize=13)
    plt.yticks(fontsize=13)
    plt.ylim(0, max(daily_summary.values) * 1.1)
    plt.grid(axis='y', linestyle='--', alpha=0.7)
    plt.tight_layout()
    savepath = os.path.join(folder, f'Ημερήσια Κατανάλωση - {monthly_names[month_number - 1]} 2019.png')
    plt.savefig(savepath, dpi=400)
    plt.close()

# --- Συνολικό μηνιαίο barplot ---
monthly_total = df.groupby('Month')['kWh'].sum()
plt.figure(figsize=(12, 7))
bars_monthly = plt.bar(monthly_abbr, monthly_total.values, color='#1f77b4')
plt.ylabel('[kWh]', fontsize=15)
plt.xlabel('Μήνας', fontsize=15)
plt.xticks(fontsize=14)
plt.yticks(fontsize=14)
for bar in bars_monthly:
    yval = bar.get_height()
    plt.text(bar.get_x() + bar.get_width() / 2.0, yval, f'{int(yval)}', va='bottom', ha='center', fontsize=16)
plt.grid(axis='y', linestyle='--', alpha=0.7)
plt.tight_layout()
savepath = os.path.join(folder, 'Συνολική Μηνιαία Κατανάλωση - 2019.png')
plt.savefig(savepath, dpi=400)
plt.close()

# --- Συνολικό ετήσιο barplot ---
annual_total = df['kWh'].sum()
plt.figure(figsize=(8, 6))
bar_annual = plt.bar(['Συνολική Ετήσια Κατανάλωση'], [annual_total], color='#1f77b4', width=0.5)
plt.ylabel('[kWh]', fontsize=15)
plt.text(bar_annual[0].get_x() + bar_annual[0].get_width() / 2.0, annual_total, f'{int(annual_total)}', va='bottom', ha='center', fontsize=20)
plt.tick_params(axis='x', which='both', bottom=False, top=False, labelbottom=False)
plt.yticks(fontsize=16)
plt.grid(axis='y', linestyle='--', alpha=0.7)
plt.tight_layout()
savepath = os.path.join(folder, 'Συνολική Ετήσια Κατανάλωση - 2019.png')
plt.savefig(savepath, dpi=400)
plt.close()

# --- Boxplot ημερήσιας κατανάλωσης ανά μήνα ---
daily_months = []
for m in range(1, 13):
    month_df = df[df['Month'] == m]
    daily_sum = month_df.groupby(month_df['Date'].dt.date)['kWh'].sum()
    daily_months.append(daily_sum)
plt.figure(figsize=(15, 7))
plt.boxplot(daily_months, tick_labels=monthly_names, patch_artist=True, boxprops=dict(facecolor='#1f77b4'))
plt.ylabel('[kWh]', fontsize=15)
plt.xticks(rotation=20, fontsize=15)
plt.yticks(fontsize=15)
plt.grid(axis='y', linestyle='--', alpha=0.7)
plt.tight_layout()
plt.savefig(os.path.join(folder, 'Boxplot_Hmerisias_Katanalosis_Ana_Mina.png'), dpi=400)
plt.close()

# --- Boxplot ημερήσιας κατανάλωσης ανά ημέρα εβδομάδας ---
daily_week = []
for wd in range(0, 7):
    weekday_df = df[df['Weekday'] == wd]
    daily_sum = weekday_df.groupby(weekday_df['Date'].dt.date)['kWh'].sum()
    daily_week.append(daily_sum)
plt.figure(figsize=(10, 6))
plt.boxplot(daily_week, tick_labels=weekday_names, patch_artist=True, boxprops=dict(facecolor='#1f77b4'))
plt.ylabel('[kWh]', fontsize=15)
plt.xticks(fontsize=15)
plt.yticks(fontsize=15)
plt.grid(axis='y', linestyle='--', alpha=0.7)
plt.tight_layout()
plt.savefig(os.path.join(folder, 'Boxplot_Katanalosis_Hmeras_Ebdomanas.png'), dpi=400)
plt.close()

# --- Seasonal summary barplot ---
season_map = {
    'Άνοιξη': [3, 4, 5],
    'Καλοκαίρι': [6, 7, 8],
    'Φθινόπωρο': [9, 10, 11],
    'Χειμώνας': [12, 1, 2]
}
season_totals = []
season_labels = []
for season, months in season_map.items():
    season_df = df[df['Month'].isin(months)]
    total = season_df['kWh'].sum()
    season_totals.append(total)
    season_labels.append(season)
plt.figure(figsize=(8, 6))
plt.bar(season_labels, season_totals, color='#1f77b4')
plt.ylabel('[kWh]', fontsize=15)
plt.xticks(fontsize=15)
plt.yticks(fontsize=15)
plt.tight_layout()
plt.grid(axis='y', linestyle='--', alpha=0.7)
plt.savefig(os.path.join(folder, 'Seasonal_Summary_Barplot.png'), dpi=400)
plt.close()

months_of_interest = {
    'Δεκέμβριος': 12,
    'Μάιος': 5,
    'Ιούλιος': 7
}

for month_name, month_num in months_of_interest.items():
    month_df = df[(df['Month'] == month_num) & (df['Day'] <= 3)]
    plt.figure(figsize=(14, 6))
    plt.plot(month_df['Date'], month_df['kWh'], color='#1f77b4')
    plt.ylabel('[kWh]', fontsize=15)
    plt.xlabel('Ημερομηνία', fontsize=15)
    plt.xticks(rotation=45, fontsize=13)
    plt.yticks(fontsize=13)
    plt.tight_layout()
    plt.grid(axis='y', linestyle='--', alpha=0.7)
    plt.savefig(os.path.join(folder, f'Linear_First4Days_15min_{month_name}.png'), dpi=400)
    plt.close()
