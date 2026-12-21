"""Client B: Test Client Bravo - experienced engineer, WORK-BASED projects (2 employers, 2 letters). All data invented.

Numbers are computed here (ASME VIII receiver, shaft fatigue check, chilled water HVAC) and reused in text, tables,
figures, CV and letters, so one value is never typed twice.
"""
import math
import shutil
from pathlib import Path

import lib

CODE = "SAMPLE-B"
FOLDER = "B_experienced-engineer_work-based_SAMPLE-B"
NAME = "Test Client Bravo"

UNI = "Lakeshore Institute of Engineering"
PROGRAM = "Bachelor of Engineering (Mechanical Engineering)"
E1 = "Marlow Steel Fabricators Pvt. Ltd."
E2 = "Coastline HVAC and Mechanical Contractors Ltd."
E1_START, E1_END = "2016-07-04", "2019-03-29"
E2_START, E2_END = "2019-04-15", "2023-06-30"
E1_TITLE = "Design Engineer (Mechanical)"
E2_TITLE = "HVAC Design Engineer (promoted to Senior HVAC Engineer in July 2021)"
E2_LETTER_TITLE = "HVAC Design Engineer, then Senior HVAC Engineer from July 2021"
SEED = "bravo"

PERIODS = {1: "Aug 2012 - Dec 2012", 2: "Jan 2013 - Jun 2013", 3: "Aug 2013 - Dec 2013", 4: "Jan 2014 - Jun 2014",
           5: "Aug 2014 - Dec 2014", 6: "Jan 2015 - Jun 2015", 7: "Aug 2015 - Dec 2015", 8: "Jan 2016 - Jun 2016"}
CURRICULUM = {
    1: [("Engineering Mathematics I", 3), ("Engineering Physics", 3), ("Engineering Chemistry", 3),
        ("Engineering Drawing", 2), ("Basic Electrical Engineering", 3), ("Communication Skills", 2)],
    2: [("Engineering Mathematics II", 3), ("Programming in C", 3), ("Engineering Mechanics", 3),
        ("Workshop Technology", 2), ("Basic Electronics", 3), ("Environmental Studies", 2)],
    3: [("Engineering Mathematics III", 3), ("Thermodynamics I", 3), ("Strength of Materials I", 3),
        ("Fluid Mechanics I", 3), ("Manufacturing Technology I", 3), ("Machine Drawing and CAD", 2)],
    4: [("Numerical Methods", 3), ("Thermodynamics II", 3), ("Strength of Materials II", 3),
        ("Kinematics of Machines", 3), ("Fluid Mechanics II", 3), ("Electrical Machines", 3),
        ("Materials Testing Laboratory", 1)],
    5: [("Dynamics of Machines", 3), ("Applied Thermodynamics", 3), ("Metrology and Measurement", 3),
        ("Material Science and Metallurgy", 3), ("Fluid Machinery", 3), ("Engineering Economics", 2)],
    6: [("Machine Design I", 3), ("Heat Transfer", 3), ("Manufacturing Processes II", 3), ("Mechanical Vibration", 3),
        ("Control Systems", 3), ("Heat Transfer Laboratory", 1)],
    7: [("Machine Design II", 3), ("Refrigeration and Air Conditioning", 3), ("Finite Element Analysis", 3),
        ("Welding Technology and Fabrication", 2), ("Industrial Management", 2), ("Project I", 2)],
    8: [("Project II (Final Year Project)", 4), ("Pressure Vessel Design (Elective)", 3), ("Power Plant Engineering", 3),
        ("HVAC Systems Design (Elective)", 3), ("Professional Practice and Ethics", 2), ("Maintenance Engineering", 2)],
}

# report titles (exact, reused in CV, details box and ABOUT)
T1 = "Design and Fabrication Drawings of a 5 m3 Vertical Compressed Air Receiver (Design Pressure 1.2 MPa) to ASME Section VIII Division 1"
T2 = "Failure Analysis and Redesign of a Bucket Elevator Head Shaft after Fatigue Fracture at the Keyway"
T3 = "Design of the Chilled Water HVAC System for a 6-Storey Commercial Office Building (Peak Cooling Load 1,250 kW)"


def expected_profile():
    """Shape of app/core/extract.build_profile output for this client (what a correct extraction should give)."""
    subs = []
    for n, rows in CURRICULUM.items():
        gs = lib.grades_for(f"{SEED}-{n}", len(rows))
        subs += [{"semester": n, "name": nm, "credit": str(cr), "grade": g} for (nm, cr), g in zip(rows, gs)]
    credits = sum(c for rows in CURRICULUM.values() for _, c in rows)
    chk = {k: True for k in ("letterhead", "employment_type", "pay_rate", "period", "job_title", "signature_contact",
                             "stamp", "issue_date", "five_duties")}
    return {
        "education": [{"university": UNI, "level": "bachelor", "faculty": "Faculty of Engineering", "program": PROGRAM,
                       "start_year": 2012, "end_year": 2016, "total_semesters": 8, "credit_hours": str(credits),
                       "subjects": subs}],
        "cv": {"employment": [
            {"employer": E1, "title": E1_TITLE, "start": E1_START[:7], "end": E1_END[:7], "duties": list(E1_DUTIES)},
            {"employer": E2, "title": E2_TITLE, "start": E2_START[:7], "end": E2_END[:7], "duties": list(E2_DUTIES)}],
            "education_claimed": [f"{PROGRAM}, {UNI}, 2012 - 2016"]},
        "letters": [
            {"type": "reference", "employer": E1, "start": E1_START, "end": E1_END, "job_title": E1_TITLE,
             "duties_count": len(L1_DUTIES), "checklist": dict(chk)},
            {"type": "reference", "employer": E2, "start": E2_START, "end": E2_END, "job_title": E2_LETTER_TITLE,
             "duties_count": len(L2_DUTIES), "checklist": dict(chk)}],
    }


# ---------------------------------------------------------------- small drawing helpers (kept local on purpose)
def _canvas(w, h, bg="white"):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (w, h), bg)
    return im, ImageDraw.Draw(im)


def _arrow(dr, p, q, col=(0, 0, 0), head=9):
    dr.line([p, q], fill=col, width=2)
    a = math.atan2(q[1] - p[1], q[0] - p[0])
    for t, ang in ((q, a), (p, a + math.pi)):
        dr.polygon([t, (t[0] - head * math.cos(ang - 0.35), t[1] - head * math.sin(ang - 0.35)),
                    (t[0] - head * math.cos(ang + 0.35), t[1] - head * math.sin(ang + 0.35))], fill=col)


def _dim_h(dr, x1, x2, y, text, f, above=True):
    _arrow(dr, (x1, y), (x2, y))
    dr.line([(x1, y - 8), (x1, y + 8)], fill=(0, 0, 0), width=1)
    dr.line([(x2, y - 8), (x2, y + 8)], fill=(0, 0, 0), width=1)
    dr.text(((x1 + x2) / 2 - f.getlength(text) / 2, y - 24 if above else y + 8), text, font=f, fill=(0, 0, 0))


def _dim_v(dr, x, y1, y2, text, f, left=True):
    _arrow(dr, (x, y1), (x, y2))
    dr.line([(x - 8, y1), (x + 8, y1)], fill=(0, 0, 0), width=1)
    dr.line([(x - 8, y2), (x + 8, y2)], fill=(0, 0, 0), width=1)
    tw = f.getlength(text)
    dr.text((x - tw - 10 if left else x + 10, (y1 + y2) / 2 - 9), text, font=f, fill=(0, 0, 0))


def _gantt(path, title, tasks, n_units, unit_label, width=1000, label_w=330, row=42, color=lib.NAVY, unit_names=None):
    """tasks: [(name, start_unit, end_unit)]; simple bar chart on a unit grid."""
    h = 90 + row * len(tasks) + 50
    im, dr = _canvas(width, h)
    f, fb = lib.font(16), lib.font(22, True)
    dr.text((width / 2 - fb.getlength(title) / 2, 12), title, font=fb, fill=(0, 0, 0))
    uw = (width - label_w - 30) / n_units
    for u in range(n_units + 1):
        x = label_w + u * uw
        dr.line([(x, 62), (x, 70 + row * len(tasks))], fill=(220, 220, 220))
        if u < n_units:
            lab = unit_names[u] if unit_names else f"{unit_label}{u + 1}"
            dr.text((x + uw / 2 - f.getlength(lab) / 2, 70 + row * len(tasks) + 8), lab, font=f, fill=(0, 0, 0))
    for i, (t, a, b) in enumerate(tasks):
        y = 70 + i * row
        dr.text((16, y + 8), t, font=f, fill=(0, 0, 0))
        dr.rectangle([label_w + a * uw, y + 4, label_w + b * uw, y + row - 8], fill=color)
    im.save(path)


def _annotate(path, plot, items, size=(1000, 640), pad=(100, 40, 70, 90)):
    """Write short labels on a lib.plot_xy picture. plot = (x0, x1, y0, y1) axis limits, items = [(x, y, text, dx, dy)]."""
    from PIL import Image, ImageDraw
    L, R, T, B = pad
    W, H = size
    x0, x1, y0, y1 = plot
    im = Image.open(path).convert("RGB")
    dr = ImageDraw.Draw(im)
    f = lib.font(17, True)
    for x, y, text, dx, dy in items:
        px = L + (x - x0) / (x1 - x0) * (W - L - R)
        py = H - B - (y - y0) / (y1 - y0) * (H - T - B)
        dr.text((px + dx, py + dy), text, font=f, fill=(150, 30, 30))
    im.save(path)


# ================================================================= P1 numbers: 5 m3 air receiver, ASME VIII Div 1
PLATES = [6, 8, 10, 12, 14, 16, 20]


def _plate_for(t_req_total):
    return next(p for p in PLATES if p >= max(t_req_total, 8))


def p1_numbers():
    n = {}
    P, Di, S, E, CA = 1.2, 1400.0, 138.0, 0.85, 1.5
    n.update(P=P, Di=Di, S=S, E=E, CA=CA, Sn=118.0, T_des=100)
    R = Di / 2 + CA
    n["R"] = R
    n["t_sh"] = P * R / (S * E - 0.6 * P)
    n["Dc"] = Di + 2 * CA
    n["t_hd"] = P * n["Dc"] / (2 * S * E - 0.2 * P)
    n["plate"] = _plate_for(n["t_sh"] + CA)
    n["hd_plate"] = _plate_for(n["t_hd"] + CA)
    n["thin"] = 0.08
    n["t_hd_min"] = n["hd_plate"] * (1 - n["thin"])
    n["t_c"] = n["plate"] - CA
    n["t_hc"] = n["t_hd_min"] - CA
    n["mawp_sh"] = S * E * n["t_c"] / (R + 0.6 * n["t_c"])
    n["mawp_hd"] = 2 * S * E * n["t_hc"] / (n["Dc"] + 0.2 * n["t_hc"])
    n["mawp"] = P
    n["ratio"] = 1.0
    n["Ph"] = 1.3 * n["mawp"] * n["ratio"]
    n["sig_h"] = n["Ph"] * (Di / 2 + 0.6 * n["plate"]) / (E * n["plate"])  # hydrotest stress, new condition
    n["sig_h_lim"] = 0.9 * 260.0
    # geometry and volume
    n["L"], n["sf"] = 2700.0, 40.0
    n["hd_depth"] = Di / 4
    v_hd = math.pi / 24 * (Di / 1000) ** 3 + math.pi / 4 * (Di / 1000) ** 2 * n["sf"] / 1000
    n["V"] = math.pi / 4 * (Di / 1000) ** 2 * n["L"] / 1000 + 2 * v_hd
    n["H_tl"] = n["L"] + 2 * (n["hd_depth"] + n["sf"])  # overall height of the vessel, head to head
    n["leg_h"] = 800.0
    # weights
    Dm = (Di + n["plate"]) / 1000
    w_sh = math.pi * Dm * n["plate"] / 1000 * n["L"] / 1000 * 7850
    w_hd = (1.084 * Dm ** 2 + math.pi * Dm * n["sf"] / 1000) * n["hd_plate"] / 1000 * 7850
    n["w_sh"], n["w_hd"] = w_sh, w_hd
    n["w_empty"] = (w_sh + 2 * w_hd) * 1.08
    n["w_water"] = n["V"] * 1000
    n["w_test"] = n["w_empty"] + n["w_water"]
    n["course_len"] = n["L"] / 2
    n["blank"] = math.pi * (Di + n["plate"])
    # manway opening, UG-37 (all stresses in MPa, lengths in mm)
    od, wall = 457.2, 9.53
    n["neck_od"], n["neck_wall"] = od, wall
    n["neck_id"] = od - 2 * wall
    tn = wall * 0.875 - CA  # mill under-tolerance 12.5 percent, corrosion allowance
    d = n["neck_id"] + 2 * CA
    tr = P * R / (S * 1.0 - 0.6 * P)
    trn = P * (d / 2) / (n["Sn"] * 1.0 - 0.6 * P)
    fr1 = n["Sn"] / S
    leg = 8.0
    t = n["t_c"]
    A_req = d * tr + 2 * tn * tr * (1 - fr1)
    A1 = max(d * (t - tr) - 2 * tn * (t - tr) * (1 - fr1), 2 * (t + tn) * (t - tr) - 2 * tn * (t - tr) * (1 - fr1))
    A2 = min(5 * (tn - trn) * fr1 * t, 5 * (tn - trn) * fr1 * tn)
    A41 = leg ** 2 * fr1
    n.update(d=d, tr=tr, trn=trn, tn=tn, fr1=fr1, leg=leg, A_req=A_req, A1=A1, A2=A2, A41=A41)
    n["A_nopad"] = A1 + A2 + A41
    n["short"] = A_req - n["A_nopad"]
    n["pad_od"], n["pad_t"] = 640.0, 10.0
    n["A42"] = leg ** 2 * fr1  # pad-to-shell outside weld (f_r3 = Sn/S)
    n["A5"] = (n["pad_od"] - d - 2 * tn) * n["pad_t"]
    n["A_pad"] = n["A_nopad"] + n["A42"] + n["A5"]
    n["A_margin"] = n["A_pad"] / A_req
    n["X"] = max(d, d / 2 + tn + t)
    n["pad_w"] = math.pi / 4 * (n["pad_od"] ** 2 - od ** 2) * n["pad_t"] * 7.85e-6
    # alternative: thicker shell course instead of a pad
    t_alt = tr + (A_req - A2 - A41 - A1 * 0 - d * 0) / d  # shell excess needed in the course alone (A2, A41 kept)
    t_alt = tr + (A_req - A2 - A41) / d
    n["alt_t_c"] = t_alt
    n["alt_plate"] = _plate_for(t_alt + CA)
    n["alt_extra_kg"] = (n["alt_plate"] - n["plate"]) / 1000 * math.pi * Dm * (n["L"] / 1000) / 2 * 7850
    # ovality, UG-80: diameters measured at 3 stations (mm)
    n["ov_before"] = [("Top course", 19.6), ("Girth seam zone", 16.8), ("Bottom course", 22.4)]
    n["ov_after"] = [7.0, 5.6, 8.4]
    n["ov_pct_before"] = [round(x / Di * 100, 1) for _, x in n["ov_before"]]
    n["ov_pct_after"] = [round(x / Di * 100, 1) for x in n["ov_after"]]
    n["ov_limit_mm"] = 0.01 * Di
    # legs and wind
    n["wind_q"], n["wind_cf"] = 1.0, 0.7
    n["D_out"] = (Di + 2 * n["plate"]) / 1000
    n["A_proj"] = n["D_out"] * n["H_tl"] / 1000 + 4 * 0.1143 * n["leg_h"] / 1000
    n["F_wind"] = n["wind_q"] * n["wind_cf"] * n["A_proj"]
    n["h_wind"] = n["leg_h"] / 1000 + n["H_tl"] / 2000
    n["M_wind"] = n["F_wind"] * n["h_wind"]
    n["leg_side"] = 0.9
    n["dF"] = n["M_wind"] / (4 * n["leg_side"] / 2)
    n["leg_dead"] = n["w_test"] * 9.81 / 1000 / 4
    n["leg_P"] = n["leg_dead"] + n["dF"]
    od_l, wl = 114.3, 6.02
    A_l = math.pi * (od_l - wl) * wl
    I_l = math.pi / 64 * (od_l ** 4 - (od_l - 2 * wl) ** 4)
    r_l = math.sqrt(I_l / A_l)
    n["leg_A"], n["leg_r"], n["leg_sr"] = A_l, r_l, 1.0 * (n["leg_h"] + 100) / r_l
    cc = math.sqrt(2 * math.pi ** 2 * 200000 / 250)
    sr = n["leg_sr"]
    fs = 5 / 3 + 3 * sr / (8 * cc) - sr ** 3 / (8 * cc ** 3)
    n["leg_Fa"] = (1 - sr ** 2 / (2 * cc ** 2)) * 250 / fs
    n["leg_sig"] = n["leg_P"] * 1000 / A_l
    n["leg_M"] = (n["F_wind"] / 4) * (n["leg_h"] + 100) / 1000
    n["leg_Z"] = I_l / (od_l / 2)
    n["leg_sigb"] = n["leg_M"] * 1e6 / n["leg_Z"]
    n["leg_util"] = n["leg_sig"] / n["leg_Fa"] + n["leg_sigb"] / (0.66 * 250)
    n["uplift"] = n["dF"] - n["w_empty"] * 9.81 / 1000 / 4
    # three pressure classes (design sheet template)
    cls = []
    for p in (0.8, 1.2, 1.6):
        ts = p * R / (S * E - 0.6 * p)
        th = p * n["Dc"] / (2 * S * E - 0.2 * p)
        cls.append((p, ts, th, _plate_for(ts + CA), _plate_for(th + CA)))
    n["classes"] = cls
    n["curve_p"] = [0.4 + 0.1 * i for i in range(17)]
    n["curve_sh"] = [p * R / (S * E - 0.6 * p) + CA for p in n["curve_p"]]
    n["curve_hd"] = [p * n["Dc"] / (2 * S * E - 0.2 * p) + CA for p in n["curve_p"]]
    n["h_before"], n["h_after"] = 16.0, 3.0  # design time hours: 2 days of 8 h, then 3 h
    return n


# ================================================================= P2 numbers: bucket elevator head shaft
def _q_notch(rm, r, torsion=False):
    """Neuber/Peterson notch sensitivity q = 1 / (1 + a / r), constant a from tensile strength (Shigley polynomial)."""
    s = rm / 6.894757
    if torsion:
        sq = 0.190 - 2.51e-3 * s + 1.35e-5 * s ** 2 - 2.67e-8 * s ** 3
    else:
        sq = 0.246 - 3.08e-3 * s + 1.51e-5 * s ** 2 - 2.67e-8 * s ** 3
    a_mm = (sq ** 2) * 25.4
    return 1 / (1 + a_mm / r), a_mm


def _fatigue(d, rm, sy, kt_b, kt_s, r, M, T, load=1.0):
    """Modified Goodman, von Mises combination; bending fully reversed, torque steady. M in Nm, T in Nm, d in mm."""
    se0 = 0.5 * rm
    ka = 4.51 * rm ** -0.265
    kb = (d / 7.62) ** -0.107
    ke = 0.814
    se = ka * kb * ke * se0
    qb, _ = _q_notch(rm, r)
    qs, _ = _q_notch(rm, r, True)
    kf_b, kf_s = 1 + qb * (kt_b - 1), 1 + qs * (kt_s - 1)
    sb = 32 * M * load * 1000 / (math.pi * d ** 3)
    tm = 16 * T * load * 1000 / (math.pi * d ** 3)
    sa = kf_b * sb
    sm = math.sqrt(3) * kf_s * tm
    nfs = 1 / (sa / se + sm / rm)
    return dict(se=se, ka=ka, kb=kb, ke=ke, qb=qb, qs=qs, kf_b=kf_b, kf_s=kf_s, sb=sb, tm=tm, sa=sa, sm=sm, n=nfs)


