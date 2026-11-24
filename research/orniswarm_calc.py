"""OrniSwarm ornithopter (v8 / v8.1) - reproducible design calculations.

Every input carries a tag:
  MEASURED  - weighed / filmed on the bench
  DESIGN    - from the CAD model
  MODEL     - output of the whole-craft flight-lab simulation (error ~ +/-3 g of thrust)
  ASSUMED   - not yet measured; the number the calculation is waiting on
Outputs are CALCULATED from those inputs with the formulas shown below.
Run:  python3 orniswarm_calc.py      -> prints a table and writes orniswarm_data.csv
"""
import csv, math, pathlib

rows = []
def put(key, name, value, unit, tag, source):
    rows.append(dict(id=key, quantity=name, value=value, unit=unit, type=tag, source=source))
    return value

g, rho, nu = 9.81, 1.204, 1.51e-5          # ISA-ish sea level, 20 C (rho kg/m^3, nu m^2/s)

# ---------- inputs ----------
R    = put("R", "Wing length, root to tip (each wing)", 0.230, "m", "DESIGN", "v8 CAD")
c    = put("c_root", "Root chord", 0.108, "m", "DESIGN", "v8 CAD")
Phi_deg = put("Phi", "Stroke angle (+55.6 / -45.4 deg)", 101.0, "deg", "DESIGN", "crank-rocker linkage")
A    = put("A_tip", "Wingtip peak-to-peak excursion", 0.336, "m", "MODEL", "flight lab, v8 kinematics")
z    = [(8, 54), (8, 51), (10, 39)]
eta  = put("eta", "Gear train + linkage efficiency", 0.77, "-", "ASSUMED", "flight-lab assumption; bench suggests it may be lower")
m_lab = put("m_lab", "Mass in the flight-lab v8 runs", 0.0226, "kg", "MODEL", "flight lab v8")
m_81  = put("m_v81", "All-up mass v8.1 (280 mAh cell, 715 motor)", 0.0259, "kg", "DESIGN", "CAD v8.1")
U    = put("U", "Trim speed", 5.0, "m/s", "MODEL", "flight lab v8 trim (body 11 deg)")
f    = put("f_cruise", "Flap frequency, level flight", 2.8, "Hz", "MODEL", "flight lab v8, ~65 % throttle")
I_b  = put("I_batt", "Battery current, level flight (incl. ~0.15 A electronics)", 0.41, "A", "MODEL", "flight lab v8")
I_e  = put("I_elec", "Electronics current (ESP32-S3 + camera)", 0.15, "A", "ASSUMED", "flight-lab allowance")
Vb   = put("V_batt", "Battery voltage, nominal", 3.7, "V", "ASSUMED", "1S LiPo")
KV   = put("KV", "Motor speed constant (BetaFPV 7x16, label not yet read)", 19000, "rpm/V", "ASSUMED", "maker's listing for the assumed type")
CdA  = put("CdA_body", "Body drag area (bare gearbox, 934 mm2 x Cd 1.05)", 9.8e-4, "m^2", "MODEL", "v5 CAD frontal area; v8 body is smaller")
CD0  = put("CD0", "Wing profile drag coefficient", 0.04, "-", "ASSUMED", "flight-lab value")
air_lo, air_hi = 94.0, 110.0
put("tau_air", "Peak air-load torque at the crank (min-max over trim / pulled down)", "94-110", "N*mm", "MODEL", "flight lab v8, helical 1:167.8")

# ---------- geometry ----------
S_w  = math.pi * R * c / 4                    # semi-elliptic planform (lab convention; reproduces v6 0.027 / v7 0.048 m^2)
S    = put("S", "Wing area, both wings  S = 2*pi*R*c/4", round(2 * S_w, 4), "m^2", "CALCULATED", "semi-elliptic planform")
cbar = put("c_mean", "Mean chord  c = S_wing / R", round(S_w / R, 4), "m", "CALCULATED", "")
b    = 2 * R
put("b", "Span (tip to tip, hinge offset ignored)", round(b, 3), "m", "CALCULATED", "~2R")
AR   = put("AR", "Aspect ratio  b^2 / S", round(b**2 / (2 * S_w), 2), "-", "CALCULATED", "")
for key, m, lab in (("WS_lab", m_lab, "22.6 g"), ("WS_v81", m_81, "25.9 g")):
    put(key, f"Wing loading at {lab}  mg / S", round(m * g / (2 * S_w), 2), "N/m^2", "CALCULATED", "")

# ---------- gearing ----------
N = 1.0
for a, b_ in z: N *= b_ / a
put("N", "Reduction ratio  (54/8)(51/8)(39/10)", round(N, 1), "-", "DESIGN", "stages 1-2 helical 10 deg, stage 3 spur")
for V in (3.8, 4.35):
    put(f"f0_{V}", f"No-load flap rate at {V} V  KV*V/(60*N)", round(KV * V / 60 / N, 2), "Hz", "CALCULATED", "assumed KV; real value lower under load")

# ---------- dimensionless flapping numbers (model kinematics) ----------
Phi = math.radians(Phi_deg)
put("Re", "Reynolds number  U*c/nu", round(U * cbar / nu, -2), "-", "CALCULATED", "forward speed only")
put("St", "Strouhal number  f*A/U  (animals cruise at 0.2-0.4)", round(f * A / U, 3), "-", "CALCULATED", "Taylor et al. 2003")
put("k", "Reduced frequency  pi*f*c/U  (>0.05 = unsteady)", round(math.pi * f * cbar / U, 3), "-", "CALCULATED", "")
put("J", "Advance ratio  U / (2*Phi*f*R)", round(U / (2 * Phi * f * R), 2), "-", "CALCULATED", "Ellington 1984 definition")
put("U_tip", "Mean wingtip flapping speed  2*Phi*f*R", round(2 * Phi * f * R, 2), "m/s", "CALCULATED", "")
f_pen = m_lab**(3/8) * g**0.5 * b**(-23/24) * (2 * S_w)**(-1/3) * rho**(-3/8)
put("f_penny", "Bird-scaling wingbeat frequency  m^3/8 g^1/2 b^-23/24 S^-1/3 rho^-3/8", round(f_pen, 2), "Hz", "CALCULATED", "Pennycuick 2001 (birds, not membranes)")

