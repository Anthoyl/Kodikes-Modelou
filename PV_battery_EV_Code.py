import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import random
import os
import calendar

save_folder = r'C:\Users\user\Desktop\Προσομοιωση_σεναριο4'
if not os.path.exists(save_folder):
    os.makedirs(save_folder)

def επιλογή_οχήματος():
    τύποι_οχημάτων = [
        {"τύπος": "Μηχανή", "χωρητικότητα": 3.6, "αθροιστική_πιθανότητα": 0.115},
        {"τύπος": "Μικρό ιδιωτικό αυτοκίνητο", "χωρητικότητα": 16, "αθροιστική_πιθανότητα": 0.485},
        {"τύπος": "Μεγάλο ιδιωτικό αυτοκίνητο", "χωρητικότητα": 25, "αθροιστική_πιθανότητα": 0.865},
        {"τύπος": "Βαν", "χωρητικότητα": 63, "αθροιστική_πιθανότητα": 1.0}
    ]
    τυχαίος_αριθμός = random.random()
    for όχημα in τύποι_οχημάτων:
        if τυχαίος_αριθμός <= όχημα["αθροιστική_πιθανότητα"]:
            return όχημα["χωρητικότητα"]
    return 0

def αρχική_κατάσταση_φόρτισης():
    μέση_τιμή = 3.0
    τυπική_απόκλιση = 0.8
    τιμή_λογαριθμοκανονικής = random.lognormvariate(μέση_τιμή, τυπική_απόκλιση)
    ποσοστό_soc = min(τιμή_λογαριθμοκανονικής, 100.0)
    return ποσοστό_soc / 100.0

def προσομοίωση_ev_sessions(time_index, max_vehicles_per_day=10, charger_power_kw=22):
    active_sessions = []
    ev_power = []
    vehicles_today = 0
    current_day = None
    dt_hours = (time_index[1] - time_index[0]).total_seconds() / 3600
    max_energy_per_interval = charger_power_kw * dt_hours
    peak_intervals_per_day = (22 - 8) * int(1/dt_hours)
    arrival_prob = max_vehicles_per_day / peak_intervals_per_day if peak_intervals_per_day > 0 else 0
    sessions_log = []
    for ts in time_index:
        if ts.date() != current_day:
            current_day = ts.date()
            vehicles_today = 0
        is_peak_hour = 8 <= ts.hour < 22
        new_ev = None
        if is_peak_hour and vehicles_today < max_vehicles_per_day and random.random() < arrival_prob:
            vehicles_today += 1
            cap = επιλογή_οχήματος()
            soc = αρχική_κατάσταση_φόρτισης()
            needed = cap * (1 - soc)
            new_ev = [needed, ts]
            sessions_log.append({'start': ts, 'capacity': cap, 'needed': needed})
        if new_ev:
            active_sessions.append(new_ev)
        total_session_power = 0
        finished_sessions = []
        for session in active_sessions:
            to_charge = min(session[0], max_energy_per_interval)
            total_session_power += to_charge
            session[0] -= to_charge
            if session[0] <= 0.001:
                finished_sessions.append(session)
        for session in finished_sessions:
            active_sessions.remove(session)
        ev_power.append(total_session_power)
    return pd.Series(ev_power, index=time_index), sessions_log

def calculate_battery_and_grid_flow(prod, cons, ev_cons, params):
    soc = params['initial_soc'] * params['capacity_kWh']
    battery_energy = []
    grid_energy = []
    soc_series = []
    for pv, c, ev in zip(prod, cons, ev_cons):
        total_cons = c + ev
        net_need = total_cons - pv
        if net_need <= 0:
            battery_energy.append(0)
            grid_energy.append(0)
            soc = min(soc + abs(net_need)*params['efficiency'], params['max_soc']*params['capacity_kWh'])
        else:
            usable = soc - params['min_soc']*params['capacity_kWh']
            from_batt = min(net_need, usable); from_batt = max(0, from_batt)
            battery_energy.append(from_batt)
            grid_energy.append(max(0, net_need - from_batt))
            soc -= from_batt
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
ev_load_total, sessions_log = προσομοίωση_ev_sessions(common_time, max_vehicles_per_day=10, charger_power_kw=22)
battery_params = {'capacity_kWh': 88.72, 'initial_soc': 0.9, 'efficiency': 0.9, 'max_soc': 1.0, 'min_soc': 0.5}
batt_out, grid_out, soc_arr = calculate_battery_and_grid_flow(
    prod_kWh_hourly.values, energy_cons_kWh.values, ev_load_total.values, battery_params)