def p2_numbers():
    n = {}
    n.update(cap=80.0, H=18.0, rpm=24.0, pcd=0.750, eta=0.45, P=9.0, T2=6000.0, W_s=3100.0, span=1600.0, xs=450.0)
    n["v_chain"] = math.pi * n["pcd"] * n["rpm"] / 60
    n["P_lift"] = n["cap"] * 1000 / 3600 * 9.81 * n["H"] / 1000
    n["P_req"] = n["P_lift"] / n["eta"]
    n["omega"] = 2 * math.pi * n["rpm"] / 60
    n["T"] = n["P"] * 1000 / n["omega"]
    n["Fnet"] = n["T"] / (n["pcd"] / 2)
    n["T1"] = n["T2"] + n["Fnet"]
    n["Fv"] = n["T1"] + n["T2"] + n["W_s"]
    n["R"] = n["Fv"] / 2
    n["M"] = n["R"] * n["xs"] / 1000
    n["T_peak"] = 2.2 * n["T"]
    n["load_f"] = round(26.3 / 21.0, 2)
    n["I_meas"], n["I_rated"] = 26.3, 21.0
    # original shaft: C45+N, d 100, key 28 x 16, t1 10.0, keyway corner radius 0.5 mm
    n["o"] = dict(d=100.0, rm=580.0, sy=305.0, kt_b=2.4, kt_s=2.1, r=0.5, key="28 x 16", t1=10.0)
    n["o_des"] = _fatigue(100.0, 580.0, 305.0, 2.4, 2.1, 0.5, n["M"], n["T"])
    n["o_meas"] = _fatigue(100.0, 580.0, 305.0, 2.4, 2.1, 0.5, n["M"], n["T"], n["load_f"])
    # option B: same geometry, better steel (42CrMo4+QT)
    n["b_meas"] = _fatigue(100.0, 800.0, 550.0, 2.4, 2.1, 0.5, n["M"], n["T"], n["load_f"])
    # chosen redesign: d 110 sled-runner keyway, root radius 1.6 mm, 42CrMo4+QT
    n["nw"] = dict(d=110.0, rm=800.0, sy=550.0, kt_b=1.6, kt_s=1.4, r=1.6, key="28 x 16", t1=10.0)
    n["n_des"] = _fatigue(110.0, 800.0, 550.0, 1.6, 1.4, 1.6, n["M"], n["T"])
    n["n_meas"] = _fatigue(110.0, 800.0, 550.0, 1.6, 1.4, 1.6, n["M"], n["T"], n["load_f"])
    # option C: 120 mm straight shaft (needs new housings and bearings)
    n["c_meas"] = _fatigue(120.0, 800.0, 550.0, 1.6, 1.4, 1.6, n["M"], n["T"], n["load_f"])
    # shoulder 110 -> 100 near the bearing: M at 130 mm from the bearing centre, fillet r 4 mm
    xb = 130.0
    n["M_sh"] = n["R"] * xb / 1000
    n["sh"] = _fatigue(100.0, 800.0, 550.0, 1.9, 1.5, 4.0, n["M_sh"], 0.0, n["load_f"])
    # static check at peak torque, new shaft section d 110
    d = 110.0
    sb = 32 * n["M"] * 1000 / (math.pi * d ** 3)
    tp = 16 * n["T_peak"] * 1000 / (math.pi * d ** 3)
    n["static_vm"] = math.sqrt(sb ** 2 + 3 * tp ** 2)
    n["static_n"] = 550.0 / n["static_vm"]
    # keys, DIN 6885 28 x 16 x 180 (form A), hub side contact depth t2 6.4, each sprocket takes half the torque
    n["key_l"], n["key_t2"], n["key_b"] = 180.0, 6.4, 28.0
    n["key_leff"] = n["key_l"] - n["key_b"]
    n["key_p"] = 2 * (n["T"] / 2) * 1000 / (110.0 * n["key_t2"] * n["key_leff"])
    n["key_p_peak"] = n["key_p"] * 2.2
    # bearings: 22220, C = 450 kN from the plant record, radial load only, load factor 1.25
    n["C"] = 450.0
    n["Pb"] = n["R"] / 1000 * n["load_f"]
    n["L10"] = (n["C"] / n["Pb"]) ** (10 / 3)
    n["L10h"] = n["L10"] * 1e6 / (60 * n["rpm"])
    n["cycles"] = n["rpm"] * 60 * 24 * 365 * 0.85 * 4.5 / 1e6
    n["w_old_kg"], n["w_new_kg"] = 118.0, 131.0
    n["shut_plan"] = [("Isolate, lock out, empty the casing, open the inspection doors", 4),
                      ("Slacken the take-up, lift both chains off the sprockets", 5),
                      ("Remove the old shaft with sprockets, bearings and coupling half", 6),
                      ("Set the pre-assembled new shaft module, fit bearings and coupling, align", 8),
                      ("Refit chains, set tension, close the casing", 6),
                      ("Empty run: alignment, vibration, bearing temperature", 4),
                      ("Run with product: record motor current, handover", 3)]
    return n


# ================================================================= P3 numbers: chilled water HVAC
DN = [(50, 52.5), (65, 62.7), (80, 77.9), (100, 102.3), (125, 128.2), (150, 154.1), (200, 202.7), (250, 254.5), (300, 303.3)]


def pipe_dp(q_ls, id_mm, rough=0.045):
    """Friction (Pa/m), velocity (m/s), Reynolds number for water at about 10 deg C (Darcy, Swamee-Jain)."""
    d = id_mm / 1000
    v = (q_ls / 1000) / (math.pi * d * d / 4)
    re = v * d / 1.33e-6
    f = 0.25 / (math.log10(rough / 1000 / (3.7 * d) + 5.74 / re ** 0.9)) ** 2
    return f / d * 1000 * v * v / 2, v, re


def size_pipe(q_ls, max_dp=250.0, max_v=2.4):
    for dn, idm in DN:
        dp, v, re = pipe_dp(q_ls, idm)
        if dp <= max_dp and v <= max_v:
            return dn, idm, dp, v
    raise ValueError("no pipe")


def duct_round_dp(q, d):
    """Friction (Pa/m) of a round duct, air 1.2 kg/m3, 0.09 mm roughness."""
    v = q / (math.pi * d * d / 4)
    re = v * d / 1.5e-5
    f = 0.25 / (math.log10(0.09e-3 / (3.7 * d) + 5.74 / re ** 0.9)) ** 2
    return f / d * 1.2 * v * v / 2, v


def duct_size_equal_friction(q, rate):
    lo, hi = 0.2, 2.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if duct_round_dp(q, mid)[0] > rate:
            lo = mid
        else:
            hi = mid
    return hi


def d_equiv(a, b):
    """Equivalent round diameter (m) of a rectangular duct a x b (m) for equal friction (Huebscher)."""
    return 1.30 * (a * b) ** 0.625 / (a + b) ** 0.25


def p3_numbers():
    n = {}
    n["floors"], n["plate"] = 6, 1600.0
    n["area"] = n["floors"] * n["plate"]
    n["persons"] = 1300
    n["t_out"], n["w_out"], n["t_in"], n["w_in"] = 35.0, 0.0200, 24.0, 0.0093
    h = lambda t, w: 1.006 * t + w * (2501 + 1.86 * t)  # noqa: E731
    n["h_out"], n["h_in"] = h(n["t_out"], n["w_out"]), h(n["t_in"], n["w_in"])
    # envelope
    perim, ftf = 200.0, 3.8
    facade = perim * ftf * n["floors"]
    glass = 0.55 * facade
    opaque = facade - glass
    n["glass"], n["opaque"] = glass, opaque
    env = {"Glass solar gain (SHGC 0.30, 390 W/m2)": glass * 0.30 * 390 / 1000,
           "Glass conduction (U 2.1, 11 K)": 2.1 * glass * 11 / 1000,
           "Opaque walls (U 0.55, 18 K equivalent)": 0.55 * opaque * 18 / 1000,
           "Roof (U 0.30, 28 K equivalent)": 0.30 * n["plate"] * 28 / 1000}
    n["env_parts"] = env
    n["envelope"] = sum(env.values())
    n["people_s"] = n["persons"] * 75 / 1000
    n["people_l"] = n["persons"] * 55 / 1000
    n["lighting"] = 10.0 * n["area"] / 1000
    n["equipment"] = (15.0 + 7.0) * n["area"] / 1000
    # ventilation, ASHRAE 62.1 office: 2.5 L/s per person + 0.3 L/s per m2, Ez = 1.0
    n["oa"] = (2.5 * n["persons"] + 0.3 * n["area"]) / 1000  # m3/s
    n["oa_kg"] = n["oa"] * 1.15
    n["vent"] = n["oa_kg"] * (n["h_out"] - n["h_in"])
    sub = n["envelope"] + n["people_s"] + n["people_l"] + n["lighting"] + n["equipment"] + n["vent"]
    n["fan_gain"] = 0.05 * sub
    n["margin"] = 0.05 * (sub + n["fan_gain"])
    n["subtotal"] = sub
    n["peak_raw"] = sub + n["fan_gain"] + n["margin"]
    n["peak"] = round(n["peak_raw"], -1)
    assert n["peak"] == 1250.0 and abs(n["peak_raw"] - 1250.0) < 3.0, n["peak_raw"]
    n["peak_w_m2"] = n["peak"] * 1000 / n["area"]
    n["sens_room"] = n["envelope"] + n["people_s"] + n["lighting"] + n["equipment"]
    n["load_rows"] = [("Envelope (walls, glass, roof)", n["envelope"]), ("People (sensible and latent)", n["people_s"] + n["people_l"]),
                      ("Lighting", n["lighting"]), ("Equipment and server rooms", n["equipment"]),
                      ("Ventilation air (ASHRAE 62.1)", n["vent"]), ("Fan, duct and pump heat (5 percent)", n["fan_gain"]),
                      ("Design margin (5 percent)", n["margin"])]
    # chilled water
    n["t_sup"], n["t_ret"] = 7.0, 12.5
    n["dT"] = n["t_ret"] - n["t_sup"]
    n["flow"] = n["peak"] / (4.186 * n["dT"])  # kg/s = L/s
    n["flow_m3h"] = n["flow"] * 3.6
    n["main"] = size_pipe(n["flow"])
    n["riser"] = size_pipe(n["flow"] / 2)
    n["ahu_w"] = [0.96, 0.96, 0.96, 0.96, 0.96, 1.20]
    n["ahu_kw"] = [n["peak"] * w / 6 for w in n["ahu_w"]]
    n["ahu_q"] = [k / (4.186 * n["dT"]) for k in n["ahu_kw"]]
    n["branch"] = [size_pipe(q) for q in n["ahu_q"]]
    n["ahu_air"] = [(n["sens_room"] * w / 6) / (1.207 * 11.0) for w in n["ahu_w"]]  # m3/s, supply air 13 deg C, room 24
    n["air_total"] = sum(n["ahu_air"])
    # ducts: equal friction 0.8 Pa/m, main branch of AHU-3
    n["duct_q"] = round(n["ahu_air"][2] / 3, 1)
    n["duct_rate"] = 0.8
    n["duct_de"] = duct_size_equal_friction(n["duct_q"], n["duct_rate"])
    n["duct_old"], n["duct_new"] = (0.9, 0.5), (1.2, 0.4)
    n["de_old"], n["de_new"] = d_equiv(*n["duct_old"]), d_equiv(*n["duct_new"])
    n["v_old"], n["v_new"] = n["duct_q"] / (0.9 * 0.5), n["duct_q"] / (1.2 * 0.4)
    n["dp_old"] = duct_round_dp(n["duct_q"], n["de_old"])[0]
    n["dp_new"] = duct_round_dp(n["duct_q"], n["de_new"])[0]
    n["void"], n["beam"], n["insul"], n["hang"] = 1100.0, 550.0, 50.0, 50.0
    n["clear"] = n["void"] - n["beam"]
    n["need_old"] = 500 + n["insul"] + n["hang"]
    n["need_new"] = 400 + n["insul"] + n["hang"]
    n["duct_len"] = 40.0
    n["dp_extra"] = (n["dp_new"] - n["dp_old"]) * n["duct_len"] + 2 * 0.15 * 1.2 * n["v_new"] ** 2 / 2
    # pump head (kPa) along the index circuit (plant -> riser -> AHU-6)
    mdn, mid, mdp, mv = n["main"]
    rdn, rid, rdp, rv = n["riser"]
    bdn, bid, bdp, bv = n["branch"][5]
    n["len_main"], n["len_riser"], n["len_branch"] = 80.0, 2 * 3.8 * 6, 190.0
    n["dp_main"] = mdp * n["len_main"] / 1000
    n["dp_riser"] = rdp * n["len_riser"] / 1000
    n["dp_branch_pipe"] = bdp * n["len_branch"] / 1000
    n["dp_pipes"] = (n["dp_main"] + n["dp_riser"]) * 1.5  # fittings add 50 percent on the shared pipes
    n["dp_evap"], n["dp_plant"], n["dp_picv"] = 60.0, 30.0, 35.0
    n["dp_coil"] = [38.0, 40.0, 42.0, 44.0, 46.0, 58.0]
    n["dp_valve_open"] = 8.0
    n["dp_idx"] = n["dp_evap"] + n["dp_plant"] + n["dp_pipes"] + n["dp_coil"][5] + n["dp_picv"] + n["dp_branch_pipe"]
    n["head_kpa"] = n["dp_idx"] * 1.10
    n["head_m"] = n["head_kpa"] / 9.81
    n["pump_q"] = n["flow"] / 2  # L/s per duty pump (2 duty + 1 standby)
    n["p_hyd"] = n["flow"] / 1000 * n["head_kpa"]
    n["eta_pump"], n["eta_motor"] = 0.75, 0.93
    n["p_shaft"] = n["p_hyd"] / n["eta_pump"]
    n["p_elec"] = n["p_shaft"] / n["eta_motor"]
    n["p_elec_each"] = n["p_elec"] / 2
    # chillers and plant
    n["chiller_kw"], n["cop"] = 650.0, 5.8
    n["comp_kw"] = n["peak"] / n["cop"]
    n["reject"] = n["peak"] + n["comp_kw"]
    n["cw_flow"] = n["reject"] / (4.186 * 5.5)
    n["air_cop"], n["wc_cop_all"] = 3.3, 5.0
    n["efl"] = 1800.0
    n["e_air"] = n["peak"] * n["efl"] / n["air_cop"] / 1000
    n["e_wc"] = n["peak"] * n["efl"] / n["wc_cop_all"] / 1000
    n["tariff"] = 0.12
    n["save_wc"] = (n["e_air"] - n["e_wc"]) * 1000 * n["tariff"]
    n["extra_cost_wc"] = 58000.0
    n["payback_wc"] = n["extra_cost_wc"] / n["save_wc"]
    # load profile on the design day (fraction of peak by hour) and hours above one chiller
    prof = [0.18, 0.17, 0.16, 0.16, 0.16, 0.17, 0.20, 0.32, 0.50, 0.70, 0.82, 0.90, 0.94, 0.97, 1.00, 0.98, 0.92, 0.80,
            0.58, 0.40, 0.30, 0.24, 0.21, 0.19]
    n["prof"] = [n["peak"] * p for p in prof]
    n["hours_above"] = sum(1 for v in n["prof"] if v > n["chiller_kw"])
    # network: flows with all valves wide open (first layout, no balancing) - solved with the pump curve
    q_d = n["ahu_q"]
    pipe_len = [70.0, 85.0, 100.0, 115.0, 130.0, 190.0]
    pipe_dp_kpa = [pipe_dp(q, n["branch"][i][1])[0] * pipe_len[i] / 1000 for i, q in enumerate(q_d)]
    n["pipe_len"], n["pipe_dp_kpa"] = pipe_len, pipe_dp_kpa
    r_i = [(n["dp_coil"][i] + n["dp_valve_open"] + pipe_dp_kpa[i]) / q_d[i] ** 2 for i in range(6)]
    k_sh = (n["dp_evap"] + n["dp_plant"] + n["dp_pipes"]) / n["flow"] ** 2
    h_d1 = n["dp_evap"] + n["dp_plant"] + n["dp_pipes"] + n["dp_coil"][5] + n["dp_valve_open"] + pipe_dp_kpa[5]
    n["h_d1"] = h_d1
    h_so = 1.25 * h_d1
    c = (h_so - h_d1) / n["flow"] ** 2

    def total(q_tot):
        dp_branch = h_so - c * q_tot ** 2 - k_sh * q_tot ** 2
        dp_branch = max(dp_branch, 1.0)
        return sum(math.sqrt(dp_branch / r) for r in r_i), dp_branch
    lo, hi = 1.0, n["flow"] * 2
    for _ in range(80):
        mid = (lo + hi) / 2
        if total(mid)[0] > mid:
            lo = mid
        else:
            hi = mid
    q_tot = (lo + hi) / 2
    dp_b = total(q_tot)[1]
    n["q_unbal"] = [math.sqrt(dp_b / r) for r in r_i]
    n["r_unbal"] = [qa / qd for qa, qd in zip(n["q_unbal"], q_d)]
    n["cap_exp"] = 0.3
    n["cap_unbal"] = [r ** n["cap_exp"] for r in n["r_unbal"]]
    heat = sum(cp * k for cp, k in zip(n["cap_unbal"], n["ahu_kw"]))
    n["dT_unbal"] = heat / (4.186 * sum(n["q_unbal"]))
    n["dT_picv"] = n["dT"]
    n["tot_unbal"] = sum(n["q_unbal"])
    # pump / system curves (L/s, kPa -> m)
    n["h_so_m"] = (1.25 * n["head_kpa"]) / 9.81
    n["c_pump"] = (1.25 * n["head_kpa"] - n["head_kpa"]) / n["flow"] ** 2
    n["k_sys"] = n["head_kpa"] / n["flow"] ** 2
    # DP control at 2/3 of the index circuit: constant part a = head needed beyond the sensor
    beyond = (n["dp_coil"][5] + n["dp_picv"] + n["dp_branch_pipe"]) + (n["dp_pipes"]) / 3
    n["a_const"] = beyond * 1.10 / n["head_kpa"]
    bins = [(0.30, 1500), (0.45, 900), (0.60, 700), (0.75, 350), (0.90, 150), (1.00, 50)]
    n["bins"] = bins
    n["hours"] = sum(hh for _, hh in bins)
    n["e_const"] = n["p_elec"] * n["hours"]
    n["pw_ratio"] = lambda x: x * (n["a_const"] + (1 - n["a_const"]) * x * x)  # noqa: E731
    n["e_vfd"] = sum(n["p_elec"] * n["pw_ratio"](x) * hh for x, hh in bins)
    n["e_cube"] = sum(n["p_elec"] * x ** 3 * hh for x, hh in bins)
    n["e_save"] = n["e_const"] - n["e_vfd"]
    n["e_save_pct"] = 100 * n["e_save"] / n["e_const"]
    n["vfd_save_sc"] = n["e_save"] * n["tariff"]
    n["vfd_cost"] = 3 * 1400.0 + 2 * 450.0
    n["vfd_payback"] = n["vfd_cost"] / n["vfd_save_sc"]
    return n


