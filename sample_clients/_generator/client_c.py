"""Client C: Test Client Charlie - MIXED: bachelor + master's (two transcripts), master's thesis (research), final-year design
and a current work project; 2 employers, 2 letters (one for the current job, end date "present"). All data invented."""
import math
import shutil
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

import lib

CODE = "SAMPLE-C"
FOLDER = "C_mixed-bachelor-master-work_SAMPLE-C"
NAME = "Test Client Charlie"

UNI_B, PROG_B = "Granite Peak Technical University", "Bachelor of Engineering (Mechanical Engineering)"
UNI_M, PROG_M = "Harborview University", "Master of Engineering (Thermal and Energy Systems)"
E1, E2 = "Eastgate Thermal Power Company Ltd.", "Summit Energy Consultants Pvt. Ltd."
E1_TITLE = "Plant Engineer (Boiler and Turbine Maintenance)"
E2_TITLE = "Energy Engineer"
T1 = "CFD and Experimental Study of Heat Transfer Enhancement by Twisted-Tape Inserts in a Double-Pipe Heat Exchanger"
T2 = "Design and Performance Prediction of a Waste Heat Recovery Unit for a 500 kVA Diesel Generator"
T3 = "Energy Audit and Steam System Efficiency Improvement for a Textile Dyeing Mill (8 TPH oil-fired boiler)"
FOOT = "Synthetic test document - invented client, not real work"

PERIODS_B = {1: "Aug 2013 - Dec 2013", 2: "Jan 2014 - Jun 2014", 3: "Aug 2014 - Dec 2014", 4: "Jan 2015 - Jun 2015",
             5: "Aug 2015 - Dec 2015", 6: "Jan 2016 - Jun 2016", 7: "Aug 2016 - Dec 2016", 8: "Jan 2017 - Jun 2017"}
CURR_B = {
    1: [("Engineering Mathematics I", 3), ("Engineering Physics", 3), ("Engineering Chemistry", 3),
        ("Engineering Drawing", 2), ("Basic Electrical Engineering", 3), ("Communication Skills", 2)],
    2: [("Engineering Mathematics II", 3), ("Programming Fundamentals", 3), ("Engineering Mechanics", 3),
        ("Basic Electronics", 3), ("Workshop Technology", 2), ("Technical Writing", 2)],
    3: [("Engineering Mathematics III", 3), ("Thermodynamics I", 3), ("Strength of Materials I", 3),
        ("Fluid Mechanics", 3), ("Material Science", 3), ("Computer Aided Drawing", 2)],
    4: [("Numerical Methods", 3), ("Thermodynamics II", 3), ("Strength of Materials II", 3),
        ("Kinematics of Machines", 3), ("Electrical Machines", 3), ("Manufacturing Technology", 3)],
    5: [("Dynamics of Machines", 3), ("Applied Thermodynamics", 3), ("Metrology and Measurement", 3),
        ("Engineering Economics", 2), ("Fluid Machinery", 3), ("Machine Drawing", 2)],
    6: [("Heat Transfer", 3), ("Machine Design I", 3), ("Internal Combustion Engines", 3), ("Mechanical Vibration", 3),
        ("Control Systems", 3), ("Heat Transfer Laboratory", 1)],
    7: [("Refrigeration and Air Conditioning", 3), ("Power Plant Engineering", 3), ("Machine Design II", 3),
        ("Computer Aided Design", 3), ("Industrial Management", 2), ("Project I", 2)],
    8: [("Project II (Final Year Project)", 4), ("Steam Boilers and Turbines", 3), ("Renewable Energy Systems", 3),
        ("Mechatronics", 3), ("Professional Practice and Ethics", 2)],
}
PERIODS_M = {1: "Aug 2020 - Jan 2021", 2: "Feb 2021 - Jul 2021", 3: "Aug 2021 - Jan 2022", 4: "Feb 2022 - Jul 2022"}
CURR_M = {
    1: [("Advanced Thermodynamics", 3), ("Advanced Fluid Mechanics", 3), ("Applied Mathematics for Engineers", 3),
        ("Combustion and Fuels", 3)],
    2: [("Advanced Heat Transfer", 3), ("Computational Fluid Dynamics", 3), ("Energy Systems Modelling", 3),
        ("Research Methodology", 2), ("Thermal Measurement and Instrumentation", 3)],
    3: [("Thesis I", 6), ("Renewable Energy Technology", 3), ("Thermal Power Systems", 3), ("Heat Exchanger Design", 3)],
    4: [("Thesis II", 6), ("Energy Management and Auditing", 3), ("Refrigeration and Heat Pump Systems", 3),
        ("Engineering Project Management", 2)],
}
TRANSCRIPTS = {
    "B": dict(uni=UNI_B, address="Summit Road, Granite Peak, Sampleland", office="Office of the Controller of Examinations",
              student=NAME, student_id="GPT-13-0861", faculty="Faculty of Engineering", program=PROG_B, level="Bachelor",
              start_year=2013, end_year=2017, seed="charlie-b", issue="20 September 2017", controller="Prof. Anselm Sampleton",
              extra=["Medium of instruction: English. Mode: full time. 8 semesters."], seal_name="GRANITE PEAK TU", code="ME",
              periods=PERIODS_B, curr=CURR_B),
    "M": dict(uni=UNI_M, address="Quay Street, Harborview, Sampleland", office="Office of the Controller of Examinations",
              student=NAME, student_id="HBU-20-0112", faculty="Faculty of Engineering", program=PROG_M, level="Master",
              start_year=2020, end_year=2022, seed="charlie-m", issue="12 August 2022", controller="Dr. Beatrix Placeholder",
              extra=["Medium of instruction: English. Mode: full time. 4 semesters (Aug 2020 - Jul 2022)."],
              seal_name="HARBORVIEW UNIV", code="TE", periods=PERIODS_M, curr=CURR_M),
}


def _fmt(x, d=1):
    return f"{x:,.{d}f}"


# ================================================================= P1: master's thesis, twisted-tape inserts (CFD + rig)
RHO, MU, KW, PR, CPW = 994.0, 0.000720, 0.623, 4.83, 4178.0  # water at 35 deg C
D_IN, L_T, W_TAPE, T_TAPE = 0.019, 1.5, 0.0188, 0.0008
RES = [5000, 8000, 12000, 16000, 20000]
YS = [3, 4, 5]
CFD_K_NU = [1.075, 1.060, 1.045, 1.033, 1.025]    # CFD plain tube / Dittus-Boelter
CFD_K_F = [0.965, 0.972, 0.978, 0.984, 0.990]     # CFD plain tube / Blasius
EXP_K_NU = [0.985, 0.990, 0.995, 1.000, 1.002]    # measured plain tube / Dittus-Boelter
EXP_K_F = [1.030, 1.022, 1.016, 1.011, 1.008]     # measured plain tube / Blasius
CFD_NU_R = {3: [2.01, 1.96, 1.91, 1.86, 1.83], 4: [1.86, 1.81, 1.76, 1.72, 1.69], 5: [1.70, 1.66, 1.62, 1.59, 1.57]}
CFD_F_R = {3: [2.75, 2.85, 2.93, 2.99, 3.04], 4: [2.35, 2.42, 2.48, 2.52, 2.56], 5: [1.95, 2.00, 2.05, 2.08, 2.11]}
EXP_NU_R = {3: [1.98, 1.92, 1.88, 1.84, 1.80], 4: [1.82, 1.78, 1.74, 1.69, 1.66], 5: [1.67, 1.63, 1.60, 1.57, 1.54]}
EXP_F_R = {3: [2.83, 2.93, 3.02, 3.07, 3.13], 4: [2.42, 2.49, 2.55, 2.59, 2.64], 5: [2.01, 2.06, 2.11, 2.14, 2.18]}
YCOL = {3: lib.NAVY, 4: lib.RED, 5: lib.GREEN}


def _dense(xs, ys, k=60):
    """Linear interpolation to k points, so that lib's dashed lines (every second segment) look dashed."""
    out_x = [xs[0] + (xs[-1] - xs[0]) * i / (k - 1) for i in range(k)]
    out_y = []
    for x in out_x:
        j = max(i for i in range(len(xs) - 1) if xs[i] <= x + 1e-9) if x < xs[-1] else len(xs) - 2
        out_y.append(ys[j] + (ys[j + 1] - ys[j]) * (x - xs[j]) / (xs[j + 1] - xs[j]))
    return out_x, out_y


def nu_db(re):
    return 0.023 * re ** 0.8 * PR ** 0.4


def f_bl(re):
    return 0.316 * re ** -0.25


def p1_numbers():
    n = {"m": {}, "v": {}, "nu0": {}, "f0": {}}
    for re in RES:
        n["m"][re] = re * MU * math.pi * D_IN / 4
        n["v"][re] = re * MU / (RHO * D_IN)
        n["nu0"][re], n["f0"][re] = nu_db(re), f_bl(re)
    n["plain"] = []
    for i, re in enumerate(RES):
        nc, ne = n["nu0"][re] * CFD_K_NU[i], n["nu0"][re] * EXP_K_NU[i]
        n["plain"].append(dict(re=re, nu0=n["nu0"][re], nu_c=nc, dev_c=100 * (nc / n["nu0"][re] - 1), nu_e=ne,
                               dev_e=100 * (ne / n["nu0"][re] - 1), f0=n["f0"][re], f_c=n["f0"][re] * CFD_K_F[i],
                               f_e=n["f0"][re] * EXP_K_F[i]))
    n["max_dev_c"] = max(abs(p["dev_c"]) for p in n["plain"])
    n["max_dev_e"] = max(abs(p["dev_e"]) for p in n["plain"])
    rows = []
    for y in YS:
        for i, re in enumerate(RES):
            pl = n["plain"][i]
            rc, fc, rn_e, fe = CFD_NU_R[y][i], CFD_F_R[y][i], EXP_NU_R[y][i], EXP_F_R[y][i]
            rows.append(dict(re=re, y=y, i=i, nu_c=pl["nu_c"] * rc, rn_c=rc, rf_c=fc, tpf_c=rc / fc ** (1 / 3),
                             nu_e=pl["nu_e"] * rn_e, rn_e=rn_e, rf_e=fe, tpf_e=rn_e / fe ** (1 / 3),
                             f_e=pl["f_e"] * fe))
    n["rows"] = rows
    n["tpf_min"] = min(min(r["tpf_c"], r["tpf_e"]) for r in rows)
    n["tpf_max"] = max(max(r["tpf_c"], r["tpf_e"]) for r in rows)
    n["tpf_best_c"] = max(rows, key=lambda r: r["tpf_c"])
    n["tpf_best_e"] = max(rows, key=lambda r: r["tpf_e"])
    n["nu_r_min"] = min(min(r["rn_c"], r["rn_e"]) for r in rows)
    n["nu_r_max"] = max(max(r["rn_c"], r["rn_e"]) for r in rows)
    n["f_r_min"] = min(min(r["rf_c"], r["rf_e"]) for r in rows)
    n["f_r_max"] = max(max(r["rf_c"], r["rf_e"]) for r in rows)
    n["mean_tpf_dev"] = sum(abs(r["tpf_c"] - r["tpf_e"]) / r["tpf_e"] for r in rows) / len(rows) * 100
    # geometry
    n["H"] = {y: y * W_TAPE * 1000 for y in YS}  # twist pitch (180 deg) in mm
    # mesh study (Re 12,000, y = 3)
    c = 0.016
    r3 = next(r for r in rows if r["re"] == 12000 and r["y"] == 3)
    nu3 = r3["nu_c"]
    inf = nu3 / (1 - 1.5625 * c)
    cells = [0.43, 0.83, 1.62, 3.17]
    errs = [3.815 * c, 2.441 * c, 1.5625 * c, c]
    nus = [inf * (1 - e) for e in errs]
    n["mesh"] = dict(cells=cells, nu=nus, chosen=2)
    n["mesh_p"] = math.log((nus[2] - nus[1]) / (nus[3] - nus[2])) / math.log(1.25)
    n["mesh_gci3"] = 1.25 * abs((nus[1] - nus[2]) / nus[2]) / (1.25 ** n["mesh_p"] - 1) * 100
    n["mesh_d34"] = (nus[3] / nus[2] - 1) * 100
    # y+ with 10 um first cell
    nu_k = MU / RHO
    y1 = 10e-6
    ut_p = n["v"][20000] * math.sqrt(n["f0"][20000] / 8)
    ut_t = n["v"][20000] * math.sqrt(n["f0"][20000] * CFD_F_R[3][-1] * CFD_K_F[-1] / 8)
    n["yplus_plain"], n["yplus_tape"] = y1 * ut_p / nu_k, y1 * ut_t / nu_k
    n["layers_total_mm"] = 10 * (1.2 ** 12 - 1) / 0.2 / 1000
    n["last_layer_um"] = 10 * 1.2 ** 11
    # solve time
    n["t_old"], n["t_new"], n["runs"] = 14.0, 2.1, 24
    n["t_saved_pct"] = 100 * (1 - n["t_new"] / n["t_old"])
    n["t_saved_h"] = n["runs"] * (n["t_old"] - n["t_new"])
    # orifice (12 mm bore, 50 mm line, beta 0.24, C = 0.60)
    d_o, beta, C = 0.012, 0.24, 0.60
    n["orifice_dp"] = {re: (n["m"][re] * math.sqrt(1 - beta ** 4) / (C * math.pi / 4 * d_o ** 2)) ** 2 / (2 * RHO) for re in RES}
    # heat balance at Re 12,000, y = 3
    m = n["m"][12000]
    A_i = math.pi * D_IN * L_T
    cph = 4195.0
    mh = 0.50
    hb = {}
    for tag, (tci, tco, thi, tho) in (("before", (28.3, 40.6, 80.2, 76.6)), ("after", (28.1, 40.8, 80.0, 76.6))):
        qc, qh = m * CPW * (tco - tci), mh * cph * (thi - tho)
        hb[tag] = dict(tci=tci, tco=tco, dtc=tco - tci, qc=qc, thi=thi, tho=tho, dth=thi - tho, qh=qh, imb=100 * (qh - qc) / qh)
    a_loss, h_tot, t_amb = 0.62, 10.0, 24.0
    t_ann = (hb["before"]["thi"] + hb["before"]["tho"]) / 2
    hb["loss_before"] = h_tot * a_loss * (t_ann - t_amb)
    r_ins = math.log(52 / 27) / (2 * math.pi * 0.04 * L_T) + 1 / (h_tot * 2 * math.pi * 0.052 * L_T)
    hb["loss_after"] = (t_ann - t_amb) / r_ins * (a_loss / (math.pi * 0.054 * L_T))
    hb["share_loss_b"] = 100 * hb["loss_before"] / hb["before"]["qh"]
    hb["share_tc_b"] = hb["before"]["imb"] - hb["share_loss_b"]
    hb["share_loss_a"] = 100 * hb["loss_after"] / hb["after"]["qh"]
    hb["share_rest_a"] = hb["after"]["imb"] - hb["share_loss_a"]
    hb["A_i"] = A_i
    assert round(hb["before"]["imb"]) == 12 and round(hb["after"]["imb"]) == 4, hb
    n["hb"] = hb
    # uncertainty budget (relative standard uncertainty, percent) at Re 12,000, y = 3
    dtc = hb["after"]["dtc"]
    nu_budget = [("Cold-side temperature rise (2 thermocouples, 0.08 K each, dT = %.1f K)" % dtc, math.sqrt(2) * 0.08 / dtc * 100),
                 ("Mass flow (orifice and DP cell, checked by weigh tank)", 0.90),
                 ("Heat loss correction to the wall heat flux", 0.50),
                 ("Wall-to-bulk temperature difference (5 wall thermocouples, contact and conduction)", 1.80),
                 ("Tube diameter and length", 0.40), ("Water properties at mean temperature", 0.60)]
    f_budget = [("Differential pressure (0.25 percent of 3 kPa range at 0.76 kPa)", 1.00),
                ("Mass flow, counted twice (velocity squared)", 1.80),
                ("Tube diameter and test length", 1.30), ("Water density and viscosity", 0.30)]
    n["nu_budget"], n["f_budget"] = nu_budget, f_budget
    n["u_nu"] = 2 * math.sqrt(sum(v * v for _, v in nu_budget))
    n["u_f"] = 2 * math.sqrt(sum(v * v for _, v in f_budget))
    # V&V 20 style comparison at Re 12,000, y = 3
    e = (r3["nu_c"] - r3["nu_e"]) / r3["nu_e"] * 100
    u_num, u_in, u_d = n["mesh_gci3"], 1.5, n["u_nu"] / 2
    n["vv"] = dict(E=e, u_num=u_num, u_in=u_in, u_d=u_d, u_val=math.sqrt(u_num ** 2 + u_in ** 2 + u_d ** 2), nu_c=r3["nu_c"], nu_e=r3["nu_e"])
    n["r3"] = r3
    # log for the after-fix point
    qpp = hb["after"]["qc"] / A_i
    h_e = r3["nu_e"] * KW / D_IN
    n["log_dt_wb"] = qpp / h_e
    n["log_q_flux"] = qpp
    n["log_h"] = h_e
    n["log_dp"] = r3["f_e"] * L_T / D_IN * 0.5 * RHO * n["v"][12000] ** 2
    return n


def _canvas(w, h, bg="white"):
    im = Image.new("RGB", (w, h), bg)
    return im, ImageDraw.Draw(im)