# ---------- power budget (lower bound) ----------
W = m_lab * g
P_ind = 1.2 * W**2 / (2 * rho * U * math.pi * b**2 / 4)
P_par = 0.5 * rho * U**3 * CdA
P_pro = 0.5 * rho * U**3 * (2 * S_w) * CD0
put("P_ind", "Induced power  k*W^2 / (2*rho*U*pi*b^2/4), k=1.2", round(P_ind, 3), "W", "CALCULATED", "momentum theory")
put("P_par", "Body drag power  0.5*rho*U^3*CdA", round(P_par, 3), "W", "CALCULATED", "")
put("P_pro", "Wing profile power, forward speed only  0.5*rho*U^3*S*CD0", round(P_pro, 3), "W", "CALCULATED", "ignores flapping velocity -> lower bound")
P_aero = P_ind + P_par + P_pro
put("P_aero", "Aerodynamic power, lower bound", round(P_aero, 3), "W", "CALCULATED", "sum of the three")
P_mot = (I_b - I_e) * Vb
put("P_motor", "Electrical power into the motor at level flight", round(P_mot, 2), "W", "CALCULATED", "(I_batt - I_elec) * V")
put("eta_total", "Implied motor-to-air efficiency (lower bound)", round(P_aero / P_mot, 2), "-", "CALCULATED", "P_aero / P_motor")

# ---------- endurance ----------
for C in (150, 280):
    put(f"t_{C}", f"Flight time, {C} mAh, 80 % usable, at 0.41 A", round(0.8 * C / 1000 / I_b * 60, 1), "min", "CALCULATED", "280 mAh adds 2.7 g -> current rises; lab: ~25-28 min")

# ---------- drive authority vs motor winding resistance (the open measurement) ----------
Kt = 60 / (2 * math.pi * KV)
put("Kt", "Torque constant  60/(2*pi*KV)", round(Kt * 1000, 3), "mN*m/A", "CALCULATED", "")
authority = []
for Rw in (0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0):
    tau = Kt * 3.8 / Rw * N * eta * 1000          # N*mm at the crank, stall, 3.8 V
    authority.append((Rw, tau, air_lo / tau * 100, air_hi / tau * 100))
    put(f"tau_{Rw}", f"Stall torque at the crank, R = {Rw} ohm, 3.8 V  Kt*(V/R)*N*eta", round(tau), "N*mm", "CALCULATED", f"air load = {air_lo/tau*100:.0f}-{air_hi/tau*100:.0f} % of it")

# check: the same formula with the lab's 716 model motor (50k rpm at 3.7 V, 1.0 ohm)
KV716 = 50000 / 3.7
tau716 = 60 / (2 * math.pi * KV716) * 3.7 / 1.0 * N * eta * 1000
put("check_716", "Check: lab 716 model motor at 1.0 ohm (lab gave 330 N*mm)", round(tau716), "N*mm", "CALCULATED", "formula vs simulation")

# ---------- v4 bench (measured) ----------
N4 = (45/10) * (42/10) * (37/10)
on, off = 2.73, 12.63
put("v4_on", "v4 flap rate, full throttle, wings on", on, "Hz", "MEASURED", "120 fps video, 2026-11-04")
put("v4_off", "v4 flap rate, full throttle, wings off", off, "Hz", "MEASURED", "240 fps video, 2026-11-04")
put("v4_N", "v4 reduction ratio", round(N4, 2), "-", "DESIGN", "10:45, 10:42, 10:37")
put("v4_rpm_on", "v4 motor speed, wings on  f*N*60", round(on * N4 * 60, -2), "rpm", "CALCULATED", "from the measured flap rate")
put("v4_rpm_off", "v4 motor speed, wings off", round(off * N4 * 60, -2), "rpm", "CALCULATED", "")
put("v4_ratio", "Loaded / unloaded speed", round(on / off, 3), "-", "CALCULATED", "~0.2 = motor near stall, overloaded")

# ---------- masses (measured vs CAD) ----------
for key, name, meas, cad in (
    ("air_v8", "v8 airframe: gearbox + wings + keel + anchor", 8.21, 9.47),
    ("panel_v4", "v4 wing panel (each)", 1.60, 1.05),
):
    put(key, f"{name} (measured vs CAD {cad} g)", meas, "g", "MEASURED", f"CAD error {100*(cad-meas)/meas:+.0f} %")
put("bat_150", "1S 150 mAh LiPo with lead", 4.20, "g", "MEASURED", "kitchen scale, 2026-11-19")
put("bat_280", "1S 280 mAh LiHV with plug", 6.87, "g", "MEASURED", "kitchen scale, 2026-11-19")
put("body_v4", "v4 body without wings, tail, servo", 17.88, "g", "MEASURED", "2026-11-04")

if __name__ == "__main__":
    out = pathlib.Path(__file__).with_name("orniswarm_data.csv")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    for r in rows:
        print(f"{r['type']:<11} {r['quantity'][:70]:<70} {r['value']!s:>9} {r['unit']}")
    print("\nDrive authority (air load as % of stall torque at the crank):")
    for Rw, tau, lo, hi in authority:
        print(f"  R = {Rw:4} ohm  stall {tau:5.0f} N*mm  air load {lo:3.0f}-{hi:3.0f} %")