# ================================================================= duties (CV and letters, kept consistent with the projects)
E1_DUTIES = [
    "Designed pressure vessels, storage tanks, conveyor frames and steel structures to ASME Section VIII Division 1 and company standards, "
    "with thickness, nozzle reinforcement and support calculations.",
    "Prepared general arrangement and fabrication drawings, bills of materials and weld and NDE plans, and directed the draftsman on drawing packages.",
    "Wrote welding procedure and welder qualification plans with the welding supervisor (ASME Section IX) and followed up NDE and "
    "hydrostatic test results with the QA inspector.",
    "Investigated failures of customer machinery (shafts, chutes, supports) and issued redesigns with fatigue and strength checks.",
    "Built an Excel design-sheet template for air receivers in three pressure classes that cut design time from about 2 days to 3 hours.",
    "Supervised fabrication stages on the shop floor, checked dimensions against drawings and answered customer technical queries.",
]
E2_DUTIES = [
    "Calculated cooling loads with Hourly Analysis Program and checked the results with manual estimates.",
    "Designed chilled water, ducted air and ventilation systems: pipe and duct sizing, pump, fan, chiller and air handling unit selection.",
    "Produced and coordinated 3D models and drawings in Revit MEP and AutoCAD with architect, structural and electrical consultants.",
    "Led design packages as team lead of a junior engineer and CAD draftsmen: task assignment, weekly coordination meetings and drawing checks.",
    "Prepared equipment submittals, schedules and bill of quantities data, and answered technical queries from clients and consultants.",
    "Carried out site visits and inspections and supported testing, balancing and commissioning.",
    "From July 2021, as Senior HVAC Engineer, reviewed the designs of junior engineers, managed package schedules and mentored staff.",
]
L1_DUTIES = [
    "Design of pressure vessels, tanks, conveyors and structural steelwork, including thickness, nozzle reinforcement and support "
    "calculations to ASME Section VIII Division 1.",
    "Preparation of general arrangement and fabrication drawings, bills of materials, weld maps and NDE plans with the drawing office.",
    "Preparation of welding procedures and welder qualification plans with the welding supervisor, and review of NDE and hydrostatic test records.",
    "Failure investigation and redesign of customer machine components, including shaft fatigue calculations.",
    "Development of an Excel design-sheet template for air receivers that shortened the design time.",
    "Supervision of fabrication stages and dimensional checks on the shop floor.",
]
L2_DUTIES = [
    "Cooling load calculation with Hourly Analysis Program for commercial and industrial buildings.",
    "Design of chilled water plants, air handling systems, ductwork and pipework, including equipment selection.",
    "Preparation and coordination of Revit MEP and AutoCAD models and drawings with architects and structural and electrical consultants.",
    "Leading design teams of a junior engineer and CAD draftsmen, including task assignment, weekly coordination meetings and drawing checks.",
    "Preparation of equipment submittals, schedules and bill of quantities data for tenders and projects.",
    "Site visits, inspection of installation work and support of testing, balancing and commissioning.",
    "Review of junior engineers' designs and management of package schedules in the Senior HVAC Engineer role from July 2021.",
]


# ================================================================= P1 figures and report
def _head_pts(cx, y_tl, half_w, depth_px, up):
    """Half-ellipse points for a 2:1 head. up=True: dome above the tangent line y_tl."""
    pts = []
    for i in range(0, 61):
        a = math.pi * i / 60
        x = cx - half_w * math.cos(a)
        y = y_tl - depth_px * math.sin(a) if up else y_tl + depth_px * math.sin(a)
        pts.append((x, y))
    return pts


def p1_figures(out, n):
    f = {}
    # --- general arrangement schematic
    im, dr = _canvas(1000, 1010)
    s = 0.19
    cx, y0 = 470, 130
    hw = n["Di"] / 2 * s
    hd = n["hd_depth"] * s
    sf = n["sf"] * s
    y_tt = y0 + hd + sf
    y_bt = y_tt + n["L"] * s
    y_bot = y_bt + sf + hd
    y_fl = y_bot + n["leg_h"] * s
    fn, fb, fs = lib.font(17), lib.font(21, True), lib.font(15)
    dr.text((500 - fb.getlength("General arrangement (schematic, not to scale for details)") / 2, 14),
            "General arrangement (schematic, not to scale for details)", font=fb, fill=(0, 0, 0))
    steel = (226, 234, 245)
    # shell and heads
    top = _head_pts(cx, y_tt, hw, hd, True)
    bot = _head_pts(cx, y_bt, hw, hd, False)
    dr.polygon(top + [(cx + hw, y_tt), (cx - hw, y_tt)], fill=steel)
    dr.rectangle([cx - hw, y_tt, cx + hw, y_bt], fill=steel)
    dr.polygon(bot, fill=steel)
    dr.line(top + [(cx + hw, y_tt)], fill=(0, 0, 0), width=3)
    dr.line([(cx - hw, y_tt), (cx - hw, y_bt)], fill=(0, 0, 0), width=3)
    dr.line([(cx + hw, y_tt), (cx + hw, y_bt)], fill=(0, 0, 0), width=3)
    dr.line(bot, fill=(0, 0, 0), width=3)
    dr.line([(cx - hw, y_tt), (cx + hw, y_tt)], fill=(120, 120, 120), width=1)
    dr.line([(cx - hw, y_tt + n["L"] / 2 * s), (cx + hw, y_tt + n["L"] / 2 * s)], fill=(190, 40, 40), width=2)
    dr.text((cx - hw + 6, y_tt + n["L"] / 2 * s - 22), "girth seam", font=fs, fill=(190, 40, 40))
    # legs
    for dx in (-0.45, 0.45):
        lx = cx + dx * 1000 * s
        r_ = abs(dx) * 1000
        y_att = y_bt + (n["sf"] + 350 * math.sqrt(1 - (r_ / 700) ** 2)) * s
        dr.rectangle([lx - 11, y_att, lx + 11, y_fl], fill=(205, 205, 205), outline=(0, 0, 0))
        dr.rectangle([lx - 24, y_fl - 5, lx + 24, y_fl], fill=(120, 120, 120))
    dr.line([(cx - 200, y_fl), (cx + 330, y_fl)], fill=(0, 0, 0), width=3)
    # manway on the shell (right), centre 900 mm above the bottom tangent line, clear of the girth seam
    ym = y_bt - 900 * s
    pad_h = n["pad_od"] * s
    dr.rectangle([cx + hw - 2, ym - pad_h / 2, cx + hw + 3, ym + pad_h / 2], fill=(214, 125, 20))
    dr.rectangle([cx + hw, ym - 228.6 * s, cx + hw + 55, ym + 228.6 * s], fill=steel, outline=(0, 0, 0), width=2)
    dr.rectangle([cx + hw + 55, ym - 317 * s, cx + hw + 66, ym + 317 * s], fill=(180, 190, 205), outline=(0, 0, 0), width=2)
    # nozzles N1 inlet (450 below top TL) and N2 outlet (400 above bottom TL), right side
    for yy in (y_tt + 450 * s, y_bt - 400 * s):
        dr.rectangle([cx + hw, yy - 57 * s, cx + hw + 40, yy + 57 * s], fill=steel, outline=(0, 0, 0), width=2)
        dr.rectangle([cx + hw + 40, yy - 85 * s, cx + hw + 48, yy + 85 * s], fill=(180, 190, 205), outline=(0, 0, 0), width=2)
    # top and bottom connections
    dr.rectangle([cx - 14, y0 - 30, cx + 14, y0 + 2], fill=(180, 190, 205), outline=(0, 0, 0), width=2)
    dr.rectangle([cx - 8, y_bot - 2, cx + 8, y_bot + 22], fill=(180, 190, 205), outline=(0, 0, 0), width=2)
    # labels (right)
    lx = cx + hw + 100
    lab = [(y_tt + 450 * s, "N1 air inlet NPS 4, Class 150 flange"), (ym, "M1 manway NPS 18 (450 mm nominal)"),
           (y_bt - 400 * s, "N2 air outlet NPS 4, Class 150 flange")]
    for yy, t in lab:
        dr.line([(cx + hw + 70, yy), (lx - 6, yy)], fill=(90, 90, 90), width=1)
        dr.text((lx, yy - 10), t, font=fn, fill=(0, 0, 0))
    dr.text((lx, ym + 12), f"with reinforcing pad, OD {n['pad_od']:.0f} x {n['pad_t']:.0f} mm", font=fs, fill=(214, 125, 20))
    dr.text((lx, ym + 32), "and 6 mm tell-tale hole", font=fs, fill=(214, 125, 20))
    dr.line([(cx + 14, y0 - 22), (lx - 6, y0 - 22)], fill=(90, 90, 90), width=1)
    dr.text((lx, y0 - 32), "N3 safety valve NPS 2 (set at 1.2 MPa)", font=fn, fill=(0, 0, 0))
    dr.line([(cx + 8, y_bot + 12), (lx - 6, y_bot + 12)], fill=(90, 90, 90), width=1)
    dr.text((lx, y_bot + 2), "N4 drain NPS 1", font=fn, fill=(0, 0, 0))
    dr.text((lx, y_fl - 40), "4 legs NPS 4 sch 40, 800 mm,", font=fn, fill=(0, 0, 0))
    dr.text((lx, y_fl - 20), "base plates, 2 x M16 anchors each", font=fn, fill=(0, 0, 0))
    # dimensions (left)
    xd = cx - hw - 55
    _dim_v(dr, xd, y_tt, y_bt, f"{n['L']:.0f}", fs)
    _dim_v(dr, xd - 62, y0, y_bot, f"{n['H_tl']:.0f}", fs)
    _dim_v(dr, xd - 124, y_bot, y_fl, f"{n['leg_h']:.0f}", fs)
    _dim_h(dr, cx - hw, cx + hw, y0 - 56, f"ID {n['Di']:.0f}", fs)
    dr.text((20, y_fl + 14), f"Dimensions in mm: {n['L']:.0f} tangent to tangent, {n['H_tl']:.0f} overall head to head, {n['leg_h']:.0f} leg height. "
                             f"Manway centre 900 mm above the lower tangent line.", font=fs, fill=(0, 0, 0))
    dr.text((20, y_fl + 36), f"Shell and heads SA-516 Gr 70, {n['plate']:.0f} mm plate, 1.5 mm corrosion allowance. 2:1 ellipsoidal heads, straight flange {n['sf']:.0f} mm.",
            font=fs, fill=(0, 0, 0))
    im.save(out / "fig_air_receiver_general_arrangement_schematic.png")
    f["ga"] = out / "fig_air_receiver_general_arrangement_schematic.png"
    # --- thickness vs pressure
    path = out / "fig_air_receiver_shell_thickness_vs_design_pressure.png"
    cls = n["classes"]
    lib.plot_xy(path, "Required plate thickness against design pressure (D = 1.4 m, SA-516 Gr 70, E = 0.85)",
                "Design pressure (MPa)", "Thickness incl. 1.5 mm corrosion allowance (mm)",
                [dict(label="Shell (UG-27)", x=n["curve_p"], y=n["curve_sh"], color=lib.NAVY),
                 dict(label="2:1 ellipsoidal head (UG-32)", x=n["curve_p"], y=n["curve_hd"], color=lib.RED),
                 dict(label="Three pressure classes", x=[c[0] for c in cls], y=[c[1] + n["CA"] for c in cls], color=lib.GREEN, points=True)],
                xlim=(0.4, 2.0), ylim=(0, 18), hlines=(8, 10, 12, 14))
    _annotate(path, (0.4, 2.0, 0, 18),
              [(0.8, 6.3, "0.8 MPa: 8 mm plate", 14, 6), (1.2, 8.72, "1.2 MPa: 10 mm plate", 14, 6), (1.6, 11.15, "1.6 MPa: 12 mm plate", 14, 6),
               (0.42, 8.0, "8 mm plate", 0, -22), (0.42, 10.0, "10 mm plate", 0, -22), (0.42, 12.0, "12 mm plate", 0, -22), (0.42, 14.0, "14 mm plate", 0, -22)])
    f["thick"] = path
    # --- reinforcement area bars
    lib.bars(out / "fig_air_receiver_manway_reinforcement_area_required_vs_available.png",
             "Manway opening reinforcement (UG-37): area in mm2", "Area (mm2)", [f"With {n['pad_t']:.0f} mm pad", "Without pad"],
             [("Area required", [round(n["A_req"])] * 2, lib.GREY), ("Area available", [round(n["A_pad"]), round(n["A_nopad"])], lib.GREEN)])
    f["reinf"] = out / "fig_air_receiver_manway_reinforcement_area_required_vs_available.png"
    # --- ovality
    lib.bars(out / "fig_air_receiver_ovality_before_and_after_weld_sequence_change.png",
             "Out-of-roundness of the shell at three stations (percent of 1,400 mm)", "Ovality (percent)",
             ["Top course", "Bottom course", "Girth seam zone"],
             [("Before change", [n["ov_pct_before"][0], n["ov_pct_before"][2], n["ov_pct_before"][1]], lib.RED),
              ("After change", [n["ov_pct_after"][0], n["ov_pct_after"][2], n["ov_pct_after"][1]], lib.GREEN),
              ("UG-80 limit", [1.0, 1.0, 1.0], lib.GREY)])
    f["oval"] = out / "fig_air_receiver_ovality_before_and_after_weld_sequence_change.png"
    # --- weld sequence and spider
    im, dr = _canvas(1000, 560)
    dr.text((500 - fb.getlength("Longitudinal seam welding sequence and temporary spider") / 2, 12),
            "Longitudinal seam welding sequence and temporary spider", font=fb, fill=(0, 0, 0))
    ccx, ccy, rr = 250, 300, 150
    dr.ellipse([ccx - rr, ccy - rr, ccx + rr, ccy + rr], outline=(0, 0, 0), width=6)
    dr.ellipse([ccx - rr - 22, ccy - rr + 14, ccx + rr + 22, ccy + rr - 14], outline=(190, 40, 40), width=1)
    dr.text((ccx - 100, ccy + rr + 22), "shape before the change (exaggerated)", font=fs, fill=(190, 40, 40))
    for a in (0, 90, 180, 270):
        ex, ey = round(ccx + rr * math.cos(math.radians(a))), round(ccy - rr * math.sin(math.radians(a)))
        dr.line([(ccx, ccy), (ex, ey)], fill=lib.TEAL, width=7)
        dr.rectangle([ex - 8, ey - 8, ex + 8, ey + 8], fill=lib.TEAL)
    dr.rectangle([ccx + rr - 10, ccy - 14, ccx + rr + 4, ccy + 14], fill=(214, 125, 20))
    dr.text((ccx + rr + 14, ccy - 10), "seam", font=fs, fill=(214, 125, 20))
    dr.text((ccx - 125, ccy + 14), "4 temporary arms", font=fs, fill=lib.TEAL)
    dr.text((ccx - 150, ccy - rr - 50), "Cross-section of one shell course", font=fn, fill=(0, 0, 0))
    dr.text((ccx - 150, ccy + rr + 46), "(50 mm square bar spiders at 1/3 and 2/3 of the length)", font=fs, fill=(0, 0, 0))
    sx0, sx1, sy = 520, 960, 250
    seg = (sx1 - sx0) / 6
    order = [5, 3, 1, 2, 4, 6]  # welding order shown at each position (1 = first)
    dr.text((sx0, 130), f"Seam {n['course_len']:.0f} mm long = 6 segments of {n['course_len'] / 6:.0f} mm", font=fn, fill=(0, 0, 0))
    for row_i, (lab_, col) in enumerate((("Outside pass", lib.NAVY), ("Inside pass after back-gouging", lib.GREEN))):
        y = sy + row_i * 130
        dr.text((sx0, y - 34), lab_, font=fn, fill=(0, 0, 0))
        for i in range(6):
            dr.rectangle([sx0 + i * seg, y, sx0 + (i + 1) * seg, y + 50], fill=(235, 240, 250), outline=col, width=3)
            t = str(order[i])
            dr.text((sx0 + i * seg + seg / 2 - fb.getlength(t) / 2, y + 12), t, font=fb, fill=col)
    dr.text((sx0, sy + 262 - 48), "Number = welding order, centre outwards, alternating sides.", font=fs, fill=(0, 0, 0))
    dr.text((sx0, sy + 262 - 28), "Each segment is welded in the direction away from the", font=fs, fill=(0, 0, 0))
    dr.text((sx0, sy + 262 - 8), "centre (back-step) and cooled before the next one.", font=fs, fill=(0, 0, 0))
    im.save(out / "fig_air_receiver_weld_sequence_and_temporary_spider.png")
    f["weld"] = out / "fig_air_receiver_weld_sequence_and_temporary_spider.png"
    return f