def p1_figures(out, n):
    f = {}
    rows = n["rows"]

    def ser(key_c, key_e, extra_plain=None, scale=1.0):
        s = []
        for y in YS:
            ry = [r for r in rows if r["y"] == y]
            s.append(dict(label=f"y = {y}, CFD", x=[r["re"] for r in ry], y=[r[key_c] * scale for r in ry], color=YCOL[y]))
            s.append(dict(label=f"y = {y}, experiment", x=[r["re"] for r in ry], y=[r[key_e] * scale for r in ry], color=YCOL[y], points=True))
        return s
    # Nu vs Re
    s = ser("nu_c", "nu_e")
    dx, dy = _dense(RES, [n["nu0"][r] for r in RES])
    s.append(dict(label="Plain (Dittus-Boelter)", x=dx, y=dy, color=lib.GREY, dash=True))
    p = out / "fig_twisted_tape_nusselt_number_vs_reynolds_number.png"
    lib.plot_xy(p, "Nusselt number against Reynolds number (inner tube 19 mm)", "Reynolds number", "Nusselt number", s,
                xlim=(4000, 21000), ylim=(0, 420))
    f["nu"] = p
    # friction factor
    s = []
    for y in YS:
        ry = [r for r in rows if r["y"] == y]
        s.append(dict(label=f"y = {y}, CFD", x=[r["re"] for r in ry], y=[n["plain"][r["i"]]["f_c"] * r["rf_c"] for r in ry], color=YCOL[y]))
        s.append(dict(label=f"y = {y}, experiment", x=[r["re"] for r in ry], y=[r["f_e"] for r in ry], color=YCOL[y], points=True))
    dx, dy = _dense(RES, [n["f0"][r] for r in RES])
    s.append(dict(label="Plain (Blasius)", x=dx, y=dy, color=lib.GREY, dash=True))
    p = out / "fig_twisted_tape_friction_factor_vs_reynolds_number.png"
    lib.plot_xy(p, "Darcy friction factor against Reynolds number", "Reynolds number", "Friction factor f", s,
                xlim=(4000, 21000), ylim=(0, 0.2))
    f["f"] = p
    # TPF
    s = []
    for y in YS:
        ry = [r for r in rows if r["y"] == y]
        s.append(dict(label=f"y = {y}, CFD", x=[r["re"] for r in ry], y=[r["tpf_c"] for r in ry], color=YCOL[y]))
        s.append(dict(label=f"y = {y}, experiment", x=[r["re"] for r in ry], y=[r["tpf_e"] for r in ry], color=YCOL[y], points=True))
    p = out / "fig_twisted_tape_thermal_performance_factor_vs_reynolds_number.png"
    lib.plot_xy(p, "Thermal performance factor TPF against Reynolds number", "Reynolds number", "TPF = (Nu/Nu0) / (f/f0)^(1/3)", s,
                xlim=(4000, 21000), ylim=(0.9, 1.7), hlines=(1.0,))
    f["tpf"] = p
    # mesh convergence
    ms = n["mesh"]
    p = out / "fig_cfd_mesh_independence_study_twisted_tape.png"
    lib.plot_xy(p, "Mesh independence study (periodic domain, y = 3, Re = 12,000)", "Number of cells (million)", "Nusselt number from CFD",
                [dict(label="Nu, 4 meshes", x=ms["cells"], y=ms["nu"], color=lib.GREEN, points=True),
                 dict(x=ms["cells"], y=ms["nu"], color=lib.GREEN)], xlim=(0, 3.5), ylim=(130, 170))
    f["mesh"] = p
    # rig schematic
    p = out / "fig_double_pipe_test_rig_schematic_twisted_tape.png"
    lib.blocks(p, "Double-pipe test rig with twisted-tape insert",
               {"ct": (30, 70, 200, 80, "Cold water tank\n200 L, 28 deg C"), "cp": (30, 220, 200, 80, "Cold water pump\n+ bypass valve"),
                "or": (30, 370, 200, 90, "Orifice plate 12 mm\nin 50 mm line\n+ DP cell"),
                "dl": (330, 60, 330, 100, "Data logger 1 Hz\n9 thermocouples,\nDP cells"),
                "ts": (330, 220, 300, 120, "Test section, 1.5 m\ncopper tube 19 mm ID\nwith twisted tape\n5 wall thermocouples"),
                "dp": (330, 400, 330, 70, "DP transmitters\n0-500 Pa and 0-3 kPa"),
                "hh": (780, 70, 190, 90, "Hot water tank\n9 kW heaters\n80 deg C"), "hp": (780, 230, 190, 80, "Hot water pump\n0.5 kg/s in annulus")},
               [("ct", "cp", "cold water"), ("cp", "or", ""), ("or", "ts", ""), ("ts", "dl", "signals"), ("ts", "dp", "taps"),
                ("hh", "hp", ""), ("hp", "ts", "annulus")], size=(1000, 500))
    f["rig"] = p
    # temperature colour map
    W, H = 1000, 600
    im, dr = _canvas(W, H)
    cx, cy, R = 340, 320, 230
    lo, hi = 30.0, 55.0
    th_t = math.radians(32)
    t_bulk, t_wall = 34.0, 55.0
    for px in range(cx - R, cx + R + 1):
        for py in range(cy - R, cy + R + 1):
            x, y = (px - cx) / R, (py - cy) / R
            r = math.hypot(x, y)
            if r > 1.0:
                continue
            ang = math.atan2(y, x)
            side = math.sin(ang - th_t)
            g = r ** 5 * (1 + 0.28 * side * min(1.0, r * 1.4)) + 0.06 * math.cos(2 * (ang - th_t)) * r ** 2
            T = t_bulk + (t_wall - t_bulk) * max(0.0, min(1.0, g))
            dr.point((px, py), fill=lib.jet((T - lo) / (hi - lo)))
    dr.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(0, 0, 0), width=3)
    # tape (0.8 mm thick x 18.8 mm wide, scaled: tube ID 19 mm = 2R px)
    hw = 18.8 / 19.0 * R
    ht = 0.8 / 19.0 * R / 2 * 2.6
    ux, uy = math.cos(th_t), math.sin(th_t)
    nx, ny = -uy, ux
    poly = [(cx + ux * hw + nx * ht, cy + uy * hw + ny * ht), (cx + ux * hw - nx * ht, cy + uy * hw - ny * ht),
            (cx - ux * hw - nx * ht, cy - uy * hw - ny * ht), (cx - ux * hw + nx * ht, cy - uy * hw + ny * ht)]
    dr.polygon(poly, fill=(60, 60, 60), outline=(0, 0, 0))
    fb, fn = lib.font(22, True), lib.font(18)
    dr.text((W / 2 - fb.getlength("Temperature in the tube cross-section, y = 3, Re = 12,000 (CFD)") / 2, 14),
            "Temperature in the tube cross-section, y = 3, Re = 12,000 (CFD)", font=fb, fill=(0, 0, 0))
    dr.line([(cx + ux * 120 + 10, cy + uy * 120 + 8), (600, 430)], fill=(0, 0, 0), width=2)
    dr.text((604, 420), "twisted tape (0.8 mm thick)", font=fn, fill=(0, 0, 0))
    dr.text((cx - 60, cy - R - 30), "tube wall 55 deg C", font=fn, fill=(0, 0, 0))
    dr.text((610, 130), "Inner diameter 19 mm", font=fn, fill=(0, 0, 0))
    dr.text((610, 160), "Tape 18.8 mm x 0.8 mm", font=fn, fill=(0, 0, 0))
    dr.text((610, 190), "Cold core about 34 deg C", font=fn, fill=(0, 0, 0))
    dr.text((610, 220), "Swirl pushes warm fluid", font=fn, fill=(0, 0, 0))
    dr.text((610, 245), "from the wall to the core", font=fn, fill=(0, 0, 0))
    lib.colorbar(dr, 880, 120, 26, 320, lo, hi, "deg C", steps=5)
    p = out / "fig_cfd_temperature_contour_twisted_tape_tube_cross_section.png"
    im.save(p)
    f["map"] = p
    return f


