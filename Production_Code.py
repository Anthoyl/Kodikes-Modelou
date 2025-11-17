
# built-in python modules
import os
import inspect

# scientific python add-ons
import numpy as np
import pandas as pd

# plotting stuff
import matplotlib.pyplot as plt
import matplotlib as mpl

# we import the pvlib library
import pvlib
import pvlib.pvsystem as pvsystem

# finally adding API libraries for PVGIS mining
import urllib.request, urllib.parse, urllib.error

#  προσδιορίζουμε τα χαρακτηριστηκά του συστήματος φωτοβολταϊκών.
# Αρχικά Δεδομένα
lati = 41.141816091983856
long = 24.891168951039393
tizo = "Europe/Athens"
name = "Κτήριο Μηχανικών Περιβάλλοντος, Πολυτεχνική Σχολή Ξάνθης, Δ.Π.Θ."
surface_tilt = 30
surface_azimuth = 180 # Η pvlib χρησιμοποιεί 0=North, 90=East, 180=South, 270=West κατά συνθήκη.
albedo = 0.25
year = '2019-01-01'

#  Από το PVGIS εισάγουμε στο σημειωματάριο, μέσω API, τα τυπικά μετεωρολογικά δεδομένα ενός έτους, της περιοχής εγκατάστασης της Φ/Β συστήματος.
# We generate an hourly datetime index for the current year
y = pd.date_range(year, periods=8760, freq='60min')

# We connect to PVGIS API and download the relevant data
time_UTC, T2m, RH, GHI, DNI, DHI, IR_h, WS10m, WD10m, SP = ([] for i in range(10))
fhand = urllib.request.urlopen(f'https://re.jrc.ec.europa.eu/api/tmy?lat={lati}&lon={long}')
for line in fhand:
    line = line.decode()
    if line.startswith("Elevation"):
        e = line.split(':')
        elevation = float(e[1])
    if line.startswith("20"):
        words = line.split(',')
        time_UTC.append(words[0])
        T2m.append(float(words[1]))
        RH.append(float(words[2]))
        GHI.append(float(words[3]))
        DNI.append(float(words[4]))
        DHI.append(float(words[5]))
        IR_h.append(float(words[6]))
        WS10m.append(float(words[7]))
        WD10m.append(float(words[8]))
        SP.append(float(words[9]))
dic = {"time_UTC": time_UTC, "T2m": T2m, "RH": RH, "GHI": GHI, "DNI": DNI, "DHI": DHI, "IR_h": IR_h, "WS10m": WS10m,
       "WD10m": WD10m, "SP": SP}

# We create TMY dataframe
df_tmy = pd.DataFrame.from_dict(dic)

# We bind the datetime index to the TMY dataframe
df_tmy.index = pd.to_datetime(y, utc='True', format="%Y%m%d:%H%M")
df_tmy.index.name = 'dt'

# create pvlib Location object based on meta data
sand_point = pvlib.location.Location(lati, long, tz= tizo, altitude= elevation, name= name.replace('"',''))
print(sand_point)

#  Εξετάζουμε τα δεδομένα του Τυπικού Μετεωρολογικού Έτους (TMY) που εισάγαμε.
print("\nΕξέταση δεδομένων TMY:")
print(df_tmy.head())

#  Αποτυπώνουμε την ετήσια μεταβολή της ολικής οριζόντιας ακτινοβολίας (GHI) σε γράφημα
plt.rcParams['figure.figsize'] = [15, 10]
df_tmy['GHI'].plot()
plt.ylabel('Irradiance (W/m**2)')
plt.title('GHI')
plt.show()

#  Υπολογισμός των ενδιάμεσων μεγεθών για την μοντελοποίηση ΦΒ ισχύος
#  Ηλιακή θέση (Solar position)
solpos = pvlib.solarposition.get_solarposition(df_tmy.index, sand_point.latitude, sand_point.longitude)
solpos.loc[year[:4]+ '-06-22':year[:4]+ '-07-04'].plot()
plt.ylabel('Degrees')
plt.title('Solar Position Angles')
plt.show()

#  Eξωγήινη ακτινοβολία (DNI ET)
dni_extra = pvlib.irradiance.get_extra_radiation(df_tmy.index)
dni_extra = pd.Series(dni_extra, index=df_tmy.index)
dni_extra.plot()
plt.ylabel('Irradiance in W / m^2')
plt.title('Extra terrestrial radiation')
plt.show()