def p1(base):
    d = base / "project" / "P1_air-receiver-5m3-ASME-VIII-design-and-drawings"
    d.mkdir(parents=True, exist_ok=True)
    n = p1_numbers()
    f = p1_figures(d, n)
    cls = n["classes"]
    tors = 0.885 * n["P"] * n["Dc"] / (n["S"] * n["E"] - 0.1 * n["P"])
    tors_plate = _plate_for(tors + n["CA"])
    mawp_note = (f"{n['mawp_sh']:.3f} MPa (shell) and {n['mawp_hd']:.3f} MPa (head, thinned)")
    blocks = [
        ("t", "Document control", ["Rev", "Date", "Description", "Prepared", "Checked", "Approved"],
         [("A", "25 Aug 2017", "First issue of calculations for design review", "T. C. Bravo", "-", "-"),
          ("B", "15 Sep 2017", "Manway reinforcing pad added, weld sequence added to the fabrication drawings", "T. C. Bravo", "V. Codewright", "-"),
          ("C", "06 Oct 2017", "Final: test results and as-built dimensions added", "T. C. Bravo", "V. Codewright", "G. Millbrook")],
         [0.9, 2.2, 6.0, 2.4, 2.6, 2.4]),
        ("h1", "1. Background"),
        "A compressed air receiver is a pressure vessel that stores air next to the compressor. It smooths the compressor pulses and gives a reserve at demand peaks. "
        "Because a failed vessel releases a large amount of energy, it must follow a pressure vessel code. Seaview Bottling Works Ltd. ordered a vertical receiver of 5 m3 "
        f"for its compressor house from Marlow Steel Fabricators, with a design pressure of {n['P']} MPa, built to ASME Section VIII Division 1 and inspected by an "
        "independent Authorised Inspector (Mr. Colm Stampfield). The design department received the order on 21 August 2017 and the vessel left the shop after the "
        "hydrostatic test on 6 October 2017.",
        ("h1", "2. Objectives"),
        ("b", [f"Main objective: to design the {n['V']:.1f} m3 vertical air receiver and issue approved fabrication drawings that meet ASME Section "
               "VIII Division 1 for a design pressure of 1.2 MPa.",
               "To calculate shell, head, nozzle opening and support thicknesses and select standard plate sizes.",
               "To prepare a weld and NDE plan so that welders, welding supervisor and QA inspector can build and test the vessel without queries.",
               "To keep the design time short and repeatable for later receivers of other pressures."]),
        ("h1", "3. Scope, deliverables and constraints"),
        "Deliverables: calculation report, general arrangement and detail drawings, bill of materials, weld map and NDE plan, hydrostatic test procedure and a "
        "design-sheet template. The scope covers the pressure parts, the manway, four nozzles and four legs; the compressor, safety valve and foundation were by the "
        "customer. Constraints: delivery in seven weeks; plate stock of SA-516 Gr 70 in 10 and 12 mm; the shop rolls plate up to 12 mm; the test pump reaches 3 MPa; "
        "the Authorised Inspector approves the drawings before cutting.",
        ("h1", "4. Design inputs and conditions"),
        ("t", "Inputs and the reason for each choice", ["Parameter", "Value", "Reason"],
         [("Design pressure", f"{n['P']} MPa at {n['T_des']} deg C", "customer specification, compressor cut-out 1.0 MPa plus margin"),
          ("Inside diameter", f"{n['Di']:.0f} mm", "gives 5 m3 with a shell length that fits the plate width (2 courses of 1,350 mm)"),
          ("Shell and head material", "SA-516 Gr 70, S = 138 MPa", "stocked plate, normal grade for air receivers, good weldability"),
          ("Joint efficiency E", f"{n['E']}", "Type 1 butt joints with spot radiography (UW-12)"),
          ("Corrosion allowance", f"{n['CA']} mm", "compressed air carries condensate; one year of inspection interval"),
          ("Manway neck", f"NPS 18 pipe, SA-106 Gr B, S = {n['Sn']:.0f} MPa", "pipe is cheaper than rolled plate and matches a B16.5 flange"),
          ("Wind pressure", f"{n['wind_q']} kPa on projected area", "site data from the customer for the legs and anchors")],
         [3.4, 4.6, 8.2]),
        ("fig", str(f["ga"]), "General arrangement of the 5 m3 air receiver with nozzles M1, N1 to N4 and four legs.",
         "Schematic elevation of a vertical air receiver on four legs with a side manway, two side nozzles, a top safety valve connection and a bottom drain"),
        ("h1", "5. Team and organisation"),
        ("t", "People on the project", ["Name", "Position", "Part in the project"],
         [(NAME, "Design Engineer (Mechanical)", "design lead: all calculations, drawing requirements, weld plan, test procedure"),
          ("Pedro Linework", "Draftsman", "drew the general arrangement and detail drawings from my sketches"),
          ("Hector Arcwell", "Welding supervisor", "weld procedures and welder assignment, weld sequence in the shop"),
          ("Joss Beadman and Nico Fillett", "Welders (2)", "rolling support, fit-up and welding of all joints"),
          ("Marta Gaugeson", "QA inspector", "dimensional checks, NDE coordination, hydrostatic test record"),
          ("Vivian Codewright", "Chief Design Engineer", "checked the calculations and drawings"),
          ("Gareth Millbrook", "Plant Manager", "approved the final documents")],
         [4.2, 4.0, 8.0]),
        "The team was six people with me as design lead. The Authorised Inspector (outside the company) reviewed the drawings and "
        "witnessed the radiography review and the hydrostatic test.",
        ("h1", "6. Methods and calculations"),
        "All calculations follow ASME Section VIII Division 1 and were done by me in an Excel sheet and checked by hand. Stresses are in MPa and lengths in mm.",
        ("t", "Pressure part thickness and capacity", ["Item", "Formula (clause)", "Result"],
         [("Corroded shell radius R", "700 + 1.5", f"{n['R']:.1f} mm"),
          ("Shell thickness (UG-27)", "t = P R / (S E - 0.6 P)", f"{n['t_sh']:.2f} mm, plus 1.5 = {n['t_sh'] + n['CA']:.2f} mm, plate {n['plate']:.0f} mm"),
          ("Head thickness (UG-32)", "t = P D / (2 S E - 0.2 P), D = 1,403 mm", f"{n['t_hd']:.2f} mm, plus 1.5 = {n['t_hd'] + n['CA']:.2f} mm, plate {n['hd_plate']:.0f} mm"),
          ("Head thickness after forming", "10 mm less 8 percent thinning", f"{n['t_hd_min']:.1f} mm, above the {n['t_hd'] + n['CA']:.2f} mm needed"),
          ("MAWP, corroded", "S E t / (R + 0.6 t) and 2 S E t / (D + 0.2 t)", mawp_note),
          ("MAWP marked on the vessel", "set equal to design pressure", f"{n['mawp']} MPa at {n['T_des']} deg C"),
          ("Hydrostatic test pressure (UG-99)", "1.3 x MAWP x stress ratio (138 / 138 = 1.00)", f"{n['Ph']:.2f} MPa"),
          ("Stress in the shell at test", "P (R + 0.6 t) / (E t), new condition", f"{n['sig_h']:.1f} MPa, limit 0.9 x 260 = {n['sig_h_lim']:.0f} MPa"),
          ("Volume", "cylinder 2,700 mm plus two heads with 40 mm flange", f"{n['V']:.3f} m3"),
          ("Weight empty / full of water", "shell, heads and 8 percent for fittings", f"{n['w_empty']:,.0f} kg / {n['w_test']:,.0f} kg")],
         [4.4, 6.2, 5.8]),
        ("h2", "6.1 Options compared for the heads"),
        f"A 2:1 ellipsoidal head needs {n['t_hd'] + n['CA']:.1f} mm including corrosion allowance and is made from 10 mm plate. A torispherical head "
        f"(crown radius equal to the diameter, t = 0.885 P L / (S E - 0.1 P)) needs {tors:.1f} mm of thickness, so {tors + n['CA']:.1f} mm with "
        f"the allowance, which means {tors_plate} mm plate: more steel and a deeper press. I chose the 2:1 ellipsoidal head. The thickness "
        f"of the shell and heads is the same ({n['plate']:.0f} mm), so one plate size serves the whole vessel.",
        ("h2", "6.2 Manway opening reinforcement (UG-37)"),
        f"The manway neck has an outside diameter of {n['neck_od']} mm and a wall of {n['neck_wall']} mm, so the opening in the corroded condition is d = "
        f"{n['neck_id']:.1f} + 3.0 = {n['d']:.1f} mm. The shell needs t_r = {n['tr']:.2f} mm for pressure at the opening (E = 1). The area required is "
        f"A = d t_r + 2 t_n t_r (1 - f_r1) = {n['A_req']:,.0f} mm2. The area available without a pad is the shell excess A1 = {n['A1']:,.0f} mm2 plus the "
        f"neck excess A2 = {n['A2']:,.0f} mm2 plus the neck weld A41 = {n['A41']:.0f} mm2, which is {n['A_nopad']:,.0f} mm2. This is "
        f"{n['short']:,.0f} mm2 short, so the opening needs reinforcement (see problem 1). The manway centre is 900 mm above the lower tangent line, clear of the girth seam and of the longitudinal seam.",
        ("fig", str(f["reinf"]), f"Required and available reinforcement area, without and with the {n['pad_t']:.0f} mm pad.",
         f"Bar chart comparing required area {n['A_req']:,.0f} mm2 with available area {n['A_nopad']:,.0f} mm2 without a pad and {n['A_pad']:,.0f} mm2 with a pad"),
        ("h2", "6.3 Legs and anchors"),
        f"Four legs of NPS 4 schedule 40 pipe stand on a square of {n['leg_side'] * 1000:.0f} mm. Wind of {n['wind_q']} kPa with a shape factor of {n['wind_cf']} on "
        f"{n['A_proj']:.2f} m2 gives {n['F_wind']:.2f} kN and an overturning moment of {n['M_wind']:.1f} kN m. Full of water the load is {n['leg_P']:.1f} kN per leg including wind, "
        f"the stress is {n['leg_sig']:.1f} MPa against an allowable {n['leg_Fa']:.0f} MPa and the combined utilisation is {n['leg_util']:.2f}. Empty, the wind lifts the "
        f"windward legs by {n['uplift']:.1f} kN, which two M16 anchors per leg carry.",
        ("h1", "7. Procedure in order"),
        ("n", ["Calculated shell, heads, nozzle openings and supports and selected plate sizes.",
               "Sketched the arrangement and details; Pedro Linework drew them in AutoCAD and I checked each drawing.",
               "Issued revision A for design review by Vivian Codewright and the Authorised Inspector.",
               "Wrote the weld and NDE plan and the hydrostatic test procedure; Hector Arcwell checked the weld procedures against ASME Section IX.",
               "Attended fit-up of each course and checked the diameters with Marta Gaugeson.",
               "Welding, radiography and magnetic particle testing, then the hydrostatic test and issue of revision C."]),
        ("h1", "8. Results and testing"),
        ("t", "Result summary", ["Item", "Result"],
         [("Plate", f"{n['plate']:.0f} mm SA-516 Gr 70 for shell and heads; reinforcing pad {n['pad_od']:.0f} x {n['pad_t']:.0f} mm; weight empty {n['w_empty']:,.0f} kg"),
          ("Radiography", "6 spot films (UW-52 and Section V Article 2): all accepted"),
          ("Magnetic particle testing", "manway neck, pad and leg attachment welds (Section V Article 7): no indications"),
          ("Ovality (UG-80)", f"{n['ov_pct_before'][2]} percent after welding, {n['ov_pct_after'][2]} percent after the weld sequence change; limit 1.0 percent"),
          ("Hydrostatic test", f"{n['Ph']:.2f} MPa held for 30 minutes on a 0 to 4 MPa gauge: no leak, no visible deformation"),
          ("Design time per vessel", f"about {n['h_before']:.0f} hours (2 days) before, {n['h_after']:.0f} hours with the design sheet")],
         [4.2, 12.0]),
        ("h1", "9. Technical problems and solutions"),
        ("n", [f"Manway reinforcement shortfall. When I checked my own calculation before releasing revision A, the area available at the 450 mm "
               f"manway was {n['A_nopad']:,.0f} mm2 against {n['A_req']:,.0f} mm2 required, a shortfall of {n['short']:,.0f} mm2. The effect would have "
               f"been a rejected design at the Authorised Inspector review or, worse, a weak opening in a vessel at 1.2 MPa. I rechecked the limits "
               f"of reinforcement and the allowable stress of the SA-106 neck (118 MPa against 138 MPa for the shell) and found the opening is "
               f"large ({n['d']:.0f} mm in a 1,400 mm shell) while the shell has only {n['t_c'] - n['tr']:.2f} mm of excess thickness. I compared two "
               f"fixes. A thicker shell course would need {n['alt_plate']:.0f} mm plate and add about {n['alt_extra_kg']:.0f} kg. A reinforcing pad "
               f"of {n['pad_od']:.0f} mm OD and {n['pad_t']:.0f} mm thickness weighs {n['pad_w']:.1f} kg. I chose the pad, within the limit of "
               f"reinforcement of {n['X']:.0f} mm, with a tell-tale hole for the leak test. The available area became {n['A_pad']:,.0f} mm2, which is "
               f"{100 * n['A_margin'] - 100:.0f} percent above the {n['A_req']:,.0f} mm2 required, and the Authorised Inspector accepted revision B.",
               f"Ovality after welding. After the longitudinal seams were welded the bottom course measured {n['ov_before'][2][1]:.1f} mm between largest "
               f"and smallest inside diameter, which is {n['ov_pct_before'][2]} percent of the diameter against the UG-80 limit of 1 percent "
               f"({n['ov_limit_mm']:.0f} mm). The effect was that the head could not be fitted without force and the course would have been rejected. "
               f"With Marta Gaugeson I measured eight diameters on each ring before and after welding. The seam had pulled in (peaking) because the "
               f"plate ends were not pre-bent enough and the seam had been welded in one run from one end. I had the plate ends pre-bent again, "
               f"added two temporary four-arm spiders of 50 mm square bar to each course, and changed the weld sequence to six segments of "
               f"{n['course_len'] / 6:.0f} mm welded centre outwards, alternating sides, outside then inside after back-gouging. The ovality fell to "
               f"{n['ov_pct_after'][2]} percent ({n['ov_after'][2]:.1f} mm), inside the limit, and the heads fitted with the normal gap."]),
        ("fig", str(f["oval"]), "Ovality at three stations before and after the weld sequence change, with the UG-80 limit.",
         "Bar chart of ovality in percent at top course, girth seam zone and bottom course before and after the change, with the 1 percent limit"),
        ("fig", str(f["weld"]), "Welding order of the six segments and the temporary spider that held the roundness.",
         "Diagram of a shell cross-section with four temporary arms and a strip showing the six weld segments and their order"),
        ("h1", "10. Creative work: design-sheet template for three pressure classes"),
        f"I proposed and built an Excel design-sheet template for air receivers in three pressure classes, 0.8, 1.2 and 1.6 MPa. The user picks the class, diameter and "
        f"material from lists. The sheet gives the shell and head thickness (UG-27, UG-32), the standard plate size, MAWP, hydrotest pressure, volume, weights and the "
        f"opening reinforcement check, and prints a one-page calculation and a plate cutting list. For D = 1,400 mm it gives plate sizes of {cls[0][3]:.0f}, {cls[1][3]:.0f} "
        f"and {cls[2][3]:.0f} mm. Locked formulas and a red flag when a nozzle needs a pad make errors like problem 1 visible at once. I checked the sheet against this vessel "
        f"and against the approved calculation of an earlier 3 m3 receiver; thicknesses agreed within 0.05 mm. Design time fell from about {n['h_before']:.0f} hours (2 days) "
        f"to {n['h_after']:.0f} hours because the repeated hand calculation and the re-typing of data are gone.",
        ("fig", str(f["thick"]), "Required thickness against design pressure for shell and head, with the three classes of the design sheet.",
         "Line graph of required shell and head thickness rising with design pressure from 0.4 to 2.0 MPa with plate size lines at 8, 10, 12 and 14 mm"),
        ("h1", "11. Individual contribution (my part)"),
        f"I was the design lead. I wrote the design inputs with the customer, did every calculation in this report and checked the results by hand, and "
        f"prepared sketches and drawing requirements for Pedro Linework. I found the reinforcement shortfall and designed the pad. I wrote the weld and NDE plan "
        f"with Hector Arcwell and the hydrostatic test procedure. I led the investigation of the ovality, designed the temporary spiders and set the weld sequence. "
        f"I attended fit-up and the hydrostatic test, and I built the design-sheet template.",
        ("h1", "12. Team management"),
        "I assigned the work in a short task list: calculations to me, drawings to Pedro Linework, weld procedures to Hector Arcwell, inspection to Marta Gaugeson. "
        "We met for 20 minutes at the start of each day in the drawing office and held a design review with Vivian Codewright at the end of weeks 2 and 5. I sent a "
        "weekly one-page progress note to Gareth Millbrook. Drawings went through my check before the chief's check; the Authorised Inspector received revisions A and B "
        "and the test records. When the ovality problem appeared I briefed the welders on the new sequence and supervised the first seam myself.",
        ("h1", "13. Codes and standards used"),
        ("b", ["ASME Boiler and Pressure Vessel Code Section VIII Division 1: shell and head thickness (UG-27, UG-32), opening reinforcement (UG-37), "
               "out-of-roundness (UG-80), hydrostatic test pressure (UG-99), joint efficiency and spot radiography (UW-12, UW-52).",
               "ASME Section IX: welding procedure and welder qualification, which decided the electrode (E7018) and the qualified welders.",
               "ASME Section V: radiographic (Article 2) and magnetic particle (Article 7) testing methods and acceptance records.",
               "ASME B16.5: Class 150 flanges for the manway and the NPS 4 nozzles."]),
        ("h1", "14. What I learned"),
        "I learned to check the opening reinforcement before releasing drawings, because a large manway needs more than the shell excess. I learned that "
        "distortion needs a welding sequence and fixtures planned in the design stage, and that a reusable calculation sheet saves more time than a faster hand calculation.",
    ]
    lib.report_docx(d / "P1_air_receiver_design_report_MSF-CR-0412_rev-C.docx", T1,
                    ["Document number: MSF-CR-0412, revision C",
                     f"Organisation: {E1}, Design Department, Marlow Bay, Sampleland",
                     "Customer: Seaview Bottling Works Ltd., Marlow Bay, Sampleland",
                     f"Prepared by: {NAME}, Design Engineer (Mechanical). Team of 6 (design lead)",
                     "Duration: 21 August 2017 to 6 October 2017 (August 2017 to October 2017, about 1.5 months, 7 weeks)"],
                    blocks, header="MARLOW STEEL FABRICATORS PVT. LTD. - Design Department - MSF-CR-0412 rev C",
                    footer="Synthetic test document - invented client, company and data")
    # drawing list + BOM + weld / NDE plan
    sh_w = n["w_sh"] / 2
    L = ["DRAWING LIST, BILL OF MATERIALS AND WELD / NDE PLAN - 5 m3 AIR RECEIVER (synthetic test document)",
         f"Order: Seaview Bottling Works Ltd. Vessel tag AR-501. Design {n['P']} MPa at {n['T_des']} deg C, MAWP {n['mawp']} MPa, hydrotest {n['Ph']:.2f} MPa.",
         f"Prepared by {NAME} (Design Engineer), drawings by Pedro Linework, checked by Vivian Codewright. Report MSF-CR-0412 rev C.", "",
         "A. DRAWING LIST", "No.             Title                                        Rev  Date",
         "MSF-5107-01     General arrangement                          C    06 Oct 2017",
         "MSF-5107-02     Shell courses 1 and 2, rolling and seams     C    06 Oct 2017",
         "MSF-5107-03     2:1 ellipsoidal heads                        B    15 Sep 2017",
         "MSF-5107-04     Manway M1, neck, pad and flange              B    15 Sep 2017",
         "MSF-5107-05     Nozzles N1 to N4 and connections             B    15 Sep 2017",
         "MSF-5107-06     Legs, base plates and anchor bolts           A    04 Sep 2017",
         "MSF-5107-07     Weld map and NDE plan                        C    06 Oct 2017", "",
         "B. BILL OF MATERIALS", "Item  Description                                   Material         Qty  Mass (kg)",
         f"1     Shell course, 1,350 x {n['blank']:.0f} x {n['plate']:.0f} mm plate   SA-516 Gr 70     2    {sh_w:.0f} each",
         f"2     2:1 ellipsoidal head, {n['hd_plate']:.0f} mm, 40 mm flange        SA-516 Gr 70     2    {n['w_hd']:.0f} each",
         f"3     Manway neck NPS 18 pipe, OD {n['neck_od']} x {n['neck_wall']} mm       SA-106 Gr B      1    -",
         f"4     Reinforcing pad {n['pad_od']:.0f} OD x {n['pad_t']:.0f} mm, tell-tale hole    SA-516 Gr 70     1    {n['pad_w']:.1f}",
         "5     Weld neck flange NPS 18 Class 150 and blind flange   SA-105          1+1  -",
         "6     Nozzle neck and flange NPS 4 Class 150 (N1, N2)      SA-106 B / SA-105 2    -",
         "7     Connections N3 NPS 2 and N4 NPS 1, half couplings    SA-105           2    -",
         "8     Leg, NPS 4 schedule 40 x 800 mm with base plate       SA-106 Gr B      4    -",
         "9     Anchor bolts M16                                      grade 8.8        8    -",
         f"Total mass empty about {n['w_empty']:,.0f} kg (shell and heads plus 8 percent for fittings).", "",
         "C. WELD AND NDE PLAN", "Joint                         Process / filler          NDE",
         f"Longitudinal seams (2 x {n['course_len']:.0f} mm)   SMAW E7018, WPS-07       spot RT (UW-52), VT 100 percent",
         f"Girth seam (about {math.pi * (n['Di'] + n['plate']) / 1000:.2f} m)   SMAW E7018, WPS-07       spot RT, VT 100 percent",
         "Head to shell (2 joints)      SMAW E7018, WPS-07       spot RT, VT 100 percent",
         "Manway neck to shell and pad  SMAW E7018, WPS-09       MT (Section V Art. 7), VT, tell-tale air test",
         "Nozzles N1 to N4              SMAW E7018, WPS-09       MT, VT",
         "Leg attachment pads          SMAW E7018, WPS-09       MT, VT",
         "Welders: J. Beadman and N. Fillett, both qualified to ASME Section IX (WPQ on file). Welding supervisor: H. Arcwell.",
         "Longitudinal seam sequence: 6 segments of 225 mm, centre outwards, alternating sides; temporary spiders fitted until the heads are welded.",
         "Hydrostatic test: 1.56 MPa for 30 minutes, gauge 0 to 4 MPa, witnessed by the Authorised Inspector (Mr. Colm Stampfield)."]
    (d / "P1_drawing_list_BOM_and_weld_NDE_plan.txt").write_text("\n".join(lib.asc(x) for x in L) + "\n", encoding="ascii")
    return n