def p1(base, n):
    d = base / "project" / "P1_masters-thesis_twisted-tape-heat-exchanger-CFD-and-experiment"
    d.mkdir(parents=True, exist_ok=True)
    f = p1_figures(d, n)
    rows, hb, vv = n["rows"], n["hb"], n["vv"]
    pl = n["plain"]
    ms = n["mesh"]
    best_c, best_e = n["tpf_best_c"], n["tpf_best_e"]
    par_rows = [("Inner tube", "copper, 19 mm ID, 22 mm OD, 1.5 m heated test length", "standard size; 1.5 m is 79 diameters, long enough for developed flow"),
                ("Annulus", "outer steel pipe 50 mm ID, hot water 80 deg C in, 0.5 kg/s, counter-flow", "gives a wall temperature of about 50 to 55 deg C"),
                ("Reynolds number", "5,000 to 20,000 (5 points)", "turbulent to transitional range of industrial heat exchangers; pump limit"),
                ("Twist ratio y = H/W", "3, 4 and 5 (H = 56.4, 75.2, 94.0 mm for W = 18.8 mm)", "tight to loose twist; y below 3 gives too high a pressure drop"),
                ("Tape", "aluminium, 18.8 mm x 0.8 mm, 1.5 m long", "0.1 mm clearance each side so that the tape can be pushed in"),
                ("Fluid", "water at 28 deg C inlet, properties at 35 deg C", "mean bulk temperature of the tests"),
                ("Plain tube reference", "Dittus-Boelter Nu0 = 0.023 Re^0.8 Pr^0.4; Blasius f0 = 0.316 Re^-0.25", "standard correlations for heating of water in smooth tubes")]
    ref_rows = [(f"{p['re']:,}", f"{n['v'][p['re']]:.3f}", f"{n['m'][p['re']]:.4f}", f"{p['nu0']:.1f}", f"{p['f0']:.4f}",
                 f"{n['orifice_dp'][p['re']]:,.0f}") for p in pl]
    val_rows = [(f"{p['re']:,}", f"{p['nu0']:.1f}", f"{p['nu_c']:.1f}", f"{p['dev_c']:+.1f}", f"{p['nu_e']:.1f}", f"{p['dev_e']:+.1f}",
                 f"{p['f0']:.4f}", f"{p['f_e']:.4f}") for p in pl]
    res_rows = [(f"{r['re']:,}", str(r["y"]), f"{r['nu_c']:.1f}", f"{r['rn_c']:.2f}", f"{r['rf_c']:.2f}", f"{r['tpf_c']:.2f}",
                 f"{r['rn_e']:.2f}", f"{r['rf_e']:.2f}", f"{r['tpf_e']:.2f}") for r in rows]
    mesh_rows = [(str(i + 1), f"{ms['cells'][i]:.2f}", f"{ms['nu'][i]:.1f}", f"{(ms['nu'][i] / ms['nu'][3] - 1) * 100:+.1f}" if i < 3 else "0.0 (reference)") for i in range(4)]
    hb_rows = [("Cold water inlet / outlet (deg C)", f"{hb['before']['tci']} / {hb['before']['tco']}", f"{hb['after']['tci']} / {hb['after']['tco']}"),
               ("Cold-side temperature rise (K)", f"{hb['before']['dtc']:.1f}", f"{hb['after']['dtc']:.1f}"),
               ("Heat to cold water m cp dT (W)", f"{hb['before']['qc']:,.0f}", f"{hb['after']['qc']:,.0f}"),
               ("Hot water inlet / outlet (deg C)", f"{hb['before']['thi']} / {hb['before']['tho']}", f"{hb['after']['thi']} / {hb['after']['tho']}"),
               ("Hot-side temperature drop (K)", f"{hb['before']['dth']:.1f}", f"{hb['after']['dth']:.1f}"),
               ("Heat from hot water (W)", f"{hb['before']['qh']:,.0f}", f"{hb['after']['qh']:,.0f}"),
               ("Imbalance (Qhot - Qcold) / Qhot", f"{hb['before']['imb']:.1f} percent", f"{hb['after']['imb']:.1f} percent"),
               ("Estimated annulus heat loss (W)", f"{hb['loss_before']:.0f}", f"{hb['loss_after']:.0f}")]
    unc_rows = [(a, f"{b:.2f}") for a, b in n["nu_budget"]] + [("Expanded uncertainty of Nu (k = 2)", f"{n['u_nu']:.1f}")]
    unc_f = [(a, f"{b:.2f}") for a, b in n["f_budget"]] + [("Expanded uncertainty of f (k = 2)", f"{n['u_f']:.1f}")]
    blocks = [
        ("h1", "1. Abstract"),
        "Twisted-tape inserts are a passive way to raise the heat transfer coefficient inside a tube. This thesis studied tapes of twist "
        "ratio y = 3, 4 and 5 in the 19 mm inner tube of a double-pipe heat exchanger, for water at Reynolds numbers from 5,000 to 20,000. "
        "The work combined a CFD model in ANSYS Fluent (SST k-omega, periodic single-pitch domain) and a purpose-built test rig. "
        f"The Nusselt number rose by a factor of {n['nu_r_min']:.2f} to {n['nu_r_max']:.2f} and the friction factor by a factor of "
        f"{n['f_r_min']:.2f} to {n['f_r_max']:.2f}. The thermal performance factor TPF was {n['tpf_min']:.2f} to {n['tpf_max']:.2f}; the "
        f"best value, {best_e['tpf_e']:.2f} in the experiment and {best_c['tpf_c']:.2f} in CFD, occurred at y = 3 and Re = 5,000. "
        f"The plain-tube CFD result agreed with the Dittus-Boelter correlation within {n['max_dev_c']:.1f} percent.",
        ("h1", "2. Background"),
        "In a plain tube the thermal resistance sits in a thin layer of fluid at the wall. A twisted tape forces the water to follow a "
        "helical path, which adds a swirl velocity, thins the wall layer and mixes the core with the wall region. The cost is a higher "
        "pressure drop, because the flow path is longer and the tape adds friction. A tape is cheap and can be fitted to an existing "
        "tube, so it is used to upgrade shell-and-tube and double-pipe exchangers. The twist ratio y is the length H of a 180 degree twist "
        "divided by the tape width W. A smaller y means a tighter twist, more swirl and more pressure drop. The usual measure of the net "
        "benefit at equal pumping power is the thermal performance factor TPF = (Nu/Nu0) / (f/f0)^(1/3), where the subscript 0 is the "
        "plain tube. A TPF above 1 means that the insert is worth its pumping cost.",
        ("h1", "3. Objectives"),
        ("b", ["Main objective: to determine, by CFD and by experiment, how the twist ratio of a tape insert changes the heat transfer and "
               "the pressure drop of water in a tube, and which twist ratio gives the best TPF.",
               "To build and commission a double-pipe test rig and measure Nu and f for a plain tube and three tapes.",
               "To build a CFD model that is validated against the plain tube and against the rig data.",
               "To estimate the uncertainty of the measurements and to state how well the model agrees with them."]),
        ("h1", "4. Scope and deliverables"),
        "Deliverables were the rig and its drawings, the measured data for 20 test conditions (a plain tube and three tapes at five Reynolds "
        "numbers, each repeated three times), the CFD cases, a validation and mesh study, and the thesis. The work was done in the Thermal "
        "Engineering Laboratory and the computing laboratory of Harborview University between 2 August 2021 and 8 July 2022 "
        "(Thesis I in semester 3 and Thesis II in semester 4). Constraints were the water supply (the pump limited Re to 20,000), the "
        "laboratory budget, a workstation with 16 cores shared with other students, and the safety rule of the laboratory that hot water "
        "above 80 deg C is not allowed. Nanofluids, other tape shapes and boiling were outside the scope.",
        ("h1", "5. Literature review"),
        "The review covered the textbook theory of convective heat transfer in tubes, the thermal performance factor, and a set of journal "
        "papers on twisted tapes that my supervisor selected and that are listed in the thesis bibliography (not reproduced here). "
        "From this reading the decisions were taken to use y = 3, 4 and 5 as the test range, to use the Dittus-Boelter and Blasius "
        "correlations as the plain-tube reference, to use the SST k-omega model with y+ near 1 for the swirling flow, and to "
        "report the results as ratios to the plain tube.",
        ("h1", "6. Test rig and parameters"),
        ("t", "Rig parameters and the reason for each choice", ["Parameter", "Value", "Reason"], par_rows, [2.6, 6.2, 6.6]),
        ("fig", str(f["rig"]), "Schematic of the double-pipe test rig.",
         "Block diagram of the test rig: cold water tank, pump, orifice plate, test section with twisted tape, hot water tank and pump in the annulus, data logger and pressure transmitters"),
        "The cold water flowed through the inner tube and the hot water through the annulus in counter-flow. The cold flow rate was "
        "measured with a sharp-edged orifice plate (12 mm bore in a 50 mm line, beta = 0.24) and a differential pressure cell, as laid "
        "out in ISO 5167-2. Nine thermocouples (inlet and outlet of both fluids and five on the outer wall of the test tube) were read by a "
        "data logger once per second. The pressure drop of the 1.5 m test length was read by two transmitters (0 to 500 Pa and 0 to 3 kPa).",
        ("h1", "7. Reference correlations"),
        ("t", "Plain-tube reference values (water, Pr = 4.83)", ["Re", "Velocity (m/s)", "Mass flow (kg/s)", "Nu0", "f0", "Orifice DP (Pa)"],
         ref_rows, [1.6, 2.2, 2.4, 1.6, 1.6, 2.4]),
        "The Nusselt number is Nu = h D / k with k = 0.623 W/mK. The Dittus-Boelter equation is strictly valid for Re above 10,000. Below "
        "that it was used only as the common reference, and the ratios in Section 11 use the plain tube measured on the same rig.",
        ("h1", "8. Experimental procedure"),
        ("n", ["Fit the tape in the test tube and check by eye that it is straight and not rubbing along its length.",
               "Heat the hot water tank to 80 deg C and start the annulus pump at 0.5 kg/s; start the cold pump and set Re with the bypass valve.",
               "Wait until the outlet temperatures change by less than 0.1 K in 5 minutes (about 20 minutes).",
               "Log all channels for 5 minutes and average them; then read the pressure drop on the correct transmitter.",
               "Calculate the heat to the cold water, the heat flux, the mean wall-to-bulk temperature difference, h, Nu and f.",
               "Repeat each point three times on different days and change to the next Re. Then change the tape."]),
        ("h1", "9. CFD model"),
        f"The geometry was one twist pitch H of the tube with the tape (thickness 0.8 mm, 0.1 mm clearance to the wall), so that for y = 3 the "
        f"domain was {n['H'][3]:.1f} mm long. Translational periodic boundaries joined the two ends, with the mass flow fixed and thermally "
        "periodic flow at a constant wall temperature of 55 deg C. The mesh had 12 inflation layers on the tube wall and tape faces "
        f"(first layer 10 um, growth 1.2, total {n['layers_total_mm']:.2f} mm) and tetrahedral cells in the core, which gave y+ of "
        f"{n['yplus_plain']:.1f} for the plain tube and {n['yplus_tape']:.1f} for y = 3 at Re = 20,000. The solver was pressure-based and "
        "coupled, with second-order upwind discretisation, and a case was accepted when the scaled residuals were below 1e-5 (1e-6 for energy) and "
        "the wall heat flux no longer changed. Four meshes were compared.",
        ("t", "Mesh independence (y = 3, Re = 12,000)", ["Mesh", "Cells (million)", "Nu (CFD)", "Difference to mesh 4 (%)"], mesh_rows, [2.0, 3.0, 3.0, 5.0]),
        ("fig", str(f["mesh"]), f"Nu against the number of cells; mesh 3 ({ms['cells'][2]:.2f} million cells) was used.",
         "Graph of the CFD Nusselt number against the number of cells for four meshes, rising and levelling off near 150"),
        f"The observed order of convergence was {n['mesh_p']:.1f}. Mesh 3 was within {abs(n['mesh_d34']):.1f} percent of mesh 4 and its grid "
        f"convergence index was {n['mesh_gci3']:.1f} percent, so mesh 3 was used for all cases.",
        ("h1", "10. Validation of the plain tube"),
        ("t", "Plain tube: CFD and experiment against the correlations", ["Re", "Nu Dittus-Boelter", "Nu CFD", "CFD dev. (%)", "Nu measured", "Meas. dev. (%)", "f Blasius", "f measured"],
         val_rows, [1.3, 2.0, 1.6, 1.7, 1.8, 1.8, 1.6, 1.8]),
        f"The CFD Nusselt number was within {n['max_dev_c']:.1f} percent of the correlation at every Re (largest at Re = 5,000) and the measured plain tube "
        f"within {n['max_dev_e']:.1f} percent. Comparing CFD with the measurement for y = 3 at Re = 12,000 gives E = {vv['E']:.1f} percent "
        f"(Nu {vv['nu_c']:.1f} against {vv['nu_e']:.1f}). The validation uncertainty from the grid ({vv['u_num']:.1f} percent), the input data "
        f"({vv['u_in']:.1f} percent) and the experiment ({vv['u_d']:.1f} percent) is {vv['u_val']:.1f} percent. E is larger than this, so a model bias of a few percent "
        "remains, and the CFD ratios were therefore formed with the CFD plain tube and the measured ratios with the measured plain tube.",
        ("h1", "11. Results"),
        ("t", "Nusselt number, friction factor and TPF for each twist ratio and Re (ratios to the plain tube of the same method)",
         ["Re", "y", "Nu (CFD)", "Nu/Nu0 CFD", "f/f0 CFD", "TPF CFD", "Nu/Nu0 exp.", "f/f0 exp.", "TPF exp."], res_rows,
         [1.3, 0.8, 1.6, 1.7, 1.6, 1.5, 1.8, 1.6, 1.5]),
        ("fig", str(f["nu"]), "Nusselt number against Reynolds number: CFD (lines) and experiment (points) for the three twist ratios.",
         "Graph of Nusselt number against Reynolds number for twist ratios 3, 4 and 5 with the plain tube reference below"),
        ("fig", str(f["f"]), "Friction factor against Reynolds number; the tapes raise f by a factor of 1.95 to 3.13.",
         "Graph of the friction factor against Reynolds number for three twist ratios and the Blasius plain tube line"),
        ("fig", str(f["tpf"]), "Thermal performance factor against Reynolds number; y = 3 is best at every Re and TPF falls as Re rises.",
         "Graph of the thermal performance factor against Reynolds number, all values above 1, highest for twist ratio 3 at low Reynolds number"),
        ("fig", str(f["map"]), "Temperature field in the cross-section at the middle of the periodic domain.",
         "Colour map of temperature in the tube cross-section with the twisted tape, warm wall region and cold core"),
        f"In every case TPF was above 1. For y = 3 it fell from {best_e['tpf_e']:.2f} (experiment) at Re = 5,000 to "
        f"{[r for r in rows if r['y'] == 3 and r['re'] == 20000][0]['tpf_e']:.2f} at Re = 20,000. The tightest tape (y = 3) gave the highest TPF at every Re: "
        f"its larger rise in Nu outweighed the rise in friction at equal pumping power, and the looser tapes gave less of both. The mean difference between the CFD and the measured TPF was {n['mean_tpf_dev']:.1f} percent.",
        ("h1", "12. Heat balance and uncertainty"),
        ("t", "Heat balance at Re = 12,000, y = 3, before and after the correction", ["Item", "Before", "After"], hb_rows, [7.0, 4.2, 4.2]),
        ("t", "Uncertainty budget for Nu at Re = 12,000, y = 3 (relative standard uncertainty, percent)", ["Source", "u (%)"], unc_rows, [12.0, 3.0]),
        ("t", "Uncertainty budget for f (relative standard uncertainty, percent)", ["Source", "u (%)"], unc_f, [12.0, 3.0]),
        ("h1", "13. Technical problems and solutions"),
        ("n", [f"CFD divergence at the thin tape edge. The first model used a tape of 0.1 mm thickness touching the tube wall. The mesh report "
               f"showed a maximum skewness of 0.97 at the tape edge and the solution diverged after about 380 iterations, so no result could be "
               f"obtained and about three weeks of the thesis schedule were lost. The cause was found by plotting the cells with skewness above "
               f"0.9: sliver cells formed along the contact line of the tape and the wall, and the first layer of 0.05 mm with only 5 inflation layers "
               f"could not follow the thin edge. The model was rebuilt with the measured tape thickness of 0.8 mm, a 0.1 mm clearance to the wall "
               f"(as in the rig), 12 inflation layers with a first height of 10 um and a skewness limit of 0.85 in the mesh settings. The "
               f"maximum skewness fell to 0.82, the cases converged, and the largest y+ was {n['yplus_tape']:.1f}.",
               f"Heat balance error of 12 percent on the rig. At Re = 12,000 and y = 3 the heat balance error (Qhot - Qcold) / Qhot was {hb['before']['imb']:.1f} percent, "
               f"which made the Nusselt numbers unreliable. Two causes were investigated: the "
               f"bare annulus lost about {hb['loss_before']:.0f} W to the room ({hb['share_loss_b']:.1f} percent of the heat), and an ice-bath and "
               f"water-bath check against a reference thermometer showed offsets of -0.30 to +0.40 K in the thermocouples, which is large "
               f"against the hot-side drop of only 3 to 4 K. The annulus, flanges and hoses were insulated with 25 mm of glass wool, each thermocouple "
               f"received its own correction curve, and all tests were repeated. The imbalance fell to {hb['after']['imb']:.1f} percent, "
               f"inside the combined uncertainty."]),
        ("h1", "14. Own creative idea: periodic single-pitch CFD model"),
        f"A model of the whole 1.5 m test length needs about 26 times as many cells as one pitch of 56 mm. The first working model had three pitches with an "
        f"inlet and an outlet section and needed {n['t_old']:.1f} hours per case on the 16-core workstation. I proposed to model only one "
        f"pitch with periodic boundaries, because the flow in a tape with 180 degree twist repeats after every pitch. One case then took "
        f"{n['t_new']:.1f} hours, a reduction of {n['t_saved_pct']:.0f} percent. For the {n['runs']} cases of the study this saved about "
        f"{n['t_saved_h']:.0f} hours (12 days) of computer time, and it allowed the finer mesh 3 within the memory of the shared machine. The "
        "periodic model also removes the artificial inlet and outlet effects, which makes the Nusselt number the fully developed value that "
        "the rig measures at the middle of its test length.",
        ("h1", "15. Individual contribution (my part)"),
        "I worked alone on this thesis. I designed the test rig with Mr. Tobias Rigman, the laboratory technician: I chose the tube sizes and "
        "the Re range, selected the orifice and the transmitters, drew the layout and the tape twisting jig, and Mr. Rigman built the "
        "piping and the heaters. I twisted and fitted the tapes myself, ran all 60 test runs, wrote the data logging sheets in Microsoft "
        "Excel and calculated Nu, f, TPF and the uncertainty. I built the CFD geometry and mesh, set up the Fluent cases, ran the mesh study and "
        "the 20 production cases, and post-processed the results in MATLAB. I diagnosed the mesh problem and the heat balance error, and "
        "proposed the periodic single-pitch model. I wrote the thesis. Prof. Henrik Samplewood checked my plan and results and Dr. Priya "
        "Mockfield advised on the CFD set-up.",
        ("h1", "16. Project management and supervision"),
        "The project was done solo under supervision. I met the supervisor every second Thursday for 45 minutes with a one-page progress "
        "note and an action list, and the co-supervisor every month for the CFD work. The laboratory technician and I agreed rig tasks "
        "and dates every Monday. Progress was reported in the Thesis I mid-term presentation (October 2021) and in the Thesis I report "
        "(January 2022), and the thesis committee examined Thesis II on 8 July 2022. The supervisor approved the rig design before "
        "building and reviewed each chapter; the co-supervisor reviewed the CFD chapter.",
        ("h1", "17. Codes and standards used"),
        ("b", ["ASME V&V 20 (verification and validation in computational fluid dynamics and heat transfer): decided the mesh "
               "convergence index and the way the CFD was compared with the measurement.",
               "ISO 5167-2 (flow measurement by orifice plates): decided the orifice geometry, the tapping positions and the discharge coefficient.",
               "ISO/IEC Guide 98-3 (guide to the expression of uncertainty in measurement): decided the uncertainty budget and the coverage "
               "factor k = 2."]),
        ("h1", "18. Conclusion and what I learned"),
        f"Twisted tapes raised the Nusselt number by up to {n['nu_r_max']:.2f} times and the friction factor by up to {n['f_r_max']:.2f} times. "
        f"The best TPF was at y = 3 and low Re. The validated periodic CFD model predicted the trends and the TPF within "
        f"{n['mean_tpf_dev']:.1f} percent on average. I learned to check the mesh quality before trusting a result, to verify "
        "an energy balance before using measured data, and to plan computer time as carefully as laboratory time.",
    ]
    pdf = lib.Pdf(footer="Master's thesis excerpt (Thesis I and II) - synthetic test document (invented client)")
    pdf.para("MASTER'S THESIS (EXCERPT)", 9, True, gap=2)
    pdf.para(T1.upper(), 14, True)
    for m_ in ["Thesis I and Thesis II, Master of Engineering (Thermal and Energy Systems)",
               f"Institution: Faculty of Engineering, {UNI_M}, Harborview, Sampleland (Thermal Engineering Laboratory)",
               f"Student: {NAME} (individual research project). Supervisor: Prof. Henrik Samplewood. Co-supervisor: Dr. Priya Mockfield. "
               "Laboratory technician: Mr. Tobias Rigman",
               "Duration: 2 August 2021 to 8 July 2022 (11 months)"]:
        pdf.para(m_, 9.5, gap=1)
    pdf.y -= 8
    pdf.report(blocks)
    pdf.save(d / "P1_masters_thesis_twisted_tape_heat_exchanger_CFD_and_experiment.pdf")
    # experiment data log
    r3 = n["r3"]
    zs = [0.15, 0.45, 0.75, 1.05, 1.35]
    noise = [0.1, -0.1, 0.0, 0.05, -0.05]
    tin, tout = hb["after"]["tci"], hb["after"]["tco"]
    wall = []
    for z, e in zip(zs, noise):
        tb = tin + (tout - tin) * z / L_T
        wall.append(round(tb + n["log_dt_wb"] + 0.30 + e, 1))
    mean_wall_in = sum(w - 0.30 for w in wall) / 5
    mean_bulk = (tin + tout) / 2
    nu_log = n["log_q_flux"] * D_IN / (KW * (mean_wall_in - mean_bulk))
    log = ["EXPERIMENT DATA LOG - twisted-tape rig, Thermal Engineering Laboratory (invented data, synthetic test document)",
           "Operator: Test Client Charlie (Thesis II, solo). Technician present: Mr. Tobias Rigman. Rig: copper tube 19 mm ID, test length 1.5 m.",
           "Tape y = 3 (H = 56.4 mm, W = 18.8 mm, t = 0.8 mm aluminium). Date of run: 15 March 2022. Run 3 of 3 at this point.", "",
           "A. THERMOCOUPLE CHECK (ice bath 0.0 deg C and water bath 40.0 deg C against reference thermometer, 8 February 2022)",
           "TC-1 cold in +0.18 K | TC-2 cold out -0.27 K | TC-3 hot in +0.12 K | TC-4 hot out -0.10 K",
           "Wall TC-5..TC-9: +0.40, -0.30, +0.15, +0.22, -0.12 K. Corrections applied from 9 February 2022. Residual after correction: +/- 0.05 K.", "",
           "B. HEAT BALANCE BEFORE THE FIX (Re 12,000, 2 February 2022, annulus not insulated, no TC correction)",
           f"Cold water: flow 0.1289 kg/s, in {hb['before']['tci']} C, out {hb['before']['tco']} C, rise {hb['before']['dtc']:.1f} K, heat {hb['before']['qc']:,.0f} W",
           f"Hot water: flow 0.50 kg/s, in {hb['before']['thi']} C, out {hb['before']['tho']} C, drop {hb['before']['dth']:.1f} K, heat {hb['before']['qh']:,.0f} W",
           f"Imbalance: {hb['before']['imb']:.1f} percent (estimated annulus loss {hb['loss_before']:.0f} W). Test stopped, rig insulated, thermocouples corrected.", "",
           "C. RUN AFTER THE FIX (Re 12,000, tape y = 3, annulus insulated with 25 mm glass wool, TC corrections applied)",
           f"Cold water: flow 0.1289 kg/s, in {tin} C, out {tout} C, rise {hb['after']['dtc']:.1f} K, heat {hb['after']['qc']:,.0f} W",
           f"Hot water: flow 0.50 kg/s, in {hb['after']['thi']} C, out {hb['after']['tho']} C, drop {hb['after']['dth']:.1f} K, heat {hb['after']['qh']:,.0f} W",
           f"Imbalance: {hb['after']['imb']:.1f} percent (estimated annulus loss {hb['loss_after']:.0f} W).", "",
           "Wall thermocouples (outer surface, deg C) at z = 0.15, 0.45, 0.75, 1.05, 1.35 m: " + ", ".join(f"{w:.1f}" for w in wall),
           "Copper wall correction to the inner surface: 0.30 K (heat flux x 1.5 mm / 385 W/mK).",
           f"Heat flux at the inner wall: {hb['after']['qc']:,.0f} W / {hb['A_i']:.4f} m2 = {n['log_q_flux'] / 1000:.1f} kW/m2",
           f"Mean wall minus mean bulk temperature: {mean_wall_in - mean_bulk:.1f} K -> h = {n['log_q_flux'] / (mean_wall_in - mean_bulk):,.0f} W/m2K -> Nu = {nu_log:.1f}",
           f"(Table 5 of the thesis gives Nu = {r3['nu_e']:.1f} for this point: mean of the three repeats.)",
           f"Pressure drop 0-3 kPa transmitter: {n['log_dp']:,.0f} Pa over 1.5 m -> friction factor {r3['f_e']:.4f}, f/f0 = {r3['rf_e']:.2f}",
           f"Orifice DP at this flow: {n['orifice_dp'][12000]:,.0f} Pa (12 mm bore, 50 mm line).", "",
           "D. NOTES", "Run discarded once: 22 February 2022, hot water pump air lock, outlet temperature drifting.",
           "Weigh-tank check of the orifice flow, 10 March 2022: 0.1281 kg/s by weighing against 0.1289 kg/s by orifice (0.6 percent)."]
    (d / "P1_experiment_data_log_y3_Re12000.txt").write_text("\n".join(log) + "\n", encoding="ascii")
    return dict(best_c=best_c, best_e=best_e, hb=hb, vv=vv, nu_log=nu_log)