#  Aέρια μάζα (Airmass)
airmass = pvlib.atmosphere.get_relative_airmass(solpos['apparent_zenith'])
airmass.loc[year[:4]+ '-06-22':year[:4]+ '-06-28'].plot()
plt.ylabel('Units')
plt.title('Airmass')
plt.show()

#  Διάχυτη ακτινοβολία ουρανού (POA Sky Diffuse)
poa_sky_diffuse = pvlib.irradiance.haydavies(surface_tilt, surface_azimuth,
                                             df_tmy['DHI'], df_tmy['DNI'], dni_extra,
                                             solpos['apparent_zenith'], solpos['azimuth'])
poa_sky_diffuse.plot()
plt.ylabel('Irradiance (W/m**2)')
plt.title('POA sky diffuse')
plt.show()

#  Διάχυτη ακτινοβολία εδάφους (POA Ground Diffuse)
poa_ground_diffuse = pvlib.irradiance.get_ground_diffuse(surface_tilt, df_tmy['GHI'], albedo=albedo)
poa_ground_diffuse.plot()
plt.title('POA ground diffuse')
plt.ylabel('Irradiance (W/m**2)')
plt.show()

#  Γωνία πρόσπτωσης (ΑΟΙ)
aoi = pvlib.irradiance.aoi(surface_tilt, surface_azimuth, solpos['apparent_zenith'], solpos['azimuth'])
aoi.loc[year[:4]+ '-06-22':year[:4]+ '-06-28'].plot()
plt.title('AOI')
plt.ylabel('Angle of incidence (deg)')
plt.show()

#  Συνολική προσπίπτουσα ηλιακή ακτινοβολία (Total POA)
poa_irrad = pvlib.irradiance.poa_components(aoi, df_tmy['DNI'], poa_sky_diffuse, poa_ground_diffuse)
poa_irrad.plot()


poa_irrad.plot()
plt.ylabel('Irradiance in W/m^2')
plt.title('Total POA')
plt.show()

dtstart = year[:4]+ '-05-22'
dtend = year[:4]+ '-05-28'
poa_irrad.loc[dtstart:dtend].plot()
plt.ylabel('Irradiance in W/m^2')
plt.title('Total POA from ' + dtstart + ' to ' + dtend)
plt.show()

#  Θερμοκρασία ΦΒ κυψελών (Cell Temperature)
thermal_params = pvlib.temperature.TEMPERATURE_MODEL_PARAMETERS['sapm']['open_rack_glass_polymer']
pvtemps = pvlib.temperature.sapm_cell(poa_irrad['poa_global'], df_tmy['T2m'], df_tmy['WS10m'], **thermal_params)
pvtemps.plot(color='red')
plt.title('PV Cell Temperature')
plt.ylabel('Temperature (C)')
plt.show()
print(f"H χαμηλότερη θερμοκρασία των Φ/Β κυψελών εκτιμούμε ότι θα φτάσει {round(pvtemps.min(), 2)} °C")
print(f"H υψηλότερη θερμοκρασία των Φ/Β κυψελών εκτιμούμε ότι θα φτάσει {round(pvtemps.max(), 2)} °C")

#  Υπολογισμός της φωτοβολταϊκής DC ισχύος με την χρήση του μοντέλου μονής διόδου
#  Αρχικά ορίζουμε την ΦΒ μονάδα που σκοπεύουμε να χρησημοποιήσουμε
cec_modules = pvlib.pvsystem.retrieve_sam('CECMod')
myModule = cec_modules['Canadian_Solar_Inc__CS3W_400P']

#  Υπολογισμός της ισχύος στην έξοδο μιας ΦΒ μονάδας
d = {k: myModule[k] for k in ['a_ref', 'I_L_ref', 'I_o_ref', 'R_sh_ref', 'R_s']}
photocurrent, saturation_current, resistance_series, resistance_shunt, nNsVth = (
    pvlib.pvsystem.calcparams_desoto(poa_irrad.poa_global,
                                     pvtemps,
                                     myModule['alpha_sc'],
                                     EgRef=1.121,
                                     dEgdT=-0.0002677, **d))
single_diode_out = pvlib.pvsystem.singlediode(photocurrent, saturation_current,
                                              resistance_series, resistance_shunt, nNsVth)
single_diode_out[['p_mp']].plot()
plt.title('DC Power Output from a single PV module')
plt.ylabel('DC Power (W)')
plt.show()

dtstart = year[:4]+ '-05-22'
dtend = year[:4]+ '-05-28'
single_diode_out[['p_mp']].loc[dtstart:dtend].plot()
plt.title('DC Power Output from a single PV module from '+ dtstart + ' to ' + dtend)
plt.ylabel('DC Power (W)')
plt.show()