# ================================================================= P2 figures and report
def _fracture_share(R=200, ox=-56, oy=-160, rf=310, step=4):
    """Share of the round section inside the fatigue zone (a disc of radius rf around the crack origin)."""
    inside = tot = 0
    for x in range(-R, R + 1, step):
        for y in range(-R, R + 1, step):
            if x * x + y * y <= R * R:
                tot += 1
                if (x - ox) ** 2 + (y - oy) ** 2 <= rf * rf:
                    inside += 1
    return inside / tot


def p2_figures(out, n):
    from PIL import Image, ImageDraw
    f = {}
    fn, fb, fs = lib.font(17), lib.font(21, True), lib.font(15)
    # --- fracture surface with beach marks
    im, dr = _canvas(1000, 600)
    dr.text((500 - fb.getlength("Fracture surface of the head shaft at the keyway (schematic)") / 2, 12),
            "Fracture surface of the head shaft at the keyway (schematic)", font=fb, fill=(0, 0, 0))
    cx, cy, R = 300, 320, 200
    ox, oy, rf = -56, -160, 310
    mask = Image.new("L", (1000, 600), 0)
    ImageDraw.Draw(mask).ellipse([cx - R, cy - R, cx + R, cy + R], fill=255)
    fat = Image.new("L", (1000, 600), 0)
    ImageDraw.Draw(fat).ellipse([cx + ox - rf, cy + oy - rf, cx + ox + rf, cy + oy + rf], fill=255)
    base = Image.new("RGB", (1000, 600), (255, 255, 255))
    zone = Image.new("RGB", (1000, 600), (150, 150, 150))
    base.paste(zone, mask=mask)
    smooth = Image.new("RGB", (1000, 600), (222, 222, 222))
    both = Image.new("L", (1000, 600), 0)
    both.paste(fat, mask=mask)
    base.paste(smooth, mask=both)
    im.paste(base)
    dr = ImageDraw.Draw(im)
    dr.text((500 - fb.getlength("Fracture surface of the head shaft at the keyway (schematic)") / 2, 12),
            "Fracture surface of the head shaft at the keyway (schematic)", font=fb, fill=(0, 0, 0))
    layer = Image.new("RGBA", (1000, 600), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    for k, rad in enumerate((45, 80, 118, 158, 200, 245)):
        ld.ellipse([cx + ox - rad, cy + oy - rad, cx + ox + rad, cy + oy + rad], outline=(70, 70, 70, 255), width=2 if k % 2 else 3)
    clipped = Image.new("RGBA", (1000, 600), (0, 0, 0, 0))
    clipped.paste(layer, mask=both)
    im.paste(clipped, mask=clipped.split()[3])
    dr = ImageDraw.Draw(im)
    dr.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(0, 0, 0), width=4)
    # keyway notch at the top: 28 mm wide, 10 mm deep, 4 px per mm (shaft 100 mm = 200 px radius)
    dr.rectangle([cx - 56, cy - R - 2, cx + 56, cy - R + 40], fill="white", outline=(0, 0, 0), width=3)
    dr.ellipse([cx + ox - 6, cy + oy - 6 + 0, cx + ox + 6, cy + oy + 6], fill=(200, 30, 30))
    share = _fracture_share()
    n["fat_share"], n["fin_share"] = round(100 * share), round(100 * (1 - share))
    x0 = 540
    items = [(["1  Crack origin at the inner corner", "    of the keyway (r = 0.5 mm)"], (200, 30, 30)),
             (["2  Beach marks: each arc is one stage", "    of crack growth"], (60, 60, 60)),
             ([f"3  Fatigue zone (smooth): about {n['fat_share']} percent", "    of the section"], (90, 90, 90)),
             ([f"4  Final fast fracture zone (rough):", f"    about {n['fin_share']} percent of the section"], (60, 60, 60)),
             (["5  Keyway 28 x 16 mm (DIN 6885),", "    depth in the shaft 10 mm"], (60, 60, 60))]
    for i, (t, c) in enumerate(items):
        for j, ln in enumerate(t):
            dr.text((x0, 110 + i * 66 + j * 22), ln, font=fn, fill=c)
    dr.text((x0, 470), "A limited rough zone means a low nominal stress: a high", font=fs, fill=(0, 0, 0))
    dr.text((x0, 492), "stress concentration at the keyway corner, not a big overload.", font=fs, fill=(0, 0, 0))
    dr.text((cx - 90, cy + R + 22), "Shaft diameter 100 mm", font=fn, fill=(0, 0, 0))
    im.save(out / "fig_bucket_elevator_head_shaft_fracture_surface_beach_marks_schematic.png")
    f["fract"] = out / "fig_bucket_elevator_head_shaft_fracture_surface_beach_marks_schematic.png"
    # --- Goodman diagram
    o, nw = n["o_des"], n["n_des"]
    om, nm = n["o_meas"], n["n_meas"]
    path = out / "fig_bucket_elevator_shaft_goodman_diagram_original_vs_redesign.png"
    lib.plot_xy(path, "Modified Goodman diagram at the keyway (von Mises mean and amplitude stress)",
                "Mean stress (MPa)", "Stress amplitude (MPa)",
                [dict(label="Original line (C45+N)", x=[0, 580], y=[o["se"], 0], color=lib.RED),
                 dict(label="New line (42CrMo4)", x=[0, 800], y=[nw["se"], 0], color=lib.GREEN),
                 dict(label="Original, design", x=[o["sm"]], y=[o["sa"]], color=lib.ORANGE, points=True),
                 dict(label="Original, measured", x=[om["sm"]], y=[om["sa"]], color=lib.RED, points=True),
                 dict(label="New, measured", x=[nm["sm"]], y=[nm["sa"]], color=lib.NAVY, points=True)],
                xlim=(0, 800), ylim=(0, 200))
    _annotate(path, (0, 800, 0, 200), [(om["sm"], om["sa"], "outside the line: S = %.2f" % om["n"], 12, -30),
                                      (o["sm"], o["sa"], "S = %.2f" % o["n"], 12, 4),
                                      (nm["sm"], nm["sa"], "S = %.2f" % nm["n"], 12, -30)])
    f["good"] = path
    # --- safety factor bars
    lib.bars(out / "fig_bucket_elevator_shaft_safety_factor_original_vs_redesign.png",
             "Fatigue safety factor at the keyway section", "Safety factor (-)", ["Design load", "Measured load (x1.25)"],
             [("Original shaft", [round(o["n"], 2), round(om["n"], 2)], lib.RED),
              ("Redesigned shaft", [round(nw["n"], 2), round(nm["n"], 2)], lib.GREEN)])
    f["sf"] = out / "fig_bucket_elevator_shaft_safety_factor_original_vs_redesign.png"
    # --- shaft loads, bending moment and torque
    im, dr = _canvas(1000, 780)
    dr.text((500 - fb.getlength("Head shaft: loads, bending moment and torque (design load)") / 2, 12),
            "Head shaft: loads, bending moment and torque (design load)", font=fb, fill=(0, 0, 0))
    px = lambda x: 80 + (x + 250) * 0.4  # noqa: E731
    ys = 175
    dr.rectangle([px(-250), ys - 14, px(1850), ys + 14], fill=(214, 220, 232), outline=(0, 0, 0), width=2)
    for xs_ in (0, 1600):  # bearings
        dr.polygon([(px(xs_), ys + 14), (px(xs_) - 16, ys + 46), (px(xs_) + 16, ys + 46)], outline=(0, 0, 0), fill=(240, 240, 240))
    for xs_ in (n["xs"], n["span"] - n["xs"]):
        _arrow(dr, (px(xs_), ys - 84), (px(xs_), ys - 16), (190, 40, 40), 11)
        dr.rectangle([px(xs_) - 12, ys - 26, px(xs_) + 12, ys + 26], outline=lib.NAVY, width=3)
        dr.text((px(xs_) - 55, ys - 112), f"F = {n['Fv'] / 2000:.2f} kN", font=fn, fill=(190, 40, 40))
        dr.text((px(xs_) - 30, ys + 56), "sprocket", font=fs, fill=lib.NAVY)
    for xs_ in (0, 1600):
        _arrow(dr, (px(xs_), ys + 100), (px(xs_), ys + 50), lib.GREEN, 11)
        dr.text((px(xs_) - 52, ys + 104), f"R = {n['R'] / 1000:.2f} kN", font=fn, fill=lib.GREEN)
    dr.text((px(-250), ys - 40), "drive end (coupling)", font=fs, fill=(0, 0, 0))
    dr.text((px(1500), ys + 130), "bearings at 0 and 1,600 mm", font=fs, fill=(0, 0, 0))
    # bending moment diagram
    yb = 470
    dr.text((20, yb - 100), "Bending moment (kN m)", font=fn, fill=(0, 0, 0))
    sc = 90 / (n["M"] / 1000)
    pts = [(px(0), yb), (px(n["xs"]), yb - n["M"] / 1000 * sc), (px(n["span"] - n["xs"]), yb - n["M"] / 1000 * sc), (px(n["span"]), yb)]
    dr.polygon(pts, fill=(255, 226, 200), outline=(214, 125, 20))
    dr.line(pts, fill=(214, 125, 20), width=3)
    dr.line([(px(0), yb), (px(1600), yb)], fill=(0, 0, 0), width=2)
    dr.text((px(700), yb - n["M"] / 1000 * sc - 28), f"M = {n['M'] / 1000:.2f} kN m between the sprockets", font=fn, fill=(214, 125, 20))
    dr.text((px(n["xs"]) - 20, yb + 8), "keyway section: M at the inner end of the hub", font=fs, fill=(0, 0, 0))
    # torque diagram
    yt = 700
    dr.text((20, yt - 150), "Torque (kN m)", font=fn, fill=(0, 0, 0))
    sct = 80 / (n["T"] / 1000)
    pts = [(px(-250), yt), (px(-250), yt - n["T"] / 1000 * sct), (px(n["xs"]), yt - n["T"] / 1000 * sct),
           (px(n["xs"]), yt - n["T"] / 2000 * sct), (px(n["span"] - n["xs"]), yt - n["T"] / 2000 * sct), (px(n["span"] - n["xs"]), yt)]
    dr.polygon(pts, fill=(205, 232, 215), outline=lib.GREEN)
    dr.line(pts, fill=lib.GREEN, width=3)
    dr.line([(px(-250), yt), (px(1850), yt)], fill=(0, 0, 0), width=2)
    dr.text((px(-230), yt - n["T"] / 1000 * sct - 26), f"T = {n['T'] / 1000:.2f} kN m (9 kW at 24 rpm)", font=fn, fill=lib.GREEN)
    dr.text((px(620), yt - n["T"] / 2000 * sct - 26), f"T/2 = {n['T'] / 2000:.2f} kN m", font=fn, fill=lib.GREEN)
    dr.text((px(-230), yt + 14), "The check at the keyway uses the full torque T (conservative: covers unequal chain sharing).", font=fs, fill=(0, 0, 0))
    im.save(out / "fig_bucket_elevator_head_shaft_torque_and_bending_moment_diagram.png")
    f["load"] = out / "fig_bucket_elevator_head_shaft_torque_and_bending_moment_diagram.png"
    return f