# ================================================================= P2: waste heat recovery unit (bachelor FYP, design, team of 3)
P2_GEOM = dict(d=0.038, h=0.016, t=0.0012, ST=0.105, Lt=0.40, Nt=2, Dd=0.25)
P2_ZETA = {("staggered", 3): 1.59, ("staggered", 4): 1.35, ("staggered", 5): 1.15, ("staggered", 6): 0.98,
           ("inline", 3): 0.97, ("inline", 4): 0.82, ("inline", 5): 0.72, ("inline", 6): 0.63}


def _fin_area_per_m(p_mm):
    g = P2_GEOM
    p = p_mm / 1000.0
    nfin = 1 / p
    fin = 2 * math.pi / 4 * ((g["d"] + 2 * g["h"]) ** 2 - g["d"] ** 2) + math.pi * (g["d"] + 2 * g["h"]) * g["t"]
    return nfin * fin + math.pi * g["d"] * (1 - nfin * g["t"])


def _eps(ntu, cr):
    x = math.exp(-ntu * (1 - cr))
    return (1 - x) / (1 - cr * x)


def p2_numbers():
    n = dict(kva=500, kw=400, m_g=0.60, t_in=480.0, cp_g=1.11, t_out=180.0, t_out0=90.0, w_in=60.0, w_out=90.0, cp_w=4.19,
             U=45.0, F=0.95, dew=150.0, p_lim=3000.0)
    g = P2_GEOM
    n["q"] = n["m_g"] * n["cp_g"] * (n["t_in"] - n["t_out"])
    n["q0"] = n["m_g"] * n["cp_g"] * (n["t_in"] - n["t_out0"])

    def lmtd(tgo):
        d1, d2 = n["t_in"] - n["w_out"], tgo - n["w_in"]
        return (d1 - d2) / math.log(d1 / d2)
    n["lmtd"], n["lmtd0"] = lmtd(n["t_out"]), lmtd(n["t_out0"])
    n["a_req"] = n["q"] * 1000 / (n["U"] * n["F"] * n["lmtd"])
    n["a_req0"] = n["q0"] * 1000 / (n["U"] * n["F"] * n["lmtd0"])
    n["m_w"] = n["q"] / (n["cp_w"] * (n["w_out"] - n["w_in"]))
    n["m_w0"] = n["q0"] / (n["cp_w"] * (n["w_out"] - n["w_in"]))
    n["rho"] = 101325 / (287 * (330 + 273.15))
    n["qv"] = n["m_g"] / n["rho"]
    a_duct = math.pi / 4 * g["Dd"] ** 2
    n["v_duct"] = n["qv"] / a_duct
    n["dyn_duct"] = 0.5 * n["rho"] * n["v_duct"] ** 2
    n["k_ends"] = 2.0
    n["dp_ends"] = n["k_ends"] * n["dyn_duct"]
    opts = []
    for lay in ("staggered", "inline"):
        for p in (3, 4, 5, 6):
            per_m = _fin_area_per_m(p)
            row_len = g["Nt"] * g["Lt"]
            rows = math.ceil(1.05 * n["a_req"] / (per_m * row_len))
            area = rows * row_len * per_m
            block = g["d"] + 2 * g["h"] * g["t"] / (p / 1000)
            a_ff = g["Lt"] * g["Nt"] * (g["ST"] - block)
            v = n["qv"] / a_ff
            dyn = 0.5 * n["rho"] * v * v
            dp = rows * P2_ZETA[(lay, p)] * dyn + n["dp_ends"]
            opts.append(dict(lay=lay, p=p, per_m=per_m, rows=rows, tubes=rows * g["Nt"], tube_m=rows * row_len, area=area, v=v, dp=dp,
                             margin=100 * (area / n["a_req"] - 1), zeta=P2_ZETA[(lay, p)]))
    n["opts"] = opts
    n["first"] = next(o for o in opts if o["lay"] == "staggered" and o["p"] == 3)
    n["final"] = next(o for o in opts if o["lay"] == "inline" and o["p"] == 5)
    n["stag5"] = next(o for o in opts if o["lay"] == "staggered" and o["p"] == 5)
    n["depth"] = n["final"]["rows"] * 0.075
    # first concept (260 kW, exit 90 deg C): 3 mm fins
    n["tube0_m"] = n["a_req0"] / _fin_area_per_m(3)
    # water side
    di = g["d"] - 2 * 0.0032
    n["di"] = di
    n["w_circ"], n["w_tubes_per"] = 2, n["final"]["tubes"] // 2
    n["w_v"] = (n["m_w"] / 2) / (975 * math.pi / 4 * di ** 2)
    n["w_re"] = n["w_v"] * di / 0.39e-6
    # ASME VIII-1 tube thickness
    n["P"], n["S"], n["t_req"] = 1.0, 118.0, 1.0 * 19.0 / (118.0 + 0.4)
    n["t_corr"] = 1.5
    # temperature profile (counter-flow)
    cg, cw = n["m_g"] * n["cp_g"], n["m_w"] * n["cp_w"]
    n["cr"] = cg / cw
    n["ntu"] = -math.log((n["t_out"] - n["w_in"]) / (n["t_in"] - n["w_out"])) / (1 - n["cr"])
    prof = []
    for k in range(0, 21):
        x = k / 20
        theta = (n["t_in"] - n["w_out"]) * math.exp(-(1 - n["cr"]) * n["ntu"] * x)
        tg = (theta - n["cr"] * n["t_out"] + n["w_in"]) / (1 - n["cr"])
        tw = n["w_in"] + n["cr"] * (tg - n["t_out"])
        prof.append((x, tg, tw))
    n["prof"] = prof
    # part load with diverter damper
    ua0 = n["U"] * n["final"]["area"] * n["F"]
    n["ua"] = ua0
    loads = [(100, 0.60, 480.0, 700), (75, 0.48, 450.0, 1000), (50, 0.34, 400.0, 700)]
    pl = []
    for pct, m, t_in, hrs in loads:
        def run(b):
            mu = (1 - b) * m
            ua = ua0 * (mu / 0.60) ** 0.6
            cgu = mu * n["cp_g"] * 1000
            cwu = n["m_w"] * n["cp_w"] * 1000
            e = _eps(ua / cgu, cgu / cwu)
            te = t_in - e * (t_in - n["w_in"])
            tmix = ((1 - b) * te + b * t_in)
            q = e * cgu * (t_in - n["w_in"]) / 1000
            return te, tmix, q
        te0, tmix0, q0 = run(0.0)
        b = 0.0
        if tmix0 < n["t_out"]:
            lo, hi = 0.0, 0.95
            for _ in range(60):
                mid = (lo + hi) / 2
                if run(mid)[1] < n["t_out"]:
                    lo = mid
                else:
                    hi = mid
            b = hi
        te, tmix, q = run(b)
        pl.append(dict(pct=pct, m=m, t_in=t_in, te0=te0, b=b * 100, tmix=tmix, q=q, tw=n["w_in"] + q / (n["m_w"] * n["cp_w"]), hrs=hrs))
    n["pl"] = pl
    n["e_year"] = sum(p["q"] * p["hrs"] for p in pl)  # kWh
    n["hours"] = sum(p["hrs"] for p in pl)
    n["boiler_eff"], n["diesel_kwh_l"], n["fuel_price"] = 0.80, 10.0, 0.55
    n["litres"] = n["e_year"] / n["boiler_eff"] / n["diesel_kwh_l"]
    n["fuel_saving"] = n["litres"] * n["fuel_price"]
    n["maint"] = 1200.0
    n["net"] = n["fuel_saving"] - n["maint"]
    cost = [("Carbon steel finned tubes, 40 tubes (38 mm x 3.2 mm, 16 mm fins at 5 mm pitch)", 11600),
            ("316L stainless finned tubes for the two cold-end rows, 4 tubes", 3400),
            ("Headers, return bends, tube sheets, casing and insulation", 9800),
            ("Bypass diverter damper with actuator", 4600), ("Controller, thermocouples and instruments", 2300),
            ("Hot water circulation pump, piping and valves", 3900), ("Pressure relief valve, expansion vessel and fittings", 1700),
            ("Fabrication labour, welding inspection and hydrotest", 8500), ("Installation and commissioning", 5200)]
    n["cost"], n["capex"] = cost, sum(c for _, c in cost)
    n["payback"] = n["capex"] / n["net"]
    return n


