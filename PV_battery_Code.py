import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import os

save_folder = r'C:\Users\user\Desktop\Προσομοιωση_σεναριο3'
if not os.path.exists(save_folder):
    os.makedirs(save_folder)

def calculate_battery_and_grid_flow(production, consumption, params):
    soc = params['initial_soc'] * params['capacity_kWh']
    battery_energy = []
    grid_energy = []
    soc_series = []
    for prod_kwh, cons_kwh in zip(production, consumption):
        net_need = cons_kwh - prod_kwh
        if net_need <= 0:
            battery_energy.append(0)
            grid_energy.append(0)
            soc_new = min(soc + abs(net_need) * params['efficiency'], params['max_soc'] * params['capacity_kWh'])
            soc = soc_new
        else:
            energy_possible_from_batt = soc - params['min_soc'] * params['capacity_kWh']
            energy_from_batt = min(net_need, energy_possible_from_batt)
            energy_from_batt = max(0, energy_from_batt)
            battery_energy.append(energy_from_batt)
            energy_from_grid = net_need - energy_from_batt
            energy_from_grid = max(0, energy_from_grid)
            grid_energy.append(energy_from_grid)
            soc = soc - energy_from_batt
        soc_series.append(soc / params['capacity_kWh'])
    return np.array(battery_energy), np.array(grid_energy), np.array(soc_series)

df_prod = pd.read_excel('output.xlsx', engine='openpyxl')
df_cons = pd.read_excel('2019_καθαρό.xlsx', engine='openpyxl')
df_cons['Time'] = pd.to_datetime(df_cons['Date'].astype(str), errors='coerce')
df_prod['Time'] = pd.to_datetime(df_prod['dt'])
df_cons = df_cons.drop_duplicates(subset='Time').set_index('Time')
df_prod = df_prod.drop_duplicates(subset='Time').set_index('Time')

cons_Wh_hourly = df_cons['SUM[W]'].resample('h').sum().fillna(0)
energy_cons_kWh = cons_Wh_hourly * 0.25 / 1000
prod_kWh_hourly = df_prod['Inverter_Output'].resample('h').sum().fillna(0) / 1000

common_time = energy_cons_kWh.index.intersection(prod_kWh_hourly.index)
energy_cons_kWh = energy_cons_kWh.loc[common_time]
prod_kWh_hourly = prod_kWh_hourly.loc[common_time]

battery_params = {'capacity_kWh': 88.72, 'initial_soc': 0.9, 'efficiency': 0.9, 'max_soc': 1.0, 'min_soc': 0.5}
batt_out, grid_out, soc_arr = calculate_battery_and_grid_flow(
    prod_kWh_hourly.values, energy_cons_kWh.values, battery_params)

# --- ΕΤΗΣΙΟ barplot  ---
fig, ax = plt.subplots(figsize=(12, 7))
categories = ['Παραγωγή PV', 'Κατανάλωση Κτιρίου', 'Από Μπαταρία', 'Από Δίκτυο']
totals = [prod_kWh_hourly.sum(), energy_cons_kWh.sum(), batt_out.sum(), grid_out.sum()]
colors = ['limegreen', 'blue', 'orange', 'purple']
bars = ax.bar(categories, totals, color=colors)
for bar in bars:
    yval = bar.get_height()
    plt.text(bar.get_x() + bar.get_width()/2, yval, f'{yval:.0f}',
             va='bottom', ha='center', fontsize=22)
ax.set_ylabel('Ενέργεια (kWh)', fontsize=24)
ax.tick_params(axis='x', labelsize=18)
ax.tick_params(axis='y', labelsize=18)
plt.tight_layout()
plt.savefig(os.path.join(save_folder, 'barplot_corrected_battery_grid.png'), dpi=300)
plt.close(fig)

# --- ΜΗΝΙΑΙΟ barplot ---
monthly_cons = energy_cons_kWh.resample('MS').sum()
monthly_prod = prod_kWh_hourly.resample('MS').sum()
months = ['Ιαν','Φεβ','Μαρ','Απρ','Μαι','Ιουν','Ιουλ','Αυγ','Σεπ','Οκτ','Νοε','Δεκ']
labels = months
x = np.arange(len(labels)); width = 0.3
fig, ax = plt.subplots(figsize=(12, 7))
ax.bar(x, monthly_cons, width, label='Κατανάλωση Κτιρίου', color='blue')
ax.bar(x+width, monthly_prod, width, label='Παραγωγή PV', color='limegreen')
ax.set_ylabel(' Ενέργεια (kWh)', fontsize=24)
ax.set_xlabel('Μήνας', fontsize=24)
ax.set_xticks(x)
ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=22)
plt.legend(fontsize=13, loc='lower left', bbox_to_anchor=(0.0, -0.4), frameon=False)
plt.tight_layout()
plt.savefig(os.path.join(save_folder, 'barplot_monthly_total_noEV.png'), dpi=300)
plt.close(fig)


# --- Μηνιαίο % SOC ≤ 50% ---
months = ['Ιαν','Φεβ','Μαρ','Απρ','Μαι','Ιουν','Ιουλ','Αυγ','Σεπ','Οκτ','Νοε','Δεκ']
perc_low_soc_month = []
for month in range(1, 13):
    mask = (energy_cons_kWh.index.month == month)
    soc_in_month = soc_arr[mask]
    perc = 100 * np.sum(soc_in_month <= 0.5) / soc_in_month.size if soc_in_month.size > 0 else np.nan
    perc_low_soc_month.append(perc)