def p2(base):
    d = base / "project" / "P2_bucket-elevator-head-shaft-failure-analysis-and-redesign"
    d.mkdir(parents=True, exist_ok=True)
    n = p2_numbers()
    f = p2_figures(d, n)
    o, om, od = n["o_des"], n["o_meas"], n["o"]
    nd, nm, nn = n["n_des"], n["n_meas"], n["nw"]
    bm, cm = n["b_meas"], n["c_meas"]
    sh = n["sh"]
    shut = n["shut_plan"]
    shut_rows, t0 = [], 0
    for txt, h_ in shut:
        shut_rows.append((f"{t0} to {t0 + h_}", txt, str(h_)))
        t0 += h_
    blocks = [
        ("h1", "1. Background"),
        "A bucket elevator lifts granular material in buckets fixed to two chains that run over two sprockets on the head shaft, which a gear reducer turns. The elevator at "
        f"Greenfield Agro-Fertilizers Pvt. Ltd. lifts {n['cap']:.0f} t/h of granular fertilizer over {n['H']:.0f} m. On 5 February 2018 the head shaft broke in operation "
        "and the granulation line stopped. The plant asked Marlow Steel Fabricators to find the cause and to supply a replacement shaft that would not fail again. "
        "The work ran from 12 February 2018 to 13 April 2018.",
        ("h1", "2. Objectives"),
        ("b", ["Main objective: to find the root cause of the head shaft fracture and to design, supply and fit a replacement shaft with a fatigue safety factor of at least 2.0 at the measured operating load.",
               "To read the fracture surface and measure the shaft, keyway, bearings and drive loads to confirm the cause.",
               "To redesign the shaft to fit the existing bearing housings and standard parts so that the plant stops for no more than 36 hours.",
               "To check keys, bearings and the other shaft sections for the new design."]),
        ("h1", "3. Scope, constraints and inputs"),
        f"Scope: investigation, calculation, redesign, drawings, purchase and machining of the new shaft, a shutdown plan and the commissioning check; the casing, chains "
        f"and reducer were not in scope. Constraints: a plant stop of 36 hours at most, the existing bearing housings and the 28 x 16 key standard had to stay, and the "
        f"machine shop had three weeks. Inputs from the plant: {n['cap']:.0f} t/h, {n['H']:.0f} m lift, sprockets of {n['pcd'] * 1000:.0f} mm pitch circle diameter, "
        f"{n['rpm']:.0f} rpm (chain speed {n['v_chain']:.2f} m/s), an 11 kW motor (rated current {n['I_rated']:.1f} A) and spherical roller bearings 22220 in plummer blocks.",
        ("h1", "4. People and organisation"),
        ("t", "People on the project", ["Name", "Position", "Part"],
         [(NAME, "Design Engineer (Mechanical)", "solo investigator and designer: all analysis, redesign, drawings, shutdown plan"),
          ("Wendell Turnbull", "Machinist, Marlow Steel workshop", "machined the new shaft and re-bored the spare sprockets"),
          ("Aisha Spannerton", "Fitter, Marlow Steel workshop", "pre-assembled the shaft module and helped during the shutdown"),
          ("Bruno Greaseman", "Maintenance engineer, Greenfield Agro-Fertilizers", "gave plant data, current readings and the shutdown window"),
          ("Vivian Codewright", "Chief Design Engineer", "reviewed the calculations and the drawings")],
         [3.8, 5.6, 7.2]),
        "The investigation and the redesign were my own work. I was solo on the analysis; the workshop people supported manufacturing.",
        ("h1", "5. Investigation"),
        ("n", [f"Collected the facts from Bruno Greaseman: the shaft had run about 4.5 years, which is about {n['cycles']:.0f} million revolutions.",
               "Examined the broken shaft: the break was at the inner end of the keyway of the drive-side sprocket seat, with beach marks from the keyway corner and a small "
               "rough final zone.",
               "Measured the keyway: corner radius 0.5 mm, depth 10.0 mm, width 28.0 mm; the drawing only said 'break sharp edges'.",
               "Checked misalignment: housings coaxial within 0.08 mm over 1.6 m, level within 0.06 mm per metre, sprocket run-out 0.30 mm; all within limits, so "
               "misalignment was ruled out.",
               "Checked the material: hardness 168 to 176 HB along the shaft, normal for normalised C45; no inclusions or pits at the origin.",
               f"Measured the load: the motor drew {n['I_meas']:.1f} A against {n['I_rated']:.1f} A rated, a factor of {n['load_f']:.2f}, caused by product build-up in "
               "the boot; I applied it to the chain pull and the torque."]),
        ("fig", str(f["fract"]), "Fracture surface: crack origin at the keyway corner, beach marks and a small final fracture zone.",
         "Schematic round fracture surface with the origin at the keyway corner, arcs of beach marks spreading across the section and a small rough final zone"),
        ("h1", "6. Methods and calculations"),
        ("t", "Loads on the head shaft (design condition)", ["Item", "Formula", "Result"],
         [("Lifting power", f"{n['cap']:.0f} t/h x 9.81 x {n['H']:.0f} m / 3600", f"{n['P_lift']:.2f} kW"),
          ("Power at the head shaft", f"{n['P_lift']:.2f} / {n['eta']} overall efficiency, rounded up", f"{n['P_req']:.2f} kW, used {n['P']:.1f} kW"),
          ("Torque T", f"P / omega, omega = 2 pi x {n['rpm']:.0f} / 60 = {n['omega']:.3f} rad/s", f"{n['T']:,.0f} N m"),
          ("Net chain pull", f"T / (0.375 m)", f"{n['Fnet']:,.0f} N"),
          ("Chain tensions", f"slack side {n['T2']:,.0f} N (plant data), tight side + net pull", f"T1 = {n['T1']:,.0f} N"),
          ("Vertical load on the shaft", f"T1 + T2 + {n['W_s']:,.0f} N sprockets and shaft", f"{n['Fv']:,.0f} N"),
          ("Bearing reaction R", "half of the load (sprockets 450 mm from each bearing)", f"{n['R']:,.0f} N"),
          ("Bending moment M", f"R x 0.45 m", f"{n['M']:,.0f} N m")],
         [3.8, 7.2, 5.6]),
        ("fig", str(f["load"]), "Loads, bending moment and torque on the head shaft at design load.",
         "Shaft drawing with two bearing supports, two sprocket loads, a trapezoid bending moment diagram and a stepped torque diagram"),
        f"I checked fatigue at the keyway with a modified Goodman line, following the steps of the DIN 743 approach in a simplified form: endurance limit 0.5 Rm, "
        f"surface factor k_a = {o['ka']:.3f}, size factor k_b = {o['kb']:.3f}, reliability factor k_e = {o['ke']} (99 percent) and the notch factor "
        f"K_f = 1 + q (K_t - 1) at the keyway. Bending is fully reversed (the shaft turns under a load of fixed direction) and the torque is steady. The von Mises "
        f"combination is sigma_a' = K_f,b x 32 M / (pi d3) and sigma_m' = sqrt(3) x K_f,s x 16 T / (pi d3), and 1 / S = sigma_a' / S_e + sigma_m' / R_m.",
        ("t", "Fatigue check at the keyway: original and redesigned shaft",
         ["Item", "Original shaft", "Redesigned shaft"],
         [("Material", "C45+N, Rm 580, Re 305 MPa", "42CrMo4+QT, Rm 800, Rp0.2 550 MPa (supplier data)"),
          ("Seat diameter, key", "100 mm, key 28 x 16", "110 mm, key 28 x 16 (same standard key)"),
          ("Keyway", "end-milled, corner radius 0.5 mm, K_t = 2.4 / 2.1", "sled-runner, root radius 1.6 mm, K_t = 1.6 / 1.4"),
          ("Notch sensitivity q (bending, torsion)", f"{o['qb']:.2f}, {o['qs']:.2f}", f"{nd['qb']:.2f}, {nd['qs']:.2f}"),
          ("Notch factor K_f (bending, torsion)", f"{o['kf_b']:.2f}, {o['kf_s']:.2f}", f"{nd['kf_b']:.2f}, {nd['kf_s']:.2f}"),
          ("Endurance limit S_e (MPa)", f"{o['se']:.1f}", f"{nd['se']:.1f}"),
          ("sigma_a', sigma_m' at design load (MPa)", f"{o['sa']:.1f}, {o['sm']:.1f}", f"{nd['sa']:.1f}, {nd['sm']:.1f}"),
          ("Safety factor, design load", f"{o['n']:.2f}", f"{nd['n']:.2f}"),
          (f"sigma_a', sigma_m' at measured load x {n['load_f']:.2f}", f"{om['sa']:.1f}, {om['sm']:.1f}", f"{nm['sa']:.1f}, {nm['sm']:.1f}"),
          ("Safety factor, measured load", f"{om['n']:.2f}", f"{nm['n']:.2f}")],
         [5.2, 5.2, 6.2]),
        ("fig", str(f["good"]), "Goodman diagram: the original shaft at the measured load lies outside its line; the redesign lies well inside.",
         "Goodman diagram with two fatigue limit lines and three stress points, the original at measured load being outside its line"),
        ("h2", "6.1 How the original shaft failed"),
        f"At the design load the original shaft had a safety factor of only {o['n']:.2f}, too small for shock loads and a load known only from the motor current. The plant "
        f"ran the elevator at {n['load_f']:.2f} times the design load, so the safety factor was {om['n']:.2f}, below 1.0: the stress at the sharp keyway corner was above the "
        f"fatigue limit. A crack started at the corner, grew with every revolution (the beach marks) and after about {n['cycles']:.0f} million revolutions the remaining "
        f"section broke.",
        ("h2", "6.2 Options compared"),
        ("t", "Options for the new shaft at the measured load", ["Option", "Safety factor", "Decision"],
         [("Weld repair and reuse of the old shaft", "-", "rejected: heat input and an unknown crack front, no guarantee"),
          ("Same size 100 mm, better steel only", f"{bm['n']:.2f}", "rejected: higher strength raises notch sensitivity, little gain"),
          (f"Straight 120 mm shaft, new housings and bearings", f"{cm['n']:.2f}", "rejected: needs new housings (about 6 weeks), cannot be done in 36 hours"),
          ("Stepped shaft 110 / 100 mm, sled-runner keyway, 42CrMo4+QT", f"{nm['n']:.2f}", "chosen: drop-in, reaches the target of 2.0")],
         [6.8, 2.6, 7.2]),
        ("fig", str(f["sf"]), "Fatigue safety factor of the original and the redesigned shaft at design and measured load.",
         f"Bar chart of safety factors: original {o['n']:.2f} and {om['n']:.2f}, redesigned {nd['n']:.2f} and {nm['n']:.2f}"),
        ("h2", "6.3 Other checks on the new shaft"),
        ("b", [f"Shoulder from 110 to 100 mm near the bearing, fillet radius 4 mm, bending moment {n['M_sh'] / 1000:.2f} kN m at 130 mm from the bearing: safety factor {sh['n']:.1f}.",
               f"Static check at peak start-up torque (2.2 x T = {n['T_peak']:,.0f} N m): von Mises {n['static_vm']:.1f} MPa against 550 MPa, a factor of {n['static_n']:.1f}.",
               f"Parallel key 28 x 16 x 180 (DIN 6885, form A), hub contact depth 6.4 mm, each sprocket carrying half the torque: surface pressure {n['key_p']:.1f} MPa "
               f"(peak {n['key_p_peak']:.1f} MPa), accepted for a steel hub.",
               f"Bearing 22220 (C = {n['C']:.0f} kN from the plant record), radial load {n['Pb']:.1f} kN including the 1.25 factor: L10 = (C / P)^(10/3) = "
               f"{n['L10']:,.0f} million revolutions, L10h = {n['L10h']:.2e} hours at {n['rpm']:.0f} rpm (ISO 281); the bearing is not the limit and stays.",
               "Fits (ISO 286-1): sprocket seat 110 k6 with hub bore 110 H7, bearing seats 100 m6. Key width: shaft P9, hub JS9."]),
        ("h1", "7. Technical problems and solutions"),
        ("n", [f"Finding the root cause. The first suspects were misalignment and bad material, and each would need a different repair; a wrong answer would mean a second "
               f"failure within months. I started from the fracture surface (single origin at the keyway corner, beach marks, small final zone of {n['fin_share']} percent), "
               f"which points to a high stress concentration at low nominal stress. I then measured: housings coaxial within 0.08 mm, run-out 0.30 mm, even hardness, a keyway "
               f"radius of only 0.5 mm, and a motor current of {n['I_meas']:.1f} A showing a 25 percent overload. The calculation reproduced the failure ({om['n']:.2f} at the "
               f"measured load). The confirmed cause was fatigue at the sharp keyway corner under a 25 percent overload; misalignment was ruled out by the measurements.",
               f"Only 36 hours of shutdown. The plant could stop for 36 hours, but a normal larger shaft would have needed new bearing housings and sprockets. I designed the new "
               f"shaft to the existing housings and kept the standard parts: the bearing seats stay 100 mm for the 22220 bearings, the coupling end stays 90 mm, and the sprocket "
               f"seat grows from 100 to 110 mm so that the same 28 x 16 key can be used (DIN 6885 uses this key for 95 to 110 mm). The bigger seat is the step of a stepped shaft. "
               f"The spare sprockets were re-bored from 100 to 110 mm in the workshop while the elevator ran, and the new shaft was machined and pre-assembled off site. The "
               f"replacement took 36 hours (plan below); with the boot cleaned, the elevator restarted at a motor current of {n['I_meas'] - 3.4:.1f} A, with no vibration "
               f"problem and normal bearing temperatures."]),
        ("t", "Shutdown plan used (36 hours)", ["Hours", "Activity", "Duration (h)"], shut_rows + [("Total", "", str(sum(h_ for _, h_ in shut)))], [2.4, 11.4, 2.8]),
        ("h1", "8. Creative work: pre-assembled shaft module and a current alarm"),
        "I proposed to assemble and align the new shaft with both sprockets and bearings on a trestle in the workshop before the shutdown, and to set the teeth of the two "
        "sprockets in the same phase with a straight edge and a laser line so that both chains take equal load. Assembly in place would have needed about 50 hours; the "
        "module cut the time on site to 36 hours, the only way to fit the window, and the phased sprockets share the load equally, which is better for the shaft than "
        "the old unphased pair. I also suggested a trip alarm at 115 percent of the rated motor current in the existing starter, which costs almost nothing and warns "
        "operators of product build-up before it overloads the shaft again.",
        ("h1", "9. Individual contribution (my part)"),
        "I did the investigation, the fracture reading and all measurements with the workshop fitter. I calculated the loads, the fatigue check and the options, "
        "chose the stepped shaft with the sled-runner keyway and the new steel, and wrote the drawings and the order to the steel supplier. I planned the 36 hour "
        "shutdown, supervised the pre-assembly and the replacement on site, and checked the elevator during the first run.",
        ("h1", "10. Team tasks, coordination and review"),
        "I agreed the tasks with Wendell Turnbull (machining) and Aisha Spannerton (assembly) at a short meeting every Monday and wrote job cards with dates. I held a "
        "daily 10 minute call with Bruno Greaseman in the three weeks before the shutdown and a planning meeting on site two days before it. Vivian Codewright reviewed "
        "the calculation and drawings before the order was placed; I sent the plant a failure analysis summary in week 4 and the final report at the end.",
        ("h1", "11. Codes and standards used"),
        ("b", ["DIN 743: the method for the fatigue check of shafts (notch factor, size and surface factors, safety against fatigue fracture).",
               "ISO 281: dynamic load rating and life of the 22220 bearings, which confirmed that the bearings can stay.",
               "ISO 286-1: tolerance classes of the seats (k6, m6, H7).",
               "DIN 6885 (parallel keys): key size 28 x 16, keyway depth 10.0 mm and width tolerances for the shaft and hub."]),
        ("h1", "12. Testing and results"),
        f"After the replacement I measured coupling alignment 0.05 mm, vibration 2.1 mm/s RMS at the bearings, bearing temperature 48 deg C after 4 hours and motor "
        f"current {n['I_meas'] - 3.4:.1f} A at full feed; a check after four weeks showed no change. The new shaft has a safety factor of {nm['n']:.2f} at the measured load "
        f"and {nd['n']:.2f} at the design load, against {om['n']:.2f} and {o['n']:.2f} for the old one, and weighs {n['w_new_kg']:.0f} kg against {n['w_old_kg']:.0f} kg.",
        ("h1", "13. What I learned"),
        "I learned to read a fracture surface before calculating, to measure the real load instead of using the design load, and that a better steel does not "
        "help when the notch is the problem. I also learned to plan a repair around the plant's stop window and to prepare the work off site.",
    ]
    pdf = lib.Pdf(footer="Failure analysis report MSF-FA-0061 rev B - synthetic test document (invented client)")
    pdf.para(T2.upper(), 14, True)
    for m in ["Document number: MSF-FA-0061, revision B",
              f"Organisation: {E1}, Design Department, Marlow Bay, Sampleland",
              "Customer: Greenfield Agro-Fertilizers Pvt. Ltd., fertilizer plant at Marlow Bay Industrial Estate, Sampleland",
              f"Prepared by: {NAME}, Design Engineer (Mechanical). Solo investigator with workshop support",
              "Duration: 12 February 2018 to 13 April 2018 (February 2018 to April 2018, about 2 months, 9 weeks)"]:
        pdf.para(m, 9.5, gap=1)
    pdf.y -= 8
    pdf.report(blocks)
    pdf.save(d / "P2_bucket_elevator_head_shaft_failure_analysis_report_MSF-FA-0061.pdf")
    log = ["INSPECTION AND MEASUREMENT LOG - bucket elevator BE-3 head shaft (synthetic test document, invented data)",
           "Customer: Greenfield Agro-Fertilizers Pvt. Ltd. Inspected by: Test Client Bravo with Aisha Spannerton (fitter).", "",
           "Date          Item                                         Result",
           "12 Feb 2018   Shaft recovered from the plant, tagged BE-3-HS-1.   Run time about 4.5 years (about %.0f million revolutions)" % n["cycles"],
           "13 Feb 2018   Fracture location                            inner end of keyway, drive-side sprocket seat",
           f"13 Feb 2018   Fracture surface                             single origin at keyway corner, beach marks, final zone about {n['fin_share']} percent",
           "14 Feb 2018   Keyway width / depth                         28.0 mm / 10.0 mm (key 28 x 16)",
           "14 Feb 2018   Keyway corner radius (radius gauge)          0.5 mm (drawing: break sharp edges)",
           "14 Feb 2018   Shaft diameter at seat                       99.97 mm (nominal 100)",
           "15 Feb 2018   Hardness, Leeb tester, 6 points along shaft  168, 170, 171, 173, 175, 176 HB",
           "15 Feb 2018   Visual, section at origin                    no inclusions, no corrosion pits, no fretting at the hub",
           "19 Feb 2018   Bearing housing coaxiality (taut wire)       0.08 mm over 1.6 m (limit 0.20 mm)",
           "19 Feb 2018   Bearing housing level (precision level)      0.06 mm per m (limit 0.10 mm per m)",
           "19 Feb 2018   Sprocket run-out, drive side / far side      0.30 mm / 0.27 mm (limit 0.50 mm)",
           "20 Feb 2018   Chain pitch wear                             1.1 percent (limit 2 percent)",
           f"21 Feb 2018   Motor current, full feed                     {n['I_meas']:.1f} A (rated {n['I_rated']:.1f} A), factor {n['load_f']:.2f}",
           "21 Feb 2018   Boot, product build-up                       about 0.4 m of compacted product above the tail sprocket", "",
           "CONCLUSION OF THE INSPECTION: misalignment ruled out; material normal; cause = fatigue at a sharp keyway corner under a 25 percent overload.", "",
           "NEW SHAFT MANUFACTURING AND FIT CHECKS",
           "26 Mar 2018   Bar 42CrMo4+QT, 125 mm, certificate checked    Rm and Rp0.2 above the values used (800 / 550 MPa)",
           "02 Apr 2018   Seat 110 mm k6, measured                       110.02 mm; bearing seats 100.03 mm (m6)",
           "02 Apr 2018   Keyway 28 P9 sled-runner, root radius 1.6 mm    checked with radius gauge and profile template",
           "04 Apr 2018   Sprockets re-bored 100 -> 110 H7               110.01 mm and 110.02 mm",
           "06 Apr 2018   Module pre-assembled and phased on trestle      tooth phase error below 1 mm",
           "11 Apr 2018   Shutdown, hours 0 to 36 (see report)            completed in 36 hours",
           f"13 Apr 2018   Run test: current {n['I_meas'] - 3.4:.1f} A, vibration 2.1 mm/s RMS, bearing temperature 48 deg C   accepted"]
    (d / "P2_inspection_and_measurement_log_BE-3.txt").write_text("\n".join(lib.asc(x) for x in log) + "\n", encoding="ascii")
    return n


# ================================================================= P3 figures and report
def p3_figures(out, n):
    f = {}
    # --- plant schematic
    p = out / "fig_chilled_water_plant_schematic_variable_primary_flow.png"
    lib.blocks(p, "Chilled water plant: variable primary flow with PICV on every AHU",
               {"ct": (30, 70, 240, 80, "Cooling towers CT-1, CT-2\n(roof, 2 cells)"),
                "cwp": (30, 220, 240, 80, "Condenser water pumps\n2 duty + 1 standby"),
                "ch": (350, 190, 250, 110, "Chillers CH-1, CH-2\n650 kW each\nwater-cooled screw"),
                "pu": (320, 370, 290, 80, "Chilled water pumps CHWP-1/2/3\n(2 duty + 1 standby, VFD)"),
                "hd": (660, 370, 160, 80, "Supply 7 deg C\nReturn 12.5 deg C"),
                "ri": (850, 190, 130, 80, "Risers R1, R2"),
                "ah": (840, 340, 155, 160, "AHU-1 to AHU-6\nPICV on each coil\n(AHU-6 farthest)"),
                "dp": (350, 520, 250, 70, "DP sensor at 2/3 of the\nindex circuit")},
               [("ch", "ct", "heat"), ("cwp", "ch", ""), ("ch", "pu", "7 deg C"), ("pu", "hd", ""), ("hd", "ri", ""),
                ("ri", "ah", ""), ("dp", "pu", "signal to VFD")], size=(1000, 620))
    f["plant"] = p
    # --- load profile
    p = out / "fig_cooling_load_profile_design_day_chiller_capacity.png"
    hrs = list(range(1, 25))
    lib.plot_xy(p, "Cooling load on the design day with chiller capacity", "Hour of the day", "Cooling load (kW)",
                [dict(label="Building load", x=hrs, y=n["prof"], color=lib.NAVY),
                 dict(label="One chiller (650 kW)", x=lib.lin(1, 24, 47), y=[n["chiller_kw"]] * 47, color=lib.ORANGE, dash=True),
                 dict(label="Both chillers (1,300 kW)", x=lib.lin(1, 24, 47), y=[2 * n["chiller_kw"]] * 47, color=lib.GREEN, dash=True)],
                xlim=(1, 24), ylim=(0, 1800))
    _annotate(p, (1, 24, 0, 1800), [(15, n["peak"], "peak 1,250 kW at 15:00", -100, 40)])
    f["prof"] = p
    # --- pump and system curves
    p = out / "fig_chilled_water_pump_curve_vs_system_curve_with_dp_control.png"
    qs = lib.lin(0, 70, 36)
    hso = n["h_so_m"]
    c_m = n["c_pump"] / 9.81
    hd = n["head_m"]
    a = n["a_const"]
    lib.plot_xy(p, "Pump curve, system curve and DP control line (two duty pumps in parallel)", "Chilled water flow (L/s)", "Head (m of water)",
                [dict(label="Pump at 100 percent speed", x=qs, y=[hso - c_m * q * q for q in qs], color=lib.NAVY),
                 dict(label="Pump at 70 percent speed", x=qs[:26], y=[0.49 * hso - c_m * q * q for q in qs[:26]], color=lib.TEAL),
                 dict(label="System curve (fixed valves)", x=qs, y=[hd * (q / n["flow"]) ** 2 for q in qs], color=lib.RED),
                 dict(label="DP control line (2/3 index)", x=qs[:30], y=[hd * (a + (1 - a) * (q / n["flow"]) ** 2) for q in qs[:30]],
                      color=lib.GREEN),
                 dict(label="Design point", x=[n["flow"]], y=[hd], color=lib.ORANGE, points=True)],
                xlim=(0, 70), ylim=(0, 40))
    _annotate(p, (0, 70, 0, 40), [(n["flow"], hd, f"{n['flow']:.1f} L/s, {hd:.1f} m", -250, -34)])
    f["curve"] = p
    # --- load breakdown bars
    p = out / "fig_cooling_load_breakdown_by_component_kw.png"
    vals = [round(v) for _, v in n["load_rows"]]
    lib.bars(p, "Peak cooling load by component (kW), total 1,250 kW", "Cooling load (kW)",
             ["Envelope", "People", "Lighting", "Equipment", "Ventilation", "Fan/pump", "Margin"],
             [("Peak hour, July 15:00", vals, lib.NAVY)])
    f["bars"] = p
    # --- schedule gantt
    p = out / "fig_project_schedule_gantt_oct2019_feb2020.png"
    _gantt(p, "Design schedule, 3 October 2019 to 28 February 2020", [
        ("Cooling load calculation (HAP)", 0, 1.0), ("System selection and hydraulic design", 0.6, 2.0),
        ("Revit MEP model and coordination", 1.0, 4.2), ("Clash resolution and re-routing", 2.2, 3.4),
        ("Equipment submittals", 2.6, 4.6), ("Site visit 1: riser shafts and slabs", 1.5, 1.65), ("Site visit 2: plant room and roof", 3.3, 3.45),
        ("Final drawing issue", 4.6, 5.0)],
           5, "", unit_names=["Oct", "Nov", "Dec", "Jan", "Feb"], label_w=340)
    f["gantt"] = p
    return f