def p2(base, n):
    d = base / "project" / "P2_final-year-project_waste-heat-recovery-unit-diesel-generator"
    d.mkdir(parents=True, exist_ok=True)
    fin, first, stag5 = n["final"], n["first"], n["stag5"]
    # figures
    p_prof = d / "fig_waste_heat_recovery_exhaust_gas_and_water_temperature_profile.png"
    xs = [100 * k[0] for k in n["prof"]]
    lib.plot_xy(p_prof, "Gas and water temperature along the exchanger (counter-flow)", "Position along the gas path (percent of heat transfer area)",
                "Temperature (deg C)",
                [dict(label="Exhaust gas", x=xs, y=[k[1] for k in n["prof"]], color=lib.RED),
                 dict(label="Hot water", x=xs, y=[k[2] for k in n["prof"]], color=lib.NAVY),
                 dict(label="Acid dew point 150 deg C", x=_dense([0, 100], [n["dew"], n["dew"]])[0], y=[n["dew"]] * 60, color=lib.GREY, dash=True)],
                xlim=(0, 100), ylim=(0, 560))
    p_lay = d / "fig_waste_heat_recovery_unit_layout_schematic_with_bypass_damper.png"
    lib.blocks(p_lay, "Waste heat recovery unit on the 500 kVA generator exhaust",
               {"en": (30, 60, 190, 80, f"500 kVA diesel engine\n(exhaust {n['m_g']:.2f} kg/s)"), "dm": (360, 60, 210, 80, "Diverter damper\n(actuator, 4-20 mA)"),
                "wh": (360, 230, 210, 110, f"Finned-tube unit\n{fin['rows']} rows, inline\n5 mm fin pitch"), "sl": (700, 60, 190, 80, "Silencer\nand stack"),
                "tt": (690, 230, 210, 90, "Exit gas sensor\n+ PID controller"),
                "wr": (30, 250, 220, 80, f"Hot water return\n60 deg C, {n['m_w']:.2f} kg/s"), "ws": (360, 400, 210, 70, "Hot water supply\n90 deg C"),
                "pm": (30, 400, 220, 70, "Circulation pump\n+ relief valve")},
               [("en", "dm", "exhaust"), ("dm", "wh", "to unit"), ("dm", "sl", "bypass"), ("wh", "tt", "gas"), ("tt", "sl", "to stack"),
                ("tt", "dm", "control signal"), ("wr", "wh", ""), ("wh", "ws", ""), ("pm", "wr", "")], size=(1000, 500))
    p_dp = d / "fig_gas_side_pressure_drop_vs_fin_pitch_staggered_and_inline.png"
    pitches = [3, 4, 5, 6]
    lib.plot_xy(p_dp, "Gas-side pressure drop against fin pitch (duty 200 kW)", "Fin pitch (mm)", "Pressure drop (kPa)",
                [dict(label="Staggered", x=pitches, y=[o["dp"] / 1000 for o in n["opts"] if o["lay"] == "staggered"], color=lib.RED, points=True),
                 dict(x=pitches, y=[o["dp"] / 1000 for o in n["opts"] if o["lay"] == "staggered"], color=lib.RED),
                 dict(label="Inline", x=pitches, y=[o["dp"] / 1000 for o in n["opts"] if o["lay"] == "inline"], color=lib.GREEN, points=True),
                 dict(x=pitches, y=[o["dp"] / 1000 for o in n["opts"] if o["lay"] == "inline"], color=lib.GREEN)],
                xlim=(2.5, 6.5), ylim=(0, 5.5), hlines=(3.0,))
    p_pay = d / "fig_waste_heat_recovery_cumulative_savings_payback_plot.png"
    yrs = [i * 0.5 for i in range(0, 9)]
    lib.plot_xy(p_pay, "Cumulative net saving against capital cost", "Years after commissioning", "Currency units (SC)",
                [dict(label="Cumulative net saving", x=yrs, y=[n["net"] * y for y in yrs], color=lib.NAVY),
                 dict(label=f"Capital cost {n['capex']:,}", x=[0, 4], y=[n["capex"]] * 2, color=lib.RED, dash=True)], xlim=(0, 4),
                ylim=(0, math.ceil(n["net"] * 4 * 1.2 / 10000) * 10000), vlines=(n["payback"],))
    opt_rows = [(o["lay"], str(o["p"]), f"{o['per_m']:.3f}", str(o["rows"]), f"{o['area']:.1f}", f"{o['v']:.1f}", f"{o['zeta']:.2f}", f"{o['dp'] / 1000:.2f}")
                for o in n["opts"]]
    pl_rows = [(str(p["pct"]), f"{p['m']:.2f}", f"{p['t_in']:.0f}", f"{p['te0']:.0f}", f"{p['b']:.1f}", f"{p['tmix']:.0f}", f"{p['q']:.0f}", f"{p['tw']:.0f}")
               for p in n["pl"]]
    cost_rows = [(a, f"{b:,}") for a, b in n["cost"]] + [("Total", f"{n['capex']:,}")]
    blocks = [
        ("h1", "1. Summary"),
        f"A finned-tube waste heat recovery unit was designed for the exhaust of a {n['kva']} kVA diesel generator ({n['kw']} kW at 0.8 power "
        f"factor). The exhaust flow is {n['m_g']:.2f} kg/s at {n['t_in']:.0f} deg C. The unit cools it to {n['t_out']:.0f} deg C, recovers {n['q']:.0f} kW "
        f"and heats {n['m_w']:.2f} kg/s of water from {n['w_in']:.0f} to {n['w_out']:.0f} deg C. The design has {fin['rows']} rows of 38 mm tubes with "
        f"16 mm fins at {fin['p']} mm pitch in an inline layout, a heat transfer area of {fin['area']:.1f} m2 and a gas-side pressure drop of "
        f"{fin['dp'] / 1000:.1f} kPa against the limit of 3 kPa. A bypass diverter damper holds the exit gas above {n['t_out']:.0f} deg C. The "
        f"capital cost is {n['capex']:,} SC and the simple payback is {n['payback']:.1f} years.",
        ("h1", "2. Background"),
        "A diesel generator converts only about one third of the fuel energy to electricity and rejects most of the rest in the "
        "exhaust gas and the cooling water. The Granite Peak Dairy Cooperative runs a 500 kVA generator as its main power source and "
        "heats wash water for cleaning-in-place with an oil-fired boiler. The plant engineer, Mr. Oskar Fieldman, asked the department for a "
        "design that uses the exhaust heat to make hot water at 60 to 90 deg C. The project was the Final Year Project of the Department of "
        "Mechanical Engineering (Project I in semester 7, Project II in semester 8).",
        ("h1", "3. Objectives"),
        ("b", ["Main objective: to design a waste heat recovery unit that recovers heat from the exhaust of the 500 kVA generator "
               "without raising the engine back-pressure above its limit.",
               "To size the heat transfer area, the tube layout and the fin pitch from the exhaust data.",
               "To keep the exhaust gas above the acid dew point and to protect the pressure parts of the water circuit.",
               "To estimate the cost, the heat recovered in a year and the payback."]),
        ("h1", "4. Scope, deliverables and team"),
        "Deliverables: the design calculations, the general arrangement and detail drawings, a control scheme, the cost estimate and this "
        "report. Fabrication and testing of the unit were outside the scope. The work ran from 8 August 2016 to 26 May 2017 (about 10 months). "
        "The team had three students under Dr. Ingrid Fakestad.",
        ("t", "Team roles", ["Member", "Responsibility"],
         [(NAME, "Thermal design lead: heat balance, area, fin and tube layout, pressure drop, dew point, control scheme, design calculations"),
          ("Bikram Draftwell", "Mechanical design, casing, supports and the fabrication drawings"),
          ("Layla Costwright", "Cost estimate, economics and the project schedule")], [4.0, 12.0]),
        ("h1", "5. Design inputs and conditions"),
        ("t", "Inputs and the source of each", ["Input", "Value", "Source"],
         [("Generator", "500 kVA, 0.8 power factor, prime power, 1,500 rpm", "generator data sheet, ISO 8528-1 rating"),
          ("Exhaust gas flow and temperature", f"{n['m_g']:.2f} kg/s at {n['t_in']:.0f} deg C at full load", "engine data sheet at ISO 3046-1 reference conditions and the site measurement"),
          ("Mean gas specific heat", f"{n['cp_g']:.2f} kJ/kgK", "gas table at the mean temperature"),
          ("Engine back-pressure limit", "3 kPa", "engine manufacturer"),
          ("Fuel sulfur", "0.5 percent by mass", "fuel supplier certificate"),
          ("Hot water", "60 deg C return, 90 deg C supply", "cleaning-in-place demand of the dairy"),
          ("Operating pattern", "2,400 h a year: 700 h at full load, 1,000 h at 75 percent, 700 h at 50 percent", "plant log of the last year")], [4.0, 6.5, 6.0]),
        ("h1", "6. Options compared"),
        "Three types were compared. A shell-and-tube unit with gas inside the tubes was rejected because soot would block small tubes and the "
        "unit would be large. A heat pipe exchanger was rejected because it cost about 40 percent more. A finned-tube bank in a rectangular duct, with "
        "water inside the tubes, was chosen because it is compact, can be cleaned from the side, and the fin area makes up for the low gas-side "
        "heat transfer coefficient. The supplier of the finned tubes advised a fin pitch of at least 5 mm for soot-laden diesel exhaust.",
        ("h1", "7. Thermal design"),
        f"The heat recovered is Q = m cp (Tin - Tout) = {n['m_g']:.2f} x {n['cp_g']:.2f} x ({n['t_in']:.0f} - {n['t_out']:.0f}) = {n['q']:.1f} kW. "
        f"The water flow is m = Q / (cp x dT) = {n['q']:.1f} / ({n['cp_w']:.2f} x 30) = {n['m_w']:.2f} kg/s. For counter-flow the temperature "
        f"differences are {n['t_in'] - n['w_out']:.0f} K at the hot end and {n['t_out'] - n['w_in']:.0f} K at the cold end, so the log mean "
        f"temperature difference is {n['lmtd']:.1f} K. I applied a correction factor of F = {n['F']:.2f} for the cross-counter flow of a tube bank and "
        f"assumed an overall coefficient of U = {n['U']:.0f} W/m2K, based on the total finned surface, from the finned-tube data sheet for "
        f"gas at about 20 m/s with a fouling allowance. The required area is A = Q / (U F LMTD) = {n['q'] * 1000:,.0f} / "
        f"({n['U']:.0f} x {n['F']:.2f} x {n['lmtd']:.1f}) = {n['a_req']:.1f} m2. The tube is 38 mm outside diameter with helical carbon steel "
        f"fins 16 mm high and 1.2 mm thick; the finned area per metre of tube is {_fin_area_per_m(5):.3f} m2 at 5 mm pitch and "
        f"{_fin_area_per_m(3):.3f} m2 at 3 mm. With a 5 percent margin the unit needs {fin['tube_m']:.1f} m of tube at 5 mm pitch "
        f"({fin['tubes']} tubes of 0.40 m, two per row), which is {fin['area']:.1f} m2. The tubes are joined in two parallel water "
        f"circuits; the water velocity is {n['w_v']:.2f} m/s and the Reynolds number {n['w_re']:,.0f}.",
        ("fig", str(p_prof), "Gas and water temperatures along the exchanger; the dashed horizontal line is the acid dew point of 150 deg C.",
         "Graph of exhaust gas temperature falling from 480 to 180 deg C and water temperature rising from 60 to 90 deg C along the exchanger with the acid dew point line"),
        ("h1", "8. Gas-side pressure drop"),
        f"The pressure drop of the bank is dp = N x zeta x rho v2 / 2 plus {n['k_ends']:.1f} velocity heads of the 250 mm inlet and outlet ducts "
        f"({n['dp_ends']:.0f} Pa). The gas density at the mean gas temperature of 330 deg C is {n['rho']:.3f} kg/m3, so the volume flow is "
        f"{n['qv']:.3f} m3/s. The loss coefficient zeta per row for each fin pitch and layout was taken from the supplier's pressure loss data "
        "sheet. Eight combinations were calculated for the same duty.",
        ("t", "Pressure drop of the options at 200 kW (3 kPa limit)", ["Layout", "Fin pitch (mm)", "Area per m tube (m2)", "Rows", "Area (m2)", "Max. gas speed (m/s)", "zeta per row", "dp (kPa)"],
         opt_rows, [2.0, 1.5, 2.0, 1.1, 1.5, 2.0, 1.5, 1.4]),
        ("fig", str(p_dp), "Gas-side pressure drop for fin pitches of 3 to 6 mm; the horizontal line is the 3 kPa limit.",
         "Graph of gas-side pressure drop against fin pitch for staggered and inline layouts with the 3 kPa limit line"),
        ("h1", "9. Acid dew point and the cold end"),
        f"The fuel contains 0.5 percent sulfur, so the exhaust holds sulfur trioxide that condenses as sulfuric acid below an acid dew point that "
        f"I estimated at {n['dew']:.0f} deg C from the engine supplier's guide. The first concept cooled the gas to {n['t_out0']:.0f} deg C, which "
        f"gave {n['q0']:.0f} kW but would put the exhaust duct, the damper and the silencer in the condensing range. The minimum exit gas temperature was "
        f"therefore set at {n['dew']:.0f} + 30 = {n['t_out']:.0f} deg C. This reduced the heat recovery from {n['q0']:.0f} kW to {n['q']:.0f} kW. The tube wall in the last "
        "two rows (water inlet end) is cooler than the gas, so these rows use 316L stainless steel tubes and fins.",
        ("h1", "10. Water side and pressure parts"),
        f"The hot water circuit has a design pressure of {n['P']:.1f} MPa. The thickness of the 38 mm tube by the ASME Section VIII Division 1 "
        f"formula t = P Ro / (S E + 0.4 P) with S = {n['S']:.0f} MPa and E = 1.0 is {n['t_req']:.2f} mm. With a corrosion allowance of "
        f"{n['t_corr']:.1f} mm, a thickness of {n['t_req'] + n['t_corr']:.2f} mm is needed, and the standard 3.2 mm wall was adopted. A relief valve set at 0.9 MPa, "
        "below the maximum allowable working pressure of 1.0 MPa, an expansion vessel and a hydrostatic test at 1.3 MPa complete the circuit.",
        ("h1", "11. Own idea: bypass diverter damper controlled by the exit gas temperature"),
        "The unit has more area than the 200 kW duty needs (a 5 percent margin plus whole rows), and the engine often runs at part load, "
        "when the exhaust is cooler. Without control the exit gas would fall below the safe limit. I added a three-way diverter damper in "
        "front of the unit with a PID controller that reads the exit gas thermocouple and opens the bypass when the temperature would "
        f"fall below {n['t_out']:.0f} deg C. The damper also goes to full bypass if the water flow stops or the water outlet exceeds 93 deg C, and "
        "it allows the engine to run while the unit is cleaned. It is better than a fixed design because the unit stays above the "
        "dew point at every load and the engine is never throttled by a blocked or shut unit.",
        ("t", "Behaviour with the damper at part load", ["Engine load (%)", "Exhaust (kg/s)", "Gas in (deg C)", "Exit without bypass (deg C)", "Bypass (%)", "Exit gas with damper (deg C)", "Heat recovered (kW)", "Water out (deg C)"],
         pl_rows, [1.6, 1.6, 1.6, 2.2, 1.4, 2.2, 1.8, 1.6]),
        ("fig", str(p_lay), "Layout of the unit with the damper, the unit, the silencer and the water circuit.",
         "Block diagram showing the engine, diverter damper, finned-tube unit, silencer and stack, hot water loop and the exit gas thermocouple and controller"),
        ("h1", "12. Cost and payback"),
        ("t", "Estimated capital cost (SC = Sample Currency)", ["Item", "Cost (SC)"], cost_rows, [12.5, 3.0]),
        f"Over the operating pattern in Section 5 the unit recovers {n['e_year'] / 1000:,.0f} MWh of heat a year. An oil-fired boiler of 80 percent efficiency "
        f"would need {n['litres']:,.0f} litres of diesel (10 kWh per litre) for this heat, which costs {n['fuel_saving']:,.0f} SC at 0.55 SC per litre. "
        f"After the cleaning and maintenance cost of {n['maint']:,.0f} SC a year, the net saving is {n['net']:,.0f} SC a year and the simple payback is "
        f"{n['capex']:,} / {n['net']:,.0f} = {n['payback']:.1f} years.",
        ("fig", str(p_pay), "Cumulative net saving against the capital cost of the unit.",
         "Line graph of cumulative net saving rising across the capital cost line at the payback time"),
        ("h1", "13. Technical problems and solutions"),
        ("n", [f"Gas-side pressure drop above the limit. The first detailed design had a staggered layout with 3 mm fin pitch and gave "
               f"{first['dp'] / 1000:.1f} kPa against the engine limit of 3 kPa, which would have reduced the engine power and raised the exhaust "
               f"temperature. The pressure drop was broken into rows, velocity and loss coefficient. A wider fin pitch alone (5 mm, staggered) still gave "
               f"{stag5['dp'] / 1000:.1f} kPa because the unit then needs {stag5['rows']} rows instead of {first['rows']}. Changing to an inline layout lowers the loss per row. "
               f"The fin pitch was increased from 3 mm to 5 mm and the layout was changed from staggered to inline, which gave "
               f"{fin['dp'] / 1000:.1f} kPa. The 6 mm pitch gives nearly the same pressure drop but makes the unit longer, so 5 mm was kept.",
               f"Acid dew point corrosion risk. The first concept recovered {n['q0']:.0f} kW by cooling the gas to {n['t_out0']:.0f} deg C, which is below the "
               f"acid dew point of about {n['dew']:.0f} deg C for the 0.5 percent sulfur fuel, so sulfuric acid would corrode the "
               f"carbon steel duct, silencer and damper within a few years. At the design review the supervisor asked for the dew point. I "
               f"estimated it from the engine guide, raised the minimum exhaust exit temperature to {n['t_out']:.0f} deg C and recalculated the "
               f"unit. The recoverable heat fell from {n['q0']:.0f} kW to {n['q']:.0f} kW, the required area from {n['a_req0']:.1f} m2 to {n['a_req']:.1f} m2, "
               "and the two cold-end rows were changed to 316L."]),
        ("h1", "14. Design checks and review"),
        f"The heat balance was solved in Microsoft Excel and checked by the effectiveness-NTU method (NTU = {n['ntu']:.2f}, exit gas "
        f"{n['t_out']:.0f} deg C reproduced). Layla Costwright checked my area and tube count against a quick rating from the tube supplier, "
        "and the supervisor reviewed the design at three meetings (week 6, week 16 and week 28). Mr. Oskar Fieldman of the cooperative checked the "
        "inputs and the operating pattern.",
        ("h1", "15. Individual contribution (my part)"),
        "As the thermal design lead I did the heat balance and the area calculation, I compared the three unit types and chose the finned-tube "
        "bank, and I calculated the pressure drop of the eight layouts and chose the fin pitch and the inline layout. I estimated the acid dew "
        "point and set the minimum exit temperature. I proposed the diverter damper and wrote its control logic and the part-load "
        "table. I wrote the design calculations and sections 5 to 11 of the report. Bikram Draftwell drew the casing and the fabrication "
        "drawings from my tube layout, and Layla Costwright prepared the cost table and the payback.",
        ("h1", "16. Team organisation"),
        "We met every Wednesday for 40 minutes. I kept a task list with the owner, the date and the status and assigned the calculation "
        "tasks, Bikram took the drawings and Layla the costs. We worked by design iterations: I issued the tube layout, Bikram "
        "drew it, and Layla priced it. Progress was reported to Dr. Ingrid Fakestad at the proposal, the design review, the mid-term and "
        "the final presentation, and the supervisor approved the design basis before detailed work began.",
        ("h1", "17. Codes and standards used"),
        ("b", ["ISO 3046-1 (reciprocating internal combustion engines, performance): gave the reference conditions for the exhaust flow and temperature.",
               "ISO 8528-1 (generating sets driven by reciprocating engines): gave the rating and load definitions of the generator.",
               "ASME Section VIII Division 1: gave the tube thickness formula, the relief valve setting and the hydrostatic test pressure of the hot water parts."]),
        ("h1", "18. Conclusion and what I learned"),
        f"The unit recovers {n['q']:.0f} kW at full load with {fin['dp'] / 1000:.1f} kPa of back-pressure and pays back in {n['payback']:.1f} years. I learned "
        "that the limit on the engine decides the layout as much as the heat transfer does, to check the cold end for corrosion, and to organise "
        "a small team around one design basis.",
    ]
    lib.report_docx(d / "P2_final_year_project_report_waste_heat_recovery_unit.docx", T2,
                    ["Final Year Project (Project I and Project II), Department of Mechanical Engineering",
                     f"Institution: Faculty of Engineering, {UNI_B}, Granite Peak, Sampleland",
                     f"Team: {NAME} (thermal design lead), Bikram Draftwell, Layla Costwright (3 students). Supervisor: Dr. Ingrid Fakestad",
                     "Industry contact: Mr. Oskar Fieldman, plant engineer, Granite Peak Dairy Cooperative",
                     "Duration: 8 August 2016 to 26 May 2017 (about 10 months)"], blocks, footer=FOOT)
    csv = ["item,value,unit,note",
           f"exhaust_flow,{n['m_g']:.2f},kg/s,full load",
           f"gas_inlet_temperature,{n['t_in']:.0f},deg C,",
           f"gas_exit_temperature_final,{n['t_out']:.0f},deg C,acid dew point 150 deg C plus 30 K",
           f"heat_recovered_final,{n['q']:.1f},kW,m cp dT",
           f"heat_recovered_first_concept,{n['q0']:.1f},kW,exit 90 deg C (rejected)",
           f"water_flow,{n['m_w']:.2f},kg/s,60 to 90 deg C",
           f"LMTD_final,{n['lmtd']:.1f},K,counter-flow",
           f"required_area_final,{n['a_req']:.1f},m2,U 45 W/m2K F 0.95",
           f"required_area_first_concept,{n['a_req0']:.1f},m2,",
           f"installed_area_final,{fin['area']:.1f},m2,{fin['rows']} rows inline 5 mm",
           f"pressure_drop_first_design,{first['dp'] / 1000:.2f},kPa,staggered 3 mm",
           f"pressure_drop_final,{fin['dp'] / 1000:.2f},kPa,inline 5 mm",
           f"capital_cost,{n['capex']},SC,",
           f"net_saving_per_year,{n['net']:.0f},SC,",
           f"payback,{n['payback']:.1f},years,"]
    csv += ["", "layout,fin_pitch_mm,rows,area_m2,max_gas_speed_m_s,zeta_per_row,dp_kPa"]
    csv += [f"{o['lay']},{o['p']},{o['rows']},{o['area']:.1f},{o['v']:.1f},{o['zeta']:.2f},{o['dp'] / 1000:.2f}" for o in n["opts"]]
    (d / "P2_design_calculation_summary_and_options.csv").write_text("\n".join(csv) + "\n", encoding="ascii")
    return n


# ================================================================= P3: energy audit, textile dyeing mill (current job, team of 4)
C_, H_, S_, N_, O_ = 0.850, 0.118, 0.028, 0.003, 0.001
GCV = 43000.0  # kJ/kg furnace oil
A_TH = 11.6 * C_ + 34.8 * (H_ - O_ / 8) + 4.35 * S_
HS, HF, HFG = 2781.7, 781.1, 2000.6  # sat. steam at 11 bar abs (10 bar g)


def _losses(o2, tg, ta=30.0, hum=0.016, rad=1.2, unb=0.5):
    ea = o2 / (21 - o2)
    a_act = A_TH * (1 + ea)
    m_dg = 44 / 12 * C_ + 2 * S_ + N_ + 0.768 * a_act + 0.232 * (a_act - A_TH)
    l1 = m_dg * 1.01 * (tg - ta) / GCV * 100
    l2 = 9 * H_ * (2442 + 1.88 * (tg - ta)) / GCV * 100
    l4 = hum * a_act * 1.88 * (tg - ta) / GCV * 100
    tot = l1 + l2 + l4 + rad + unb
    return dict(ea=ea * 100, a_act=a_act, m_dg=m_dg, l1=l1, l2=l2, l4=l4, rad=rad, unb=unb, tot=tot, eta=100 - tot, o2=o2, tg=tg)


def _fuel(ms, eta, t_feed, bd):
    hfw = 4.18 * t_feed
    return ms * ((HS - hfw) + bd * (HF - hfw)) / (eta / 100 * GCV)