# --- ΕΤΗΣΙΟ barplot ---
fig, ax = plt.subplots(figsize=(13, 7))
totals = [
    prod_kWh_hourly.sum(),
    energy_cons_kWh.sum(),
    ev_load_total.sum(),
    batt_out.sum(),
    grid_out.sum()
]
categories = ['PV', 'Κατανάλωση Κτιρίου', 'EV', 'Μπαταρία', 'Δίκτυο']
colors = ['limegreen', 'blue', 'grey', 'orange', 'purple']
bars = ax.bar(range(5), totals, color=colors)
ax.set_xticks(range(5))
ax.set_xticklabels(categories)
ax.set_ylabel('Ενέργεια (kWh)', fontsize=20)
ax.tick_params(axis='x', labelsize=18)
ax.tick_params(axis='y', labelsize=18)
for bar in bars:
    yval = bar.get_height()
    ax.text(bar.get_x() + bar.get_width() / 2, yval + yval * 0.01, f'{yval:.0f}',
            ha='center', va='bottom', fontsize=18)
plt.tight_layout()
plt.savefig(os.path.join(save_folder, 'barplot_annual_energy_balance_splitEV.png'), dpi=300, bbox_inches="tight")
plt.close(fig)


# --- ΜΗΝΙΑΙΟ barplot με αγγλικούς 3-letter μήνες ---
months = ['Ιαν','Φεβ','Μαρ','Απρ','Μαι','Ιουν','Ιουλ','Αυγ','Σεπ','Οκτ','Νοε','Δεκ']
labels = months
monthly_cons = energy_cons_kWh.resample('MS').sum()
monthly_ev = ev_load_total.resample('MS').sum()
monthly_prod = prod_kWh_hourly.resample('MS').sum()
x = np.arange(len(labels)); width = 0.22
fig, ax = plt.subplots(figsize=(13, 7))
ax.bar(x, monthly_cons, width, label='Κατανάλωση Κτιρίου', color='blue')
ax.bar(x+width, monthly_ev, width, label='Κατανάλωση EV', color='purple')
ax.bar(x+2*width, monthly_prod, width, label='Παραγωγή PV', color='limegreen')
ax.set_ylabel('Ενέργεια (kWh)', fontsize=20)
ax.set_xlabel('Μήνας', fontsize=19)
ax.set_xticks(x)
ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=18)
ax.tick_params(axis='x', labelsize=18)
ax.tick_params(axis='y', labelsize=18)
plt.legend(fontsize=13, loc='lower left', bbox_to_anchor=(0.01, -0.30), frameon=False)
plt.tight_layout()
plt.savefig(os.path.join(save_folder, 'barplot_monthly_total_splitEV.png'), dpi=300)
plt.close(fig)

# --- DAILY barplot ---
unique_months = monthly_cons.index.to_period('M').unique()
for month in unique_months:
    start_date = month.start_time
    end_date = month.end_time
    month_name_greek = start_date.strftime('%B_%Y')
    daily_cons = energy_cons_kWh[(energy_cons_kWh.index >= start_date) & (energy_cons_kWh.index <= end_date)].resample('D').sum()
    daily_ev = ev_load_total[(ev_load_total.index >= start_date) & (ev_load_total.index <= end_date)].resample('D').sum()
    daily_prod = prod_kWh_hourly[(prod_kWh_hourly.index >= start_date) & (prod_kWh_hourly.index <= end_date)].resample('D').sum()
    labels = daily_cons.index.strftime('%d-%m')
    x = np.arange(len(labels))
    width = 0.22
    fig, ax = plt.subplots(figsize=(14, 6))
    b1 = ax.bar(x, daily_cons, width, label='Κατανάλωση Κτιρίου', color='blue')
    b2 = ax.bar(x+width, daily_ev, width, label='Κατανάλωση EV', color='purple')
    b3 = ax.bar(x+2*width, daily_prod, width, label='Παραγωγή PV', color='limegreen')
    ax.set_ylabel('Ημερήσια Ενέργεια (kWh)', fontsize=20)
    ax.set_xlabel('Ημέρα', fontsize=18)
    ax.tick_params(axis='x', labelsize=15)
    ax.tick_params(axis='y', labelsize=15)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=13)
    plt.legend(fontsize=11, loc='lower left', bbox_to_anchor=(0.01, -0.3), frameon=False)
    plt.tight_layout()
    fname = os.path.join(save_folder, f'barplot_daily_{month_name_greek}_splitEV.png')
    plt.savefig(fname, dpi=300)
    plt.close(fig)