#  Δημιουργία καμπυλών Έντασης - Τάσης της ΦΒ μονάδας
print("\nPVLIB Version:")
print(pvlib.__version__)

#  Υπολογισμός ισχύος στην έξοδο της ΦΒ συστοιχίας
sdo = single_diode_out
sdo['Total_Loss'] = 0.03
sdo['PVArray_Module_Count'] = 48
sdo['PVArray_Power_Output'] = np.round(sdo['PVArray_Module_Count'] * sdo['p_mp'] * (1.0 - sdo['Total_Loss']), 3)

print("\nΤα περιληπτικά στατιστικά της ετήσιας Φ/Β παραγωγής (χρονοσειρά) είναι:")
print(sdo['PVArray_Power_Output'].describe())

pv_output = np.round(sdo['PVArray_Power_Output']/1000, 3)
print(f"\nΗ ετήσια Φ/Β παραγωγή της συστοιχίας εκτιμούμε ότι θα φτάσει {np.round(pv_output.sum(), 3)} kWh")
print(f"H υψηλότερη στιγμιαία Φ/Β Ισχύς εκτιμούμε ότι θα φτάσει {np.round(pv_output.max(), 3)} kW")
pv_output.plot()
plt.title('Estimation of the DC Power Output from a PV Array for the '+ year[:4])
plt.ylabel('PV Array Power (kW)')
plt.show()

#  Υπολογισμός της AC ισχύος της ΦΒ συστοιχίας, μετά τον αντιστροφέα
#  Διαστασιολόγηση του Inverter
inv_power = 19200.0
inverted = np.round(sdo['PVArray_Power_Output'][sdo['PVArray_Power_Output'] <= inv_power].sum()/1000, 3)
clipped = np.round(sdo['PVArray_Power_Output'][sdo['PVArray_Power_Output'] > inv_power].sum()/1000, 3)
if (clipped + inverted) > 0:
    percent = np.round(100 * clipped / (clipped + inverted), 2)
else:
    percent = 0

print(f"\nΟ Αντιστροφέας μετέτρεψε από DC σε AC {inverted} kWh και Απέρριψε {clipped} kWh")
print(f"Το ποσοστό της συνολικής παραγωγής που δεν πέρασε από τον Αντιστροφέα είναι {percent} %")

#  Επιλογή ενός διαθέσιμου αντιστροφέα από την βάση δεδομένων του SAM
sapm_inverters = pvlib.pvsystem.retrieve_sam('sandiainverter')
inv = sapm_inverters.T
try:
    inv['Vac'] = pd.to_numeric(inv['Vac'], errors='coerce')
    inv['Paco'] = pd.to_numeric(inv['Paco'], errors='coerce')
except Exception as e:
    print(e)
poss_invs = inv.where((inv['Paco'] > inv_power) & (inv['Paco'] < (1.25 * inv_power)))
poss_invs = poss_invs.dropna()
print("\nΠιθανοί Αντιστροφείς:")
print(poss_invs)

sapm_inverter = sapm_inverters['Canadian_Solar_Inc___CSI_23KTL_CT__480V_']
print("\nΕπιλεγμένος Αντιστροφέας:")
print(sapm_inverter)

p_acs = pd.DataFrame()

v_mp_filled = sdo.v_mp.fillna(0)
p_acs['sd'] = pvlib.inverter.sandia(v_mp_filled, sdo['PVArray_Power_Output'], sapm_inverter)
p_acs.plot(color='orange')
plt.title("AC Power Output in a year")
plt.ylabel('AC Power (W)')
plt.show()

dtstart = year[:4] + '-05-22'
dtend = year[:4] + '-05-28'

plt.plot(sdo['PVArray_Power_Output'].loc[dtstart:dtend], label="DC Inverter Input")
plt.plot(p_acs.loc[dtstart:dtend], label="AC Inverter Output")
plt.title('DC Inverter Input & AC Inverter Output from '+ dtstart + ' to ' + dtend)
plt.legend()
plt.ylabel('Power (W)')
plt.show()

#  Αποθηκεύουμε τα δεδομένα της προσομοίωσης σε αρχείο
sdo['GHI'] = df_tmy['GHI']
sdo['T2m'] = df_tmy['T2m']
sdo['Tcell'] = pvtemps
sdo['WS10m'] = df_tmy['WS10m']
sdo['Epoa'] = poa_irrad['poa_global']
sdo['Inverter_Output'] = p_acs['sd']
sdo.index = sdo.index.tz_localize(None)
sdo.to_excel('output.xlsx')