def p3_numbers():
    n = {}
    n["before"], n["tuned"], n["after"] = _losses(7.5, 240.0), _losses(4.0, 240.0), _losses(4.0, 170.0)
    b = n["before"]
    n["siegert"] = (240 - 30) * (0.68 / (21 - 7.5) + 0.007)
    n["ncv"] = GCV - 2442 * 9 * H_
    n["F0"], n["bd0"], n["r0"], n["r1"] = 430.0, 0.065, 0.30, 0.75
    ms = 5600.0
    for _ in range(6):
        feed = ms * (1 + n["bd0"])
        mc = n["r0"] * ms
        t0 = (mc * 85 + (feed - mc) * 28) / feed
        q_u = n["F0"] * GCV * b["eta"] / 100
        ms = q_u / ((HS - 4.18 * t0) + n["bd0"] * (HF - 4.18 * t0))
    n["ms0"], n["t_feed0"], n["q_u"] = ms, t0, q_u
    n["mu0"] = ms * (1 + n["bd0"]) - n["r0"] * ms
    # steam trap survey and insulation
    n["traps"], n["failed"], n["blocked"] = 186, 31, 9
    n["leak_each"] = 8.5
    n["leak0"] = n["failed"] * n["leak_each"]
    n["ins_kw0"] = 15 * 24 * (150 - 35) / 1000
    n["ins_ms0"] = n["ins_kw0"] * 3600 / (HS - 4.18 * t0)
    n["ins_kw1"] = n["ins_kw0"] * 0.15
    n["leak1"] = 2 * n["leak_each"]
    n["proc"] = ms - n["leak0"] - n["ins_ms0"]
    n["ms1"] = n["proc"] + n["leak1"] + n["ins_ms0"] * 0.15
    # blowdown after TDS control and flash recovery
    n["bd1"] = 0.025
    # stages
    st = [("Baseline (O2 7.5 percent, exit gas 240 deg C, return 30 percent)", n["F0"])]
    f_a = _fuel(ms, n["tuned"]["eta"], t0, n["bd0"])
    f_b = _fuel(ms, n["after"]["eta"], t0, n["bd0"])
    feed_c = ms * (1 + n["bd0"])
    t_c = (n["r1"] * ms * 85 + (feed_c - n["r1"] * ms) * 28) / feed_c
    f_c = _fuel(ms, n["after"]["eta"], t_c, n["bd0"])
    # blowdown flash + heat exchanger (1.3 bar abs flash vessel)
    bw = n["bd1"] * ms
    fl = (HF - 449.2) / 2230.0
    m_fl = fl * bw
    q_hx = (bw - m_fl) * (449.2 - 4.18 * 45)  # kJ/h
    feed_d = ms * (1 + n["bd1"])
    m_c = n["r1"] * ms
    m_mu = feed_d - m_c - m_fl
    d_t_hx = q_hx / (m_mu * 4.18)
    h_feed = (m_c * 4.18 * 85 + m_mu * 4.18 * (28 + d_t_hx) + m_fl * 2687.0) / feed_d
    t_d = h_feed / 4.18
    f_d = _fuel(ms, n["after"]["eta"], t_d, n["bd1"])
    f_e = _fuel(n["ms1"], n["after"]["eta"], t_d, n["bd1"])
    n.update(bw=bw, m_fl=m_fl, flash_pct=fl * 100, q_hx=q_hx / 3600, d_t_hx=d_t_hx, t_feed1=t_d, t_feed_c=t_c,
             q_recov=(m_fl * (2687.0 - 4.18 * t_d) + q_hx) / 3600, mu1=m_mu + 0.0)
    n["q_recov_save_kg"] = n["q_recov"] * 3600 / (n["after"]["eta"] / 100 * GCV)
    st += [("1. Excess oxygen trimmed from 7.5 to 4 percent (burner and air damper tuning, O2 analyser)", f_a),
           ("2. Economizer, exit gas 240 to 170 deg C", f_b),
           ("3. Condensate return raised from 30 to 75 percent", f_c),
           ("4. Blowdown control and flash heat recovery (blowdown 6.5 to 2.5 percent)", f_d),
           ("5. Steam trap repair and insulation of bare valves and flanges", f_e)]
    n["stages"] = st
    n["F1"] = f_e
    n["fuel_save"] = n["F0"] - n["F1"]
    n["fuel_save_pct"] = 100 * n["fuel_save"] / n["F0"]
    n["hours"], n["fuel_price"] = 5400, 0.62
    n["fuel_t_year"] = n["fuel_save"] * n["hours"] / 1000
    n["fuel_sc"] = n["fuel_t_year"] * 1000 * n["fuel_price"]
    n["mu1_kg"] = m_mu
    n["water_save_m3"] = (n["mu0"] - m_mu) * n["hours"] / 1000
    n["water_sc"] = n["water_save_m3"] * 1.5
    n["pump_sc"] = 3.7 * n["hours"] * 0.11
    n["total_sc"] = n["fuel_sc"] + n["water_sc"] - n["pump_sc"]
    cost = [("Economizer (finned-tube, 170 kW) with by-pass and installation", 118000),
            ("Condensate return system (pumps, piping, insulated tank, 3.7 kW)", 84000),
            ("Oxygen analyser, burner and air damper tuning", 46000),
            ("Blowdown flash vessel and plate heat exchanger", 29500),
            ("Conductivity monitoring and dump valve on the return header", 16500),
            ("Steam trap replacement (40 traps)", 13800), ("Insulation jackets for valves and flanges", 9200)]
    n["cost"], n["capex"] = cost, sum(c for _, c in cost)
    n["payback_m"] = n["capex"] / (n["total_sc"] / 12)
    # meter
    n["meter"] = round(ms * 0.86, -1)
    n["meter_diff"] = 100 * (ms - n["meter"]) / ms
    n["eta_direct"] = n["meter"] * ((HS - 4.18 * t0) + n["bd0"] * (HF - 4.18 * t0)) / (n["F0"] * GCV) * 100
    t2 = 122.5
    h2 = 2675.5 + 2.0 * (t2 - 99.6)
    n["x0"] = (h2 - HF) / HFG
    n["t2_0"] = t2
    t2b = 137.5
    n["x1"] = (2675.5 + 2.0 * (t2b - 99.6) - HF) / HFG
    n["t2_1"] = t2b
    n["wet_factor"] = math.sqrt(n["x0"])
    # feed tank cross-check
    area_tank = 3.2 * 1.5
    n["tank_dh"] = 0.627
    n["m_fw"] = n["tank_dh"] * area_tank * 990.0 / 0.5
    n["ms_fw"] = n["m_fw"] / (1 + n["bd0"])
    n["fw_diff"] = 100 * (n["ms_fw"] - ms) / ms
    n["meter_new"] = round(n["ms1"] * 0.985, -1)
    n["meter_new_diff"] = 100 * (n["meter_new"] - n["ms1"]) / n["ms1"]
    # condensate contamination event
    n["cond_set"], n["cond_event"] = 50, 640
    # profile
    rel = [0.88, 0.90, 0.92, 0.91, 0.90, 0.93, 1.02, 1.10, 1.18, 1.22, 1.20, 1.12, 1.00, 1.05, 1.15, 1.20, 1.18, 1.08, 0.98, 0.92, 0.88, 0.85, 0.84, 0.86]
    mean = sum(rel) / 24
    n["prof"] = [ms * r / mean for r in rel]
    return n