def p3(base):
    d = base / "project" / "P3_chilled-water-HVAC-design-6-storey-office-1250kW"
    d.mkdir(parents=True, exist_ok=True)
    n = p3_numbers()
    f = p3_figures(d, n)
    ahu_rows = []
    for i in range(6):
        ahu_rows.append((f"AHU-{i + 1}", f"{n['ahu_air'][i]:.1f}", f"{n['ahu_kw'][i]:.0f}", f"{n['ahu_q'][i]:.1f}", f"DN{n['branch'][i][0]}",
                         f"{n['dp_coil'][i]:.0f}"))
    unb = [(f"AHU-{i + 1}", f"{n['ahu_q'][i]:.1f}", f"{n['q_unbal'][i]:.1f}", f"{100 * n['r_unbal'][i]:.0f}") for i in range(6)]
    load_rows = [(a, f"{v:,.0f}", f"{100 * v / n['peak']:.0f}") for a, v in n["load_rows"]] + [("Peak cooling load adopted", f"{n['peak']:,.0f}", "100")]
    mdn, riser = n["main"], n["riser"]
    bins = n["bins"]
    bin_rows = [(f"{x:.2f}", f"{hh:,}", f"{n['p_elec']:.1f}", f"{n['p_elec'] * n['pw_ratio'](x):.1f}", f"{n['p_elec'] * x ** 3:.1f}") for x, hh in bins]
    blocks = [
        ("h1", "1. Introduction and background"),
        "A chilled water system makes cold water in chillers and pumps it to air handling units (AHUs), which cool and dry the air blown into the offices. In a "
        "variable-flow system the pumps slow down when the demand falls, which saves energy. The owner, Bayfront Properties Ltd., is building a 6-storey office block of "
        "9,600 m2 conditioned area in the Marlow Bay commercial district. Coastline HVAC and Mechanical Contractors Ltd. won the design-and-build package for the air "
        "conditioning, and its design office was responsible for the load calculation, system design, 3D model, equipment submittals and coordination with the other "
        "consultants. The work ran from 3 October 2019 to 28 February 2020.",
        ("h1", "2. Objectives"),
        ("b", [f"Main objective: to design a chilled water air-conditioning system for the 6-storey office building with a peak cooling load of {n['peak']:,.0f} kW that "
               "meets the indoor comfort and ventilation criteria and is approved for construction.",
               "To calculate the cooling load, the chilled water flow, the pipe and duct sizes and to select the pumps, chillers and AHUs.",
               "To produce a coordinated Revit MEP model and drawings without clashes with the structure and the other services.",
               "To keep the plant energy use low with variable-flow pumping, and to submit equipment for approval on time."]),
        ("h1", "3. Scope, deliverables and constraints"),
        f"Deliverables: load calculation report, schematics, pipe and duct sizing, equipment schedule, Revit MEP model and 2D drawings, submittals, pump and system curves "
        f"and a commissioning plan. Not in scope: electrical supply, controls software and structure. Constraints: ceiling height of 2.7 m set by the architect; a "
        f"{n['void']:.0f} mm void between slab and ceiling shared by ducts, pipes, sprinklers and lights; beams {n['beam']:.0f} mm deep; roof space for two cooling-tower "
        f"cells; a fixed budget and the contract submittal dates.",
        ("h1", "4. Team and organisation"),
        ("t", "People on the project", ["Name", "Position", "Part in the project"],
         [(NAME, "HVAC Design Engineer, team lead", "led the design: load calculation review, system design, plant selection, coordination, submittals"),
          ("Mira Placeholder", "Junior engineer", "duct sizing sheets, AHU schedule, pipe network checks under my direction"),
          ("Joel Revitson", "CAD draftsman", "Revit MEP model of ducts and equipment"),
          ("Nita Cadsworth", "CAD draftsman", "pipework model and 2D drawings in AutoCAD"),
          ("Harold Examplesmith", "Head of Design", "reviewed and approved the design and submittals"),
          ("Tamsin Schedule", "Project manager", "contract programme and site access"),
          ("Harborview Architects; Tidewater Structural Consultants; Brightline Electrical Consultants", "consultants", "ceiling and room layout; beams and slab openings; power for plant")],
         [4.6, 3.6, 8.4]),
        "The team was four people including me as the lead. I assigned work packages, checked every output before it went to the consultants, and reported to the Head of Design.",
        ("h1", "5. Design inputs and conditions"),
        ("t", "Inputs and the reason for each choice", ["Parameter", "Value", "Reason"],
         [("Outdoor design condition", f"{n['t_out']:.0f} deg C dry bulb, humidity ratio {n['w_out']:.4f}, enthalpy {n['h_out']:.1f} kJ/kg", "hot humid coastal site, peak summer data"),
          ("Indoor condition", f"{n['t_in']:.0f} deg C, 50 percent RH (enthalpy {n['h_in']:.1f} kJ/kg)", "ISO 7730 category B comfort: PMV between -0.5 and +0.5"),
          ("Occupancy", f"{n['persons']:,} people (1 per 7.4 m2), 75 W sensible and 55 W latent each", "architect's space plan, office use"),
          ("Lighting and equipment", "10 W/m2 and 22 W/m2 (workstations 15, server and print rooms 7)", "electrical consultant and client IT brief"),
          ("Glazing", f"{n['glass']:,.0f} m2 (55 percent of the facade), U 2.1, SHGC 0.30, solar 390 W/m2 at the peak", "architect's facade design, low-e glass"),
          ("Outdoor air", f"{n['oa'] * 1000:,.0f} L/s", "ASHRAE 62.1: 2.5 L/s per person plus 0.3 L/s per m2, Ez = 1.0"),
          ("Chilled water", f"{n['t_sup']:.0f} deg C supply, {n['t_ret']} deg C return, delta T {n['dT']} K", "good coil performance and moderate pipe sizes"),
          ("Supply air", "13 deg C at the coil, room 24 deg C, delta T 11 K", "standard for comfort cooling with enough dehumidification")],
         [3.8, 6.8, 6.0]),
        ("h1", "6. Steps and calculations"),
        ("h2", "6.1 Cooling load"),
        f"I defined the spaces and the envelope with Mira Placeholder and entered them in Hourly Analysis Program (HAP). The peak hour was 15:00 in July. We checked the "
        f"result with a manual build-up, shown below. The total is {n['peak']:,.0f} kW, which is {n['peak_w_m2']:.0f} W/m2 of conditioned area.",
        ("t", "Peak cooling load build-up", ["Component", "Load (kW)", "Share (percent)"], load_rows, [9.0, 3.6, 4.0]),
        ("note", f"Components are rounded to 1 kW; the unrounded sum is {n['peak_raw']:.1f} kW and the adopted peak is {n['peak']:,.0f} kW."),
        ("fig", str(f["bars"]), "Peak cooling load by component; ventilation air and the envelope are the largest parts.",
         "Bar chart of peak cooling load in kW for envelope, people, lighting, equipment, ventilation, fan and pump heat and design margin"),
        ("h2", "6.2 Chilled water flow and pipes"),
        f"The chilled water flow is m = Q / (cp x delta T) = {n['peak']:,.0f} / (4.186 x {n['dT']}) = {n['flow']:.1f} L/s ({n['flow_m3h']:.0f} m3/h). I sized pipes "
        f"for a friction rate of at most 250 Pa/m and a velocity of at most 2.4 m/s with the Darcy equation: the main headers are DN{mdn[0]} ({mdn[3]:.2f} m/s, {mdn[2]:.0f} Pa/m), "
        f"the two risers take {n['flow'] / 2:.1f} L/s each in DN{riser[0]} ({riser[3]:.2f} m/s, {riser[2]:.0f} Pa/m) and the AHU branches are DN{n['branch'][0][0]} "
        f"({n['branch'][0][3]:.2f} m/s). The branch to AHU-6 carries {n['ahu_q'][5]:.1f} L/s in DN{n['branch'][5][0]} at {n['branch'][5][3]:.2f} m/s.",
        ("t", "Air handling units and branch pipes", ["AHU", "Air (m3/s)", "Cooling (kW)", "Water (L/s)", "Branch pipe", "Coil DP (kPa)"], ahu_rows,
         [2.0, 2.6, 2.8, 2.8, 2.8, 3.0]),
        ("h2", "6.3 Ducts"),
        f"Ducts were sized by the equal friction method at {n['duct_rate']} Pa/m, with pressure class and construction to SMACNA and fire dampers to NFPA 90A. "
        f"The branch main of AHU-3 carries {n['duct_q']} m3/s, which needs a round equivalent of {n['duct_de'] * 1000:.0f} mm; I used the rectangular equivalent "
        f"De = 1.30 (a b)^0.625 / (a + b)^0.25. The original size was {n['duct_old'][0] * 1000:.0f} x {n['duct_old'][1] * 1000:.0f} mm "
        f"(De {n['de_old'] * 1000:.0f} mm, {n['v_old']:.1f} m/s).",
        ("h2", "6.4 Pump head and power"),
        f"The index circuit runs from the plant to AHU-6: chiller evaporator {n['dp_evap']:.0f} kPa, plant fittings and strainers {n['dp_plant']:.0f} kPa, main and riser "
        f"pipes with 50 percent for fittings {n['dp_pipes']:.1f} kPa, AHU-6 coil {n['dp_coil'][5]:.0f} kPa, PICV {n['dp_picv']:.0f} kPa and the {n['len_branch']:.0f} m "
        f"branch pipe {n['dp_branch_pipe']:.1f} kPa, a total of {n['dp_idx']:.0f} kPa. With a 10 percent margin the pump head is {n['head_kpa']:.0f} kPa ({n['head_m']:.1f} m). "
        f"The hydraulic power is {n['flow']:.1f} L/s x {n['head_kpa']:.0f} kPa = {n['p_hyd']:.1f} kW; at a pump efficiency of {n['eta_pump']} and a motor efficiency of "
        f"{n['eta_motor']} the electrical power is {n['p_elec']:.1f} kW. I selected three pumps of {n['pump_q']:.1f} L/s at {n['head_m']:.0f} m with 11 kW motors, two duty "
        f"and one standby, each on a VFD.",
        ("fig", str(f["curve"]), f"Pump curve, system curve and DP control line; the design point is at {n['flow']:.1f} L/s.",
         "Line graph of pump curves at 100 and 70 percent speed, a rising system curve, a DP control line and the design point"),
        ("h2", "6.5 Chillers and heat rejection"),
        ("t", "Plant options compared", ["Option", "Result", "Decision"],
         [("1 x 1,250 kW chiller", "no standby capacity, poor part load", "rejected"),
          ("3 x 430 kW chillers", "more space and cost, 3 sets of pipes", "rejected"),
          ("2 x 650 kW chillers", f"{2 * n['chiller_kw']:,.0f} kW installed = 104 percent of the peak; one chiller carries 52 percent; both are needed for {n['hours_above']} hours of the design day", "chosen"),
          ("Air-cooled chillers", f"seasonal COP {n['air_cop']}: {n['e_air']:,.0f} MWh per year", "rejected on energy"),
          ("Water-cooled chillers with cooling towers", f"seasonal COP {n['wc_cop_all']} including tower and condenser pumps: {n['e_wc']:,.0f} MWh per year", "chosen")],
         [5.0, 8.4, 3.2]),
        f"I chose the water-cooled plant with two cooling-tower cells. At {n['efl']:,.0f} equivalent full-load hours it uses {n['e_air'] - n['e_wc']:,.0f} MWh less per year, "
        f"{n['save_wc']:,.0f} SC per year at {n['tariff']} SC/kWh. Towers, condenser pumps and water treatment cost about {n['extra_cost_wc']:,.0f} SC more, a payback of "
        f"{n['payback_wc']:.1f} years. At a full-load COP of {n['cop']} the compressor power is {n['comp_kw']:.0f} kW, the heat rejected {n['reject']:,.0f} kW and the "
        f"condenser water flow {n['cw_flow']:.1f} L/s. Water is available on site and the roof can carry the towers. The chiller efficiency was checked against the "
        "ASHRAE 90.1 minimum for its size and compliance path.",
        ("fig", str(f["prof"]), "Design day cooling load against chiller capacity; both chillers are needed during the working day.",
         "Line graph of hourly cooling load rising to 1250 kW at 15:00 with dashed lines for one chiller at 650 kW and both chillers at 1300 kW"),
        ("fig", str(f["plant"]), "Chilled water plant schematic with variable primary flow, PICV on each AHU and the DP sensor.",
         "Block diagram of cooling towers, condenser pumps, chillers, variable speed chilled water pumps, headers, risers, AHUs with valves and a DP sensor"),
        ("h1", "7. Technical problems and solutions"),
        ("n", [f"Duct and beam clash. In the Revit MEP coordination run the main supply duct of AHU-3 ({n['duct_old'][0] * 1000:.0f} x {n['duct_old'][1] * 1000:.0f} mm) hit the "
               f"{n['beam']:.0f} mm deep transfer beam on grid line C on floors 2 to 5. The void was {n['void']:.0f} mm, so {n['clear']:.0f} mm remained under the beam, while "
               f"the duct needed {n['need_old']:.0f} mm with 50 mm insulation and 50 mm for hangers: a clash of {n['need_old'] - n['clear']:.0f} mm at 4 locations. The effect "
               f"would have been a site change after the beams were cast, or a lower ceiling that the architect had refused. I compared three moves: lower the ceiling "
               f"(refused), split the duct in two (more cost and two more fire dampers) and change the shape. I chose a flat duct with an aspect ratio of 1:3, "
               f"{n['duct_new'][0] * 1000:.0f} x {n['duct_new'][1] * 1000:.0f} mm (De {n['de_new'] * 1000:.0f} mm against {n['duct_de'] * 1000:.0f} mm needed), which needs "
               f"{n['need_new']:.0f} mm and fits in the {n['clear']:.0f} mm space. The velocity changed from {n['v_old']:.1f} to {n['v_new']:.1f} m/s, the friction rate from "
               f"{n['dp_old']:.2f} to {n['dp_new']:.2f} Pa/m, and the two transitions added about {n['dp_extra']:.0f} Pa to the fan external pressure, which the fan margin "
               f"absorbed. Revit showed no clash afterwards and the structural consultant accepted the layout without changing any beam.",
               f"Low flow to the farthest AHU. My pipe network calculation of the first layout (manual valves fully open, no balancing) showed that the short branches "
               f"took more water and the longest branch took less. AHU-6 on the top floor, the farthest, received only {100 * n['r_unbal'][5]:.0f} percent of its design flow "
               f"({n['q_unbal'][5]:.1f} against {n['ahu_q'][5]:.1f} L/s), while AHU-1 received {100 * n['r_unbal'][0]:.0f} percent. I solved the network with the pump curve: "
               f"the total flow rose to {n['tot_unbal']:.1f} L/s and the pump head fell, which hurt the far branch first. The cause was that every branch had a different length "
               f"({n['pipe_len'][0]:.0f} to {n['pipe_len'][5]:.0f} m) and a different coil pressure drop, but the same pressure was available to all. The effect was a cooling shortfall of "
               f"about {100 - 100 * n['cap_unbal'][5]:.0f} percent on the top floor, which has the highest load, and a lower return water temperature of {n['t_sup'] + n['dT_unbal']:.1f} deg C "
               f"instead of {n['t_ret']} deg C (delta T {n['dT_unbal']:.2f} K instead of {n['dT']} K), which makes the chillers less efficient. Manual balancing valves set at "
               f"commissioning would not hold their setting when the pumps run at variable speed. I specified a pressure-independent control valve (PICV) on every coil, set to the design flow, "
               f"and added the {n['dp_picv']:.0f} kPa the valve needs to the pump head. The model then gave each AHU its design flow within 3 percent over the whole load range, "
               f"AHU-6 reached 100 percent of its flow and the delta T stayed at {n['dT']} K."]),
        unb and ("t", "Branch flows of the first layout (no balancing) compared with design", ["AHU", "Design (L/s)", "First layout (L/s)", "Percent of design"], unb,
                 [3.0, 4.0, 4.6, 4.6]),
        ("h1", "8. Creative work: variable primary flow with DP control at 2/3 index"),
        f"I proposed variable primary flow: the chilled water pumps run on VFDs and a differential pressure sensor at two thirds of the index circuit sets the pump speed, "
        f"with a PICV on every coil. In the ideal cube law the pump power falls with the cube of the flow, but the DP setpoint keeps part of the head: the sensor holds "
        f"{n['a_const'] * n['head_kpa']:.0f} kPa, which is {100 * n['a_const']:.0f} percent of the design head, so P = P_design x r x (a + (1 - a) r2) with r the flow ratio and "
        f"a = {n['a_const']:.2f}. For the {n['hours']:,} operating hours in the table, constant-flow pumping would use {n['e_const']:,.0f} kWh per year and the VFD with DP "
        f"control {n['e_vfd']:,.0f} kWh, a saving of {n['e_save']:,.0f} kWh or {n['e_save_pct']:.0f} percent (the pure cube law would give {n['e_cube']:,.0f} kWh). At "
        f"{n['tariff']} SC/kWh this is {n['vfd_save_sc']:,.0f} SC per year against about {n['vfd_cost']:,.0f} SC for three VFDs and two sensors, a payback of "
        f"{n['vfd_payback']:.1f} years. It is better than constant flow with three-way valves because the pumps deliver only the flow the AHUs ask for, and a "
        "minimum-flow bypass valve protects the chillers.",
        ("t", "Pump power at part load (total of both duty pumps)", ["Flow ratio", "Hours per year", "Constant flow (kW)", "VFD with DP control (kW)", "Pure cube law (kW)"],
         bin_rows, [2.4, 3.0, 3.6, 4.4, 3.4]),
        ("h1", "9. Individual contribution (my part)"),
        "I led the package. I reviewed the HAP model and the load build-up and decided the design conditions with the Head of Design. I selected the system type, calculated the "
        "flow, pipe sizes and pump head, chose the chillers and the cooling-tower plant, and defined the VFD and DP control strategy. I found and solved the hydraulic imbalance "
        "and the duct clash, wrote the equipment schedule and the submittals, and checked all drawings before they left the team.",
        ("h1", "10. Team management"),
        "I split the work into packages: duct sizing and the AHU schedule for the junior engineer, the duct model for Joel Revitson, pipework and 2D drawings for Nita Cadsworth, "
        "and plant selection and coordination for myself. The team used a task list with names and dates, updated every Monday. We held a short stand-up each morning and a "
        "weekly coordination meeting on Wednesdays with the architect, the structural and the electrical consultants; I wrote the minutes and tracked the clash list in Revit "
        "until it was closed. I reported progress to the Head of Design every two weeks, and equipment submittals were reviewed by him before they went to the consultants. "
        "I made two site visits, one to check the riser shafts and slab openings and one to inspect the plant room base and the roof area for the towers.",
        ("fig", str(f["gantt"]), "Design schedule from October 2019 to February 2020.", "Gantt chart of the design programme with load calculation, model coordination, submittals and final issue"),
        ("h1", "11. Codes and standards used"),
        ("b", ["ASHRAE 90.1: minimum chiller efficiency, variable-speed pumping, duct insulation and the energy limits that decided the water-cooled chillers and the VFDs.",
               f"ASHRAE 62.1: outdoor air rates of 2.5 L/s per person and 0.3 L/s per m2, which gave {n['oa'] * 1000:,.0f} L/s.",
               "ISO 7730: comfort design at 24 deg C and 50 percent RH with PMV between -0.5 and +0.5.",
               "SMACNA duct construction standards: pressure class, joints, supports and leakage class of the ducts.",
               "NFPA 90A: fire and smoke dampers at floor and shaft penetrations and the materials of the duct systems."]),
        ("h1", "12. Review, approval and results"),
        f"The Head of Design reviewed the calculations and the model, the consultants approved the coordinated drawings and the client approved the equipment submittals before "
        f"the final issue on 28 February 2020. The result is a plant of 2 x 650 kW chillers, {n['air_total']:.0f} m3/s of supply air through six AHUs, a chilled water flow of "
        f"{n['flow']:.1f} L/s at {n['head_m']:.0f} m pump head and a pump energy saving of about {n['e_save_pct']:.0f} percent.",
        ("h1", "13. What I learned"),
        "I learned to run a design team with clear packages, to use the 3D model to find clashes before the site does, and to test a hydraulic design at part load and not only at the "
        "design point. I also learned that energy saving needs the whole system to work at variable flow, not only the pumps.",
    ]
    blocks = [b for b in blocks if b]
    lib.report_docx(d / "P3_chilled_water_HVAC_design_report_CHM-DR-1907.docx", T3,
                    ["Document number: CHM-DR-1907, revision 2",
                     f"Organisation: {E2}, Design Office, Marlow Bay, Sampleland",
                     "Client: Bayfront Properties Ltd., Marlow Bay commercial district, Sampleland",
                     f"Prepared by: {NAME}, HVAC Design Engineer. Team lead of 4 (one junior engineer and two CAD draftsmen)",
                     "Duration: 3 October 2019 to 28 February 2020 (October 2019 to February 2020, about 5 months)"],
                    blocks, header="COASTLINE HVAC AND MECHANICAL CONTRACTORS LTD. - Design Office - CHM-DR-1907 rev 2",
                    footer="Synthetic test document - invented client, company and data")
    # equipment schedule
    L = ["EQUIPMENT SCHEDULE - chilled water HVAC system, 6-storey office building (synthetic test document)",
         f"Prepared by {NAME}, HVAC Design Engineer. Document CHM-DR-1907 rev 2, February 2020. Peak cooling load {n['peak']:,.0f} kW.", "",
         "CHILLERS", "Tag     Type                       Capacity  COP   Chilled water        Condenser water",
         f"CH-1    water-cooled screw          {n['chiller_kw']:.0f} kW   {n['cop']}   {n['flow'] / 2:.1f} L/s, 12.5 -> 7 C   {n['cw_flow'] / 2:.0f} L/s",
         f"CH-2    water-cooled screw          {n['chiller_kw']:.0f} kW   {n['cop']}   {n['flow'] / 2:.1f} L/s, 12.5 -> 7 C   {n['cw_flow'] / 2:.0f} L/s", "",
         "PUMPS", "Tag        Service                   Flow       Head      Motor",
         f"CHWP-1/2/3  chilled water, VFD, 2 duty + 1 standby   {n['pump_q']:.1f} L/s   {n['head_m']:.0f} m   11 kW each",
         f"CWP-1/2/3   condenser water, 2 duty + 1 standby      {n['cw_flow'] / 2:.1f} L/s   22 m   11 kW each", "",
         "COOLING TOWERS", f"CT-1, CT-2   induced draught, roof, 2 cells   {n['reject'] / 2:.0f} kW each   water 32 C supply, 5.5 K range", "",
         "AIR HANDLING UNITS (one per floor, PICV on each coil)", "Tag     Floor  Air (m3/s)  Cooling (kW)  Water (L/s)  Branch  Coil DP (kPa)"]
    for i in range(6):
        L.append(f"AHU-{i + 1}   {i + 1}      {n['ahu_air'][i]:.1f}        {n['ahu_kw'][i]:.0f}           {n['ahu_q'][i]:.1f}         DN{n['branch'][i][0]}   {n['dp_coil'][i]:.0f}")
    L += ["", "CONTROL VALVES AND SENSORS",
          f"PICV-1 to PICV-6: pressure-independent control valves, set to the AHU water flow, minimum valve DP {n['dp_picv']:.0f} kPa.",
          f"DPS-1 and DPS-2 (duty and spare): differential pressure sensors at 2/3 of the index circuit, setpoint {n['a_const'] * n['head_kpa']:.0f} kPa.",
          "Minimum-flow bypass valve at the chiller header.", "",
          "PIPE SIZES", f"Main headers DN{mdn[0]}; risers R1, R2 DN{riser[0]}; AHU branches DN100 (AHU-6 DN{n['branch'][5][0]})",
          f"Main supply duct of AHU-3: {n['duct_new'][0] * 1000:.0f} x {n['duct_new'][1] * 1000:.0f} mm (1:3), {n['duct_q']} m3/s, under the {n['beam']:.0f} mm beams."]
    (d / "P3_equipment_schedule.txt").write_text("\n".join(lib.asc(x) for x in L) + "\n", encoding="ascii")
    return n