# --- ΕΒΔΟΜΑΔΙΑΙΟ plot (legend κάτω αριστερά, όπως ζητήθηκε) ---
for month in range(1, 13):
    year = 2019
    month_start = pd.Timestamp(f"{year}-{month:02d}-01")
    month_end = month_start + pd.offsets.MonthEnd()
    month_days = pd.date_range(month_start, month_end, freq='D')
    first_monday = next((d for d in month_days if d.weekday() == 0), None)
    if first_monday is None: continue
    second_week_start = first_monday + pd.Timedelta(days=7)
    second_week_end = second_week_start + pd.Timedelta(days=7)
    mask_week = (prod_kWh_hourly.index >= second_week_start) & (prod_kWh_hourly.index < second_week_end)
    prod_week = prod_kWh_hourly[mask_week]
    cons_week = energy_cons_kWh[mask_week]
    ev_week = ev_load_total[mask_week]
    time_week = prod_week.index
    batt_out_week, grid_out_week, soc_norm_week = calculate_battery_and_grid_flow(
        prod_week.values, cons_week.values, ev_week.values, battery_params)
    if len(time_week) == 0: continue
    fig, ax1 = plt.subplots(figsize=(13, 5))
    ax2 = ax1.twinx()
    l1, = ax1.plot(time_week, soc_norm_week, color='dodgerblue', label='SOC μπαταρίας')
    l2 = ax1.axhline(1, color='red', linestyle='--', linewidth=1.2, label='SOC=1')
    l3, = ax2.plot(time_week, prod_week.values, color='limegreen', linewidth=0.7, label='Παραγωγή PV')
    l4, = ax2.plot(time_week, cons_week.values, color='gold', linewidth=2.0, label='Κατανάλωση Κτιρίου')
    l5, = ax2.plot(time_week, ev_week.values, color='purple', linewidth=2.0, label='Κατανάλωση EV')
    ax1.set_xlabel('Ημερομηνία & Ώρα', fontsize=17)
    ax1.set_ylabel('SOC μπαταρίας', fontsize=17)
    ax2.set_ylabel('Ενέργεια [kWh]', fontsize=17)
    ax1.set_ylim(0, 1.05)
    ax1.tick_params(axis='x', labelsize=16)
    ax1.tick_params(axis='y', labelsize=16)
    ax2.tick_params(axis='y', labelsize=16)
    handles = [l1, l2, l3, l4, l5]
    labels = [h.get_label() for h in handles]
    fig.legend(handles, labels, loc='lower left', bbox_to_anchor=(0.01, -0.2), fontsize=13, frameon=False, ncol=3)
    plt.subplots_adjust(top=0.87, bottom=0.29)
    ax1.xaxis.set_major_formatter(mdates.DateFormatter('%d-%H:%M'))
    ax1.xaxis.set_major_locator(mdates.DayLocator())
    plt.xticks(rotation=45, fontsize=13)
    plt.tight_layout()
    out_file = os.path.join(save_folder, f'second_week_SOC_splitEV_{year}_{second_week_start.strftime("%B")}.png')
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
print(f"Συνολική ενέργεια που τροφοδοτήθηκε από μπαταρία: {batt_out.sum():.2f} kWh")
print(f"Συνολική ενέργεια που καλύφθηκε από το δίκτυο: {grid_out.sum():.2f} kWh")
print(f"Συνολική κατανάλωση κτιρίου: {energy_cons_kWh.sum():.2f} kWh")
print(f"Συνολική κατανάλωση EV: {ev_load_total.sum():.2f} kWh")


import calendar

# Υπολογισμός ποσοστού SOC≤0.5 ανα μήνα
labels = [calendar.month_abbr[m][:3] for m in range(1, 13)]
perc_low_soc_month = []
for month in range(1, 13):
    mask = (energy_cons_kWh.index.month == month)
    soc_in_month = soc_arr[mask]
    perc = 100 * np.sum(soc_in_month <= 0.5) / soc_in_month.size if soc_in_month.size > 0 else np.nan
    perc_low_soc_month.append(perc)

fig, ax = plt.subplots(figsize=(11, 7))
b1 = ax.bar(labels, perc_low_soc_month, color='orangered', label='SOC ≤ 0.5 (%)')
ax.set_ylabel('%', fontsize=20)
ax.set_xlabel('Μήνας', fontsize=19)
ax.tick_params(axis='x', labelsize=18)
ax.tick_params(axis='y', labelsize=18)
for i, v in enumerate(perc_low_soc_month):
    ax.text(i, v+0.7, f"{v:.1f}%", ha='center', va='bottom', fontsize=15)
plt.legend(fontsize=12, loc='lower left', bbox_to_anchor=(0.01, -0.19), frameon=False)
plt.tight_layout()
plt.savefig(os.path.join(save_folder, 'monthly_lowSOC_barplot_50percent.png'), dpi=300)
plt.close(fig)


import numpy as np

# Όλα τα arrays πρέπει να είναι np.array ή Series με ίδιο μήκος.
idx_ev_active = (ev_load_total > 0)
idx_battery_active = (soc_arr > 0.5)
idx_ev_and_batt_active = idx_ev_active & idx_battery_active

EV_from_batt = np.sum(np.minimum(ev_load_total[idx_ev_and_batt_active], batt_out[idx_ev_and_batt_active]))
EV_from_grid = np.sum(np.minimum(ev_load_total[idx_ev_and_batt_active], grid_out[idx_ev_and_batt_active]))
EV_from_prod = np.sum(ev_load_total[idx_ev_and_batt_active]) - EV_from_batt - EV_from_grid

print(f"EV από Μπαταρία όταν SOC>0.5: {EV_from_batt:.2f} kWh")
print(f"EV από Δίκτυο όταν SOC>0.5: {EV_from_grid:.2f} kWh")
print(f"EV από παραγωγή PV (άμεσο) όταν SOC>0.5: {EV_from_prod:.2f} kWh")
print(f"Σύνολο ενέργειας για EV (όταν SOC>0.5): {np.sum(ev_load_total[idx_ev_and_batt_active]):.2f} kWh")