def p3(base, n):
    d = base / "project" / "P3_work-project_energy-audit-textile-dyeing-mill-steam-system"
    d.mkdir(parents=True, exist_ok=True)
    b, tu, af = n["before"], n["tuned"], n["after"]
    p_loss = d / "fig_boiler_heat_loss_breakdown_before_and_after_tuning_and_economizer.png"
    cats = ["Dry flue gas", "Hydrogen in fuel", "Moisture in air", "Radiation", "Unburnt (CO, soot)"]
    lib.bars(p_loss, "Boiler heat losses (percent of fuel GCV): before and after", "Loss (percent of GCV)", cats,
             [("Before", [round(b[k], 2) for k in ("l1", "l2", "l4", "rad", "unb")], lib.RED),
              ("After", [round(af[k], 2) for k in ("l1", "l2", "l4", "rad", "unb")], lib.GREEN)])
    p_cr = d / "fig_condensate_return_percent_vs_boiler_feed_water_temperature.png"
    feed = n["ms0"] * (1 + n["bd0"])
    rr = [i * 5 for i in range(0, 21)]
    tt = [(r / 100 * n["ms0"] * 85 + (feed - r / 100 * n["ms0"]) * 28) / feed for r in rr]
    lib.plot_xy(p_cr, "Feed tank temperature against condensate return", "Condensate returned (percent of steam generated)",
                "Feed tank temperature (deg C)", [dict(label="Condensate + make-up mix", x=rr, y=tt, color=lib.NAVY)],
                xlim=(0, 100), ylim=(0, 95), vlines=(30, 75))
    p_sd = d / "fig_steam_demand_profile_dyeing_mill_24_hours.png"
    hrs = list(range(24))
    lib.plot_xy(p_sd, "Steam demand over 24 hours (from logged fuel flow, baseline)", "Hour of the day", "Steam (kg/h)",
                [dict(label="Steam generated", x=hrs, y=n["prof"], color=lib.NAVY), dict(x=hrs, y=n["prof"], color=lib.NAVY, points=True)],
                xlim=(0, 23), ylim=(0, 9500), hlines=(8000,))
    p_pb = d / "fig_energy_savings_cumulative_payback_months.png"
    ms_ = list(range(0, 31, 3))
    lib.plot_xy(p_pb, "Cumulative savings against investment", "Months after commissioning", "Sample Currency (SC)",
                [dict(label="Cumulative savings", x=ms_, y=[n["total_sc"] / 12 * m for m in ms_], color=lib.NAVY),
                 dict(label=f"Investment {n['capex']:,}", x=[0, 30], y=[n["capex"]] * 2, color=lib.RED, dash=True)], xlim=(0, 30),
                vlines=(n["payback_m"],))
    p_fl = d / "fig_blowdown_flash_vessel_and_make_up_water_heat_exchanger_schematic.png"
    lib.blocks(p_fl, "Blowdown heat recovery: flash vessel and make-up water heat exchanger",
               {"bo": (30, 60, 220, 90, "Boiler 8 TPH\ncontinuous blowdown\n2.5 percent, 184 deg C"), "fv": (400, 60, 200, 90, "Flash vessel\n1.3 bar(a)"),
                "ft": (740, 60, 230, 90, "Feed tank\nflash steam condenses\nin the tank"), "hx": (400, 240, 200, 90, "Plate heat exchanger\nheats make-up water"),
                "mu": (30, 240, 220, 80, "Softened make-up\nwater 28 deg C"), "dr": (740, 240, 230, 80, "Drain at 45 deg C")},
               [("bo", "fv", "blowdown"), ("fv", "ft", "steam"), ("fv", "hx", "hot liquid"), ("mu", "hx", "cold"), ("hx", "dr", "cooled")],
               size=(1000, 380))
    loss_rows = [(lab, f"{b[k]:.2f}", f"{tu[k]:.2f}", f"{af[k]:.2f}") for lab, k in
                 (("Dry flue gas loss", "l1"), ("Loss due to hydrogen in fuel", "l2"), ("Loss due to moisture in air", "l4"),
                  ("Radiation and convection (ABMA-type chart)", "rad"), ("Unburnt in flue gas and ash", "unb"))]
    loss_rows += [("Total losses", f"{b['tot']:.2f}", f"{tu['tot']:.2f}", f"{af['tot']:.2f}"), ("Boiler efficiency (percent of GCV)", f"{b['eta']:.1f}", f"{tu['eta']:.1f}", f"{af['eta']:.1f}"),
                  ("Excess oxygen in dry flue gas (percent)", f"{b['o2']:.1f}", f"{tu['o2']:.1f}", f"{af['o2']:.1f}"),
                  ("Excess air (percent)", f"{b['ea']:.1f}", f"{tu['ea']:.1f}", f"{af['ea']:.1f}"),
                  ("Exit gas temperature (deg C)", f"{b['tg']:.0f}", f"{tu['tg']:.0f}", f"{af['tg']:.0f}")]
    stage_rows, prev = [], None
    for lab, f_ in n["stages"]:
        stage_rows.append((lab, f"{f_:.1f}", "-" if prev is None else f"{prev - f_:.1f}"))
        prev = f_
    stage_rows.append(("Total saving", f"{n['F1']:.1f}", f"{n['fuel_save']:.1f} ({n['fuel_save_pct']:.1f} percent)"))
    cost_rows = [(a, f"{c:,}") for a, c in n["cost"]] + [("Total investment", f"{n['capex']:,}")]
    sav_rows = [("Fuel oil saved", f"{n['fuel_save']:.1f} kg/h x {n['hours']:,} h = {n['fuel_t_year']:,.0f} t/year", f"{n['fuel_sc']:,.0f}"),
                ("Make-up water and softening saved", f"{n['water_save_m3']:,.0f} m3/year at 1.5 SC/m3", f"{n['water_sc']:,.0f}"),
                ("Extra pump electricity", f"3.7 kW x {n['hours']:,} h at 0.11 SC/kWh", f"-{n['pump_sc']:,.0f}"),
                ("Net saving per year", "", f"{n['total_sc']:,.0f}")]
    blocks = [
        ("h1", "1. Summary"),
        f"The steam system of the Lakeside Textile Dyeing Mill was audited and improved by Summit Energy Consultants. The mill runs an "
        f"8 TPH three-pass fire-tube boiler on furnace oil at 10 bar(g). The baseline boiler efficiency by the indirect (heat loss) method was "
        f"{b['eta']:.1f} percent. After trimming the excess oxygen from 7.5 to 4 percent, adding an economizer (exit gas 240 to 170 deg C), raising "
        f"the condensate return from 30 to 75 percent, recovering blowdown heat and repairing traps, the efficiency was {af['eta']:.1f} percent and the fuel use fell from "
        f"{n['F0']:.0f} to {n['F1']:.0f} kg/h ({n['fuel_save_pct']:.1f} percent). The investment of {n['capex']:,} SC pays back in "
        f"{n['payback_m']:.0f} months.",
        ("h1", "2. Background"),
        "The mill dyes and finishes cotton fabric in jet dyeing machines and stenters that use steam for process heating. The boiler "
        "supplies saturated steam at 10 bar(g). The mill's fuel bill had risen and the management asked Summit Energy Consultants for an energy "
        "audit of the steam system with a ranked list of measures and their payback. The project followed ISO 50002 for the audit "
        "and is the first step of an energy management system as in ISO 50001.",
        ("h1", "3. Objectives"),
        ("b", ["Main objective: to measure the efficiency of the steam system of the mill and to reduce its fuel consumption by a documented, "
               "verified amount.",
               "To find the losses in the boiler, the condensate system, the blowdown, the steam traps and the insulation by measurement.",
               "To design and specify the measures and to estimate their cost and payback.",
               "To verify the result by a repeat test after the work."]),
        ("h1", "4. Scope, team and schedule"),
        "The scope was the boiler house, the steam distribution, the condensate return and the feed water system. The electrical "
        "system and the dyeing process were outside it. The team of four worked from 5 December 2022 to 28 April 2023 (about 5 months).",
        ("t", "Team roles", ["Member", "Responsibility"],
         [(NAME + ", Energy Engineer", "Lead energy engineer: audit plan, boiler and steam balance, flue gas test, trap survey, measure design, report"),
          ("Hannah Gridley", "Boiler and combustion engineer: burner tuning, economizer specification"),
          ("Omar Voltwright", "Instrumentation: data loggers, steam meter relocation, conductivity monitor"),
          ("Priyanka Datafield", "Analysis and economics: cost, savings and report layout")], [5.5, 10.0]),
        "Key dates: kick-off meeting 5 December 2022; loggers installed 12 December; baseline combustion test 14 December; trap survey "
        "19 to 23 December; draft report reviewed by the Managing Director, Mr. Desmond Sampleford, 31 January 2023; work carried out "
        "March 2023; verification test 18 April 2023; final report 28 April 2023.",
        ("h1", "5. Inputs, equipment and conditions"),
        ("t", "Inputs and the instruments used", ["Item", "Value or instrument"],
         [("Boiler", "8 TPH three-pass fire-tube, 10.5 bar(g) design, furnace oil burner, no economizer"),
          ("Fuel", "furnace oil: C 85.0, H 11.8, S 2.8, N 0.3, O 0.1 percent by mass; GCV 43,000 kJ/kg (supplier certificate)"),
          ("Boiler water", "TDS target 3,000 ppm; blowdown 6.5 percent of steam before the project"),
          ("Feed water system", "open feed tank 3.2 m x 1.5 m; 30 percent condensate return at 85 deg C; make-up 28 deg C"),
          ("Instruments", "portable flue gas analyser (O2, CO, temperature), clamp-on power logger, thermal imaging camera, "
                         "throttling calorimeter, ultrasonic flow meter, temperature and fuel flow data loggers"),
          ("Operating hours", f"{n['hours']:,} hours a year; furnace oil 0.62 SC per kg")], [3.5, 12.0]),
        ("h1", "6. Methods and calculations"),
        f"The boiler efficiency was found by the heat loss method of ASME PTC 4. The theoretical air is 11.6 C + 34.8 (H - O/8) + 4.35 S = {A_TH:.2f} kg per kg of "
        f"fuel. With excess oxygen of 7.5 percent in the dry flue gas the excess air is 7.5 / (21 - 7.5) = {b['ea']:.1f} percent, the actual air {b['a_act']:.2f} kg/kg, and "
        f"the dry flue gas {b['m_dg']:.2f} kg/kg. The dry flue gas loss is m x cp x (Tg - Ta) / GCV = {b['m_dg']:.2f} x 1.01 x (240 - 30) / 43,000 = "
        f"{b['l1']:.2f} percent. A Siegert-type check, qA = (Tg - Ta) (0.68 / (21 - O2) + 0.007) = {n['siegert']:.1f} percent on the net basis, corresponds to "
        f"{n['siegert'] / (GCV / n['ncv']):.1f} percent on the gross basis, within {abs(n['siegert'] / (GCV / n['ncv']) / b['l1'] - 1) * 100:.0f} percent of the calculation. "
        f"The loss due to hydrogen is 9 H (2,442 + 1.88 (Tg - Ta)) / GCV = {b['l2']:.2f} percent. The other losses are in Table 3.",
        ("t", "Boiler losses by the indirect method (percent of GCV)", ["Item", "Before", "After O2 trim", "After economizer"], loss_rows, [6.0, 2.2, 2.6, 3.0]),
        ("fig", str(p_loss), "Boiler heat losses before and after: the dry flue gas loss fell from 10.76 to 5.69 percent.",
         "Bar chart comparing dry flue gas, hydrogen, moisture, radiation and unburnt losses before and after the improvements"),
        ("h1", "7. Condensate, blowdown, traps and insulation"),
        f"Condensate return. Only 30 percent of the steam came back, so the feed tank was at {n['t_feed0']:.1f} deg C and make-up water was "
        f"{n['mu0'] / 1000:.2f} t/h. The new condensate return system lifts the return to 75 percent and the feed tank to {n['t_feed_c']:.1f} deg C (Figure 2).",
        ("fig", str(p_cr), "Feed tank temperature against condensate return; the vertical lines mark 30 percent before and 75 percent after.",
         "Line graph of feed tank temperature rising with condensate return percentage with markers at 30 and 75 percent"),
        f"Blowdown. With the condensate return at 75 percent the feed water has less dissolved solids and the blowdown can be cut from 6.5 to 2.5 percent "
        f"({n['bw']:.0f} kg/h) with continuous conductivity control. A flash vessel at 1.3 bar(a) turns {n['flash_pct']:.1f} percent of the blowdown into "
        f"{n['m_fl']:.0f} kg/h of flash steam for the feed tank, and the hot liquid heats the make-up water in a plate heat exchanger and leaves at 45 deg C. "
        f"The heat recovered is {n['q_recov']:.0f} kW.",
        f"Steam traps and insulation. Of {n['traps']} traps surveyed with an ultrasonic tester and a thermal imaging camera, {n['failed']} had failed open and "
        f"{n['blocked']} were blocked. At about {n['leak_each']} kg/h per failed trap (from the orifice size and pressure) the leakage was "
        f"{n['leak0']:.0f} kg/h, {100 * n['leak0'] / n['ms0']:.1f} percent of the steam. {n['failed'] + n['blocked']} traps were replaced. Bare valves and flanges of "
        f"24 m2 at 150 deg C lost {n['ins_kw0']:.0f} kW; insulation jackets cut this by 85 percent.",
        ("fig", str(p_sd), "Steam demand over 24 hours, reconstructed from the logged fuel flow; the dashed line is the boiler rating of 8,000 kg/h.",
         "Line graph of hourly steam demand with two peaks in the morning and afternoon, below the 8000 kg per hour boiler rating"),
        ("h1", "8. Results"),
        ("t", "Fuel use after each measure (same steam demand)", ["Step", "Fuel (kg/h)", "Saving (kg/h)"], stage_rows, [10.5, 2.4, 3.6]),
        ("t", "Annual savings", ["Item", "Basis", "SC per year"], sav_rows, [5.0, 7.5, 3.0]),
        ("t", "Investment (SC)", ["Item", "Cost (SC)"], cost_rows, [12.5, 3.0]),
        f"The net saving is {n['total_sc']:,.0f} SC a year. The simple payback is {n['capex']:,} / ({n['total_sc']:,.0f} / 12) = {n['payback_m']:.1f} months. The repeat "
        f"test of 18 April 2023 gave O2 4.0 percent, exit gas 170 deg C and an efficiency of {af['eta']:.1f} percent.",
        ("fig", str(p_pb), "Cumulative savings against the investment; the vertical line marks the payback month.",
         "Line graph of cumulative savings rising above the investment line at about 15 months"),
        ("h1", "9. Technical problems and solutions"),
        ("n", [f"Steam flow meter inconsistent with the fuel balance. The steam meter read {n['meter']:,.0f} kg/h, which is {n['meter_diff']:.1f} percent below "
               f"the {n['ms0']:,.0f} kg/h calculated from the fuel and the efficiency, and it gave an apparent efficiency of only {n['eta_direct']:.0f} percent against "
               f"{b['eta']:.1f} percent by the indirect method. A baseline built on this meter would have hidden the real losses. The meter was suspected "
               f"because of wet steam and no straight pipe run. A throttling calorimeter gave a throttled temperature of {n['t2_0']:.1f} deg C and a dryness of {n['x0']:.3f}, "
               f"which explains only {100 * (1 - n['wet_factor']):.1f} percent; the rest came from the meter, which sat 2 pipe diameters behind a valve against 15 required by "
               f"its manual. The steam flow was therefore cross-checked by feed water: the feed tank level fell by {n['tank_dh'] * 1000:.0f} mm in 30 minutes with the make-up "
               f"and return valves closed, which gives {n['m_fw']:,.0f} kg/h of feed water and {n['ms_fw']:,.0f} kg/h of steam after the blowdown, "
               f"{abs(n['fw_diff']):.1f} percent from the fuel balance. The meter was moved to a straight run of 15 diameters upstream and 5 downstream with a steam "
               f"separator in front, dryness rose to {n['x1']:.3f} ({n['t2_1']:.1f} deg C throttled) and the new reading was {abs(n['meter_new_diff']):.1f} percent from the fuel balance.",
               f"Condensate contamination risk from the dye house. Returning more condensate carries a risk that a leaking coil of a jet dyeing machine puts "
               f"dye and salts into the boiler feed water, which would cause foaming and carry-over and stain the fabric. The risk was found when "
               f"the condensate of the dye house lines was sampled, and the conductivity of the clean lines was below 10 uS/cm. A conductivity sensor on the return "
               f"header with a set point of {n['cond_set']} uS/cm and a three-way dump valve to the drain was installed. In the first three weeks the monitor "
               f"caught one event, a leaking coil on dyeing machine 5 with {n['cond_event']} uS/cm; the valve diverted the flow within seconds, the coil was repaired, "
               "and the boiler water conductivity did not change."]),
        ("h1", "10. Own creative idea: blowdown flash vessel with heat exchanger for the make-up water"),
        f"The blowdown left the boiler at 184 deg C and was run to the drain, wasting its heat and needing cold water to cool it. I proposed a flash "
        f"vessel at 1.3 bar(a), which sends {n['m_fl']:.0f} kg/h of flash steam to the feed tank, and a plate heat exchanger that uses the remaining hot "
        f"liquid ({n['q_hx']:.1f} kW) to preheat the make-up water. Together they recover {n['q_recov']:.0f} kW, which equals {n['q_recov_save_kg']:.1f} kg/h of fuel. This is better than "
        "sending the blowdown to the drain because the heat is reused, the drain water leaves at 45 deg C, and no cooling water is needed.",
        ("fig", str(p_fl), "Blowdown heat recovery: flash vessel, feed tank and make-up water heat exchanger.",
         "Block diagram of boiler blowdown to flash vessel, flash steam to feed tank and hot liquid through a plate heat exchanger to heat make-up water"),
        ("h1", "11. Individual contribution (my part)"),
        "As the lead energy engineer I planned the audit and the measurement list, and I carried out the flue gas tests and the steam balance by hand "
        "calculation and Microsoft Excel. I did the throttling calorimeter test, found the meter error and designed the feed tank cross-check. I "
        "ran the steam trap survey with the ultrasonic tester, calculated the losses and set the target excess oxygen with Hannah Gridley during "
        "the burner tuning. I specified the economizer, the condensate return pumps, the flash vessel and the dump valve scheme, wrote the technical "
        "specifications for the mill's contractors, supervised the installation and commissioning, and wrote sections 1 to 10 of the report. "
        "Omar Voltwright installed the loggers and the conductivity monitor, and Priyanka Datafield checked the cost data.",
        ("h1", "12. Team management and review"),
        "I assigned the tasks to the three members at the kick-off meeting and kept them in a shared task list with owners and dates. We held a weekly "
        "team meeting of 30 minutes on Monday and a site meeting every second week with the mill's maintenance head, Mr. Tariq Gearwell, to agree "
        "the shutdown windows and to give him the findings. The boiler operator, Mr. Eli Boilerman, supported the tests. I reviewed the drafts of "
        "the other members, and the Managing Director of Summit Energy Consultants reviewed the report before it went to the mill's management on 28 April 2023.",
        ("h1", "13. Codes and standards used"),
        ("b", ["ASME PTC 4 (fired steam generators): the heat loss method for the boiler efficiency and the test conditions of the combustion test.",
               "ISO 50002 (energy audits): the audit steps, the data collection and the way the savings were ranked.",
               "ISO 50001 (energy management systems): the baseline and the performance indicator (kg of fuel per tonne of steam) handed to the mill."]),
        ("h1", "14. Conclusion and what I learned"),
        f"The audit found {n['fuel_save_pct']:.1f} percent of the fuel in the steam system and the measures were verified in April 2023. I learned "
        "to distrust a single instrument until it is cross-checked by a second method, to include the risk of the process side (the dye house) in an "
        "energy measure, and to lead a small consulting team to a fixed date.",
    ]
    pdf = lib.Pdf(footer="Energy audit report - synthetic test document (invented client)")
    pdf.para(T3.upper(), 14, True)
    for m_ in ["Consulting project of Summit Energy Consultants Pvt. Ltd., Marlow Bay, Sampleland (current employer)",
               "Client: Lakeside Textile Dyeing Mill (Pvt.) Ltd., Marlow Bay Industrial Zone, Marlow Bay, Sampleland",
               f"Team: {NAME} (lead energy engineer), Hannah Gridley, Omar Voltwright, Priyanka Datafield (4 engineers). Reviewed by Mr. Desmond Sampleford, Managing Director",
               "Duration: 5 December 2022 to 28 April 2023 (about 5 months)"]:
        pdf.para(m_, 9.5, gap=1)
    pdf.y -= 8
    pdf.report(blocks)
    pdf.save(d / "P3_energy_audit_report_textile_dyeing_mill_steam_system.pdf")
    o2b, tgb = [7.3, 7.7, 7.5, 7.4, 7.6, 7.5], [238, 242, 240, 241, 239, 240]
    o2a, tga = [4.1, 3.9, 4.0, 4.0, 4.1, 3.9], [169, 171, 170, 170, 172, 168]
    log = ["BOILER TEST DATA - Lakeside Textile Dyeing Mill, 8 TPH boiler (invented data, synthetic test document)",
           "Tested by Test Client Charlie and Hannah Gridley (Summit Energy Consultants). Boiler operator: Mr. Eli Boilerman.", "",
           "A. BASELINE COMBUSTION TEST, 14 December 2022, 6 hours at steady load, ambient 30 C",
           "Time   O2 (%)   Exit gas (C)", "-" * 30]
    log += [f"{9 + i * 1:02d}:00  {a:6.1f}   {t:8d}" for i, (a, t) in enumerate(zip(o2b, tgb))]
    log += [f"Mean:  {sum(o2b) / 6:6.1f}   {sum(tgb) / 6:8.0f}", f"Fuel flow (oil meter, checked by day tank dips): 2,580 kg in 6 h = {n['F0']:.0f} kg/h",
            "Fuel: furnace oil, GCV 43,000 kJ/kg, ultimate analysis C 85.0 H 11.8 S 2.8 N 0.3 O 0.1 percent",
            f"Efficiency by the indirect method: {b['eta']:.1f} percent. Steam from the fuel balance: {n['ms0']:,.0f} kg/h.", "",
            "B. STEAM METER CHECK, 15 December 2022",
            f"Steam meter reading: {n['meter']:,.0f} kg/h ({n['meter_diff']:.1f} percent below the fuel balance). Meter 2 pipe diameters downstream of a gate valve.",
            f"Throttling calorimeter: steam 11 bar(a) throttled to 1 bar(a), throttled temperature {n['t2_0']:.1f} C -> dryness {n['x0']:.3f}",
            f"Feed tank level test, 30 minutes, make-up and return closed: tank 3.2 m x 1.5 m, level drop {n['tank_dh'] * 1000:.0f} mm -> "
            f"{n['m_fw']:,.0f} kg/h feed water -> {n['ms_fw']:,.0f} kg/h steam ({abs(n['fw_diff']):.1f} percent from the fuel balance)", "",
            "C. STEAM TRAP SURVEY, 19 to 23 December 2022",
            f"{n['traps']} traps tested: {n['traps'] - n['failed'] - n['blocked']} working, {n['failed']} failed open, {n['blocked']} blocked or cold. "
            f"Estimated leakage {n['leak0']:.0f} kg/h.", "",
            "D. VERIFICATION TEST, 18 April 2023, after tuning, economizer, condensate return and trap repair",
            "Time   O2 (%)   Exit gas (C)", "-" * 30]
    log += [f"{9 + i * 1:02d}:00  {a:6.1f}   {t:8d}" for i, (a, t) in enumerate(zip(o2a, tga))]
    log += [f"Mean:  {sum(o2a) / 6:6.1f}   {sum(tga) / 6:8.0f}", f"Efficiency by the indirect method: {af['eta']:.1f} percent.",
            f"New steam meter (15 D straight run, separator): {n['meter_new']:,.0f} kg/h against {n['ms1']:,.0f} kg/h from the fuel balance ({abs(n['meter_new_diff']):.1f} percent). "
            f"Dryness {n['x1']:.3f} (throttled temperature {n['t2_1']:.1f} C).",
            f"Condensate return conductivity trip set point: {n['cond_set']} uS/cm. Event on 6 April 2023: {n['cond_event']} uS/cm on the line of dyeing machine 5, diverted to drain."]
    (d / "P3_boiler_test_data_log.txt").write_text("\n".join(log) + "\n", encoding="ascii")
    return n


# ================================================================= documents
def _letters(tmp):
    l1 = dict(employer=E1, address="Power Station Road, Eastgate, Sampleland", tagline="60 MW Thermal Power Station - Human Resources Department",
              date="18 August 2020", ref="ETPC/HR/EXP/2020/0173", subject=f"Experience certificate - {NAME}",
              intro=f"This is to certify that {NAME} was employed by {E1} as {E1_TITLE} on a full time basis at our 60 MW coal and oil-fired "
                    "thermal power station at Eastgate.",
              period_line="Period of employment: from 7 August 2017 to 31 July 2020 (the employee has left the company).",
              pay_line="Monthly gross salary at the end of the employment: SC 1,850 (Sample Currency), full time (48 hours per week).",
              duties=["Planned and supervised preventive and breakdown maintenance of the two coal and oil-fired boilers (2 x 30 MW), including tube leak repair, soot blowers and economizer work.",
                      "Planned turbine overhauls and carried out bearing inspection, alignment and vibration monitoring of the two steam turbine-generator sets.",
                      "Calculated boiler efficiency and heat rate from monthly performance tests and reported the deviations to the plant manager.",
                      "Investigated forced outages by root cause analysis (boiler tube failures, feed pump seal leaks) and wrote corrective action reports.",
                      "Prepared maintenance schedules, job cards and spare part lists and led a team of 14 technicians.",
                      "Supervised the replacement of a feed water heater and the upgrade of the cooling tower fill, and checked the work against drawings and test records."],
              closing="The work of the employee was satisfactory and we wish success for the future. This letter is issued on the request of the employee and carries the company stamp and the signature of the undersigned.",
              signer="Ms. Alma Fictionova", position="Station HR Manager", email="alma.fictionova@eastgate-thermal.example", phone="+00 555 2210",
              stamp=True, stamp_lines=["EASTGATE POWER", "COMPANY LTD.", "HR DEPARTMENT"], seed="eastgate", extra=[])
    l2 = dict(employer=E2, address="14 Harbour Lane, Marlow Bay, Sampleland", tagline="Industrial energy audits, steam and thermal systems",
              date="20 November 2026", ref="SEC/MD/EMP/2026/041", subject=f"Employment certificate - {NAME}",
              intro=f"This is to certify that {NAME} is currently employed by {E2} as Energy Engineer on a full time basis at our office in Marlow Bay.",
              period_line="Period of employment: from 5 September 2022 to date (still employed, continuing).",
              pay_line="Monthly gross salary: SC 3,120 (Sample Currency), full time (40 hours per week).",
              duties=["Carries out energy audits of industrial plants (boilers, steam and condensate systems, compressed air, chillers) using logged data and portable instruments.",
                      "Prepares heat and mass balances and boiler efficiency calculations by the indirect method (ASME PTC 4) and estimates the savings and the payback of each measure.",
                      "Leads the energy engineering work of consultant teams of three to four engineers and holds site meetings with the clients' maintenance managers.",
                      "Designs heat recovery measures (economizers, blowdown flash vessels, condensate return) and prepares the specifications for the contractors.",
                      "Installs data loggers and cross-checks flow meters by independent calculations (fuel, feed water, tank level).",
                      "Writes the audit reports, which are reviewed by the Managing Director, and presents the findings to the clients' management.",
                      "Guides two junior engineers on boiler testing and report writing."],
              closing="This letter is issued on the request of the employee and carries the company stamp and the signature of the undersigned.",
              signer="Mr. Desmond Sampleford", position="Managing Director", email="d.sampleford@summit-energy.example", phone="+00 555 7740",
              stamp=True, stamp_lines=["SUMMIT ENERGY", "CONSULTANTS", "MARLOW BAY"], seed="summit", extra=[])
    return l1, l2