# ================================================================= documents: transcript, resume, letters, details, about
def _letters(base):
    wd = base / "_tmp_letter_images"
    l1 = dict(
        employer=E1, address="Plot 14, Harbour Industrial Road, Marlow Bay, Sampleland",
        tagline="Heavy steel fabrication: pressure vessels, tanks, conveyors and structures", date="3 April 2019",
        ref="MSF/HR/2019/0147", subject=f"Employment certificate and work experience of Mr. {NAME}",
        intro=f"This is to certify that Mr. {NAME} was employed by {E1} as a Design Engineer (Mechanical) in the Design Department of our works at Marlow Bay.",
        period_line="He worked with us on a full time basis from 4 July 2016 to 29 March 2019.",
        pay_line="His monthly gross salary was SC 1,520 at the end of his employment (SC 1,250 at joining).",
        duties=L1_DUTIES,
        extra=["This letter is issued at the request of the employee for his skills assessment."],
        closing="His work and conduct were good. For verification of this letter, please contact the undersigned at the work email or phone number below.",
        signer="Mr. Gareth Millbrook", position="Plant Manager", email="gareth.millbrook@marlowsteel.example", phone="+00 555 2210",
        stamp=True, stamp_lines=["MARLOW STEEL", "PVT. LTD.", "MARLOW BAY"], seed="msf")
    l2 = dict(
        employer=E2, address="Level 3, Seaport Tower, 28 Quay Street, Marlow Bay, Sampleland",
        tagline="HVAC, mechanical services and design-and-build contractors", date="7 July 2023",
        ref="CHM/HR/2023/0311", subject=f"Experience letter for Mr. {NAME}",
        intro=f"This is to certify that Mr. {NAME} was employed by {E2} in our Design Office at Marlow Bay. He joined as an HVAC Design Engineer and was promoted "
              "to Senior HVAC Engineer in July 2021, the position he held until the end of his employment.",
        period_line="He worked with us on a full time basis from 15 April 2019 to 30 June 2023.",
        pay_line="His monthly gross salary was SC 3,180 at the end of his employment (SC 2,100 at joining).",
        duties=L2_DUTIES,
        extra=["He led design packages with a junior engineer and CAD draftsmen, including the chilled water HVAC system of a 6-storey office building."],
        closing="We found his work and conduct satisfactory. For verification of this letter, please contact the undersigned at the work email or phone number below.",
        signer="Ms. Odalys Fairweather", position="HR Manager", email="odalys.fairweather@coastlinehvac.example", phone="+00 555 3350",
        stamp=True, stamp_lines=["COASTLINE HVAC", "AND MECHANICAL", "MARLOW BAY"], seed="chm")
    lib.letter_docx(base / "letter" / "B_letter_1_Marlow-Steel-Fabricators_reference.docx", l1, wd)
    lib.letter_pdf(base / "letter" / "B_letter_2_Coastline-HVAC_reference.pdf", l2, wd)
    shutil.rmtree(wd, ignore_errors=True)


def build(root):
    base = Path(root) / FOLDER
    if base.exists():
        shutil.rmtree(base)
    for sub in ("transcript", "resume", "letter", "project"):
        (base / sub).mkdir(parents=True)
    t = dict(uni=UNI, address="Lakeshore Road, Lakeshore City, Sampleland", office="Office of the Controller of Examinations",
             student=NAME, student_id="LIE-12-0233", faculty="Faculty of Engineering", program=PROGRAM, level="Bachelor",
             start_year=2012, end_year=2016, semesters={k: (PERIODS[k], CURRICULUM[k]) for k in CURRICULUM}, seed=SEED,
             issue="12 July 2016", controller="Prof. Test Controller",
             extra=["Medium of instruction: English. Mode: full time. 8 semesters."], seal_name="LAKESHORE INST", code="ME")
    tr = lib.transcript_pdf(base / "transcript" / "B_transcript_Lakeshore-Institute.pdf", t)
    cv = dict(
        name=NAME, contact=["bravo.test@sample-mail.example", "+00 555 0202", "Marlow Bay, Sampleland"],
        summary="Mechanical engineer with seven years of experience in pressure vessel design and fabrication drawings, failure analysis and "
                "redesign of heavy machinery, and chilled water HVAC system design including team leadership. Looking for a senior mechanical "
                "design role.",
        education=[(f"{PROGRAM}, {UNI}, 2012 - 2016", f"Eight semesters, cumulative GPA {tr['cgpa']:.2f} / 4.00.")],
        employment=[
            (E1_TITLE, E1, "Marlow Bay, Sampleland", "4 July 2016 - 29 March 2019 (full time)", E1_DUTIES),
            (E2_TITLE, E2, "Marlow Bay, Sampleland", "15 April 2019 - 30 June 2023 (full time)", E2_DUTIES)],
        projects=[
            (T1, f"Work project at {E1}, design lead in a team of 6, August to October 2017. Designed the receiver to ASME Section VIII Division 1, "
                 "solved a manway reinforcement shortfall and a shell ovality problem, and built an Excel design-sheet template for three pressure classes."),
            (T2, f"Work project at {E1}, solo investigator, February to April 2018. Found a fatigue crack at the keyway as the root cause and "
                 "designed a stepped replacement shaft fitted within a 36 hour plant shutdown."),
            (T3, f"Work project at {E2}, team lead of 4, October 2019 to February 2020. Load calculation, chilled water plant, pipe and duct design, "
                 "Revit MEP coordination, variable primary flow pumping and equipment submittals.")],
        software=["AutoCAD", "SolidWorks", "Revit MEP", "Hourly Analysis Program (HAP)", "Microsoft Excel", "Microsoft Project"],
        skills=["Pressure vessel design (ASME VIII Div 1)", "Shaft fatigue analysis and failure investigation", "Welding and NDE planning",
                "HVAC load calculation and chilled water design", "Pipe and duct sizing", "Revit MEP coordination", "Team leadership and design review"],
        extra=[("Short courses", ["ASME Section VIII Division 1 pressure vessel design course, 3 days, Marlow Bay Engineering Training Centre.",
                                  "HVAC load calculation and ASHRAE 62.1 workshop, 2 days, Marlow Bay Engineering Training Centre."])],
        languages=["English (fluent)", "National language of Sampleland (native)"])
    lib.cv_docx(base / "resume" / "B_resume_Test-Client-Bravo.docx", cv)
    _letters(base)
    n1 = p1(base)
    n2 = p2(base)
    n3 = p3(base)
    (base / "details_box.txt").write_text(
        "Details for the 'details' box of the New report screen (client code SAMPLE-B):\n\n"
        "Target occupation: Mechanical Engineer. I graduated in mid 2016 and have worked as a design engineer since then. "
        "Project 1 (5 m3 compressed air receiver) and Project 2 (bucket elevator head shaft failure and redesign) were done at "
        "Marlow Steel Fabricators Pvt. Ltd. (my first employer, 4 July 2016 to 29 March 2019). Project 3 (chilled water HVAC system for a "
        "6-storey office building) was done at Coastline HVAC and Mechanical Contractors Ltd. (my second employer, 15 April 2019 to 30 June 2023). "
        "In Project 1 I was the design lead working with a draftsman, a welding supervisor, two welders and a QA inspector, who did the drawing, "
        "welding and inspection while I did the design and calculations. Project 2 was my own investigation and redesign, with a workshop "
        "machinist and fitter supporting the manufacture. In Project 3 I was the team lead of a junior engineer and two CAD draftsmen. "
        "I have two reference letters, one from each employer.\n", encoding="ascii")
    (base / "ABOUT.md").write_text(lib.asc(_about(tr, n1, n2, n3)), encoding="ascii")
    return base


def _about(tr, a, b, c):
    o, om, nd, nm = b["o_des"], b["o_meas"], b["n_des"], b["n_meas"]
    return f"""# Client B - {NAME} (code {CODE})
**Type:** experienced engineer, WORK-BASED projects, 2 employers, 2 reference letters. All people, firms and numbers are invented.

## What is in this folder (4 upload slots)
| Slot | File | Notes |
|---|---|---|
| Transcript | `transcript/B_transcript_Lakeshore-Institute.pdf` | {UNI}, {PROGRAM}, 2012-2016, 8 semesters (all present), {tr['credits']} credit hours, CGPA {tr['cgpa']:.2f}. Text layer, student ID LIE-12-0233. |
| Resume | `resume/B_resume_Test-Client-Bravo.docx` | One education line (same university and years). Two employers, one entry each: {E1} (4 Jul 2016 - 29 Mar 2019) and {E2} (15 Apr 2019 - 30 Jun 2023, promoted to Senior HVAC Engineer in July 2021). 6 and 7 duty bullets. |
| Letter | `letter/B_letter_1_Marlow-Steel-Fabricators_reference.docx`, `letter/B_letter_2_Coastline-HVAC_reference.pdf` | Both complete: letterhead, full time, monthly gross salary (SC 1,520 and SC 3,180), exact period, job title, 6 and 7 duties, signer (Plant Manager, HR Manager) with work email and phone, stamp, issue date (3 Apr 2019, 7 Jul 2023). |
| Project | `project/P1...`, `P2...`, `P3...` | One folder per project: report, figures (PNG, descriptive names) and one supporting file each (TXT or log). |
| Details box | `details_box.txt` | Paste into the details box. |

## Expected projects (3 real work projects, so no transcript-only filler)
| CE | Project | Kind / scope / solo-or-team | Source | Employer | Linked transcript subject (last 3 semesters = 6, 7, 8) |
|---|---|---|---|---|---|
| 1 | 5 m3 air receiver, ASME VIII Div 1, drawings | design / medium / team of 6, I am design lead | work | {E1} | Pressure Vessel Design (Elective) (sem 8), Machine Design II (sem 7) |
| 2 | Bucket elevator head shaft failure analysis and redesign | failure analysis + redesign (other/design) / medium / solo with workshop support | work | {E1} | Machine Design II (sem 7), Machine Design I (sem 6) |
| 3 | Chilled water HVAC, 6-storey office, 1,250 kW | design / large / team lead of 4 | work | {E2} | Refrigeration and Air Conditioning (sem 7), HVAC Systems Design (Elective) (sem 8) |

## Key facts to check that the drafts never invent or change
**P1 air receiver** (docx MSF-CR-0412 rev C, 21 Aug - 6 Oct 2017, about 1.5 months; supporting file: drawing list + BOM + weld/NDE plan TXT; 5 figures):
{a['Di']:.0f} mm ID x {a['L']:.0f} mm, volume {a['V']:.3f} m3, {a['P']} MPa at {a['T_des']} deg C, SA-516 Gr 70, S = {a['S']:.0f} MPa, E = {a['E']}, CA {a['CA']} mm;
shell {a['t_sh']:.2f} mm (+1.5), head {a['t_hd']:.2f} mm (+1.5), plate {a['plate']:.0f} mm; hydrotest {a['Ph']:.2f} MPa; empty {a['w_empty']:,.0f} kg;
manway NPS 18: area required {a['A_req']:,.0f} mm2, available {a['A_nopad']:,.0f} mm2 without pad (short {a['short']:,.0f}), {a['A_pad']:,.0f} mm2 with pad {a['pad_od']:.0f} x {a['pad_t']:.0f} mm;
ovality {a['ov_pct_before'][2]} -> {a['ov_pct_after'][2]} percent (limit 1.0, UG-80); design time 2 days -> 3 hours (Excel sheet, 3 pressure classes 0.8, 1.2, 1.6 MPa).
Team: draftsman Pedro Linework, welding supervisor Hector Arcwell, welders Joss Beadman and Nico Fillett, QA Marta Gaugeson; checked by Vivian Codewright, approved by Gareth Millbrook; Authorised Inspector Colm Stampfield.
Standards: ASME VIII Div 1, IX, V, B16.5.

**P2 bucket elevator shaft** (pdf MSF-FA-0061 rev B, 12 Feb - 13 Apr 2018, about 2 months; supporting file: inspection log TXT; 4 figures; customer Greenfield Agro-Fertilizers):
80 t/h, 18 m, 24 rpm, 9.0 kW -> T = {b['T']:,.0f} N m; M = {b['M']:,.0f} N m; motor {b['I_meas']} A vs {b['I_rated']} A rated (factor {b['load_f']});
original C45+N, 100 mm seat, keyway corner r 0.5 mm: safety factor {o['n']:.2f} (design) and {om['n']:.2f} (measured load); redesign 42CrMo4+QT, 110 mm seat, sled-runner keyway: {nd['n']:.2f} and {nm['n']:.2f};
misalignment ruled out (0.08 mm over 1.6 m); 36 hour shutdown (4+5+6+8+6+4+3 h); bearing 22220 kept (L10h {b['L10h']:.2e} h).
Creative: pre-assembled and phased shaft module on a trestle; motor current alarm at 115 percent. Solo, with machinist Wendell Turnbull and fitter Aisha Spannerton.
Standards: DIN 743, ISO 281, ISO 286-1, DIN 6885.

**P3 chilled water HVAC** (docx CHM-DR-1907 rev 2 + equipment schedule TXT, 3 Oct 2019 - 28 Feb 2020, about 5 months; 5 figures; client Bayfront Properties):
{c['area']:,.0f} m2, peak {c['peak']:,.0f} kW ({c['peak_w_m2']:.0f} W/m2), chilled water {c['flow']:.1f} L/s (7 -> 12.5 deg C), mains DN{c['main'][0]}, pump head {c['head_kpa']:.0f} kPa ({c['head_m']:.1f} m), pumps 2+1 of {c['pump_q']:.1f} L/s with 11 kW motors;
2 x 650 kW water-cooled chillers (COP {c['cop']}), 6 AHUs, {c['air_total']:.0f} m3/s supply air; duct 900 x 500 -> 1,200 x 400 (1:3) under a {c['beam']:.0f} mm beam;
AHU-6 flow {100 * c['r_unbal'][5]:.0f} percent in the first layout, fixed by PICV; VFD pump energy saving {c['e_save_pct']:.0f} percent ({c['e_save']:,.0f} kWh/yr).
Team lead of 4: junior engineer Mira Placeholder, draftsmen Joel Revitson and Nita Cadsworth; Head of Design Harold Examplesmith. Weekly coordination meeting (Wednesday), 2 site visits.
Standards: ASHRAE 90.1, ASHRAE 62.1, ISO 7730, SMACNA, NFPA 90A. Software: AutoCAD, Revit MEP, HAP, Excel.

## What a correct run should show
- Document check: no errors. The only note you may see is "company stamp could not be confirmed" for a letter: the app reads a letter as text and cannot see a stamp picture, but both letters do carry a stamp image (known app limit, not a file defect). Letters: both 9/9 checklist items; periods inside the CV periods; no employment overlap; transcript semesters 1 to 8 all present; education claim matches the transcript.
- Project picker: the 3 projects above (all work-based, tied to an employer and a letter). Each is linked to a subject in semesters 6 to 8.
- Fact Sheets: every required field (title, location, duration, role, team, team size, organisation, tools, parameters, steps, results, problems, creative idea, team tasks, standards) can be filled from the files.
- Figures: standalone PNG files have descriptive names; the same pictures are inside the docx/pdf reports with alt text and captions.
- Per CE: only facts from these files. Anything not written here (for example the cost of the receiver or names not listed) must stay `[MISSING: ...]`.
"""