fig, ax = plt.subplots(figsize=(10, 7))
bars_soc = ax.bar(months, perc_low_soc_month, color='orangered')
ax.set_ylabel('%', fontsize=22)
ax.set_xlabel('Μήνας', fontsize=22)
ax.tick_params(axis='x', labelsize=16)
ax.tick_params(axis='y', labelsize=16)
for i, v in enumerate(perc_low_soc_month):
    ax.text(i, v+0.7, f"{v:.1f}%", ha='center', va='bottom', fontsize=16)
plt.legend(['SOC ≤ 0.5'], fontsize=13, loc='lower left', bbox_to_anchor=(0.0, -0.2), frameon=False)
plt.tight_layout(pad=2.5)
plt.savefig(os.path.join(save_folder, 'monthly_lowSOC_barplot_50percent.png'), dpi=300)
plt.close(fig)


# --- DAILY PV & Consumption ανά ΜΗΝΑ ---
unique_months = monthly_cons.index.to_period('M').unique()
for month in unique_months:
    start_date = month.start_time
    end_date = month.end_time
    month_name_greek = start_date.strftime('%B_%Y')
    daily_cons = energy_cons_kWh[(energy_cons_kWh.index >= start_date) & (energy_cons_kWh.index <= end_date)].resample('D').sum()
    daily_prod = prod_kWh_hourly[(prod_kWh_hourly.index >= start_date) & (prod_kWh_hourly.index <= end_date)].resample('D').sum()
    labels = daily_cons.index.strftime('%d-%m')
    x = np.arange(len(labels))
    width = 0.3
    fig, ax = plt.subplots(figsize=(14, 6))
    ax.bar(x, daily_cons, width, label='Κατανάλωση Κτιρίου', color='blue')
    ax.bar(x+width, daily_prod, width, label='Παραγωγή PV', color='limegreen')
    ax.set_ylabel('Ενέργεια (kWh)', fontsize=22)
    ax.set_xlabel('Ημέρα', fontsize=22)
    ax.tick_params(axis='x', labelsize=18)
    ax.tick_params(axis='y', labelsize=18)

    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=16)
    plt.legend(fontsize=13, loc='lower left', bbox_to_anchor=(0.0, -0.4), frameon=False)
    plt.tight_layout()
    fname = os.path.join(save_folder, f'barplot_daily_{month_name_greek}_noEV.png')
    plt.savefig(fname, dpi=300)
    plt.close(fig)

# --- ΕΒΔΟΜΑΔΙΑΙΟ plot: μόνο 5 μέρες ---
for month in range(1, 13):
    year = 2019
    month_start = pd.Timestamp(f"{year}-{month:02d}-01")
    month_end = month_start + pd.offsets.MonthEnd()
    month_days = pd.date_range(month_start, month_end, freq='D')
    first_monday = next((d for d in month_days if d.weekday() == 0), None)
    if first_monday is None: continue
    second_week_start = first_monday + pd.Timedelta(days=7)
    second_week_end = second_week_start + pd.Timedelta(days=5)
    mask_week = (prod_kWh_hourly.index >= second_week_start) & (prod_kWh_hourly.index < second_week_end)
    prod_week = prod_kWh_hourly[mask_week]
    cons_week = energy_cons_kWh[mask_week]
    time_week = prod_week.index
    batt_out_week, grid_out_week, soc_norm_week = calculate_battery_and_grid_flow(
        prod_week.values, cons_week.values, battery_params)
    if len(time_week) == 0: continue
    fig, ax1 = plt.subplots(figsize=(13, 5))
    ax2 = ax1.twinx()

    l1, = ax1.plot(time_week, soc_norm_week, color='dodgerblue', label='SOC μπαταρίας', linewidth=2.2)
    l2 = ax1.axhline(1, color='red', linestyle='--', linewidth=2.2, label='SOC=1')
    l3, = ax2.plot(time_week, prod_week.values, color='limegreen', linewidth=2.2, label='Παραγωγή PV')
    l4, = ax2.plot(time_week, cons_week.values, color='orange', linewidth=2.7, label='Κατανάλωση Κτιρίου')
    ax1.set_xlabel('Ημερομηνία & Ώρα', fontsize=20)
    ax1.set_ylabel('SOC μπαταρίας', fontsize=20)
    ax2.set_ylabel('Ενέργεια [kWh]', fontsize=20)
    ax1.set_ylim(0, 1.05)
    handles = [l1, l2, l3, l4]
    labels = [h.get_label() for h in handles]
    fig.legend(handles, labels, loc='upper left', bbox_to_anchor=(0.0, 0.01), fontsize=16, frameon=False, ncol=2)
    plt.subplots_adjust(top=0.85, bottom=0.21)
    ax1.xaxis.set_major_formatter(mdates.DateFormatter('%d-%H:%M'))
    ax1.xaxis.set_major_locator(mdates.DayLocator())
    plt.xticks(rotation=45, fontsize=17)
    plt.tight_layout()
    out_file = os.path.join(save_folder, f'second_week_SOC_noEV_{year}_{month_start.strftime("%B")}.png')
    plt.savefig(out_file, dpi=300, bbox_inches="tight")
    plt.close(fig)

percent_low_soc = 100 * np.sum(soc_arr <= 0.5) / soc_arr.size
print(f"Ποσοστό χρόνου με SOC ≤ 0.50: {percent_low_soc:.2f}%")
tol = 0.03
cycles = 0
state = "idle"
for soc_val in soc_arr:
    if state == "idle" and soc_val <= battery_params['min_soc'] + tol:
        state = "min_reached"
    elif state == "min_reached" and soc_val >= battery_params['max_soc'] - tol:
        state = "max_reached"
    elif state == "max_reached" and soc_val <= battery_params['min_soc'] + tol:
        cycles += 1
        state = "min_reached"
print(f"Πραγματικοί πλήρεις κύκλοι μπαταρίας το έτος: {cycles}")