def _cv(tr):
    return dict(
        name=NAME, contact=["charlie.test@sample-mail.example", "+00 555 0303", "Marlow Bay, Sampleland"],
        summary="Mechanical engineer with a bachelor's degree in mechanical engineering and a master's degree in thermal and energy systems. "
                "Three years of boiler and turbine maintenance in a thermal power station, and an energy engineer in an industrial energy "
                "consultancy since 2022. Research experience in CFD and heat exchanger testing; design experience in waste heat recovery.",
        education=[(f"{PROG_B}, {UNI_B}, 2013 - 2017", f"Eight semesters, cumulative GPA {tr['B']['cgpa']:.2f} / 4.00. Final year project: design of a waste heat recovery unit (team of three)."),
                   (f"{PROG_M}, {UNI_M}, 2020 - 2022", f"Four semesters, cumulative GPA {tr['M']['cgpa']:.2f} / 4.00. Research thesis: twisted-tape inserts, CFD and experiment (individual).")],
        employment=[
            (E1_TITLE, E1, "Eastgate, Sampleland", "7 August 2017 - 31 July 2020 (full time)",
             ["Planned and supervised preventive and breakdown maintenance of two coal and oil-fired boilers (2 x 30 MW) at a 60 MW thermal power station.",
              "Planned turbine overhauls and carried out bearing inspection, alignment and vibration monitoring of two steam turbine-generator sets.",
              "Calculated boiler efficiency and heat rate from monthly performance tests and reported the deviations.",
              "Investigated forced outages by root cause analysis and wrote corrective action reports.",
              "Prepared maintenance schedules, job cards and spare part lists and led a team of 14 technicians.",
              "Supervised the replacement of a feed water heater and the upgrade of the cooling tower fill."]),
            (E2_TITLE, E2, "Marlow Bay, Sampleland", "5 September 2022 - present (full time)",
             ["Carry out energy audits of industrial plants (boilers, steam and condensate systems, compressed air, chillers) using logged data and portable instruments.",
              "Prepare heat and mass balances and boiler efficiency calculations by the indirect method (ASME PTC 4) and estimate savings and payback.",
              "Lead the energy engineering work of consultant teams of three to four engineers and hold site meetings with the clients' maintenance managers.",
              "Design heat recovery measures (economizers, blowdown flash vessels, condensate return) and prepare specifications for contractors.",
              "Install data loggers and cross-check flow meters by independent calculations (fuel, feed water, tank level).",
              "Write audit reports reviewed by the Managing Director and present the findings to the clients' management.",
              "Guide two junior engineers on boiler testing and report writing."])],
        projects=[(T1, "Master's thesis (individual, supervisor and co-supervisor, August 2021 to July 2022). Built a double-pipe test rig, "
                       "ran an ANSYS Fluent CFD study with a periodic single-pitch model, validated it and compared three twist ratios."),
                  (T2, "Bachelor final year project (team of three, thermal design lead, August 2016 to May 2017). Sized a finned-tube unit, "
                       "solved a pressure drop and an acid dew point problem and designed a bypass damper control."),
                  (T3, "Consulting project at Summit Energy Consultants (team of four, lead energy engineer, December 2022 to April 2023). "
                       "Audited the steam system and verified a fuel saving.")],
        software=["ANSYS Fluent", "ANSYS Meshing", "SolidWorks", "AutoCAD", "MATLAB", "Microsoft Excel", "Microsoft Project"],
        skills=["Heat exchanger design and testing", "Computational fluid dynamics", "Boiler and steam system efficiency", "Energy auditing",
                "Turbine and boiler maintenance planning", "Uncertainty analysis", "Technical report writing", "Team leadership"],
        extra=[("Short courses", ["Boiler operation and safety, 3 days, Eastgate Training Centre.", "Energy auditing fundamentals, 5 days, Sampleland Energy Institute."])],
        languages=["English (fluent)", "National language of Sampleland (native)"])


def build(root):
    base = Path(root) / FOLDER
    if base.exists():
        shutil.rmtree(base)
    for sub in ("transcript", "resume", "letter", "project"):
        (base / sub).mkdir(parents=True)
    tr = {}
    for key, fname in (("B", "C_transcript_Bachelor_Granite-Peak-Technical-University.pdf"), ("M", "C_transcript_Master_Harborview-University.pdf")):
        t = dict(TRANSCRIPTS[key])
        t["semesters"] = {k: (t["periods"][k], t["curr"][k]) for k in t["curr"]}
        tr[key] = lib.transcript_pdf(base / "transcript" / fname, t)
    lib.cv_docx(base / "resume" / "C_resume_Test-Client-Charlie.docx", _cv(tr))
    l1, l2 = _letters(None)
    with tempfile.TemporaryDirectory() as tmp:
        lib.letter_docx(base / "letter" / "C_letter_Eastgate-Thermal-Power_experience-certificate.docx", l1, tmp)
        lib.letter_pdf(base / "letter" / "C_letter_Summit-Energy-Consultants_current-employment.pdf", l2, tmp)
    n1 = p1_numbers()
    i1 = p1(base, n1)
    n2 = p2_numbers()
    p2(base, n2)
    n3 = p3_numbers()
    p3(base, n3)
    (base / "details_box.txt").write_text(
        "Details for the 'details' box of the New report screen (client code SAMPLE-C):\n\n"
        "Target occupation: Mechanical Engineer. I hold a bachelor (2013-2017) and a master's degree (2020-2022) and I have worked for two "
        "employers. My three projects come from three different sources. Project 1 is my master's thesis (twisted-tape heat transfer, CFD "
        "and experiment); I did it alone with a supervisor, a co-supervisor and a laboratory technician. Project 2 is my bachelor final year "
        "project (waste heat recovery unit for a diesel generator); it was a team of 3 and I was the thermal design lead. Project 3 is "
        "an energy audit of a textile dyeing mill that I did at my current job, Summit Energy Consultants; it was a team of 4 and I was the lead "
        "energy engineer. In every project I did the calculations, tests and design decisions written as my own part; the teammates, the "
        "technician and the mill staff did the drawings, costs, machine building and loggers that are named in the reports.\n", encoding="ascii")
    (base / "ABOUT.md").write_text(_about(tr, n1, i1, n2, n3), encoding="ascii")
    return base


def expected_profile():
    def edu(key):
        t = TRANSCRIPTS[key]
        subs = []
        for k, courses in t["curr"].items():
            gs = lib.grades_for(f"{t['seed']}-{k}", len(courses))
            subs += [{"semester": k, "name": nm, "credit": str(cr), "grade": g} for (nm, cr), g in zip(courses, gs)]
        return {"university": t["uni"], "level": t["level"].lower(), "faculty": t["faculty"], "program": t["program"],
                "start_year": t["start_year"], "end_year": t["end_year"], "total_semesters": len(t["curr"]),
                "credit_hours": str(sum(cr for c in t["curr"].values() for _, cr in c)), "subjects": subs}
    chk = {k: True for k in ("letterhead", "employment_type", "pay_rate", "period", "job_title", "signature_contact", "stamp", "issue_date", "five_duties")}
    l1, l2 = _letters(None)
    cv = _cv({"B": {"cgpa": 0}, "M": {"cgpa": 0}})
    return {"education": [edu("B"), edu("M")],
            "cv": {"employment": [{"employer": E1, "title": E1_TITLE, "start": "2017-08", "end": "2020-07", "duties": cv["employment"][0][4]},
                                  {"employer": E2, "title": E2_TITLE, "start": "2022-09", "end": "present", "duties": cv["employment"][1][4]}],
                   "education_claimed": [cv["education"][0][0], cv["education"][1][0]]},
            "letters": [{"type": "reference", "employer": E1, "start": "2017-08-07", "end": "2020-07-31", "job_title": E1_TITLE,
                         "duties_count": len(l1["duties"]), "checklist": dict(chk)},
                        {"type": "reference", "employer": E2, "start": "2022-09-05", "end": "present", "job_title": E2_TITLE,
                         "duties_count": len(l2["duties"]), "checklist": dict(chk)}]}


def _about(tr, n1, i1, n2, n3):
    fin, first = n2["final"], n2["first"]
    pl = n2["pl"]
    return f"""# Client C - {NAME} (code {CODE})
**Type:** MIXED. Bachelor + master's (TWO transcripts), a master's research thesis, a bachelor final-year design project and a current work
project; two employers and two letters (one for the current job, end date "present"). All people, firms, places and numbers are invented.

## What is in this folder (4 upload slots)
| Slot | File | Notes |
|---|---|---|
| Transcript 1 | `transcript/C_transcript_Bachelor_Granite-Peak-Technical-University.pdf` | {UNI_B}, {PROG_B}, 2013-2017, 8 semesters, {tr['B']['credits']} credit hours, CGPA {tr['B']['cgpa']:.2f}, student ID GPT-13-0861. Text layer. |
| Transcript 2 | `transcript/C_transcript_Master_Harborview-University.pdf` | {UNI_M}, {PROG_M}, Aug 2020 - Jul 2022, 4 semesters, {tr['M']['credits']} credit hours, CGPA {tr['M']['cgpa']:.2f}, student ID HBU-20-0112. Text layer. |
| Resume | `resume/C_resume_Test-Client-Charlie.docx` | Two education lines (one per transcript, no school lines). Two jobs, one entry each: {E1} (7 Aug 2017 - 31 Jul 2020) and {E2} (5 Sep 2022 - present). |
| Letter 1 | `letter/C_letter_Eastgate-Thermal-Power_experience-certificate.docx` | {E1}; 7 Aug 2017 - 31 Jul 2020; issued 18 Aug 2020; signed by Ms. Alma Fictionova, Station HR Manager. Complete (9 of 9 checks, 6 duties). |
| Letter 2 | `letter/C_letter_Summit-Energy-Consultants_current-employment.pdf` | {E2}; 5 Sep 2022 to date (still employed); issued 20 Nov 2026; signed by Mr. Desmond Sampleford, Managing Director. Complete (9 of 9 checks, 7 duties). Stamp and signature are pictures. |
| Project | `project/P1...`, `P2...`, `P3...` | One folder per project: a report, PNG figures (also embedded in the report) and a supporting file. |
| Details box | `details_box.txt` | Paste into the details box. |

## Expected projects (3 real projects from 3 sources, so no transcript-only filler)
Last 3 semesters of EACH transcript come first: bachelor = 6, 7, 8; master = 2, 3, 4.
| CE | Project | Kind / scope / solo | Source type | Linked transcript subject |
|---|---|---|---|---|
| 1 | Master's thesis: twisted-tape inserts, CFD + rig ({T1}) | research / LARGE / solo with supervisor, co-supervisor and lab technician | academic - master | Thesis II (sem 4) and Thesis I (sem 3) of the master transcript (both in its last 3 semesters) |
| 2 | Waste heat recovery unit for a 500 kVA diesel generator | design / medium / team of 3 (client = thermal design lead) | academic - bachelor | Project II (Final Year Project) (sem 8) of the bachelor transcript (last 3: 6, 7, 8) |
| 3 | Energy audit and steam system improvement, textile dyeing mill | other (audit and analysis) / medium / team of 4 (client = lead energy engineer) | work - current job at {E2} | none (work project; Letter 2 is the employer letter) |
Employment 1 ({E1}) has a complete letter but no project in this client's files, so the app only checks that letter; it must not invent a work CE from it.

## Key facts to check that the drafts never invent or change
**P1 thesis** (PDF + TXT data log, 2 Aug 2021 - 8 Jul 2022, 11 months, {UNI_M}, Harborview; supervisor Prof. Henrik Samplewood, co-supervisor Dr. Priya Mockfield, technician Mr. Tobias Rigman):
copper tube 19 mm ID, 1.5 m test length, water, Re 5,000-20,000, twist ratio y = 3, 4, 5 (tape 18.8 mm x 0.8 mm aluminium, H = 56.4, 75.2, 94.0 mm);
Dittus-Boelter + Blasius reference; ANSYS Fluent, SST k-omega, 12 inflation layers (first layer 10 um), y+ {n1['yplus_plain']:.1f} (plain) to {n1['yplus_tape']:.1f} (y = 3), 4 meshes, mesh 3 = {n1['mesh']['cells'][2]:.2f} million cells, plain-tube CFD within {n1['max_dev_c']:.1f} percent of the correlation;
Nu ratio {n1['nu_r_min']:.2f}-{n1['nu_r_max']:.2f}, f ratio {n1['f_r_min']:.2f}-{n1['f_r_max']:.2f}, TPF {n1['tpf_min']:.2f}-{n1['tpf_max']:.2f}, best at y = 3, Re 5,000 (experiment {i1['best_e']['tpf_e']:.2f}, CFD {i1['best_c']['tpf_c']:.2f}).
Problems: (1) CFD divergence, skewness 0.97 -> 0.82 (tape 0.1 -> 0.8 mm, 12 inflation layers, skewness limit 0.85); (2) heat balance error {i1['hb']['before']['imb']:.1f} -> {i1['hb']['after']['imb']:.1f} percent (annulus insulation + thermocouple calibration, offsets -0.30 to +0.40 K).
Creative idea: periodic single-pitch CFD model, {n1['t_old']:.1f} h -> {n1['t_new']:.1f} h per case ({n1['t_saved_pct']:.0f} percent less), about {n1['t_saved_h']:.0f} h saved over {n1['runs']} cases.
Standards: ASME V&V 20, ISO 5167-2, ISO/IEC Guide 98-3. Expanded uncertainty (k = 2): Nu {n1['u_nu']:.1f} percent, f {n1['u_f']:.1f} percent.

**P2 waste heat recovery unit** (DOCX + TXT calculation summary, 8 Aug 2016 - 26 May 2017, about 10 months, {UNI_B}, team of 3, client = thermal design lead; teammates Bikram Draftwell (mechanical design, drawings) and Layla Costwright (cost); supervisor Dr. Ingrid Fakestad; industry contact Mr. Oskar Fieldman):
500 kVA (400 kW) diesel generator, exhaust {n2['m_g']:.2f} kg/s at {n2['t_in']:.0f} deg C cooled to {n2['t_out']:.0f} deg C, Q = {n2['q']:.1f} kW, water {n2['w_in']:.0f} -> {n2['w_out']:.0f} deg C at {n2['m_w']:.2f} kg/s, LMTD {n2['lmtd']:.1f} K, U {n2['U']:.0f} W/m2K, F {n2['F']:.2f}, required area {n2['a_req']:.1f} m2;
final: {fin['rows']} rows inline, 5 mm fin pitch, 38 mm tubes with 16 mm fins, {fin['area']:.1f} m2, gas-side pressure drop {fin['dp'] / 1000:.1f} kPa (limit 3 kPa), payback {n2['payback']:.1f} years, capital cost {n2['capex']:,} SC.
Problems: (1) first design staggered 3 mm = {first['dp'] / 1000:.1f} kPa -> inline 5 mm = {fin['dp'] / 1000:.1f} kPa; (2) acid dew point about {n2['dew']:.0f} deg C (0.5 percent sulfur), exit gas raised {n2['t_out0']:.0f} -> {n2['t_out']:.0f} deg C, recovery {n2['q0']:.0f} -> {n2['q']:.0f} kW.
Creative idea: bypass diverter damper controlled by exit gas temperature (part-load bypass at 100/75/50 percent load: {pl[0]['b']:.1f}/{pl[1]['b']:.1f}/{pl[2]['b']:.1f} percent).
Standards: ISO 3046-1, ISO 8528-1, ASME Section VIII Division 1 (tube thickness {n2['t_req']:.2f} mm + 1.5 mm allowance, relief valve 0.9 MPa, hydrotest 1.3 MPa).

**P3 energy audit** (PDF + TXT test data, 5 Dec 2022 - 28 Apr 2023, about 5 months, current job {E2}, client mill Lakeside Textile Dyeing Mill, team of 4, client = lead energy engineer; teammates Hannah Gridley, Omar Voltwright, Priyanka Datafield; reviewed by Mr. Desmond Sampleford, mill maintenance head Mr. Tariq Gearwell):
8 TPH three-pass fire-tube oil-fired boiler, 10 bar(g); efficiency {n3['before']['eta']:.1f} -> {n3['after']['eta']:.1f} percent (O2 7.5 -> 4.0 percent, exit gas 240 -> 170 deg C, indirect method, ASME PTC 4);
condensate return 30 -> 75 percent, blowdown 6.5 -> 2.5 percent with flash heat recovery ({n3['q_recov']:.0f} kW), {n3['failed']} of {n3['traps']} traps failed open;
fuel {n3['F0']:.0f} -> {n3['F1']:.1f} kg/h ({n3['fuel_save_pct']:.1f} percent), net saving {n3['total_sc']:,.0f} SC/year, investment {n3['capex']:,} SC, payback {n3['payback_m']:.1f} months.
Problems: (1) steam meter {n3['meter_diff']:.1f} percent below the fuel balance (wet steam, dryness {n3['x0']:.3f}, no straight run) -> feed water and tank level cross-check, meter moved; (2) condensate contamination risk from the dye house -> conductivity monitor (50 uS/cm) and dump valve.
Creative idea: blowdown flash vessel (1.3 bar(a)) with a plate heat exchanger for make-up water. Standards: ASME PTC 4, ISO 50001, ISO 50002.

## What a correct run should show
- Document check: NO cross-check errors. The only note you may see is "company stamp could not be confirmed" for a letter: the app reads a letter as text and cannot see a stamp picture, but both letters do carry a stamp image (known app limit, not a file defect). Two education entries (one per transcript), each with all its semesters (bachelor 1-8, master 1-4); CV claims match the transcripts' universities and years; employment periods do not overlap; both letter periods lie inside the CV periods; the second letter's end date is "present".
- Both letters complete (all 9 checklist items true: letterhead, employment type, pay rate, period, job title, signature with email and phone, stamp, issue date, at least 5 duties).
- Project picker: the 3 projects above. P1 is tied to the master transcript's last 3 semesters (2, 3, 4), P2 to the bachelor transcript's last 3 (6, 7, 8); P3 is a work project. Each transcript has its own last 3 semesters.
- Source type decides the organisation name: P1 = {UNI_M}, P2 = {UNI_B}, P3 = {E2} (from the CV).
- Figures: standalone PNG files have descriptive names; the same pictures are embedded in each report with captions (and alt text in the DOCX).
- Per CE: only facts from these files. Anything not written here (for example the supervisor of P3, or a standard not listed) must stay `[MISSING: ...]`.
"""
